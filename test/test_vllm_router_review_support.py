"""Router review routes must agree across the adapter, knowledge tree and SDK."""

from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from infermatrix_copilot.adapters import load_adapter
from infermatrix_copilot.direct_routing import direct_review_plan
from infermatrix_copilot.sdk.v1 import (
    ChangedPath,
    DirectClient,
    DirectCompletionRequest,
    DirectReviewRequest,
    RepositoryRef,
)

SLUG = "vllm-project/router"
HEAD = "a" * 40


def request(*paths, alias="vllm-router", title="Update implementation"):
    return DirectReviewRequest(
        review_id="router-review",
        repository=RepositoryRef(alias=alias, full_name=SLUG),
        pr_number=1,
        expected_head_sha=HEAD,
        title=title,
        body="",
        changed_paths=tuple(ChangedPath(path, "modified") for path in paths),
    )


def test_router_manifest_and_direct_routes_agree():
    root = Path(__file__).resolve().parents[1]
    adapter = load_adapter(root / "adapters" / "vllm_router")
    table = root / "knowledge" / "repos" / "vllm-router" / "_routes.yaml"
    owners = yaml.safe_load(table.read_text(encoding="utf-8"))["owners"]
    expected = [
        (prefix, row["owner"], row["path"])
        for row in owners for prefix in row["scope_prefixes"]
    ]
    assert [(r["prefix"], r["owner"], r["doc"]) for r in adapter.review_routes] == expected
    for prefix, owner, _ in expected:
        assert adapter.module_for_path(prefix) == owner.replace("-", "_")


@pytest.mark.parametrize(("path", "owner"), [
    ("src/kv_index/source/events/subscriber.rs", "kv-discovery"),
    ("src/kv_index/source/discovery/registration.rs", "kv-discovery"),
    ("src/kv_index/storage/page_table.rs", "kv-index"),
    ("src/policies/kv_aware.rs", "kv-index"),
    ("src/policies/cache_aware.rs", "policies"),
    ("src/backend/preprocess.rs", "backend"),
    ("src/routers/http/router.rs", "http-routing"),
    ("src/routers/http/pd_kv_state.rs", "pd-routing"),
    ("src/routers/http/vllm_service_discovery.rs", "workers"),
    ("src/program_scheduling/scheduler.rs", "program-scheduling"),
    ("src/config/validation.rs", "configuration"),
    ("src/server.rs", "api"),
    ("src/metrics.rs", "observability"),
    ("py_src/vllm_router/mini_lb.py", "mini-lb"),
    ("py_src/vllm_router/worker_kv_layout/http_endpoint.py", "worker-layout"),
    (".buildkite/scripts/upload_pipeline.py", "ci"),
    ("tests/python/e2e/perf/baseline.py", "performance"),
])
def test_router_path_routes_to_pinned_knowledge(path, owner, tmp_path):
    client = DirectClient(trace_root=tmp_path)
    assert "vllm-router" in client.capabilities().supported_repositories
    plan = client.plan(request(path))
    route, = plan.knowledge_routes
    assert route.owner == owner
    assert route.document.document_id.startswith("repos/vllm-router/")
    assert route.quick_map_status == "ok" and route.quick_map
    page = client.read_document(
        route.document.document_id, review_context_id=plan.review_context_id,
    )
    assert page.sha256 == route.document.sha256


@pytest.mark.parametrize("alias", ["vllm-router", "vllm_router"])
def test_router_cross_module_and_head_validation(alias, tmp_path):
    paths = ["src/backend/preprocess.rs", "src/policies/kv_aware.rs", "src/routers/http/router.rs"]
    client = DirectClient(trace_root=tmp_path)
    plan = client.plan(request(*paths, alias=alias))
    owners = [route.owner for route in plan.knowledge_routes]
    assert set(owners) == {"backend", "kv-index", "http-routing"}
    mcp = direct_review_plan(SLUG, title="Update implementation", changed_files=paths)
    assert [route["owner"] for route in mcp["knowledge_routes"]] == owners
    completion = DirectCompletionRequest(
        review_context_id=plan.review_context_id,
        expected_head_sha=HEAD,
        evidence_head_sha=HEAD,
        subtraction_signal="none",
        existing_feedback_status="checked",
    )
    assert client.validate(completion).review_complete
    assert not client.validate(replace(completion, evidence_head_sha="b" * 40)).review_complete


def test_router_signal_priority_and_path_mentions(tmp_path):
    client = DirectClient(trace_root=tmp_path)
    metrics = request(
        "src/metrics.rs", "src/core/worker.rs", "src/policies/kv_aware.rs",
        title="Reuse Prometheus metric labels for worker load",
    )
    plan = client.plan(replace(metrics, body="Tests cover kv-aware, round robin and CLI reference"))
    assert {r.owner for r in plan.knowledge_routes} == {"observability", "workers", "kv-index"}
    grpc = request("src/backend/convert.rs", title="Return cached tokens from FinishInfo")
    plan = client.plan(replace(grpc, body="Also checked src/kv_index/source/discovery/probe.rs"))
    assert [r.owner for r in plan.knowledge_routes] == ["backend"]


def test_router_description_and_unrelated_paths(tmp_path):
    client = DirectClient(trace_root=tmp_path)
    plan = client.plan(request("src/kv_index/source/discovery/tests.rs", title="Fix external DP event ranks"))
    assert [route.owner for route in plan.knowledge_routes] == ["kv-discovery"]
    assert plan.routing["selected_by"] == "title_body"
    assert not client.plan(request("vllm_omni/core/sched/scheduler.py", "vllm_gr/v1/engine/core.py")).knowledge_routes
