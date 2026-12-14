"""The installed-consumer SDK contract, exercised without either MCP server."""

from __future__ import annotations

import os
import pytest
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

from infermatrix_copilot import __version__
from infermatrix_copilot.sdk import _resources as resource_module
from infermatrix_copilot.sdk.v1 import (
    KNOWLEDGE_API_VERSION,
    ChangedPath,
    CarriedFinding,
    FindingRecheck,
    DirectClient,
    DirectCompletionRequest,
    DirectReviewRequest,
    QualityReviewRequest,
    RepositoryRef,
    StrictReviewRequest,
    StrictRuntime,
)
from infermatrix_copilot.knowledge_service import common as knowledge_module

HEAD = "a" * 40


def _request(repo: str, changed: str) -> DirectReviewRequest:
    return DirectReviewRequest(
        review_id="attempt-1",
        repository=RepositoryRef(alias=repo),
        pr_number=7,
        expected_head_sha=HEAD,
        title="Fix runtime scheduling",
        body="Correct the affected runtime path.",
        changed_paths=(ChangedPath(changed, "modified"),),
    )


def test_direct_plan_is_typed_complete_and_path_free():
    client = DirectClient()
    plan = client.plan(
        _request("vllm-omni", "vllm_omni/core/sched/scheduler.py")
    )

    assert plan.protocol_version
    assert plan.review_context_id.startswith("sha256:")
    assert plan.resource_revision.startswith("sha256:")
    assert plan.knowledge_routes
    assert plan.mandatory_review_guides
    assert plan.first_review_checklist
    assert plan.navigation_policy["stop_after_routes"] is True
    assert plan.progress_update["github_comment"] is False
    assert plan.completion_gate["operation"] == "validate_direct_review"
    assert plan.navigation_policy["fallback_document_id"] == "AGENTS.md"
    assert "fallback_entry" not in plan.navigation_policy

    wire = plan.to_dict()
    for document in [
        wire["knowledge_entry"],
        *wire["mandatory_review_guides"],
        *wire["document_maps"],
        *(route["document"] for route in wire["knowledge_routes"]),
    ]:
        assert not Path(document["document_id"]).is_absolute()
        assert "InferMatrixCopilot" not in document["document_id"]
        assert document["sha256"].startswith("sha256:")


def test_second_adapter_routes_from_packaged_adapter_registry():
    plan = DirectClient().plan(
        _request("afd-plugin", "afd_plugin/compat/vllm.py")
    )

    assert plan.routing["status"] == "ready"
    assert plan.knowledge_routes[0].owner == "compatibility"
    assert plan.knowledge_routes[0].document.document_id.startswith(
        "repos/afd-plugin/"
    )


def test_related_depth_reaches_sdk_with_content_addressed_refs_and_read_budget():
    request = replace(_request("jiuwenswarm", "jiuwenswarm/common/model_catalog.py"),
                      title="Model platform configuration", body="models API")
    client = DirectClient()
    plan = client.plan(request)
    related = plan.related_knowledge
    assert related["status"] == "ready" and related["content_chars"] <= 6000
    models = next(d for d in related["documents"] if d["feature"] == "models")
    assert "configuration" in models["available_facets"]
    assert models["source_pins"] == ["f0a69728c96b5961d993449f1a901cbd2f4dac5b"]
    document = models["document"]
    assert document["document_id"] == models["path"]
    assert document["sha256"].startswith("sha256:")
    assert not Path(document["document_id"]).is_absolute()
    assert plan.execution_budget["knowledge_file_reads"] == (
        sum(route.read_required for route in plan.knowledge_routes)
        + len(plan.mandatory_review_guides)
        + len(plan.navigation_policy["related_document_read_paths"]))


