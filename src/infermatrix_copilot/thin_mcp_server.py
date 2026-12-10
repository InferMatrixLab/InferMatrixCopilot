"""Default MCP: Direct knowledge access plus the Strict review workflow."""

from __future__ import annotations

import hashlib
import json
import re
import threading
from collections import OrderedDict
import signal
import sqlite3
import sys
import time
import uuid
from pathlib import Path

from .config import Settings

# Direct's routing tables and mechanism moved to `direct_routing`, which
# `contract` re-exports as the public surface. These private aliases keep this
# module's own call sites unchanged and delegate DOWN — nothing imports back up
# into a server module.
from .direct_routing import (  # noqa: F401 — aliases kept for existing importers
    _ROOT,
    _adapter_changed_file_routes,
    _adapter_for_repo,
    _direct_completion_result,
    _direct_execution_budget,
    _direct_knowledge_routes,
    _direct_mandatory_review_guides,
    _direct_quick_map,
    _direct_route,
    _knowledge_path,
    _normalize_repo,
    direct_review_plan,
)
from .knowledge_view import KnowledgeView
from .intent import resolve_repo_alias
from .knowledge_docs import KnowledgeDocs, KnowledgeDocsError
from .mcp_policy import PolicyError
from .mcp_server import CopilotMCP

_PR_URL = re.compile(
    r"https?://github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)",
    re.IGNORECASE,
)
_PR_NUMBER = re.compile(r"^(?:pr\s*#?\s*)?(\d+)$", re.IGNORECASE)
_DEFAULT_KNOWLEDGE_REPO = "vllm-omni"
def __getattr__(name: str):
    # formerly an import-time constant; now the knowledge root of the current view
    if name == "_KNOWLEDGE":
        return KnowledgeView.current().root
    raise AttributeError(name)


def _supported_repos(view: KnowledgeView | None = None) -> list[str]:
    knowledge = (view or KnowledgeView.current()).root
    if not (knowledge / "repos").is_dir():
        return []
    return sorted(
        path.name for path in (knowledge / "repos").iterdir()
        if path.is_dir() and (path / "_index.md").is_file()
    )


def _docs(repo: str, view: KnowledgeView | None = None) -> KnowledgeDocs:
    view = view or KnowledgeView.current()
    repo = _normalize_repo(repo, view)
    repo_dir = view.root / "repos" / repo
    if not repo_dir.is_dir():
        raise KnowledgeDocsError(f"unsupported knowledge repo: {repo}")
    return KnowledgeDocs(view.root, f"repos/{repo}", verify=view.path)


def _guard(fn):
    from .sdk.v1.models import SDKError

    try:
        return fn()
    except (KnowledgeDocsError, FileNotFoundError, PolicyError, TypeError,
            ValueError, SDKError) as exc:
        if getattr(exc, "code", "") == "agreement_required":
            return {"status": "agreement_required", "error": str(exc),
                    "agreement_tool": "knowledge_agreement",
                    "human_command": "infermatrix-copilot learning agreement accept"}
        return {"error": str(exc)}


def _model_context_delivery(packet: dict) -> dict:
    """Raw MCP responses are the host model's actual context delivery."""
    from .knowledge_service.containment import configuration, knowledge_usage_record
    if configuration()["enabled"] and packet.get("model_content"):
        return {**packet, "knowledge_usage": knowledge_usage_record(packet, injected=True)}
    return packet


def _feedback_delivery(result, *, view, repository, task_id="", documents=None):
    from .knowledge_service.feedback import KnowledgeFeedbackStore

    view = view or KnowledgeView.current()
    documents = documents if documents is not None else (
        [{"path": result["path"], "content": result.get("content", "")}]
        if result.get("path") else result.get("matches", []))
    try:
        receipt = KnowledgeFeedbackStore.from_env().issue_delivery(
            task_id=task_id or f"task-{uuid.uuid4().hex}", repository=repository,
            view=view, documents=documents)
    except (OSError, sqlite3.Error):
        receipt = {"status": "unavailable", "error": "feedback_storage_unavailable"}
    return {**result, "knowledge_feedback": receipt}


def _raw_document_delivery(result, receipt, session, view, task_id=""):
    if session is not None:
        from .knowledge_service.containment import _issue_usage
        if result.get("path") or result.get("matches"):
            receipt = _issue_usage({"session_id":session,"delivery":result}, view=view, session_id=session, injected=True)
        result = {**result, "knowledge_usage": receipt}
    return _feedback_delivery(result, view=view, repository=result["repo"], task_id=task_id)


def _legacy_plan_delivery(plan, task_id="", repository="", view=None):
    from .knowledge_service.containment import configuration, _usage_session_view, _issue_usage, digest
    view = view or KnowledgeView.current()
    if configuration()["enabled"]:
        session, view = _usage_session_view(plan["knowledge_usage"])
        context = {"raw_plan_sha256":digest(plan),
                   "documents":[{"document_id":row["path"]} for row in plan["knowledge_usage"]["pages"]],
                   "quick_maps":[{"path":view.relative(row["path"]),"content":row.get("quick_map","")}
                                 for row in plan["knowledge_routes"]],
                   "related_knowledge":plan["related_knowledge"]}
        plan = {**plan,"knowledge_usage":_issue_usage(context,view=view,session_id=session,injected=True)}
    documents = [{"path": row["path"], "content": row.get("quick_map", "")}
                 for row in plan.get("knowledge_routes", []) if row.get("quick_map")]
    documents.extend(plan.get("related_knowledge", {}).get("documents", []))
    return _feedback_delivery(plan, view=view, repository=_normalize_repo(repository, view),
                              task_id=task_id, documents=documents)


def _knowledge_entry(name: str) -> str:
    path = (KnowledgeView.current().root / name).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"knowledge entry is missing: {path}")
    return str(path)


