"""End-to-end Strict review, offline.

Every other test in this suite exercises one seam. This one drives the whole
contract the way the reviewbot will: `start_strict_review` -> policy -> reserve
-> claim -> the real `pr-review` playbook over a real git checkout -> terminal
`run_status.json` -> `get_result`'s structured payload. Only two things are
faked — the GitHub CLI and the reviewer model — because everything between them
is what PR 2 changed and what a mocked-out test would stop proving.

It is the offline half of the plan's "end-to-end on a real PR" check: same
assertions, no network and no API key.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from infermatrix_copilot import idempotency as idem
from infermatrix_copilot import run_status as rs
from infermatrix_copilot.engine import worktrees as wt_mod
from infermatrix_copilot.engine.agent_runtime import BASE_OUTPUT_SCHEMA
from infermatrix_copilot.engine.steps import _common as common_mod
from infermatrix_copilot.engine.steps.pr import fetch as fetch_mod
from infermatrix_copilot.engine.steps.review import claim_evidence, feedback
from infermatrix_copilot.llm import Block, Reply
from infermatrix_copilot.mcp_server import CopilotMCP

REPO_ROOT = Path(__file__).resolve().parents[1]

# The finding the scripted reviewer returns, carrying the internal bookkeeping
# real runs accumulate — the boundary must drop those, not the content.
FINDING = {
    "file": "feature.py", "line": 2, "severity": "major",
    "comment": "ZeroDivisionError when x is 0.",
    "evidence": "return 1 / x", "suggestion": "guard x == 0",
    "_verified": True, "_anchor_unverified": False,
    "corroborated_by": ["lens-1"],
}


class ScriptedLLM:
    """Replies in order; records that it was called at all."""

    def __init__(self, replies):
        self._replies = list(replies)
        self.calls: list[str] = []
        self.prompts: list[str] = []
        self.available = True

    def create(self, *, system, messages, tools=None, model=None,
               max_tokens=None, on_text=None, role=""):
        self.calls.append(role)
        self.prompts.append(messages[0]["content"])
        if not self._replies:
            raise AssertionError("scripted LLM ran out of replies")
        return self._replies.pop(0)


def _review_reply(**extra) -> Reply:
    """A reply satisfying the agent runtime's structured-output contract."""
    base = {k: ([] if "list" in v else "x") for k, v in BASE_OUTPUT_SCHEMA.items()}
    base.update(status="success", summary="reviewed", confidence="high",
                next_action="none", failure_kind=None)
    base.update(extra)
    return Reply(blocks=[Block(type="text", text=json.dumps(base))])


def _git(*args, cwd) -> str:
    return subprocess.run(["git", *args], cwd=str(cwd), check=True,
                          capture_output=True, text=True).stdout.strip()


def _pr_checkout(tmp_path: Path) -> tuple[Path, str]:
    """A real clone whose upstream carries `refs/pull/7/head`.

    Real git, not a fixture double: the head gate, the pinned `refs/imx/*`
    fetch and the SHA-keyed worktree are all git behavior, and mocking git would
    mock away the parts under test."""
    up, work = tmp_path / "up.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(up)],
                   check=True, capture_output=True)
    subprocess.run(["git", "clone", "-q", str(up), str(work)], check=True,
                   capture_output=True)
    _git("config", "user.email", "t@e.x", cwd=work)
    _git("config", "user.name", "t", cwd=work)
    (work / "base.py").write_text("A = 1\n")
    _git("add", "-A", cwd=work)
    _git("commit", "-qm", "base", cwd=work)
    _git("push", "-q", "origin", "main", cwd=work)
    _git("checkout", "-q", "-b", "pr7", cwd=work)
    (work / "feature.py").write_text("def risky(x):\n    return 1 / x\n")
    _git("add", "-A", cwd=work)
    _git("commit", "-qm", "add feature", cwd=work)
    head = _git("rev-parse", "HEAD", cwd=work)
    _git("push", "-q", "origin", "HEAD:refs/pull/7/head", cwd=work)
    _git("checkout", "-q", "main", cwd=work)
    return work, head