def test_completion_is_bound_to_context_and_frozen_head():
    client = DirectClient()
    plan = client.plan(
        _request("vllm-omni", "vllm_omni/core/sched/scheduler.py")
    )
    accepted = client.validate(DirectCompletionRequest(
        review_context_id=plan.review_context_id,
        expected_head_sha=HEAD,
        evidence_head_sha=HEAD,
        subtraction_signal="none",
        existing_feedback_status="checked",
    ))
    wrong_head = client.validate(DirectCompletionRequest(
        review_context_id=plan.review_context_id,
        expected_head_sha=HEAD,
        evidence_head_sha="b" * 40,
        subtraction_signal="none",
        existing_feedback_status="checked",
    ))

    assert accepted.review_complete is True
    assert wrong_head.review_complete is False
    assert "evidence_head_sha must equal expected_head_sha" in wrong_head.missing


def test_direct_completion_scores_host_ratings_only_on_request():
    client = DirectClient()
    plan = client.plan(_request("vllm-omni", "vllm_omni/core/sched/scheduler.py"))
    base = DirectCompletionRequest(
        review_context_id=plan.review_context_id, expected_head_sha=HEAD, evidence_head_sha=HEAD,
        subtraction_signal="none", existing_feedback_status="checked")
    ratings = tuple({"dimension": key, "rating": 3, "reason": "Checked.", "path": "src/runtime.py"}
                    for key in ("scope", "correctness", "validation", "simplicity"))
    missing_claim = (*ratings, {"dimension": "claim_evidence", "rating": 0, "reason": "No raw record."})

    unscored = client.validate(base)
    assert unscored.review_score is None and "review_score" not in unscored.to_dict()

    scored = client.validate(replace(base, include_score=True, dimension_ratings=missing_claim))
    assert scored.review_complete is True
    assert (scored.review_score["score_version"], scored.review_score["rating_max"]) == (1, 3)
    assert scored.review_score["total"] == 70 and scored.review_score["reason"] == ""
    assert scored.review_score["applicable_weight"] == 100
    assert scored.review_score["reviewed_head_sha"] == HEAD
    assert scored.review_score["dimensions"]["scope"] == {
        "rating": 3, "reason": "Checked.", "path": "src/runtime.py", "weight": 15}
    assert scored.to_dict()["review_score"] == scored.review_score

    docs_only = client.validate(replace(base, include_score=True, dimension_ratings=(
        *ratings, {"dimension": "claim_evidence", "rating": "N/A", "reason": "No applicable claim."})))
    assert (docs_only.review_score["total"], docs_only.review_score["applicable_weight"]) == (100, 70)

    unassessed = client.validate(replace(base, include_score=True, dimension_ratings=(
        *ratings, {"dimension": "claim_evidence", "rating": 7, "reason": "Out of range."},
        {"dimension": "scope", "rating": 1, "reason": "A second, lower scope rating."})))
    assert unassessed.review_complete is True
    assert unassessed.review_score["total"] == 60
    assert unassessed.review_score["status"] == "provisional"
    assert unassessed.review_score["reason"] == "Unassessed dimensions counted as zero: claim_evidence."
    claim_score = unassessed.review_score["dimensions"]["claim_evidence"]
    assert (claim_score["rating"], claim_score["assessment_status"]) == (0, "unassessed")
    assert "path" not in claim_score
    assert unassessed.review_score["dimensions"]["scope"]["rating"] == 1

    wrong_head = client.validate(replace(
        base, evidence_head_sha="b" * 40, include_score=True, dimension_ratings=missing_claim))
    assert wrong_head.review_complete is False
    assert wrong_head.review_score["total"] == 70
    assert wrong_head.review_score["status"] == "provisional"
    assert wrong_head.review_score["reviewed_head_sha"] == "b" * 40
    assert wrong_head.review_score["reason"] == "The evidence was not read at the pinned head."
    partial = client.validate(replace(
        base, subtraction_signal="", include_score=True, dimension_ratings=missing_claim))
    assert partial.review_complete is False
    assert partial.review_score["reason"] == "The Direct review is incomplete."
    assert (partial.review_score["total"], partial.review_score["status"]) == (70, "provisional")

    empty = client.validate(replace(base, include_score=True))
    assert (empty.review_score["total"], empty.review_score["status"]) == (0, "provisional")
    assert all(row["assessment_status"] == "unassessed" for row in empty.review_score["dimensions"].values())

    from infermatrix_copilot.sdk.v1 import InvalidRequestError
    with pytest.raises(InvalidRequestError, match="boolean"):
        replace(base, include_score="true")

