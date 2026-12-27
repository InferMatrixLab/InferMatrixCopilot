"""Router review routes must agree across the adapter, knowledge tree and SDK."""

import re
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from infermatrix_copilot.adapters import load_adapter
from infermatrix_copilot.direct_routing import direct_review_plan
from infermatrix_copilot.knowledge_service.lifecycle import Page
from infermatrix_copilot.sdk.v1 import (
    ChangedPath,
    DirectClient,
    DirectCompletionRequest,
    DirectReviewRequest,
    RepositoryRef,
    UnsupportedRepositoryError,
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
    checklist = root / "knowledge" / adapter.manifest["knowledge"]["review_checklist"]
    text = checklist.read_text(encoding="utf-8")
    assert len(text) <= 8_000
    linked = {(checklist.parent / link).resolve() for link in re.findall(r"\]\(([^)]+)\)", text)}
    rule_ids = set()
    for row in owners:
        path = root / "knowledge" / row["path"]
        assert path.resolve() in linked
        rules = Page.parse(path.read_text(encoding="utf-8")).rules()
        assert rules, row["owner"]
        for rule in rules:
            assert rule.rule_id not in rule_ids
            rule_ids.add(rule.rule_id)


@pytest.mark.parametrize(("path", "owner"), [
    ("src/kv_index/source/events/subscriber.rs", "kv-discovery"),
    ("src/kv_index/source/discovery/registration.rs", "kv-discovery"),
    ("src/kv_index/storage/page_table.rs", "kv-index"),
    ("src/policies/kv_aware.rs", "kv-index"),
    ("src/policies/cache_aware.rs", "policies"),
    ("src/routing_key/mod.rs", "policies"),
    ("src/admission/scheduler_admission.rs", "program-scheduling"),
    ("tests/python/e2e/reliability/test_kv_event_validation.py", "kv-discovery"),
    ("tests/python/e2e/helpers/kv_events.py", "kv-discovery"),
    ("src/backend/preprocess.rs", "backend"),
    ("src/routers/http/router.rs", "http-routing"),
    ("src/routers/http/pd_kv_state.rs", "pd-routing"),
    ("src/routers/http/vllm_service_discovery.rs", "workers"),
    ("src/program_scheduling/scheduler.rs", "program-scheduling"),
    ("src/config/validation.rs", "configuration"),
    ("src/server.rs", "api"),
    ("src/metrics.rs", "observability"),
    ("src/otel_http.rs", "observability"),
    ("py_src/vllm_router/mini_lb.py", "mini-lb"),
    ("py_src/vllm_router/worker_kv_layout/http_endpoint.py", "worker-layout"),
    (".buildkite/scripts/upload_pipeline.py", "ci"),
    ("tests/python/e2e/perf/baseline.py", "performance"),
    ("benches/backend/bench_prefix_kvhit.py", "performance"),
    ("tests/python/test_bench_prefix_kvhit.py", "performance"),
])
def test_router_path_routes_to_pinned_knowledge(path, owner, tmp_path):
    client = DirectClient(trace_root=tmp_path)
    assert "vllm-router" in client.capabilities().supported_repositories
    plan = client.plan(request(path))
    route, = plan.knowledge_routes
    assert route.owner == owner
    assert route.document.document_id.startswith("repos/vllm-router/")
    assert route.document.document_id.endswith("/rules.md")
    assert route.quick_map_status == "ok" and route.quick_map
    page = client.read_document(
        route.document.document_id, review_context_id=plan.review_context_id,
    )
    assert page.sha256 == route.document.sha256
    assert Page.parse(route.quick_map).rules()
    assert [s.rule_id for s in Page.parse(route.quick_map).rules()] == [
        s.rule_id for s in Page.parse(page.content).rules()
    ]


@pytest.mark.parametrize("alias", ["vllm-router", "vllm_router", "router", SLUG])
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


@pytest.mark.parametrize("alias", ["unregistered/router", "router", "vllm-router"])
def test_router_rejects_unregistered_repository_with_same_basename(alias, tmp_path):
    client = DirectClient(trace_root=tmp_path)
    repo = RepositoryRef(alias=alias, full_name="unregistered/router")
    review = replace(request("src/server.rs"), repository=repo)
    with pytest.raises(UnsupportedRepositoryError):
        client.plan(review)


def test_adapter_alias_cannot_enable_an_unserved_slice(tmp_path, monkeypatch):
    (tmp_path / "AGENTS.md").write_text("# Empty view\n", encoding="utf-8")
    monkeypatch.setenv("KNOWLEDGE_ROOT", str(tmp_path))
    client = DirectClient(trace_root=tmp_path / "trace")
    with pytest.raises(UnsupportedRepositoryError):
        client.plan(request("src/server.rs", alias="router"))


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


@pytest.mark.parametrize(("title", "path", "owner", "symbol"), [
    ("Fix cancellation", "src/admission/scheduler_admission.rs", "program-scheduling", "AdmissionGuard::drop"),
    ("Fix session fallback", "src/routing_key/mod.rs", "policies", "extract_session_id"),
])
def test_router_moved_entry_points_without_owner_keywords(title, path, owner, symbol):
    plan = direct_review_plan(SLUG, title=title, changed_files=[path])
    route, = plan["knowledge_routes"]
    assert route["owner"] == owner
    assert path in route["quick_map"]
    assert symbol in route["quick_map"]