def _fake_gh(head: str):
    """Answer only the reads this playbook makes; anything else is a failure
    rather than a silent empty result, so an unmocked call cannot pass."""
    def gh(args, cwd=None):
        if args[:2] == ["pr", "view"]:
            fields = args[4] if len(args) > 4 else ""
            data: dict = {}
            if "baseRefName" in fields:
                data["baseRefName"] = "main"
            if "headRefOid" in fields:
                data["headRefOid"] = head
            if "commits" in fields:
                data["commits"] = [{"oid": head, "messageHeadline": "add feature"}]
            if "title" in fields:
                data.update(title="Add feature", body="Adds a divide helper.",
                            labels=[], headRefName="pr7", comments=[],
                            reviews=[])
            if "state" in fields:
                data.update(state="OPEN", isDraft=False, mergeable="MERGEABLE",
                            mergeStateStatus="CLEAN")
            return 0, json.dumps(data)
        if args[:2] == ["pr", "checks"]:
            return 0, "[]"
        if args[:2] == ["repo", "view"]:
            return 0, json.dumps({"nameWithOwner": "acme/widget"})
        return 1, "unexpected gh call: " + " ".join(args)
    return gh


class Harness:
    def __init__(self, core: CopilotMCP, llm: ScriptedLLM, work: Path, head: str):
        self.core, self.llm, self.work, self.head = core, llm, work, head

    def start(self, **overrides) -> str:
        request = {"kind": "pr_review", "repo": "widget", "pr": 7}
        request.update(overrides)
        return self.core.start_strict_review(request)

    def run(self, run_id: str) -> int:
        """Execute the reserved run in-process.

        The server would fork a child here; that path has its own tests, and
        forking would put the scripted model out of reach. Everything the child
        does — the run lock, the execution claim, the authoritative policy
        re-check, planning, the playbook — runs exactly as it would there."""
        return self.core.copilot.execute_strict_reserved(run_id)

    def result(self, run_id: str) -> dict:
        return self.core.get_result(run_id)


@pytest.fixture()
def strict(settings, tmp_path, monkeypatch):
    work, head = _pr_checkout(tmp_path)

    playbooks = tmp_path / "playbooks"
    playbooks.mkdir(exist_ok=True)
    shutil.copy(REPO_ROOT / "playbooks" / "pr-review.yaml",
                playbooks / "pr-review.yaml")
    settings.playbooks_dir = playbooks
    settings.repo_paths = {"widget": str(work)}
    settings.repo_full_names = {"widget": "acme/widget"}
    settings.mcp_repo_allowlist = ["widget"]
    settings.default_repo = "widget"
    settings.review_depth = "light"   # one model call, deterministically
    settings.eco_model = "fake-eco"
    settings.anthropic_api_key = "unused-by-the-scripted-model"

    monkeypatch.setattr(fetch_mod, "_gh", _fake_gh(head))
    monkeypatch.setattr(common_mod, "gh", _fake_gh(head))
    monkeypatch.setattr(feedback, "gh", _fake_gh(head))
    monkeypatch.setattr(claim_evidence, "gh", _fake_gh(head))
    # PR-time worktrees default to ~/.infermatrix-copilot/worktrees, which is a
    # developer's real scratch directory. A test must never materialize into it.
    monkeypatch.setattr(wt_mod.Path, "home", staticmethod(lambda: tmp_path))

    core = CopilotMCP(settings)
    llm = ScriptedLLM([_review_reply(review_comments=[dict(FINDING)])])
    core.copilot.llm = llm
    try:
        yield Harness(core, llm, work, head)
    finally:
        core.close()