def test_direct_v2_is_explicit_and_agrees_with_offline_sdk():
    from infermatrix_copilot.sdk.v1 import InvalidRequestError, direct_review_score

    client = DirectClient()
    plan = client.plan(_request("vllm-omni", "vllm_omni/core/sched/scheduler.py"))
    weights = {"scope": 15, "correctness": 35, "validation": 25, "claim_evidence": 20, "simplicity": 5}
    rows = tuple({"dimension": key, "rating": 10, "reason": "Checked.", "path": "src/runtime.py"}
                 for key in weights)
    request = DirectCompletionRequest(plan.review_context_id, HEAD, HEAD, "none", include_score=True,
                                      dimension_ratings=rows, score_version=2, existing_feedback_status="checked")
    score = client.validate(request).review_score
    assert score == direct_review_score(rows, reviewed_head_sha=HEAD)
    assert (score["score_version"], score["rating_max"], score["total"]) == (2, 10, 100)
    assert {key: row["weight"] for key, row in score["dimensions"].items()} == weights
    penalized = (*rows[:-1], {**rows[-1], "comment_penalty": True})
    assert client.validate(replace(request, dimension_ratings=penalized)).review_score["total"] == 99
    assert direct_review_score(penalized * 2)["total"] == 99
    for overrides in ({"comment_kind": "necessary"}, {"path": ""}, {"comment_penalty": 1}):
        assert direct_review_score((*rows[:-1], {**penalized[-1], **overrides}))["total"] == 100
    assert direct_review_score([{**row, "rating": 3} for row in rows])["total"] == 30
    for value in (True, -1, 11, "10", 1.5):
        score = direct_review_score([{**rows[0], "rating": value}, *rows[1:]])
        assert (score["status"], score["total"]) == ("provisional", 85)
    for version in (True, 0, 3, "2"):
        with pytest.raises(InvalidRequestError, match="score_version"):
            replace(request, score_version=version)
        with pytest.raises(ValueError, match="score_version"):
            direct_review_score(rows, score_version=version)



def test_completion_rejects_unknown_other_client_and_evicted_contexts():
    request = _request("vllm-omni", "vllm_omni/core/sched/scheduler.py")
    client = DirectClient(max_issued_contexts=1)
    first = client.plan(request)
    other = DirectClient().validate(DirectCompletionRequest(
        review_context_id=first.review_context_id,
        expected_head_sha=HEAD,
        evidence_head_sha=HEAD,
        subtraction_signal="none",
    ))
    client.plan(replace(request, review_id="attempt-2"))
    evicted = client.validate(DirectCompletionRequest(
        review_context_id=first.review_context_id,
        expected_head_sha=HEAD,
        evidence_head_sha=HEAD,
        subtraction_signal="none",
    ))

    assert other.review_complete is False
    assert evicted.review_complete is False
    assert any("not issued by this DirectClient" in item for item in other.missing)
    assert any("not issued by this DirectClient" in item for item in evicted.missing)


def test_completion_passes_feedback_evidence_to_provider_gate():
    client = DirectClient()
    plan = client.plan(
        _request("vllm-omni", "vllm_omni/core/sched/scheduler.py")
    )
    decision = client.validate(DirectCompletionRequest(
        review_context_id=plan.review_context_id,
        expected_head_sha=HEAD,
        evidence_head_sha=HEAD,
        subtraction_signal="none",
        existing_feedback_status="checked",
        finding_dispositions=({
            "anchor": "src/runtime.py:7",
            "disposition": "duplicate",
            "existing_thread": "thread-1",
        },),
    ))

    assert decision.review_complete is True
    assert decision.details["existing_feedback_status"] == "checked"
    assert decision.details["finding_dispositions"] == 1
    assert decision.details["duplicate_findings_suppressed"] == 1


