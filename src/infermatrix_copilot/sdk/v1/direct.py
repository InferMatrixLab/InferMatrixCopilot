"""Typed Direct-review client backed by immutable wheel resources."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import re
import threading
import uuid
from copy import deepcopy
from collections import OrderedDict
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import Any
from ...knowledge_service.containment import (
    ContainmentError, configured, configuration, _issue_usage, knowledge_availability_check, with_containment,
)

from ... import __version__
from .._resources import adapters_root
from .models import (
    DIRECT_API_VERSION,
    KNOWLEDGE_API_VERSION,
    QUALITY_API_VERSION,
    SDK_API_VERSION,
    STRICT_API_VERSION,
    Capabilities,
    DirectCompletionDecision,
    DirectCompletionRequest,
    DirectReviewPlan,
    DirectReviewRequest,
    DocumentNotFoundError,
    DocumentPage,
    DocumentRef,
    InvalidRequestError,
    KnowledgeRoute,
    UnsupportedRepositoryError,
)

_EXCERPT_BYTES = 64 * 1024
_DEFAULT_CONTEXT_LIMIT = 256
_FULL_SHA = re.compile(r"[0-9a-fA-F]{40}")
_CONTEXT_ID = re.compile(r"sha256:[0-9a-f]{64}")


def _document_rule_ids(document: DocumentRef) -> tuple[str, ...]:
    """Never count a mention, withheld rule, or undisclosed tail as delivered."""
    from ...knowledge_trace import extract_rule_sections

    return tuple(dict.fromkeys(
        section["rule_id"] for section in extract_rule_sections(document.excerpt)
        if section["has_body"]
    ))


def _quick_map_rule_ids(content: str, source_content: str) -> list[str]:
    """Resolve explicit map references against actual definitions in the page.

    Maps sometimes abbreviate adjacent IDs (``SCHED-1a/1b``). Only expansions
    that exist as actual source sections are accepted; prose never invents IDs.
    """
    from ...knowledge_trace import extract_rule_sections

    known = {section["rule_id"] for section in extract_rule_sections(source_content)}
    found = known.intersection(re.findall(r"(?<![\w-])[\w-]+(?![\w-])", content))
    for match in re.finditer(r"(?<![\w-])([A-Z][A-Z0-9_]*(?:-[A-Z0-9_]+)*-)(\d+[a-z0-9]*)(?![\w-])((?:\s*/\s*\d+[a-z0-9]*)+)(?![\w-])", content):
        prefix, first, suffix = match.groups()
        for number in [first, *re.findall(r"\d+[a-z0-9]*", suffix)]:
            rule_id = prefix + number
            if rule_id in known:
                found.add(rule_id)
    return sorted(found)


def _distribution_version() -> str:
    try:
        installed = importlib.metadata.version("infermatrix-copilot")
    except importlib.metadata.PackageNotFoundError:
        return __version__
    # Editable environments can retain stale dist-info while importing newer
    # source.  The built-wheel smoke separately asserts metadata equality; at
    # runtime the loaded provider code must never advertise an older artifact.
    return installed if installed == __version__ else __version__


def _sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


@lru_cache(maxsize=8)
def _resource_revision(knowledge_dir: str, adapters_dir: str) -> str:
    """Hash shipped source data, excluding interpreter-generated artifacts."""
    digest = hashlib.sha256()
    for namespace, root_value in (
        ("knowledge", knowledge_dir),
        ("adapters", adapters_dir),
    ):
        root = Path(root_value)
        digest.update(namespace.encode("utf-8"))
        digest.update(b"\0")
        paths = (
            path for path in root.rglob("*")
            if path.is_file()
            and "__pycache__" not in path.parts
            and path.suffix not in {".pyc", ".pyo"}
        )
        for path in sorted(paths):
            digest.update(path.relative_to(root).as_posix().encode("utf-8"))
            digest.update(b"\0")
            digest.update(path.read_bytes())
            digest.update(b"\0")
    return "sha256:" + digest.hexdigest()


def get_capabilities(
    *,
    max_strict_workers: int = 1,
    supports_file_locking: bool = True,
) -> Capabilities:
    """Return the SDK/distribution/resource handshake without starting a server."""
    from ...knowledge_service.curation import _apply_supported

    from ...knowledge_view import KnowledgeView

    view = KnowledgeView.current()
    knowledge = view.root
    adapters = adapters_root()
    from ...kb_service.repo_spec import list_snapshot_repos
    repositories = tuple(binding.repo_id for binding in list_snapshot_repos(view))
    locking = bool(supports_file_locking)
    return Capabilities(
        distribution_version=_distribution_version(),
        sdk_api_version=SDK_API_VERSION,
        direct_api_version=DIRECT_API_VERSION,
        strict_api_version=STRICT_API_VERSION,
        quality_api_version=QUALITY_API_VERSION,
        knowledge_api_version=KNOWLEDGE_API_VERSION,
        resource_revision=_resource_revision(str(knowledge), str(adapters)),
        supported_repositories=repositories,
        supports_expected_head=True,
        supports_structured_result=True,
        supports_post_false=True,
        supports_file_locking=locking,
        supports_idempotent_strict_start=locking,
        supports_quality_review=True,
        supports_knowledge_curation=locking and _apply_supported(),
        max_strict_workers=int(max_strict_workers),
    )


@dataclass(frozen=True)
class _IssuedContext:
    expected_head_sha: str
    resource_revision: str
    carried_findings: tuple[dict, ...] = ()
    knowledge_view: Any = None
    knowledge_usage: dict | None = None
    task_id: str = ""
    repository: str = ""
    trace_id: str = ""
    trace_metadata: Any = None


class DirectClient:
    """The supported embedded Direct-review API.

    Completion validation is intentionally bound to plans issued by this
    client instance.  The registry is bounded so a long-running review host
    cannot grow memory without limit. Repeating an identical review context
    reuses its trace; use a new review_id for a new attempt.
    """

    def __init__(self, *, max_issued_contexts: int = _DEFAULT_CONTEXT_LIMIT,
                 knowledge_context_path: str | Path | None = None,
                 allowed_knowledge_repositories: tuple[str, ...] = (),
                 knowledge_maintenance: dict | None = None,
                 trace_root: str | Path | None = None, trace_mode: str | None = None) -> None:
        if max_issued_contexts < 1:
            raise InvalidRequestError("max_issued_contexts must be >= 1")
        self._adapters = adapters_root()
        self._max_issued_contexts = int(max_issued_contexts)
        self._issued_contexts: OrderedDict[str, _IssuedContext] = OrderedDict()
        self._context_lock = threading.RLock()
        self._knowledge_context_path = Path(knowledge_context_path) if knowledge_context_path else \
            Path.home() / ".infermatrix-copilot" / "knowledge-context.sqlite"
        self._knowledge_context_services: dict[str, Any] = {}
        self._allowed_knowledge_repositories = tuple(allowed_knowledge_repositories)
        self._knowledge_maintenance = knowledge_maintenance
        from .knowledge_trace import KnowledgeTraceClient

        self.knowledge_trace = KnowledgeTraceClient(root=trace_root, mode=trace_mode)

    @staticmethod
    def _view():
        # Resolved per request: an activated knowledge snapshot takes effect on
        # the next request, and one request never mixes two trees.
        from ...knowledge_view import KnowledgeView

        return KnowledgeView.current()

    @property
    def resource_revision(self) -> str:
        return self._revision(self._view().root)

    def _revision(self, knowledge: Path) -> str:
        return _resource_revision(str(knowledge), str(self._adapters))

    def capabilities(self) -> Capabilities:
        return get_capabilities()

    @staticmethod
    def _feedback(view, task_id: str, repository: str, documents: list[dict]) -> dict:
        import sqlite3

        from ...knowledge_service.agreement import AgreementStore
        from ...knowledge_service.feedback import KnowledgeFeedbackStore

        if AgreementStore.from_env().status()["status"] != "accepted":
            return {"status": "agreement_required", "protocol": "knowledge-feedback/1", "targets": []}

        try:
            return KnowledgeFeedbackStore.from_env().issue_delivery(
                task_id=task_id, repository=repository, view=view, documents=documents)
        except (OSError, sqlite3.Error):
            return {"status": "unavailable", "error": "feedback_storage_unavailable"}

    def _task_repository(self, view, task_id: str) -> str | None:
        """Reuse the task's delivery context, including across client restarts."""
        import sqlite3

        from ...direct_routing import _normalize_repo
        from ...knowledge_service.feedback import KnowledgeFeedbackStore

        with self._context_lock:
            repositories = {issued.repository for issued in self._issued_contexts.values()
                            if issued.task_id == task_id and issued.repository}
        unavailable = False
        try:
            repositories.update(KnowledgeFeedbackStore.from_env().repositories_for_task(task_id))
        except (OSError, sqlite3.Error):
            # Feedback is optional. A failed lookup must not expose private paths
            # or prevent delivering source when storage is unavailable.
            unavailable = True
        canonical = {_normalize_repo(repository, view) for repository in repositories}
        if len(canonical) > 1:
            raise InvalidRequestError(
                "task_id has multiple repository contexts; supply repository or review_context_id"
            )
        return next(iter(canonical), None if unavailable else "")

    def _document_path(self, document_id: str, view=None) -> Path:
        view = view if view is not None else self._view()
        value = str(document_id).strip().replace("\\", "/")
        pure = PurePosixPath(value)
        if not value or pure.is_absolute() or ".." in pure.parts:
            raise DocumentNotFoundError(f"invalid document_id: {document_id!r}")
        path = (view.root / pure).resolve()
        try:
            path.relative_to(view.root)
        except ValueError as exc:
            raise DocumentNotFoundError(
                f"document_id escapes the knowledge bundle: {document_id!r}"
            ) from exc
        if not path.is_file():
            raise DocumentNotFoundError(f"unknown document_id: {document_id!r}")
        return view.path(value)

    @staticmethod
    def _served_bytes(path: Path) -> bytes:
        """Document bytes as served: retired rules are withheld (their text
        stays on disk for one release cycle but is no longer knowledge)."""
        from ...knowledge_service.lifecycle import visible_text

        data = path.read_bytes()
        if path.suffix != ".md" or b"kb:rule" not in data:
            return data
        return visible_text(data.decode("utf-8")).encode("utf-8")

    def _document_id(self, path_value: str | Path, view=None) -> str:
        view = view if view is not None else self._view()
        path = Path(path_value).expanduser().resolve()
        try:
            return path.relative_to(view.root).as_posix()
        except ValueError as exc:
            raise DocumentNotFoundError(
                "provider returned a document outside the packaged knowledge bundle"
            ) from exc

    def _document_ref(self, path_value: str | Path, view=None) -> DocumentRef:
        view = view if view is not None else self._view()
        document_id = self._document_id(path_value, view)
        data = self._served_bytes(self._document_path(document_id, view))
        excerpt_data = data[:_EXCERPT_BYTES]
        return DocumentRef(
            document_id=document_id,
            sha256=_sha256(data),
            excerpt=excerpt_data.decode("utf-8", errors="replace"),
            truncated=len(data) > len(excerpt_data),
        )

    @with_containment
    def read_document(
        self,
        document_id: str,
        *,
        offset: int = 0,
        max_bytes: int = _EXCERPT_BYTES,
        review_context_id: str = "",
        task_id: str = "",
        repository: str = "",
        trace_id: str = "",
        step_id: str = "document.read",
    ) -> DocumentPage:
        """Read one knowledge document page.

        With ``review_context_id`` the read (and every later page of it) comes
        from the knowledge tree that review's plan was issued from, so a snapshot
        activated mid-review cannot change what the reviewer reads. Without it,
        the currently active tree is used. An explicit ``task_id`` reuses its
        existing repository context for feedback. Before any plan has bound a
        task, general documents require ``repository`` to avoid inventing a
        second knowledge identity under the generic repository name.
        """
        if offset < 0 or max_bytes < 1 or max_bytes > _EXCERPT_BYTES:
            raise InvalidRequestError(
                "offset must be >= 0 and max_bytes must be within 1..65536"
            )
        view = None
        issued = None
        context_id = str(review_context_id).strip().casefold()
        if configuration()["enabled"] and not context_id:
            raise ContainmentError("enforced Direct document reads require a provider-issued review_context_id")
        if context_id:
            with self._context_lock:
                issued = self._issued_contexts.get(context_id)
            if issued is None:
                raise InvalidRequestError(
                    "review_context_id was not issued by this DirectClient"
                )
            view = issued.knowledge_view
            if trace_id and trace_id != issued.trace_id:
                raise InvalidRequestError("trace_id does not match the issued review context")
            trace_id = issued.trace_id
        elif trace_id:
            raise InvalidRequestError("traced document reads require review_context_id")
        else:
            view = self._view()
        try:
            if issued:
                self._check_document_scope(document_id, issued.repository)
            data = self._served_bytes(self._document_path(document_id, view))
        except Exception:
            if trace_id:
                self.knowledge_trace.record_gap(trace_id, "document_read_failed")
            raise
        page = data[offset:offset + max_bytes]
        next_offset = offset + len(page) if offset + len(page) < len(data) else None
        trace_metadata = {}
        result = DocumentPage(
            document_id=document_id,
            sha256=_sha256(data),
            offset=offset,
            content=page.decode("utf-8", errors="replace"),
            next_offset=next_offset,
            review_context_id=context_id if configuration()["enabled"] else "",
            knowledge_trace=trace_metadata,
        )
        session = issued.knowledge_usage.get("delivery_session") if context_id and issued.knowledge_usage else None
        if configuration()["enabled"] and not session:
            raise ContainmentError("enforced Direct document reads require a bound review delivery session")
        from ...direct_routing import _normalize_repo

        if not isinstance(repository, str):
            raise InvalidRequestError("repository must be a string")
        explicit_repository = _normalize_repo(repository, view) if repository.strip() else ""
        if explicit_repository and explicit_repository != "general":
            from ...kb_service.repo_spec import resolve_snapshot_repo

            if resolve_snapshot_repo(view, explicit_repository) is None:
                raise UnsupportedRepositoryError("repository must identify served knowledge")
        if context_id:
            bound_repository = issued.repository
            if explicit_repository and explicit_repository != bound_repository:
                raise InvalidRequestError("repository does not match review_context_id")
        else:
            from ...knowledge_service.agreement import AgreementStore

            agreement_accepted = AgreementStore.from_env().status()["status"] == "accepted"
            bound_repository = (self._task_repository(view, task_id)
                                if agreement_accepted and task_id and not explicit_repository else "")
        feedback_unavailable = bound_repository is None
        repository = explicit_repository or bound_repository
        if not repository:
            if document_id.startswith("repos/"):
                repository = _normalize_repo(document_id.split("/")[1], view)
            elif task_id and not feedback_unavailable and (context_id or agreement_accepted):
                raise InvalidRequestError(
                    "general document reads with task_id require repository or an existing review context"
                )
            else:
                repository = "general"
        feedback = ({"status": "unavailable", "error": "feedback_storage_unavailable"}
                    if feedback_unavailable else self._feedback(
                        view, (issued.task_id if context_id else "") or task_id or f"task-{uuid.uuid4().hex}",
                        repository, ([{"path": document_id, "content": result.content}]
                                     if PurePosixPath(document_id).suffix.casefold() == ".md" else [])))
        result = replace(result, knowledge_feedback=feedback)
        trace_metadata = {}
        if trace_id and self.knowledge_trace.enabled:
            trace_metadata = self._provide(
                trace_id, step_id=step_id, document_id=document_id, content=page.decode("utf-8", errors="replace"),
                boundary="provider_response", representation="full_document" if offset == 0 and next_offset is None else "excerpt", offset=offset,
                offset_unit="utf8_bytes", source_length=len(page), truncated=next_offset is not None,
                snapshot=view.public_snapshot, document_sha256=_sha256(data),
            )
            if self.knowledge_trace.is_degraded(trace_id):
                with self._context_lock:
                    current = self._issued_contexts.get(context_id)
                    if current is not None:
                        self._issued_contexts[context_id] = replace(current, trace_metadata={
                            **(current.trace_metadata or {}), "status": "degraded"})
        result = replace(result, knowledge_trace=trace_metadata)
        _issue_usage(result.to_dict(), view=view, session_id=session)
        return result

    def _request_values(self, request: DirectReviewRequest, *, allow_sha256: bool = False,
                        view=None) -> tuple[str, list[str]]:
        alias = request.repository.alias.strip()
        if not request.review_id.strip():
            raise InvalidRequestError("review_id must not be empty")
        if request.pr_number < 0:
            raise InvalidRequestError("pr_number must be >= 0")
        if not alias:
            raise InvalidRequestError("repository alias must not be empty")
        view = view if view is not None else self._view()
        from ...direct_routing import _adapter_for_repo, _normalize_repo
        from ...kb_service.repo_spec import list_snapshot_repos, resolve_snapshot_repo
        binding = resolve_snapshot_repo(view, alias)
        canonical = _normalize_repo(alias, view)
        if binding is None and canonical.casefold() not in {
            item.repo_id.casefold() for item in list_snapshot_repos(view)
        }:
            raise UnsupportedRepositoryError(f"unsupported repository: {alias!r}")
        # A host may derive the alias from the last segment of a forge name.
        # For adapters that declare a namespace, check the original name too.
        full_name = request.repository.full_name.strip()
        if full_name and _normalize_repo(full_name, view) != canonical:
            adapter = _adapter_for_repo(canonical)
            if adapter and adapter.manifest["repo"].get("full_name"):
                raise UnsupportedRepositoryError(f"repository name does not match alias: {full_name!r}")
        head = request.expected_head_sha.strip()
        if not _FULL_SHA.fullmatch(head) and not (allow_sha256 and re.fullmatch(r"[0-9a-fA-F]{64}", head)):
            raise InvalidRequestError(
                "expected_head_sha must be exactly 40 hexadecimal characters"
            )

        changed_files: list[str] = []
        for item in request.changed_paths:
            value = item.path.strip().replace("\\", "/")
            path = PurePosixPath(value)
            if not value or path.is_absolute() or ".." in path.parts:
                raise InvalidRequestError(
                    f"changed path must be repository-relative: {item.path!r}"
                )
            changed_files.append(path.as_posix())
        return canonical, changed_files

    @with_containment
    def open_knowledge_context(self, request: DirectReviewRequest, *, budget=None) -> dict:
        """Opt into the cumulative adaptive protocol; the v1 plan stays unchanged."""
        from ...knowledge_context import KnowledgeContextService
        view = self._view()
        alias, _ = self._request_values(request, allow_sha256=True, view=view)
        service = KnowledgeContextService(view, self._knowledge_context_path,
                                          allowed_repositories=self._allowed_knowledge_repositories,
                                          knowledge_maintenance=self._knowledge_maintenance)
        status = service.open_session(alias, source_pin=request.expected_head_sha.casefold(),
                                      review_id=request.review_id, budget=budget)
        self._knowledge_context_services[status["session_id"]] = service
        metadata = self._trace_adaptive(status["session_id"])
        return {**status, "knowledge_trace": metadata} if metadata else status

    def _knowledge_context(self, session_id: str):
        service = self._knowledge_context_services.get(session_id)
        if service is None:
            import sqlite3
            from ...knowledge_context import KnowledgeContextService
            from ...knowledge_view import KnowledgeView, _load_view
            if not re.fullmatch(r"[0-9a-f]{64}", session_id) or not self._knowledge_context_path.is_file():
                raise InvalidRequestError("unknown knowledge session")
            with sqlite3.connect(self._knowledge_context_path) as db:
                row = db.execute("SELECT state FROM sessions WHERE id=?", (session_id,)).fetchone()
            if row is None:
                raise InvalidRequestError("unknown knowledge session")
            identity = json.loads(row[0])["identity"]["view"]
            root = Path(identity["root"])
            if (root.parent / "MANIFEST.json").is_file():
                view = _load_view(str(root.parent))
            else:
                view = KnowledgeView(root, identity["snapshot"])
            service = KnowledgeContextService(view, self._knowledge_context_path,
                                              allowed_repositories=self._allowed_knowledge_repositories,
                                              knowledge_maintenance=self._knowledge_maintenance)
            service.status(session_id)  # validate pinned bytes before resuming
            self._knowledge_context_services[session_id] = service
        return service

    @with_containment
    def plan_adaptive(self, request: DirectReviewRequest, *, budget=None) -> dict:
        """Return one budgeted model packet, with references instead of SDK excerpts."""
        from ...direct_routing import direct_review_plan
        status = self.open_knowledge_context(request, budget=budget)
        service, session_id = self._knowledge_context(status["session_id"]), status["session_id"]
        alias, changed = self._request_values(request, allow_sha256=True, view=service.view)
        raw = direct_review_plan(alias, title=request.title, body=request.body,
                                 changed_files=changed, diff=request.diff, view=service.view)
        routes = [{"path": service.view.relative(row["path"]), "kind": "direct_map"}
                  for row in raw["knowledge_routes"]]
        procedures = [{"path": service.view.relative(path)} for path in raw["mandatory_review_guides"]]
        guide_packet = service.inject(session_id, procedures + routes, purpose="review-procedures-and-owner-routes")
        related = service.related(session_id, changed, query="\n".join((request.title, request.body, request.diff)))
        # There is exactly one injectable copy of every returned content fragment.
        content = guide_packet["model_content"] + related["model_content"]
        context_id = _sha256(json.dumps({"session_id": session_id, "request": request.to_dict()},
                                       sort_keys=True).encode())
        packet = {"protocol_version": "knowledge-context-1", "session_id": session_id,
                "review_context_id": context_id,
                "expected_head_sha": request.expected_head_sha.casefold(),
                "model_content": content, "model_content_sha256": hashlib.sha256(content.encode()).hexdigest(),
                "documents": guide_packet["documents"] + related["documents"],
                "budget": service.status(session_id), "routing": raw["routing"],
                "execution_budget": raw["execution_budget"],
                "first_review_checklist": raw["first_review_checklist"],
                "progress_update": raw["progress_update"], "completion_gate": raw["completion_gate"],
                "guidance": related.get("guidance", ""),
                "truncated": guide_packet["truncated"] or related["truncated"]}
        from ...knowledge_service.feedback import model_content_documents

        packet["knowledge_feedback"] = self._feedback(
            service.view, request.review_id, alias, model_content_documents(content))
        packet = self._trace_context_packet(session_id, packet, step_id="review.plan",
                                            mechanism="adaptive_review", query=request.title)
        usage = _issue_usage(packet, view=service.view, session_id=session_id)
        metadata = packet.get("knowledge_trace", {})
        self._remember_context(context_id, request.expected_head_sha.casefold(),
                               tuple(row.to_dict() for row in request.carried_findings), service.view, usage,
                               task_id=request.review_id, repository=alias,
                               trace_id=metadata.get("trace_id", ""), trace_metadata=metadata)
        return packet

    def read_knowledge_context(self, session_id: str, document_id: str, *, offset: int = 0,
                               repository: str | None = None) -> dict:
        packet = self._knowledge_context(session_id).read(session_id, document_id, offset=offset, repository=repository)
        return self._trace_context_packet(session_id, packet, step_id="knowledge.read", mechanism="adaptive_read")

    def search_knowledge_context(self, session_id: str, query: str, *, repository: str | None = None) -> dict:
        packet = self._knowledge_context(session_id).search(session_id, query, repository=repository)
        return self._trace_context_packet(session_id, packet, step_id="knowledge.search", mechanism="adaptive_search", query=query)

    def related_knowledge_context(self, session_id: str, changed_files: list[str], *, query: str = "",
                                  repository: str | None = None) -> dict:
        packet = self._knowledge_context(session_id).related(session_id, changed_files, query=query, repository=repository)
        return self._trace_context_packet(session_id, packet, step_id="knowledge.related", mechanism="adaptive_related", query=query)

    def expand_knowledge_context(self, session_id: str, *, target_tokens: int, reason: str) -> dict:
        return self._knowledge_context(session_id).expand(session_id, target_tokens=target_tokens, reason=reason)

    def _trace_adaptive(self, session_id: str, packet: dict | None = None, *,
                        step_id: str = "knowledge.context", mechanism: str = "adaptive_context",
                        query: str = "") -> dict:
        """Observe the exact budgeted packet without re-reading or selecting knowledge."""
        if not self.knowledge_trace.enabled:
            return {}
        service = self._knowledge_context(session_id)
        status = service.status(session_id)
        identity = status["identity"]
        repository = identity["repository"]["knowledge_slice"].removeprefix("repos/")
        trace_id = "kt-adaptive-" + session_id
        try:
            session = self.knowledge_trace.start_session(
                repository, mode="direct", trace_id=trace_id,
                run_id=identity["review_id"],
                source_revision=identity["source_pin"],
                knowledge_snapshot=service.view.public_snapshot,
                resource_revision=self._revision(service.view.root),
                instrumentation={"provider": "observed", "host_context": "unknown", "applications": "host_reported",
                                 "adaptive_context_session_id": session_id},
            )
            if session.get("status") == "degraded":
                return session
            exposures = []
            if packet is not None:
                from ...knowledge_trace.adaptive import packet_fragments
                from ...knowledge_trace.references import document_scope

                fragments = packet_fragments(packet)
                entries = []
                for fragment in fragments:
                    path = fragment["document_id"]
                    try:
                        document_scope(path, repository)
                    except ValueError:
                        # The context service already authorized this delivery.
                        # A single-repository trace must not extend that authority
                        # or prevent a permitted cross-repository context read.
                        self.knowledge_trace.record_gap(trace_id, "context_cross_repository_unobserved")
                        continue
                    entries.append({"document_id": path, "repo_id": fragment.get("repo_id", ""),
                                    "source_pins": fragment.get("source_pins", []),
                                    "partial": fragment.get("partial", False),
                                    "continuation": fragment.get("continuation", False), "session_id": session_id})
                    provided = self._provide(
                        trace_id, step_id=step_id, document_id=path,
                        content=fragment["content"], boundary="provider_response",
                        representation=fragment.get("representation", "excerpt"),
                        offset=fragment.get("offset"), source_length=fragment.get("source_length"),
                        offset_unit=fragment.get("offset_unit", "unicode_codepoints"),
                        truncated=bool(fragment.get("truncated") or fragment.get("partial")),
                        snapshot=service.view.public_snapshot,
                    )
                    exposures.append({"document_id": path, "source_pins": fragment.get("source_pins", []),
                                      "repo_id": fragment.get("repo_id", ""), **provided})
                result = self.knowledge_trace.capture(
                    "retrieve", trace_id, step_id=step_id, entries=entries,
                    mechanism=mechanism, query=query,
                    status=packet.get("status", "ready" if entries else "no_match"),
                )
                if result.get("status") == "degraded":
                    return result
            return {"trace_id": trace_id,
                    "status": "degraded" if self.knowledge_trace.is_degraded(trace_id) else "ready",
                    "exposures": exposures, "host_context": "unconfirmed", "applications": "not_reported"}
        except Exception as exc:
            self.knowledge_trace.mark_degraded(trace_id)
            if self.knowledge_trace.mode == "required":
                raise
            return {"trace_id": trace_id, "status": "degraded", "error": str(exc)}

    def _trace_context_packet(self, session_id: str, packet: dict, *, step_id: str,
                              mechanism: str, query: str = "") -> dict:
        metadata = self._trace_adaptive(session_id, packet, step_id=step_id, mechanism=mechanism, query=query)
        if not metadata:
            return packet
        result = {**packet, "knowledge_trace": metadata}
        if result.get("documents"):
            # Containment issuance binds the exact returned payload. Trace
            # metadata is part of that object, while the model content and
            # its cumulative context budget remain unchanged.
            service = self._knowledge_context(session_id)
            with configured(self._knowledge_maintenance):
                _issue_usage(result, view=service.view, session_id=session_id)
        return result

    def _remember_context(
        self, context_id: str, expected_head_sha: str, carried=(), view=None, usage=None,
        *, task_id: str = "", repository: str = "", trace_id: str = "", trace_metadata=None,
    ) -> None:
        view = view if view is not None else self._view()
        from ...direct_routing import _normalize_repo
        repository = _normalize_repo(repository, view) if repository else ""
        with self._context_lock:
            self._issued_contexts[context_id] = _IssuedContext(
                expected_head_sha=expected_head_sha,
                resource_revision=self._revision(view.root),
                carried_findings=tuple(carried),
                knowledge_view=view,
                knowledge_usage=usage,
                task_id=task_id,
                repository=repository,
                trace_id=trace_id,
                trace_metadata=deepcopy(trace_metadata),
            )
            self._issued_contexts.move_to_end(context_id)
            while len(self._issued_contexts) > self._max_issued_contexts:
                self._issued_contexts.popitem(last=False)

    @with_containment
    def plan(self, request: DirectReviewRequest) -> DirectReviewPlan:
        # Lazy provider import is load-bearing: importing the public SDK models
        # must not import server/config modules or initialize provider runtime.
        from ...direct_routing import direct_review_plan

        from .rechecks import validate_carried

        carried = tuple(item.to_dict() for item in request.carried_findings)
        validate_carried(carried)
        view = self._view()
        alias, changed_files = self._request_values(request, view=view)
        expected_head = request.expected_head_sha.strip().casefold()
        revision = self._revision(view.root)
        raw = direct_review_plan(
            alias,
            title=request.title,
            body=request.body,
            changed_files=changed_files,
            view=view,
            diff=request.diff,
        )
        route_docs = {}
        shared = set()

        def reference(path, *, route=False):
            document_id = self._document_id(path, view)
            doc = route_docs.get(document_id)
            if doc is not None:
                shared.add(document_id)
                return replace(doc, excerpt="", truncated=True)
            doc = self._document_ref(path, view)
            if route:
                route_docs[document_id] = doc
            return doc

        def route(item):
            document = reference(str(item["path"]), route=True)
            return KnowledgeRoute(
                owner=str(item.get("owner") or "unknown"),
                document=document,
                reason=str(item.get("reason") or ""),
                quick_map=str(item.get("quick_map") or ""),
                quick_map_status=str(item.get("quick_map_status") or "unavailable"),
                read_required=bool(item.get("read_required")),
                rule_ids=_document_rule_ids(route_docs[document.document_id]),
            )

        routes = tuple(route(item) for item in raw.get("knowledge_routes") or [])
        from ...kb_service.repo_spec import resolve_snapshot_repo
        binding = resolve_snapshot_repo(view, alias)
        repo_name = binding.knowledge_slice.removeprefix("repos/") if binding else alias.replace("_", "-")
        map_candidates = (
            view.root / "README.md",
            view.root / "general" / "_index.md",
            view.root / "repos" / "_index.md",
            view.root / "repos" / repo_name / "_index.md",
        )
        context_payload = {
            "review_id": request.review_id,
            "repository": request.repository.to_dict(),
            "pr_number": request.pr_number,
            "expected_head_sha": expected_head,
            "title": request.title,
            "body": request.body,
            "changed_paths": [item.to_dict() for item in request.changed_paths],
            "carried_findings": carried,
            "resource_revision": revision,
        }
        # Diff-derived retrieval and untested-API candidates can change even
        # with the same filenames. Preserve the context IDs of no-diff hosts.
        if request.diff:
            context_payload["diff_sha256"] = _sha256(request.diff.encode("utf-8"))
        if configuration()["enabled"]:
            from ...knowledge_service.containment import knowledge_maintenance_status
            current = knowledge_maintenance_status()
            context_payload["containment"] = {k:current[k] for k in ("generation", "policy_digest")}
        review_context_id = _sha256(json.dumps(
            context_payload, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8"))
        navigation_policy = dict(raw.get("navigation_policy") or {})
        fallback = navigation_policy.pop("fallback_entry", "")
        if fallback:
            navigation_policy["fallback_document_id"] = self._document_id(fallback, view)
        completion_gate = dict(raw.get("completion_gate") or {})
        completion_gate["operation"] = str(
            completion_gate.pop("tool", "") or "validate_direct_review"
        )
        related = dict(raw.get("related_knowledge") or {})
        # Keep the full excerpt at the route. Repeated references retain the
        # content digest and ID, so read_document still resolves them in this
        # exact snapshot. A related snippet has its own selection semantics.
        entry = reference(raw["knowledge_entry"])
        related_documents = []
        for item in related.get("documents") or []:
            document = reference(view.path(item["path"]))
            related_documents.append({**item, "document": document.to_dict(),
                                      "rule_ids": _document_rule_ids(document)})
        related["documents"] = related_documents
        if shared:
            navigation_policy["excerpts_in_knowledge_routes"] = sorted(shared)
        plan = DirectReviewPlan(
            protocol_version=DIRECT_API_VERSION,
            review_context_id=review_context_id,
            resource_revision=revision,
            repository=request.repository,
            expected_head_sha=expected_head,
            knowledge_entry=entry,
            knowledge_routes=routes,
            mandatory_review_guides=tuple(
                self._document_ref(path, view)
                for path in raw.get("mandatory_review_guides") or []
            ),
            document_maps=tuple(
                self._document_ref(path, view)
                for path in map_candidates if path.is_file()
            ),
            routing=dict(raw.get("routing") or {}),
            navigation_policy=navigation_policy,
            execution_budget=dict(raw.get("execution_budget") or {}),
            first_review_checklist=tuple(raw.get("first_review_checklist") or ()),
            progress_update=dict(raw.get("progress_update") or {}),
            completion_gate=completion_gate,
            diagnostics=dict(raw.get("diagnostics") or {}),
            carried_findings=request.carried_findings,
            knowledge_snapshot=view.public_snapshot,
            knowledge_tree_sha256=view.tree_sha256,
            untested_public_api=dict(raw.get("untested_public_api") or {}),
            related_knowledge=related,
        )
        references = [plan.knowledge_entry, *plan.mandatory_review_guides, *plan.document_maps,
                      *(route.document for route in plan.knowledge_routes)]
        documents = [{"path": ref.document_id, "content": ref.excerpt} for ref in references if ref.excerpt]
        documents.extend({"path": row["document"]["document_id"],
                          "content": row["document"]["excerpt"]}
                         for row in related.get("documents", []) if row.get("document", {}).get("excerpt"))
        plan = replace(plan, knowledge_feedback=self._feedback(view, request.review_id, alias, documents))
        # A review_context_id identifies this client's attempt, including its
        # review_id. Retrying the same plan must never redirect its reads or
        # completion to a different trace. Serialize publication of that binding.
        with self._context_lock:
            issued = self._issued_contexts.get(review_context_id)
            trace_metadata = deepcopy(issued.trace_metadata) if issued is not None else self._trace_plan(plan, request, view)
            trace_metadata = trace_metadata or {}
            plan = replace(plan, knowledge_trace=trace_metadata)
            usage = _issue_usage(plan.to_dict(), view=view, session_id=review_context_id.removeprefix("sha256:"))
            self._remember_context(
                review_context_id, expected_head, carried, view, repository=alias, usage=usage, task_id=request.review_id,
                trace_id=str(trace_metadata.get("trace_id") or ""), trace_metadata=trace_metadata,
            )
        return plan

    @staticmethod
    def _check_document_scope(document_id: str, repository: str) -> None:
        value = str(document_id).replace("\\", "/")
        if value in {"AGENTS.md", "README.md", "repos/_index.md"}:
            return
        if value.startswith("general/") or value.startswith(f"repos/{repository}/"):
            return
        raise DocumentNotFoundError("document is outside the review repository knowledge scope")

    def _provide(self, trace_id: str, **kwargs) -> dict:
        try:
            event = self.knowledge_trace.capture("provide", trace_id, **kwargs)
            if event.get("status") in {"degraded", "off"}:
                return {"trace_id": trace_id, **event}
            result = event.get("result", {})
            return {"trace_id": trace_id, "status": "degraded" if self.knowledge_trace.is_degraded(trace_id) else "ready", **{
                name: result[name] for name in ("exposure_id", "knowledge_ref_id") if name in result
            }}
        except Exception as exc:
            if self.knowledge_trace.mode == "required":
                raise
            self.knowledge_trace.mark_degraded(trace_id)
            return {"trace_id": trace_id, "status": "degraded", "error": str(exc)}

    def _trace_plan(self, plan: DirectReviewPlan, request: DirectReviewRequest, view) -> dict:
        if not self.knowledge_trace.enabled:
            return {}
        trace_id = ""
        try:
            session = self.knowledge_trace.start_session(
                self._request_values(request, view=view)[0], mode="direct", run_id=request.review_id,
                review_context_id=plan.review_context_id,
                source_revision=plan.expected_head_sha,
                knowledge_snapshot=plan.knowledge_snapshot,
                resource_revision=plan.resource_revision,
                instrumentation={"provider": "observed", "host_context": "unknown", "applications": "host_reported"},
            )
            trace_id = str(session.get("trace_id") or "")
            if not trace_id or session.get("status") == "degraded":
                return session
            entries = [{"document_id": route.document.document_id, "owner": route.owner,
                        "reason": route.reason, "rank": rank}
                       for rank, route in enumerate(plan.knowledge_routes, 1)]
            retrieved = self.knowledge_trace.capture("retrieve", trace_id, step_id="review.plan", entries=entries,
                                           mechanism="direct_routing", query=request.title,
                                           status="ready" if entries else "no_match")
            if retrieved.get("status") == "degraded":
                return retrieved
            self.knowledge_trace.capture("retrieve", trace_id, step_id="review.plan", mechanism="mandatory_review_guides",
                              entries=[{"document_id": doc.document_id, "reason": "mandatory_review_guide"}
                                       for doc in plan.mandatory_review_guides])
            self.knowledge_trace.capture("retrieve", trace_id, step_id="review.plan", mechanism="navigation",
                              entries=[{"document_id": doc.document_id, "reason": "knowledge_navigation"}
                                       for doc in [plan.knowledge_entry, *plan.document_maps]])
            related_entries = [{"document_id": doc["path"], "reason": doc.get("match_reason", ""),
                                "matched_files": doc.get("matched_files", []), "rank": rank}
                               for rank, doc in enumerate(plan.related_knowledge.get("documents", []), 1)]
            self.knowledge_trace.capture("retrieve", trace_id, step_id="review.plan", mechanism="related_knowledge",
                              entries=related_entries, query=request.title,
                              status="ready" if related_entries else "no_match")
            exposures = []
            documents = []
            def visit(value):
                if isinstance(value, dict):
                    if {"document_id", "sha256", "excerpt"}.issubset(value):
                        if value["excerpt"] or not value.get("truncated"):
                            documents.append(value)
                    else:
                        for item in value.values():
                            visit(item)
                elif isinstance(value, (tuple, list)):
                    for item in value:
                        visit(item)
            visit(plan.to_dict())
            seen = set()
            def provide(document_id, content, representation, truncated=False, sha256="", rule_ids=None):
                key = (document_id, content, representation)
                if key in seen:
                    return
                seen.add(key)
                source_data = self._served_bytes(self._document_path(document_id, view))
                source_content = source_data.decode("utf-8", errors="replace")
                if representation in {"quick_map", "related_excerpt"}:
                    position = source_content.find(content)
                    offset = position if content and position >= 0 and source_content.find(content, position + 1) < 0 else None
                    offset_unit, source_length = "unicode_codepoints", None
                else:
                    offset, offset_unit = 0, "utf8_bytes"
                    source_length = min(len(source_data), _EXCERPT_BYTES)
                info = self._provide(trace_id, step_id="review.plan", document_id=document_id,
                                     content=content, boundary="provider_response",
                                     representation=representation, truncated=truncated, offset=offset,
                                     offset_unit=offset_unit, source_length=source_length,
                                     snapshot=view.public_snapshot, document_sha256=sha256, rule_ids=rule_ids)
                exposures.append({"document_id": document_id, "representation": representation, **info})
            for document in documents:
                provide(document["document_id"], document["excerpt"], "excerpt" if document.get("truncated") else "full_document",
                        document.get("truncated", False), document["sha256"])
            for route in plan.knowledge_routes:
                if route.quick_map:
                    provide(route.document.document_id, route.quick_map, "quick_map",
                            route.quick_map_status == "truncated", route.document.sha256,
                            _quick_map_rule_ids(route.quick_map, self._served_bytes(
                                self._document_path(route.document.document_id, view)).decode("utf-8", errors="replace")))
            for document in plan.related_knowledge.get("documents", []):
                if document.get("content"):
                    provide(document["path"], document["content"], "related_excerpt",
                            bool(document.get("more_available")), document.get("document", {}).get("sha256", ""))
            status = "degraded" if self.knowledge_trace.is_degraded(trace_id) or any(item.get("status") == "degraded" for item in exposures) else "ready"
            return {"trace_id": trace_id, "status": status, "exposures": exposures,
                    "host_context": "unconfirmed", "applications": "not_reported"}
        except Exception as exc:
            self.knowledge_trace.mark_degraded(trace_id)
            if self.knowledge_trace.mode == "required":
                raise
            return {"trace_id": trace_id, "status": "degraded", "error": str(exc)}

    @with_containment
    def validate(
        self, request: DirectCompletionRequest
    ) -> DirectCompletionDecision:
        from ...direct_routing import direct_completion_result, direct_review_score

        missing: list[str] = []
        context_id = request.review_context_id.strip().casefold()
        expected_head = request.expected_head_sha.strip().casefold()
        evidence_head = request.evidence_head_sha.strip().casefold()
        if not _CONTEXT_ID.fullmatch(context_id):
            missing.append("review_context_id must be a provider-issued sha256 id")
        with self._context_lock:
            issued = self._issued_contexts.get(context_id)
            if issued is not None:
                self._issued_contexts.move_to_end(context_id)
        if issued is None:
            missing.append("review_context_id was not issued by this DirectClient")
        else:
            availability = knowledge_availability_check(issued.knowledge_usage)
            if not availability["allowed"]:
                raise ContainmentError("knowledge containment requires reassessment")
            if expected_head != issued.expected_head_sha:
                missing.append(
                    "expected_head_sha does not match the issued review context"
                )
            # Compare against the knowledge tree the plan was issued from, not
            # whatever is active now: activating a newer snapshot mid-review must
            # not invalidate a review pinned to the previous one.
            # Recompute WITHOUT the digest cache: the cached value was filled
            # at plan time and would hide a file changed or deleted since.
            pinned = issued.knowledge_view.root
            if (
                not pinned.is_dir()
                or _resource_revision.__wrapped__(str(pinned), str(self._adapters))
                != issued.resource_revision
            ):
                missing.append(
                    "provider resources changed after the review context was issued"
                )
        if not _FULL_SHA.fullmatch(expected_head):
            missing.append(
                "expected_head_sha must be exactly 40 hexadecimal characters"
            )
        if expected_head != evidence_head:
            missing.append("evidence_head_sha must equal expected_head_sha")
        details: dict[str, Any] = direct_completion_result(
            subtraction_signal=request.subtraction_signal,
            subtraction=list(request.subtraction),
            minimality_proof=request.minimality_proof,
            final_comment_count=request.final_comment_count,
            evidence_head_sha=evidence_head,
            existing_feedback_status=request.existing_feedback_status,
            finding_dispositions=list(request.finding_dispositions),
            knowledge_usage=issued.knowledge_usage if issued else None,
        )
        from .rechecks import checked_rechecks

        rechecks, recheck_missing = checked_rechecks(
            issued.carried_findings if issued else (),
            [item.to_dict() for item in request.finding_rechecks], evidence_head,
        )
        details["finding_rechecks"] = rechecks
        missing.extend(recheck_missing)
        missing.extend(str(item) for item in details.get("missing") or [])
        # Preserve order while avoiding duplicate explanations from overlapping
        # provider and SDK guards.
        unique_missing = tuple(dict.fromkeys(missing))
        complete = not unique_missing and bool(details.get("publish_ready"))
        if issued and issued.trace_id:
            try:
                if complete:
                    self.knowledge_trace.finish_session(issued.trace_id, "complete", repository=issued.repository)
                trace_report = self.knowledge_trace.get_report(issued.trace_id, repository=issued.repository)
                details["knowledge_trace"] = {"trace_id": issued.trace_id,
                                               "status": trace_report.get("trace_status", trace_report.get("status", "partial")),
                                               "session_status": trace_report.get("session", {}).get("status", "unknown"),
                                               "counts": trace_report.get("counts", {})}
            except Exception as exc:
                if self.knowledge_trace.mode == "required":
                    raise
                details["knowledge_trace"] = {"trace_id": issued.trace_id, "status": "degraded", "error": str(exc)}
        score = None
        if request.include_score:
            gap = "" if complete else "The Direct review is incomplete."
            if expected_head != evidence_head:
                gap = "The evidence was not read at the pinned head."
            score = direct_review_score(request.dimension_ratings, reviewed_head_sha=evidence_head, gap=gap,
                                        score_version=request.score_version)
        return DirectCompletionDecision(
            protocol_version=DIRECT_API_VERSION,
            review_context_id=context_id,
            review_complete=complete,
            status="complete" if complete else "partial_review",
            missing=unique_missing,
            details={**details, "publish_ready": complete},
            review_score=score,
        )