# ── the happy path ────────────────────────────────────────────────────────────
def test_pinned_review_returns_a_structured_result(strict):
    """What the reviewbot actually consumes: a verdict and findings as data, at
    a head it named, with no Markdown to scrape."""
    run_id = strict.start(expected_head_sha=strict.head,
                          idempotency_key="attempt-1")
    assert strict.run(run_id) == 0

    out = strict.result(run_id)
    assert out["state"] == rs.DONE
    result = out["result"]
    assert result["reviewed_head_sha"] == strict.head
    assert result["verdict"] == "REQUEST CHANGES"
    assert result["stale"] is False
    assert result["contract_version"]

    (comment,) = result["comments"]
    assert comment == {k: v for k, v in FINDING.items()
                       if not k.startswith("_") and k != "corroborated_by"}
    # the report paging stays for hosts that already use it
    assert out["report"] and "report_path" in out


def test_the_review_runs_against_the_pinned_worktree(strict):
    """The tree is cut at the requested head and keyed by repo identity + sha,
    so a concurrent run at another head cannot delete it."""
    run_id = strict.start(expected_head_sha=strict.head)
    assert strict.run(run_id) == 0

    progress = json.loads(
        (Path(strict.core.settings.run_root) / run_id / "progress.json")
        .read_text(encoding="utf-8"))
    tree = Path(progress["completed"]["fetch"]["outputs"]["state_updates"]
                ["repo_path"])
    assert tree.name.endswith(f"-pr7-{strict.head[:12]}")
    assert _git("rev-parse", "HEAD", cwd=tree) == strict.head
    assert (tree / "feature.py").is_file()
    # and this run's own pinned refs exist, holding base and head against gc
    assert _git("rev-parse", f"refs/imx/{run_id}/head",
                cwd=strict.work) == strict.head


def test_an_unpinned_review_still_works(strict):
    """The CLI path sends no head. It must not have been narrowed into
    requiring one."""
    run_id = strict.start()
    assert strict.run(run_id) == 0
    result = strict.result(run_id)["result"]
    assert result["verdict"] == "REQUEST CHANGES"
    assert result["reviewed_head_sha"] == strict.head
    assert result["stale"] is False


# ── the stale path ────────────────────────────────────────────────────────────
def test_a_moved_head_stops_before_reviewing_anything(strict):
    """The headline guarantee: a snapshot that no longer exists is refused, not
    silently reviewed at whatever the PR points at now."""
    stale_sha = "b" * 40
    run_id = strict.start(expected_head_sha=stale_sha)

    assert strict.run(run_id) != 0
    out = strict.result(run_id)
    assert out["state"] == rs.BLOCKED
    # the reason reaches the polling client, not just the child's console
    assert stale_sha[:12] in out["note"] and strict.head[:12] in out["note"]

    result = out["result"]
    assert result["stale"] is True
    assert result["expected_head_sha"] == stale_sha
    assert result["actual_head_sha"] == strict.head
    assert result["verdict"] == "" and result["comments"] == []
    # nothing was reviewed, and no tree was materialized for a refused snapshot
    assert strict.llm.calls == []
    worktrees = wt_mod.worktree_root()
    assert not worktrees.exists() or not list(worktrees.iterdir())


# ── retry semantics ───────────────────────────────────────────────────────────
def test_a_lost_response_retry_returns_the_finished_run(strict):
    """The reviewbot's real failure mode: it started a review, lost the run_id,
    and asks again. It must be handed the finished run — a second execution
    would review the same commit twice and post twice."""
    key = "attempt-42"
    first = strict.start(expected_head_sha=strict.head, idempotency_key=key)
    assert strict.run(first) == 0

    again = strict.start(expected_head_sha=strict.head, idempotency_key=key)
    assert again == first
    # the scripted model has exactly one reply left unused; a second execution
    # would consume it, so this asserts on work done, not just on the id
    assert len(strict.llm.calls) == 1
    assert strict.result(again)["result"]["verdict"] == "REQUEST CHANGES"