def test_document_reader_is_bounded_and_content_addressed():
    client = DirectClient()
    page = client.read_document("AGENTS.md", max_bytes=32)

    assert page.document_id == "AGENTS.md"
    assert page.sha256.startswith("sha256:")
    assert 0 < len(page.content.encode("utf-8")) <= 34  # UTF-8 boundary replacement
    assert page.next_offset == 32


def test_capabilities_identify_package_protocols_and_resources():
    caps = DirectClient().capabilities()

    assert caps.sdk_api_version == "1.0.0"
    assert caps.distribution_version == __version__
    assert caps.direct_api_version == "1.3.0"
    assert caps.strict_api_version
    assert caps.quality_api_version == "1.0.0"
    assert caps.knowledge_api_version == KNOWLEDGE_API_VERSION == "1.1.0"
    assert caps.supports_idempotent_strict_start is True
    assert caps.supports_quality_review is True
    assert caps.supports_knowledge_curation is True
    assert caps.resource_revision.startswith("sha256:")
    assert {"vllm-omni", "afd-plugin"} <= set(caps.supported_repositories)


def test_sdk_resources_ignore_ambient_directory_overrides(tmp_path, monkeypatch):
    fake_knowledge = tmp_path / "knowledge"
    fake_knowledge.mkdir()
    (fake_knowledge / "AGENTS.md").write_text("poisoned\n", encoding="utf-8")
    fake_adapters = tmp_path / "adapters" / "poison"
    fake_adapters.mkdir(parents=True)
    (fake_adapters / "manifest.yaml").write_text("poisoned: true\n", encoding="utf-8")
    monkeypatch.setenv("INFERMATRIX_KNOWLEDGE_DIR", str(fake_knowledge))
    monkeypatch.setenv("INFERMATRIX_ADAPTERS_DIR", str(fake_adapters.parent))

    knowledge = resource_module.knowledge_root()
    adapters = resource_module.adapters_root()

    assert knowledge != fake_knowledge.resolve()
    assert adapters != fake_adapters.parent.resolve()
    assert (knowledge / "AGENTS.md").read_text(encoding="utf-8") != "poisoned\n"


def test_capabilities_fail_closed_when_knowledge_apply_lock_is_unavailable(
    monkeypatch,
):
    monkeypatch.setattr(knowledge_module, "fcntl", None)

    caps = DirectClient().capabilities()

    assert caps.knowledge_api_version == KNOWLEDGE_API_VERSION
    assert caps.supports_knowledge_curation is False


def test_public_import_does_not_load_server_config_or_legacy_contract():
    script = """
import sys
from infermatrix_copilot.sdk.v1 import DirectClient, StrictRuntime
blocked = {
    'infermatrix_copilot.config',
    'infermatrix_copilot.contract',
    'infermatrix_copilot.direct_routing',
    'infermatrix_copilot.mcp_server',
}
loaded = sorted(blocked.intersection(sys.modules))
assert not loaded, loaded
assert DirectClient and StrictRuntime
"""
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).parents[1] / "src")}
    subprocess.run([sys.executable, "-c", script], check=True, env=env)