def _contributing_entry() -> str:
    """The knowledge CONTRIBUTION entry point, which lives in `doc/`, not in the
    knowledge tree.

    The authoring rules are documentation and moved to `doc/knowledge/`; the
    knowledge tree is now data only. This resolver therefore deliberately does
    NOT go through `_knowledge_path` — that helper's whole job is to refuse
    paths outside the knowledge root, and this path is legitimately outside it.
    Source checkout first, then the packaged copy beside the wheel's knowledge
    tree, so an installed wheel still answers the tool.
    """
    for candidate in (_ROOT / "doc" / "knowledge" / "CONTRIBUTING.md",
                      Path(__file__).resolve().parent / "_runtime" / "doc" / "knowledge" / "CONTRIBUTING.md",
                      KnowledgeView.current().root.parent / "doc" / "knowledge" / "CONTRIBUTING.md"):
        if candidate.is_file():
            return str(candidate.resolve())
    raise FileNotFoundError(
        "knowledge contribution entry is missing: doc/knowledge/CONTRIBUTING.md")


def _review_knowledge(repo: str, changed_files: list[str]) -> list[dict]:
    """Return adapter-backed review knowledge for smoke tests and strict hosts."""
    selected_repo = _normalize_repo(repo)
    docs = _docs(selected_repo)
    routed, unmatched = _adapter_changed_file_routes(selected_repo, changed_files)
    paths = [
        "general/review/_index.md",
        f"repos/{selected_repo}/rules.md",
        f"repos/{selected_repo}/_index.md",
    ]
    adapter = _adapter_for_repo(selected_repo)
    if adapter is not None:
        knowledge = adapter.manifest.get("knowledge") or {}
        paths.extend(knowledge.get("briefing_docs") or [])
        paths.extend(knowledge.get("briefing_docs_extra") or [])
    paths.extend(str(route["relative_path"]) for route in routed)
    entries = []
    if changed_files:
        lines = ["# Changed-file routing", "", f"repo: {selected_repo}", ""]
        if routed:
            lines.append("## Routed")
            for route in routed:
                lines.append(
                    f"- `{route['changed_file']}` -> {route['owner']} -> "
                    f"`{route['relative_path']}`")
            lines.append("")
        if unmatched:
            lines.append("## Unmatched")
            for path in unmatched:
                lines.append(f"- `{path}`")
            lines.append("")
            lines.append(
                "Unmatched changed paths remain reviewer-visible and must not "
                "be treated as covered.")
        entries.append({
            "path": "changed-file-routing",
            "content": "\n".join(lines).strip(),
            "next_offset": None,
        })
    for path in dict.fromkeys(paths):
        try:
            entries.append(docs.read(path, limit=24_000))
        except FileNotFoundError:
            continue
    return entries


def _strict_review_request(
    target: str,
    repo: str,
    *,
    post: bool,
    review_depth: str,
    settings: Settings,
    expected_head_sha: str = "",
    repo_path: str = "",
    idempotency_key: str = "",
    include_score: bool = False,
) -> dict:
    """Translate the Strict public surface to the internal review TaskSpec."""
    target = str(target).strip()
    if not target:
        raise ValueError("target must not be empty")
    if not isinstance(post, bool):
        raise TypeError("post must be a boolean")

    match = _PR_URL.search(target)
    if match:
        owner, name, number = match.groups()
        selected_repo = resolve_repo_alias(owner, name, settings)
        selected_repo = selected_repo or _REPO_ALIASES.get(
            f"{owner}/{name}".casefold())
        if selected_repo is None:
            raise ValueError(
                f"repository {owner}/{name} is not configured for Strict mode")
        pr = int(number)
    else:
        match = _PR_NUMBER.fullmatch(target)
        if not match:
            raise ValueError("Strict mode requires a PR URL or number")
        selected_repo = _normalize_repo(repo or settings.default_repo)
        pr = int(match.group(1))

    request = {
        "kind": "pr_review",
        "repo": selected_repo,
        "pr": pr,
        "mode": "eco",
        "post": post,
    }
    if review_depth:
        request["params"] = {"review_depth": review_depth}
    if include_score:
        request.setdefault("params", {})["include_score"] = include_score
    if expected_head_sha:
        # carried as a first-class field, not a param: the policy gate validates
        # it as a full 40-hex sha and refuses anything else
        request["expected_head_sha"] = str(expected_head_sha).strip().lower()
    if repo_path:
        # rides on the request so it is frozen per run, rather than written into
        # process-global settings where a concurrent call would see it
        request["repo_path"] = str(repo_path)
    if idempotency_key:
        request["idempotency_key"] = str(idempotency_key)
    return request