def test_a_second_child_for_a_finished_run_does_no_work(strict):
    """The serial-child window, end to end.

    A is spawned and the server dies before A records its pid; a retry
    legitimately reclaims the reservation and enqueues B; A then wakes, runs the
    whole review and marks it done. B arrives afterwards, to a free lock and a
    finished run. `RunLock` never saw the two overlap, so only the state check
    can stop B — which is why starting execution is a compare-and-set and not a
    write.

    A is modelled by a foreign pid because both children are this process here;
    the assertion is that B leaves A's ownership and A's outcome untouched."""
    run_id = strict.start(expected_head_sha=strict.head)
    run_dir = Path(strict.core.settings.run_root) / run_id
    assert rs.claim_for_execution(run_dir, child_pid=4242) is True   # child A
    rs.mark(run_dir, rs.DONE)

    assert strict.core.copilot.execute_strict_reserved(run_id) == 0  # child B

    status = rs.read_status(run_dir)
    assert status["state"] == rs.DONE      # never walked back to planning
    assert status["child_pid"] == 4242     # B did not take ownership
    assert strict.llm.calls == []          # and reviewed nothing


def test_a_new_attempt_key_reviews_again(strict):
    """A deliberate re-review is a new attempt id, and must not be deduped."""
    strict.llm._replies.append(_review_reply(review_comments=[]))
    first = strict.start(expected_head_sha=strict.head, idempotency_key="gen-1")
    strict.run(first)
    second = strict.start(expected_head_sha=strict.head, idempotency_key="gen-2")
    assert second != first
    strict.run(second)

    assert len(strict.llm.calls) == 2
    assert strict.result(second)["result"]["verdict"] == "APPROVE"


# ── the boundary refuses what it says it refuses ──────────────────────────────
def test_strict_cannot_be_asked_to_post(strict):
    """One publisher owns a PR's review marker; the MCP surface is never it."""
    from infermatrix_copilot.mcp_policy import PolicyError

    with pytest.raises(PolicyError, match="cannot post"):
        strict.start(post=True)
    assert not list(Path(strict.core.settings.run_root).glob("run-*"))


def test_a_key_reused_for_a_different_pr_is_refused(strict):
    """The index is a cache; the persisted request is the authority."""
    run_id = strict.start(expected_head_sha=strict.head, idempotency_key="k")
    assert strict.run(run_id) == 0
    with pytest.raises(idem.IdempotencyError, match="different request"):
        strict.start(pr=8, idempotency_key="k")


def _scored_reciprocal_reply(*, status="success"):
    proof = {"path": "feature.py", "quote": "return 1 / x"}
    ratings = {"scope": 10, "correctness": 0, "validation": 3, "claim_evidence": 10, "simplicity": 10}
    return _review_reply(
        status=status,
        review_comments=[FINDING],
        claim_checks=[{"claim": "The helper returns a reciprocal", "kind": "source",
                       "status": "verified", "reason": "Checked the implementation.", "records": [proof]}],
        dimension_ratings=[{"dimension": dimension, "rating": rating, "reason": "Checked the reciprocal path.", **proof}
                           for dimension, rating in ratings.items()],
    )