class _FakeStrictCore:
    def __init__(self) -> None:
        self.requests: list[dict] = []
        self.created = True

    def capabilities(self):
        return {"max_strict_workers": 1, "supports_file_locking": True}

    def strict_readiness(self, repo, repo_path=""):
        return []

    def quality_readiness(self, repo, repo_path=""):
        return []

    def reserve_strict_review(self, payload):
        self.requests.append(payload)
        return "run-20260829-010101-abcdef", self.created

    def reserve_quality_review(self, payload):
        self.requests.append(payload)
        return "run-quality-20260831-abcdef", self.created

    def get_status(self, run_id):
        return {
            "run_id": run_id,
            "status": {"state": "running"},
            "progress": {"completed": {}},
        }

    def get_result(self, run_id, offset=0):
        return {
            "run_id": run_id,
            "state": "done",
            "report": "complete",
            "report_path": "/private/provider/run/RUN_REPORT.md",
            "next_offset": None,
            "result": {"verdict": "APPROVE"},
            "offset_seen": offset,
        }

    def get_quality_result(self, run_id):
        return {
            "run_id": run_id,
            "state": "done",
            "result": {
                "contract_version": "1.0.0",
                "reviewed_head_sha": HEAD,
                "verdict": "ready",
                "confidence": "high",
                "reasons": [],
            },
        }

    def close(self):
        return None


def test_strict_facade_preserves_idempotency_and_hides_private_paths():
    runtime = object.__new__(StrictRuntime)
    core = _FakeStrictCore()
    runtime._core = core
    request = StrictReviewRequest(
        repository=RepositoryRef("vllm-omni"),
        pr_number=7,
        expected_head_sha=HEAD,
        repo_path="/authorized/checkout",
        idempotency_key="attempt-1",
        review_depth="full",
    )

    first = runtime.reserve_review(request)
    core.created = False
    retry = runtime.start_review(request)
    status = runtime.get_status(first.run_id)
    result = runtime.get_result(first.run_id, offset=12)

    assert first.created is True and retry.created is False
    assert core.requests[0]["params"] == {"review_depth": "full", "carried_findings": []}
    assert "review_depth" not in core.requests[0]
    assert status.to_dict()["payload"]["progress"] == {"completed": {}}
    assert result.to_dict()["payload"]["result"] == {"verdict": "APPROVE"}
    assert result.review.review_claim_evidence == ()
    assert result.review.review_score is None
    assert result.payload["offset_seen"] == 12
    assert "report_path" not in result.payload
    assert runtime.capabilities().distribution_version == __version__


def test_strict_typed_result_and_decode_error():
    from infermatrix_copilot.sdk.v1 import ResultDecodeError

    runtime = object.__new__(StrictRuntime)
    core = _FakeStrictCore()
    runtime._core = core
    result = runtime.get_result("run-20260829-010101-abcdef")
    assert result.review.verdict == "APPROVE"
    assert result.review.findings == ()

    core.get_result = lambda *_args, **_kwargs: {"state": "done", "result": {"comments": "invalid"}}
    with pytest.raises(ResultDecodeError, match="comments"):
        runtime.get_result("run-20260829-010101-abcdef")


def test_typed_strict_config_rejects_checkout_outside_root(tmp_path):
    from infermatrix_copilot.sdk.v1 import StrictRuntimeConfig, InvalidRequestError

    config = StrictRuntimeConfig(
        repository=RepositoryRef("demo", "owner/demo"),
        checkout_path=str(tmp_path.parent / "elsewhere"),
        allowed_root=str(tmp_path),
    )
    with pytest.raises(InvalidRequestError, match="outside the allowed root"):
        StrictRuntime(config=config)


def test_headless_strict_runtime_does_not_import_cli_or_mcp():
    script = """
import os
import sys
import tempfile
from pathlib import Path
from infermatrix_copilot.sdk.v1 import RepositoryRef, StrictRuntime, StrictRuntimeConfig
with tempfile.TemporaryDirectory() as root:
    Path(root, '.env').write_text('STRICT_BACKEND=cursor\\n')
    os.chdir(root)
    config = StrictRuntimeConfig(
        repository=RepositoryRef('demo', 'owner/demo'),
        checkout_path=root, allowed_root=root,
        backend='codex',
        run_root=str(Path(root) / 'runs'),
    )
    with StrictRuntime(config=config) as runtime:
        assert runtime.capabilities().sdk_api_version == '1.0.0'
        assert runtime._core.settings.strict_backend == 'codex'
        assert runtime._core.settings.model_config.get('env_file') is None
        assert not {'infermatrix_copilot.mcp_server',
                    'infermatrix_copilot.cli.copilot',
                    'infermatrix_copilot.cli.entry'} & sys.modules.keys()
"""
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).parents[1] / "src")}
    subprocess.run([sys.executable, "-c", script], check=True, env=env)