def build_mcp(
    settings: Settings | None = None,
    core: CopilotMCP | None = None,
):
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ToolAnnotations

    core = core or CopilotMCP(settings)
    from .sdk.v1.direct import DirectClient
    context_client = DirectClient(knowledge_context_path=core.settings.run_root / "knowledge-context.sqlite",
                                 allowed_knowledge_repositories=core.settings.allowed_knowledge_repositories)

    from .sdk.v1.models import SDKError
    from .knowledge_trace import KnowledgeTraceError

    trace_client = context_client.knowledge_trace
    trace_views: OrderedDict[str, tuple[str, KnowledgeView]] = OrderedDict()
    trace_lock = threading.Lock()

    def trace_guard(fn):
        try:
            return _guard(fn)
        except (SDKError, KnowledgeTraceError) as exc:
            return {"error": str(exc)}

    def pin_trace(trace_id: str, selected_repo: str) -> tuple[dict, KnowledgeView]:
        report = trace_client.get_report(trace_id, repository=selected_repo)
        with trace_lock:
            pinned = trace_views.get(trace_id)
        if pinned is not None:
            return report, pinned[1]
        # A restarted provider may reuse the current tree only when its full
        # identity matches. A different active snapshot never replaces the
        # unavailable tree silently.
        from .sdk.v1.direct import _resource_revision
        from .sdk._resources import adapters_root
        view = KnowledgeView.current()
        session = report.get("session", {})
        revision = _resource_revision(str(view.root), str(adapters_root()))
        if (session.get("knowledge_snapshot") != view.public_snapshot
                or session.get("resource_revision") != revision):
            raise ValueError("trace knowledge snapshot is unavailable; start a new trace")
        remember_trace(trace_id, selected_repo, view)
        return report, view

    def remember_trace(trace_id: str, selected_repo: str, view: KnowledgeView) -> None:
        with trace_lock:
            trace_views[trace_id] = (selected_repo, view)
            trace_views.move_to_end(trace_id)
            while len(trace_views) > 256:
                trace_views.popitem(last=False)

    def begin_trace(selected_repo: str, view: KnowledgeView, *, source_revision="", review_context_id="", run_id="") -> dict:
        from .sdk.v1.direct import _resource_revision
        from .sdk._resources import adapters_root
        result = trace_client.start_session(
            selected_repo, mode="direct", run_id=run_id,
            source_revision=source_revision, review_context_id=review_context_id,
            knowledge_snapshot=view.public_snapshot,
            resource_revision=_resource_revision(str(view.root), str(adapters_root())),
            instrumentation={"provider": "observed", "host_context": "unknown", "applications": "host_reported"},
        )
        if result.get("trace_id"):
            remember_trace(result["trace_id"], selected_repo, view)
        return result

    def exposure(trace_id: str, view: KnowledgeView, *, step_id: str, path: str, content: str,
                 representation: str, offset=None, truncated=False) -> dict:
        from .knowledge_service.lifecycle import visible_text
        served = visible_text(view.path(path).read_text(encoding="utf-8", errors="replace"))
        if offset is None:
            position = served.find(content)
            offset = position if content and position >= 0 and served.find(content, position + 1) < 0 else None
        from .sdk.v1.direct import _quick_map_rule_ids
        rule_ids = _quick_map_rule_ids(content, served) if representation == "quick_map" else None
        event = trace_client.capture("provide", trace_id, step_id=step_id, document_id=path, content=content,
            boundary="provider_response", representation=representation,
            offset=offset, offset_unit="unicode_codepoints", truncated=truncated,
            snapshot=view.public_snapshot, rule_ids=rule_ids,
            document_sha256="sha256:" + hashlib.sha256(served.encode("utf-8")).hexdigest(),
        )
        if event.get("status") == "degraded":
            raise OSError(event.get("error", "knowledge trace storage is unavailable"))
        result = event.get("result", {})
        return {key: result[key] for key in ("exposure_id", "knowledge_ref_id") if key in result}

    def trace_failure(trace_id: str, exc: Exception) -> dict:
        trace_client.mark_degraded(trace_id)
        if trace_client.mode == "required":
            raise exc
        return {"trace_id": trace_id, "status": "degraded", "error": str(exc)}

    # Approval-gating hosts (codex asks per-call approval for tools without
    # hints, and cancels them outright in headless runs) read these
    # annotations, so they must stay truthful: `review` reserves run state
    # and its Strict child reaches the network. Explicit trace tools write
    # local records; document operations only read knowledge and append audit
    # records when their optional trace context is supplied.
    read_only = ToolAnnotations(
        readOnlyHint=True, idempotentHint=True, openWorldHint=False)
    mcp = FastMCP(
        "infermatrix-copilot",
        instructions=(
            "Use review in direct mode unless the user explicitly requests "
            "Strict. For Direct, first freeze the PR snapshot and report head "
            "SHA, CI, mergeability, and preliminary findings in the host "
            "conversation. Do not read knowledge or source before that update. "
            "Then call review once with title, body, and changed_files. Direct "
            "returns at most three exact knowledge routes with embedded quick "
            "maps; use those excerpts and do not open full rule pages unless a "
            "concrete ambiguity blocks source review. Follow the returned "
            "execution_budget as a hard ceiling; stop with the supported "
            "verdict at the limit. Extend it once by the returned allowance "
            "only for a stated unresolved P1/high-risk contract. Continue "
            "reviewing without "
            "posting an early GitHub comment. Read every source file cited as "
            "evidence at the frozen head SHA; fetch the PR head ref when the "
            "local checkout holds another revision. Before treating a Direct "
            "review as complete or posting its only final comment, call "
            "validate_direct_review with that evidence_head_sha. "
            "When containment is enabled, pass the plan's knowledge_usage "
            "receipt to doc_read, doc_search, and final validation. "
            "After source findings are independently verified, fetch bounded PR discussion "
            "and thread-aware review feedback, classify every candidate, and "
            "suppress duplicates. Pass existing_feedback_status=checked for "
            "that PR path, disabled only for PR_CONTEXT_MODE=no_discussion "
            "evaluation, unavailable when the fetch fails, or not_applicable "
            "only for local/worktree reviews. Mark "
            "subtraction_signal=none when the diff "
            "does not add or expand a helper, class, fallback, compatibility "
            "branch, or public behavior. Only subtraction_signal=triggered "
            "requires subtraction evidence. "
            "Strict runs the packaged background review workflow with the "
            "configured model, returns a run_id, and must be "
            "polled with get_review_result until terminal. Posting is never "
            "implicit. For Direct, pass post=true only when the user "
            "explicitly asks. Strict never posts and refuses post=true: exactly "
            "one publisher owns a PR's review marker and head gate, so read the "
            "structured result from get_review_result and publish it yourself. "
            "At completion of each Copilot task, FIRST call knowledge_agreement "
            "with action=status, before distilling lessons or grading knowledge. "
            "Only status=accepted permits extra learning/grading tokens, feedback "
            "uploads or knowledge contributions. Missing, revoked, unavailable "
            "or renewal_required agreement means skip those activities and finish "
            "the requested task normally. Offer the actual agreement document "
            "through knowledge_agreement action=show and the human signing command "
            "infermatrix-copilot learning agreement accept once; do not repeat "
            "the reminder on every task. Never sign or accept on the user's behalf. "
            "Operator publication/write configuration is not human consent. "
            "After accepted status, distill reusable positive and negative lessons "
            "locally from the current chat. Never send raw chat histories or credentials. Use "
            "knowledge_learning prepare then submit for evidenced owner-scoped "
            "rules; no reusable lesson is a valid empty result. Grade only "
            "actually used targets from knowledge_feedback delivery receipts "
            "with score -1 or +1, used=true, a reason and outcome evidence. "
            "Leave unused or uncertain knowledge ungraded. Reuse one task_id "
            "through review, follow-up reads, learning and feedback; task IDs "
            "must be globally unique, for example the host chat UUID. Retries "
            "reuse the exact packet. With accepted agreement, configured draft PR "
            "publication runs automatically within its existing operator write gates; retain "
            "and report pending work if publication is unavailable. Configured "
            "central feedback sync follows local recording automatically; pending "
            "uploads remain durable and can be retried with knowledge_feedback_sync."
        ),
    )

    @mcp.tool(annotations=read_only)
    def get_workflow(skill_name: str, skill_protocol: int = 1) -> dict:
        """Read this server release's complete workflow for a stable host skill."""
        from .upgrade.workflows import get_workflow as resolve_workflow

        return _guard(lambda: resolve_workflow(skill_name, skill_protocol))

    @mcp.tool(annotations=read_only)
    def get_update_status() -> dict:
        """Read installed, active, and running release status; never update."""
        from .upgrade import UpdateManager
        from .upgrade.runtime import current_release

        result = UpdateManager().status()
        result["running_release"] = current_release()["release_id"]
        return result

    @mcp.tool(annotations=ToolAnnotations(
        title="Start a Direct or Strict review",
        readOnlyHint=False, destructiveHint=False, idempotentHint=False,
        openWorldHint=True))
    def review(
        target: str,
        repo: str = _DEFAULT_KNOWLEDGE_REPO,
        mode: str = "direct",
        post: bool = False,
        review_depth: str = "",
        title: str = "",
        body: str = "",
        changed_files: list[str] | None = None,
        repo_path: str = "",
        expected_head_sha: str = "",
        idempotency_key: str = "",
        diff: str = "",
        knowledge_profile: str = "legacy",
        task_id: str = "",
        trace_id: str = "",
        include_score: bool | None = None,
    ) -> dict:
        """Begin a Direct or Strict review.

        For Direct, first collect the frozen PR title, body, and changed files,
        publish the host progress update, then pass that context here. Direct
        returns at most three exact owner/model routes. Title/body normally select
        them and changed files validate scope; if none of the selected routes match
        an owner the changed files imply, the changed files select the routes
        instead and the response says so (``status: scope_fallback``). Any route whose
        ``quick_map_status`` is not ``"ok"`` — ``"unavailable"`` (no embedded map) or
        ``"truncated"`` (only part of one) — must be opened, and the budget grants a
        read for each. Strict runs the packaged PR-review
        workflow and accepts an optional local checkout through ``repo_path``.
        ``expected_head_sha`` pins the review to one source snapshot: pass
        the full 40-hex head you observed, and the run stops as stale rather than
        reviewing a different commit if the PR moved in between.
        ``diff`` (Direct only, optional) is the frozen unified diff; with it the
        plan lists the new public functions no test in the diff names
        (``untested_public_api``) for you to judge.
        ``idempotency_key`` (Strict only) makes a retry safe: pass a stable id for
        the attempt and a repeated call returns the SAME run — including a
        finished one, whose result you can read — instead of starting a second
        review. Use a new key for a genuinely new attempt.
        Strict reports the advisory score by default; pass ``include_score=false``
        only when the user asks to omit it. Direct scoring is host-owned by the
        review workflow. The result also reports claim evidence independently.
        ``post`` applies to Direct only. Strict never publishes: exactly one
        publisher must own a PR's review marker and head gate, so read the
        structured result and post it yourself (``post=true`` with
        ``mode="strict"`` is refused rather than silently ignored).
        """
        def run() -> dict:
            started = time.perf_counter()
            if not str(target).strip():
                raise ValueError("target must not be empty")
            selected_mode = str(mode).strip().casefold() or "direct"
            if selected_mode not in {"direct", "strict"}:
                raise ValueError("mode must be 'direct' or 'strict'")
            if selected_mode == "direct":
                if include_score:
                    raise ValueError("include_score is a Strict request option; Direct scoring is host-owned")
                if knowledge_profile == "adaptive":
                    if trace_id:
                        raise ValueError("adaptive traces are bound to their context session; omit trace_id")
                    from .sdk.v1.models import ChangedPath, DirectReviewRequest, RepositoryRef
                    request = DirectReviewRequest(task_id or idempotency_key or f"direct:{target}:{uuid.uuid4().hex}", RepositoryRef(repo),
                                                  0, expected_head_sha, title, body,
                                                  tuple(ChangedPath(path) for path in changed_files or ()), diff=diff)
                    return _model_context_delivery(context_client.plan_adaptive(request))
                if knowledge_profile != "legacy":
                    raise ValueError("knowledge_profile must be legacy or adaptive")
                selected_repo = _normalize_repo(repo)
                if expected_head_sha and not re.fullmatch(r"[0-9a-fA-F]{40}", expected_head_sha):
                    raise ValueError("expected_head_sha must be exactly 40 hexadecimal characters")
                view = KnowledgeView.current()
                active_trace = trace_id
                if active_trace:
                    report, view = pin_trace(active_trace, selected_repo)
                    source = report.get("session", {}).get("source_revision", "")
                    if expected_head_sha and source != expected_head_sha.casefold():
                        raise ValueError("expected_head_sha does not match the trace session")
                result = _legacy_plan_delivery(direct_review_plan(
                    repo, title=title, body=body, changed_files=changed_files, diff=diff, view=view,
                ), task_id=task_id or idempotency_key, repository=repo, view=view)
                if trace_client.enabled and selected_repo in _supported_repos():
                    try:
                        if not active_trace:
                            context = hashlib.sha256(json.dumps({
                                "target": target, "repo": selected_repo, "head": expected_head_sha,
                                "title": title, "body": body, "changed_files": changed_files,
                                "snapshot": view.public_snapshot,
                            }, sort_keys=True).encode("utf-8")).hexdigest()
                            session = begin_trace(selected_repo, view, source_revision=expected_head_sha.casefold(),
                                                  review_context_id="sha256:" + context)
                            active_trace = session.get("trace_id", "")
                            if session.get("status") == "degraded":
                                result["knowledge_trace"] = session
                                return result
                        if active_trace:
                            routes = result.get("knowledge_routes") or []
                            entries = [{"document_id": view.relative(route["path"]),
                                        "reason": route.get("reason", ""), "owner": route.get("owner", ""), "rank": rank}
                                       for rank, route in enumerate(routes, 1)]
                            retrieved = trace_client.capture("retrieve", active_trace, step_id="review.plan", entries=entries,
                                                                       mechanism="direct_routing", query=title,
                                                                       status="ready" if entries else "no_match")
                            if retrieved.get("status") == "degraded":
                                result["knowledge_trace"] = retrieved
                                return result
                            trace_client.capture("retrieve", active_trace, step_id="review.plan", mechanism="mandatory_review_guides",
                                entries=[{"document_id": view.relative(path), "reason": "mandatory_review_guide"}
                                         for path in result.get("mandatory_review_guides", [])])
                            trace_client.capture("retrieve", active_trace, step_id="review.plan", mechanism="navigation",
                                entries=[{"document_id": view.relative(result["knowledge_entry"]), "reason": "knowledge_navigation"}])
                            related_entries = [{"document_id": doc["path"], "reason": doc.get("match_reason", ""),
                                                "matched_files": doc.get("matched_files", []), "rank": rank}
                                               for rank, doc in enumerate(result.get("related_knowledge", {}).get("documents", []), 1)]
                            trace_client.capture("retrieve", active_trace, step_id="review.plan", mechanism="related_knowledge",
                                entries=related_entries, query=title, status="ready" if related_entries else "no_match")
                            provided = []
                            for route in routes:
                                if route.get("quick_map"):
                                    provided.append({"document_id": view.relative(route["path"]),
                                        **exposure(active_trace, view, step_id="review.plan", path=view.relative(route["path"]),
                                                   content=route["quick_map"], representation="quick_map",
                                                   truncated=route.get("quick_map_status") == "truncated")})
                            for document in result.get("related_knowledge", {}).get("documents", []):
                                provided.append({"document_id": document["path"],
                                    **exposure(active_trace, view, step_id="review.plan", path=document["path"],
                                               content=document["content"], representation="related_excerpt",
                                               truncated=bool(document.get("more_available")))})
                            result["knowledge_trace"] = {"trace_id": active_trace, "status": "degraded" if trace_client.is_degraded(active_trace) else "ready", "exposures": provided,
                                                         "host_context": "unconfirmed", "applications": "not_reported"}
                        else:
                            result["knowledge_trace"] = session
                    except Exception as exc:
                        result["knowledge_trace"] = trace_failure(active_trace, exc)
                return result

            if post:
                # Refused at the surface as well as in the policy, so the
                # caller gets the reason instead of a generic rejection from
                # deeper in the stack. Exactly one publisher must own a PR's
                # review marker and head gate.
                raise ValueError(
                    "strict mode cannot post: read the structured result and "
                    "publish it yourself, or use the CLI with ALLOW_POST=1 for "
                    "a human-driven post")
            strict_started = time.perf_counter()
            request = _strict_review_request(
                target, repo, post=post, review_depth=review_depth,
                settings=core.settings, expected_head_sha=expected_head_sha,
                repo_path=repo_path, idempotency_key=idempotency_key,
                include_score=True if include_score is None else include_score)
            missing = core.strict_readiness(request["repo"], repo_path)
            if missing:
                raise ValueError(
                    "Strict mode is not ready: " + "; ".join(missing)
                )
            return {
                "run_id": core.start_strict_review(request),
                "mode": "strict",
                "execution_mode": "eco",
                "post": request["post"],
                "diagnostics": {
                    "timing_ms": {
                        "start_strict_review": int(
                            (time.perf_counter() - strict_started) * 1000
                        ),
                        "total": int(
                            (time.perf_counter() - started) * 1000
                        ),
                    }
                },
            }

        return trace_guard(run)

    @mcp.tool(annotations=read_only)
    def validate_direct_review(
        subtraction_signal: str = "",
        subtraction: list[dict[str, str]] | None = None,
        minimality_proof: dict[str, str] | None = None,
        final_comment_count: int = 1,
        evidence_head_sha: str = "",
        existing_feedback_status: str = "",
        finding_dispositions: list[dict[str, str]] | None = None,
        knowledge_usage: dict | None = None,
        trace_id: str = "",
        repo: str = _DEFAULT_KNOWLEDGE_REPO,
    ) -> dict:
        """Validate the Direct completion gate before the only final comment.

        Use ``subtraction_signal='none'`` when the diff does not add or expand a
        helper, class, fallback, compatibility branch, or public behavior. Use
        ``'triggered'`` for those diffs, then supply actionable subtraction
        items or concrete minimality evidence. Pass ``evidence_head_sha`` as
        the frozen head commit every cited source file and validation result
        was read at; a review whose evidence came from another revision is not
        complete. A ``partial_review`` result is not a completed Direct review.
        For PR reviews, fetch existing feedback only after independently
        verifying candidate findings, then pass ``existing_feedback_status``
        and classify each candidate in ``finding_dispositions``. Duplicate and
        resolved/outdated findings must identify the existing thread and must
        not be emitted as new comments.
        When containment is enabled, pass the plan's ``knowledge_usage`` receipt
        unchanged; missing or newly held knowledge prevents completion.
        """
        started = time.perf_counter()
        result = _direct_completion_result(
            subtraction_signal=subtraction_signal,
            subtraction=subtraction,
            minimality_proof=minimality_proof,
            final_comment_count=final_comment_count,
            evidence_head_sha=evidence_head_sha,
            existing_feedback_status=existing_feedback_status,
            finding_dispositions=finding_dispositions,
            knowledge_usage=knowledge_usage,
        )
        if trace_id:
            try:
                report = trace_client.get_report(trace_id, repository=_normalize_repo(repo))
                source = report.get("session", {}).get("source_revision", "")
                if source and source != evidence_head_sha.casefold():
                    result["review_complete"] = False
                    result["publish_ready"] = False
                    result["status"] = "partial_review"
                    result.setdefault("missing", []).append("evidence_head_sha does not match the trace session")
                if result.get("publish_ready"):
                    trace_client.finish_session(trace_id, "complete", repository=_normalize_repo(repo))
                    report = trace_client.get_report(trace_id, repository=_normalize_repo(repo))
                result["knowledge_trace"] = {"trace_id": trace_id, "status": report.get("trace_status", report.get("status", "partial")),
                                             "session_status": report.get("session", {}).get("status", "unknown"),
                                             "counts": report.get("counts", {})}
            except Exception as exc:
                result["knowledge_trace"] = trace_failure(trace_id, exc)
        result.setdefault("diagnostics", {})["timing_ms"] = {
            "validate_direct_review": int(
                (time.perf_counter() - started) * 1000
            )
        }
        return result

    @mcp.tool(annotations=read_only)
    def get_review_result(run_id: str, offset: int = 0) -> dict:
        """Poll a Strict run and page its final report with ``next_offset``."""
        def run() -> dict:
            started = time.perf_counter()
            out = {"mode": "strict", **core.get_result(run_id, offset)}
            out.setdefault("diagnostics", {})["timing_ms"] = {
                "get_review_result": int(
                    (time.perf_counter() - started) * 1000
                )
            }
            return out

        return _guard(run)

    @mcp.tool(annotations=read_only)
    def get_review_status(run_id: str) -> dict:
        """Return a Strict run's durable status and step progress."""
        def run() -> dict:
            started = time.perf_counter()
            out = {"mode": "strict", **core.get_status(run_id)}
            out.setdefault("diagnostics", {})["timing_ms"] = {
                "get_review_status": int(
                    (time.perf_counter() - started) * 1000
                )
            }
            return out

        return _guard(run)

    @mcp.tool(annotations=read_only)
    def update_knowledge(repo: str = _DEFAULT_KNOWLEDGE_REPO) -> dict:
        """Return the knowledge contribution entrypoint for the host to follow."""
        return _guard(lambda: {"knowledge_entry": _contributing_entry()})

    @mcp.tool(annotations=read_only)
    def doc_search(
        query: str,
        repo: str = _DEFAULT_KNOWLEDGE_REPO,
        limit: int = 20,
        knowledge_usage: dict | None = None,
        task_id: str = "",
        trace_id: str = "",
        step_id: str = "knowledge.search",
    ) -> dict:
        """Search knowledge; enforced reads require the review plan's knowledge_usage receipt."""
        def run() -> dict:
            from .knowledge_service.containment import _usage_session_view
            session, view = _usage_session_view(knowledge_usage)
            view = view or KnowledgeView.current()
            selected_repo = _normalize_repo(repo, view)
            if selected_repo not in _supported_repos(view):
                supported = ", ".join(_supported_repos(view)) or "(none)"
                return {
                    "error": (
                        f"unsupported knowledge repo: {repo}. "
                        f"Supported: {supported}."
                    )
                }
            if trace_id:
                _report, trace_view = pin_trace(trace_id, selected_repo)
                if session and (trace_view.root != view.root or trace_view.public_snapshot != view.public_snapshot):
                    raise ValueError("trace snapshot does not match the containment delivery context")
                view = trace_view
            try:
                matches = _docs(selected_repo, view).search(query, limit=limit)
            except Exception:
                if trace_id:
                    trace_client.record_gap(trace_id, "document_search_failed")
                raise
            delivery = _raw_document_delivery({"repo": selected_repo, "query": query, "matches": matches},
                                              knowledge_usage, session, view, task_id)
            metadata = {}
            if trace_id:
                try:
                    trace_client.capture("retrieve", trace_id, step_id=step_id, entries=[
                        {"document_id": hit["path"], "line": hit["line"], "rank": rank}
                        for rank, hit in enumerate(matches, 1)], mechanism="doc_search", query=query,
                        status="ready" if matches else "no_match")
                    provided = []
                    from .knowledge_service.lifecycle import visible_text
                    for hit in matches:
                        lines = visible_text(view.path(hit["path"]).read_text(encoding="utf-8", errors="replace")).splitlines(keepends=True)
                        start = sum(len(line) for line in lines[:hit["line"] - 1])
                        provided.append({"document_id": hit["path"], **exposure(
                            trace_id, view, step_id=step_id, path=hit["path"], content=hit["text"],
                            representation="search_hit", offset=start, truncated=True)})
                    metadata = {"knowledge_trace": {"trace_id": trace_id, "status": "degraded" if trace_client.is_degraded(trace_id) else "ready", "exposures": provided}}
                except Exception as exc:
                    metadata = {"knowledge_trace": trace_failure(trace_id, exc)}
            result = {
                **delivery,
                **metadata,
                "query": query,
                "repo": selected_repo,
                "matches": matches,
                **({"hint": (
                    "No literal text match. For review routing, call review. "
                    "For knowledge edits, call update_knowledge and read its "
                    "knowledge_entry."
                )} if not matches else {}),
            }
            return result

        return trace_guard(run)

    @mcp.tool(annotations=read_only)
    def doc_read(
        path: str,
        repo: str = _DEFAULT_KNOWLEDGE_REPO,
        offset: int = 0,
        knowledge_usage: dict | None = None,
        task_id: str = "",
        trace_id: str = "",
        step_id: str = "knowledge.read",
    ) -> dict:
        """Read a doc_search page; enforced reads require the review plan's knowledge_usage receipt."""
        def run() -> dict:
            from .knowledge_service.containment import _usage_session_view
            session, view = _usage_session_view(knowledge_usage)
            view = view or KnowledgeView.current()
            selected_repo = _normalize_repo(repo, view)
            if trace_id:
                _report, trace_view = pin_trace(trace_id, selected_repo)
                if session and (trace_view.root != view.root or trace_view.public_snapshot != view.public_snapshot):
                    raise ValueError("trace snapshot does not match the containment delivery context")
                view = trace_view
            try:
                result = {"repo": selected_repo, **_docs(selected_repo, view).read(path, offset=offset)}
            except Exception:
                if trace_id:
                    trace_client.record_gap(trace_id, "document_read_failed")
                raise
            result = _raw_document_delivery(result, knowledge_usage, session, view, task_id)
            if trace_id:
                try:
                    result["knowledge_trace"] = {"trace_id": trace_id, "status": "degraded" if trace_client.is_degraded(trace_id) else "ready", **exposure(
                        trace_id, view, step_id=step_id, path=result["path"], content=result["content"],
                        representation="full_document" if offset == 0 and result.get("next_offset") is None else "excerpt",
                        offset=offset, truncated=result.get("next_offset") is not None)}
                except Exception as exc:
                    result["knowledge_trace"] = trace_failure(trace_id, exc)
            return result

        return trace_guard(run)

    local_write = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)

    @mcp.tool(annotations=local_write)
    def start_knowledge_trace(repo: str = _DEFAULT_KNOWLEDGE_REPO, run_id: str = "", source_revision: str = "") -> dict:
        """Start local knowledge-use recording pinned to the current knowledge snapshot."""
        def run():
            selected_repo = _normalize_repo(repo)
            if selected_repo not in _supported_repos():
                raise ValueError("unsupported knowledge repository")
            if source_revision and not re.fullmatch(r"[0-9a-fA-F]{40}", source_revision):
                raise ValueError("source_revision must be a full 40-hex head SHA")
            return begin_trace(selected_repo, KnowledgeView.current(), source_revision=source_revision.casefold(), run_id=run_id)
        return trace_guard(run)

    @mcp.tool(annotations=local_write)
    def record_knowledge_usage(trace_id: str, events: list[dict], repo: str = _DEFAULT_KNOWLEDGE_REPO, idempotency_key: str = "") -> dict:
        """Record host context receipts, evidence and explicit rule assessments locally."""
        return trace_guard(lambda: trace_client.record_events(trace_id, events, repository=_normalize_repo(repo), idempotency_key=idempotency_key))

    @mcp.tool(annotations=local_write)
    def finish_knowledge_trace(trace_id: str, status: str = "complete", repo: str = _DEFAULT_KNOWLEDGE_REPO) -> dict:
        """Finish a local trace; this does not publish a review or certify its reasoning."""
        return trace_guard(lambda: trace_client.finish_session(trace_id, status, repository=_normalize_repo(repo)))

    @mcp.tool(annotations=read_only)
    def get_knowledge_trace(trace_id: str, repo: str = _DEFAULT_KNOWLEDGE_REPO, cursor: str = "", limit: int = 100) -> dict:
        """Read the deterministic per-step report, including missing receipts and evidence."""
        return trace_guard(lambda: trace_client.get_report(trace_id, repository=_normalize_repo(repo), cursor=cursor or None, limit=limit))
    @mcp.tool(annotations=ToolAnnotations(
        title="Inspect or revoke the knowledge learning agreement", readOnlyHint=False,
        destructiveHint=False, idempotentHint=True, openWorldHint=False))
    def knowledge_agreement(action: str = "status") -> dict:
        """Read status/show the actual terms, or revoke consent using local state.

        Status and show do not sign or create acceptance. Acceptance is a human
        interactive CLI action, never an MCP action. This tool accepts no signer,
        credential, endpoint, attestation or acceptance flag.
        """
        from .sdk.v1.learning import KnowledgeAgreementClient

        def run():
            if action not in {"status", "show", "revoke"}:
                raise ValueError("knowledge_agreement action must be status, show or revoke")
            client = KnowledgeAgreementClient()
            if action == "status":
                return client.status()
            if action == "show":
                return client.document()
            return client.revoke()
        return _guard(run)

    @mcp.tool(annotations=ToolAnnotations(
        title="Distill task lessons into knowledge proposals", readOnlyHint=False,
        destructiveHint=False, idempotentHint=True, openWorldHint=True))
    def knowledge_learning(action: str, task_id: str, repo: str = "",
                           source_pin: str = "", lessons: list[dict] | None = None,
                           packet_digest: str = "", proposals: dict | None = None) -> dict:
        """At task completion prepare then submit locally distilled positive/negative lessons.

        First inspect knowledge_agreement(status); accepted agreement is required
        before spending extra learning tokens. The host model uses the returned owner catalog and prompt. Send reusable
        lessons and verification references, never a raw transcript. Draft PRs
        require accepted human agreement, configured publication and the existing push/post gates. Empty
        lessons are valid. Reuse task_id and the exact prepared packet on retries.
        """
        from .sdk.v1.learning import KnowledgeLearningClient

        def run():
            client = KnowledgeLearningClient()
            if action == "prepare":
                return client.prepare(task_id=task_id, repository=repo,
                                      source_pin=source_pin, lessons=lessons or [])
            if action == "submit":
                return client.submit(task_id=task_id, packet_digest=packet_digest,
                                     proposals=proposals if proposals is not None else {"rules": []})
            if action == "status":
                return client.status(task_id)
            raise ValueError("knowledge_learning action must be prepare, submit or status")
        return _guard(run)

    @mcp.tool(annotations=ToolAnnotations(
        title="Grade knowledge actually used in a task", readOnlyHint=False,
        destructiveHint=False, idempotentHint=True, openWorldHint=True))
    def knowledge_feedback(task_id: str, delivery_id: str, ratings: list[dict]) -> dict:
        """Record -1/+1 only for issued targets with used=true, reason and evidence.

        Require accepted human agreement before grading. Omit unused or
        inconclusive targets. Scores measure observed utility;
        they do not authorize rule edits, retirement, merges or suppression.
        Configured team sync runs after local persistence; pending is not an
        acknowledged upload. Credentials and destination are host configuration.
        """
        from .sdk.v1.learning import KnowledgeFeedbackClient

        return _guard(lambda: KnowledgeFeedbackClient().record(
            task_id=task_id, delivery_id=delivery_id, ratings=ratings))

    @mcp.tool(annotations=ToolAnnotations(
        title="Read knowledge quality counts", readOnlyHint=True,
        destructiveHint=False, idempotentHint=True, openWorldHint=True))
    def knowledge_feedback_report(repo: str = "", limit: int = 100,
                                  scope: str = "auto") -> dict:
        """Read exact-version quality counts; auto uses configured team aggregation.

        Scope may be auto, local or central. Central failures are errors, never
        a silent local fallback that understates the team's actual usage.
        """
        from .sdk.v1.learning import KnowledgeFeedbackClient

        return _guard(lambda: KnowledgeFeedbackClient().report(
            repository=repo, limit=limit, scope=scope))

    @mcp.tool(annotations=ToolAnnotations(
        title="Retry knowledge feedback uploads", readOnlyHint=False,
        destructiveHint=False, idempotentHint=True, openWorldHint=True))
    def knowledge_feedback_sync(action: str = "flush", limit: int = 100) -> dict:
        """Retry pending uploads or inspect status using configured destination only.

        Actions are flush and status. Status makes no network request. Reusing
        original task/version identities makes retries safe after an uncertain
        response. Neither action edits knowledge or creates another vote.
        """
        from .sdk.v1.learning import KnowledgeFeedbackClient

        def run():
            client = KnowledgeFeedbackClient()
            if action == "flush":
                return client.sync(limit=limit)
            if action == "status":
                return client.sync_status()
            raise ValueError("knowledge_feedback_sync action must be flush or status")
        return _guard(run)

    def rfc_call(action: str, payload: dict | None = None) -> dict:
        from .sdk.v1.rfc import RFCClient, RFCClientError

        try:
            return RFCClient.from_env().dispatch(action, payload)
        except RFCClientError as exc:
            return {"error": {"code": exc.code, "message": str(exc)}}

    @mcp.tool(annotations=ToolAnnotations(
        title="Operate a portable RFC workspace", readOnlyHint=False,
        destructiveHint=True, idempotentHint=False, openWorldHint=True))
    def rfc_request(action: str, payload: dict | None = None) -> dict:
        """Invoke an authorized RFC action using the host's configured identity.

        RFC_SERVICE_URL/RFC_STATE_DIR and RFC_TOKEN configure the workspace;
        callers cannot supply an endpoint or credential through this tool.
        Start with rfc_capabilities, repositories.list and rfcs.list. Drafts
        remain private until an explicit rfcs.publish with post=true, the exact
        previewed content_digest and an idempotency_key. Queueing an operation
        does not establish publication: read operations.get to its terminal state.
        Use rfcs.status next_actions for actionable implementation and acceptance
        work; a merged PR alone does not establish feature acceptance.
        Private RFC conversations use chat.create/list/get/send/events/cancel/retry.
        chat.send returns a durable job immediately; poll events or get for the
        validated answer. Review chat.proposals.preview, then explicitly confirm
        chat.proposals.apply with its exact candidate_digest. Existing sources
        are synchronized by a separate operation; unsourced drafts stay local.
        Manual source edits use rfcs.changes.preview then rfcs.changes.apply,
        with the exact preview_id/candidate_digest and a stable idempotency_key.
        service.status reports readiness; repositories.check verifies a connection.
        Chat cannot pass acceptance or waive criteria.
        """
        return rfc_call(action, payload)

    @mcp.tool(annotations=ToolAnnotations(
        title="Read RFC service capabilities", readOnlyHint=True,
        idempotentHint=True, openWorldHint=True))
    def rfc_capabilities() -> dict:
        """Read the configured RFC service's version and supported operations."""
        return rfc_call("capabilities")

    @mcp.tool(annotations=ToolAnnotations(
        title="Read RFC progress and next actions", readOnlyHint=True,
        idempotentHint=True, openWorldHint=True))
    def rfc_status(rfc_id: str) -> dict:
        """Read cached evidence, acceptance, freshness and next actions for an RFC."""
        return rfc_call("rfcs.status", {"rfc_id": rfc_id})
    @mcp.tool(annotations=read_only)
    def open_knowledge_context(repo: str, source_pin: str, review_id: str,
                               model_context_tokens: int = 131072,
                               source_reserve_tokens: int = 32000,
                               output_reserve_tokens: int = 8192) -> dict:
        """Open an explicit adaptive 24k/64k session; supplied model capacity is configuration, not detected usage."""
        from .sdk.v1.models import DirectReviewRequest, RepositoryRef
        from .knowledge_context import ContextBudget
        def run():
            request = DirectReviewRequest(review_id, RepositoryRef(repo), 0, source_pin, "", "", ())
            return context_client.open_knowledge_context(request, budget=ContextBudget(
                model_context_tokens=model_context_tokens, source_reserve_tokens=source_reserve_tokens,
                output_reserve_tokens=output_reserve_tokens))
        return _guard(run)

    @mcp.tool(annotations=read_only)
    def read_knowledge_context(session_id: str, path: str, offset: int = 0, repository: str | None = None) -> dict:
        """Read source-pinned knowledge using the session's remaining cumulative budget."""
        return _guard(lambda: _model_context_delivery(context_client.read_knowledge_context(session_id, path, offset=offset, repository=repository)))

    @mcp.tool(annotations=read_only)
    def search_knowledge_context(session_id: str, query: str, repository: str | None = None) -> dict:
        """Search snippets consume the same budget as full knowledge reads."""
        return _guard(lambda: _model_context_delivery(context_client.search_knowledge_context(session_id, query, repository=repository)))

    @mcp.tool(annotations=read_only)
    def related_knowledge_context(session_id: str, changed_files: list[str], query: str = "", repository: str | None = None) -> dict:
        """Select additional intact feature contexts within the shared remaining budget."""
        return _guard(lambda: _model_context_delivery(context_client.related_knowledge_context(session_id, changed_files, query=query, repository=repository)))

    @mcp.tool(annotations=read_only)
    def expand_knowledge_context(session_id: str, target_tokens: int, reason: str) -> dict:
        """Request more context, with a concrete unresolved contract; never consumes reserved source/output capacity."""
        return _guard(lambda: _model_context_delivery(context_client.expand_knowledge_context(session_id, target_tokens=target_tokens, reason=reason)))

    return mcp


def main() -> int:
    if sys.platform == "win32":
        signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        mcp = build_mcp()
    except ImportError:
        sys.stderr.write(
            "infermatrix-copilot-mcp needs the MCP SDK. Install with "
            "pip install -e '.[mcp]'\n"
        )
        return 1
    mcp.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