@pytest.mark.parametrize("include_score,head_moves,draft_status", [
    (False, False, "success"),
    (True, False, "success"),
    (True, True, "success"),
    (True, False, "needs_review"),
])
def test_sdk_returns_pinned_claim_evidence_and_opt_in_score(
    strict, include_score, head_moves, draft_status, monkeypatch,
):
    from dataclasses import replace
    from infermatrix_copilot.sdk.v1 import RepositoryRef, StrictReviewRequest, StrictRuntime

    strict.llm._replies = [_scored_reciprocal_reply(status=draft_status)]
    if head_moves:
        def live_gh(args, cwd=None):
            head = "b" * 40 if strict.llm.calls else strict.head
            return _fake_gh(head)(args, cwd=cwd)
        monkeypatch.setattr(fetch_mod, "_gh", live_gh)
    runtime = object.__new__(StrictRuntime)
    runtime._core = strict.core
    request = StrictReviewRequest(RepositoryRef("widget"), 7, strict.head, "", "score-attempt",
                                  review_depth="light", include_score=include_score)
    run_id = runtime.reserve_review(request).run_id
    assert strict.run(run_id) == 0
    response = runtime.get_result(run_id)
    prompt = strict.llm.prompts[0]
    assert "investigation is complete, with or without actionable findings" in prompt
    assert "Use needs_review when a human must resolve an evidence gap" in prompt
    assert response.review.verdict == "REQUEST CHANGES"
    assert response.review.stale is head_moves
    if head_moves:
        assert response.payload["result"]["actual_head_sha"] == "b" * 40
    assert response.review.review_claim_evidence[0]["status"] == "verified"
    assert "The helper returns a reciprocal" in response.payload["report"]
    assert response.review.finding_dispositions[0]["disposition"] == "publish"
    if include_score:
        score = response.review.review_score
        assert score["reviewed_head_sha"] == strict.head
        provisional = head_moves or draft_status == "needs_review"
        assert score["total"] == 48
        assert (score["score_version"], score["rating_max"]) == (2, 10)
        assert "integer ratings 0..10" in prompt
        assert "Never award points just for deleting code" in prompt
        assert "validation · 3/10" in response.payload["report"]
        assert score.get("status") == ("provisional" if provisional else None)
        assert "48/100" in response.payload["report"]
        assert ("48/100 (provisional:" in response.payload["report"]) is provisional
        if draft_status == "needs_review":
            assert "Part of the investigation was incomplete." in score["reason"]
        if head_moves:
            assert "The PR head moved." in score["reason"]
    else:
        assert response.review.review_score is None
        assert "review_score" not in response.payload["result"]
        assert "Advisory score" not in response.payload["report"]

    with pytest.raises(idem.IdempotencyError, match="different request"):
        runtime.reserve_review(replace(request, include_score=not include_score))


def test_frozen_worker_finalizes_against_original_head(strict, tmp_path, monkeypatch):
    import asyncio
    from infermatrix_copilot.engine.step import StepContext
    from infermatrix_copilot.improve import drivers, runtime
    from infermatrix_copilot.run_trace import RunTrace
    from infermatrix_copilot.trace_store import TraceStore, bind_store

    settings = strict.core.settings
    settings.knowledge_dir = tmp_path / "fixture-knowledge"
    state = {
        "task_spec": {"kind": "pr_review", "pr": 7, "repo": "widget", "params": {"include_score": True}},
        "repo_path": str(strict.work), "pr_head_sha": strict.head, "pr_base_sha": _git("rev-parse", "main", cwd=strict.work),
        "diff_text": _git("diff", "main", strict.head, cwd=strict.work),
        "pr_context": "PR description\n## Review summaries\nOLD REVIEWER TEXT",
    }
    strict.llm._replies = [_scored_reciprocal_reply()]
    entry = {"workflows": ["pr-review.agent.review_diff"], "artifact": str(REPO_ROOT)}
    monkeypatch.setattr(runtime, "active", lambda _: entry)
    # The production worker owns /tmp inside its sandbox. Redirect that private
    # root under pytest while exercising the real worker and its synthetic Git tree.
    worker_root = tmp_path / "worker"
    worker_root.mkdir()
    monkeypatch.setattr(drivers, "Path", lambda path: worker_root / Path(path).name)

    def isolated_worker(_settings, _store, _workflow, frozen, llm):
        assert "OLD REVIEWER TEXT" not in frozen["context_text"]
        return drivers.worker_run({"driver": "pr-review", "input": frozen}, _settings, llm)

    monkeypatch.setattr(runtime, "execute", isolated_worker)
    context = StepContext(settings, state, {}, tmp_path, RunTrace(tmp_path / "live.jsonl"), strict.llm)
    with bind_store(TraceStore(tmp_path / "store", environ={})):
        result = asyncio.run(runtime.review_step(context))
    assert result.ok
    assert _git("rev-parse", "HEAD", cwd=worker_root / "repository") != strict.head
    assert result.outputs["review_score"]["reviewed_head_sha"] == strict.head
    assert result.outputs["review_score"]["total"] == 48
    assert result.outputs["review_claim_evidence"][0]["status"] == "verified"
    assert len(strict.llm.calls) == 1