def test_quality_facade_is_typed_idempotent_and_head_bound():
    runtime = object.__new__(StrictRuntime)
    core = _FakeStrictCore()
    runtime._core = core
    request = QualityReviewRequest(
        repository=RepositoryRef("vllm-omni"),
        pr_number=7,
        expected_head_sha=HEAD,
        repo_path="/authorized/checkout",
        idempotency_key="quality-attempt-1",
        deterministic_signals=("Q2: no test changes",),
    )

    first = runtime.reserve_quality_review(request)
    core.created = False
    retry = runtime.start_quality_review(request)
    result = runtime.get_quality_result(first.run_id)

    assert first.created is True and retry.created is False
    assert core.requests[0]["kind"] == "pr_quality"
    assert core.requests[0]["post"] is False
    assert core.requests[0]["expected_head_sha"] == HEAD
    assert core.requests[0]["params"] == {
        "deterministic_signals": ["Q2: no test changes"],
    }
    assert result.terminal and result.payload["result"]["verdict"] == "ready"


def test_strict_runtime_public_capabilities_smoke(tmp_path):
    with StrictRuntime(settings_overrides={
        "_env_file": None,
        "run_root": tmp_path / "runs",
    }) as runtime:
        caps = runtime.capabilities()

    assert caps.distribution_version == __version__
    assert caps.strict_api_version == "1.6.0"
    assert caps.knowledge_api_version == KNOWLEDGE_API_VERSION
    assert caps.supports_knowledge_curation is True


def _carried():
    return CarriedFinding("finding-7", "b" * 40, "blocker", "mod_a.py", "Missing guard")


@pytest.mark.parametrize("outcome", ["fixed", "still_affected", "unverified"])
def test_direct_rechecks_are_explicit_and_bound_to_issued_findings(outcome):
    client = DirectClient()
    base = _request("vllm-omni", "vllm_omni/core/sched/scheduler.py")
    plan = client.plan(replace(base, carried_findings=(_carried(),)))
    plain = client.plan(base)
    assert plain.review_context_id != plan.review_context_id
    assert plan.to_dict()["carried_findings"][0]["finding_id"] == "finding-7"
    request = DirectCompletionRequest(
        plan.review_context_id, HEAD, HEAD, "none", existing_feedback_status="checked",
        finding_rechecks=(FindingRecheck("finding-7", HEAD, outcome, "Read current guard"),),
    )
    assert client.validate(request).review_complete
    assert not client.validate(replace(request, finding_rechecks=())).review_complete
    assert not client.validate(replace(request, review_context_id=plain.review_context_id)).review_complete
    assert not client.validate(replace(request, finding_rechecks=request.finding_rechecks * 2)).review_complete
    wrong = replace(request.finding_rechecks[0], head_sha="c" * 40)
    assert not client.validate(replace(request, finding_rechecks=(wrong,))).review_complete


def test_strict_reservation_carries_evidence_through_policy(settings):
    runtime = object.__new__(StrictRuntime)
    runtime._core = _FakeStrictCore()
    runtime.reserve_review(StrictReviewRequest(
        RepositoryRef("vllm-omni"), 7, HEAD, "", "attempt-1",
        carried_findings=(_carried(),),
    ))
    payload = runtime._core.requests[0]
    assert payload["params"]["carried_findings"] == [_carried().to_dict()]
    from infermatrix_copilot.mcp_policy import enforce_mcp_policy
    spec = enforce_mcp_policy(payload, allowed_repos=["vllm-omni"])
    assert spec.params["carried_findings"] == [_carried().to_dict()]
