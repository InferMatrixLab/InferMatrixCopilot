"""Direct entry points checked against each upstream's pinned review examples."""

import pytest

from infermatrix_copilot.direct_routing import direct_review_plan
from infermatrix_copilot.kb_service.knowledge_depth import FACETS


@pytest.mark.parametrize(("file", "owner", "symbol"), [
    ("config.py", "plugin-boundary", "pyproject.toml"),
    ("v1/worker/npu/attention_model_runner_v2.py", "attention-runtime", "attention_metadata.py"),
    ("v1/worker/npu/async_mega_ffn_model_runner.py", "ffn-runtime", "async_mega_ffn_model_runner.py"),
    ("connectors/npu/camp2p/connector.py", "connectors", "camp2p/connector.py"),
    ("v1/worker/npu/ubatch_runner.py", "execution-platforms", "ubatch_runner.py"),
    ("model_executor/models/__init__.py", "model-integration", "model_integration.md"),
    ("compat/vllm.py", "compatibility", "TARGET_VLLM_VERSION"),
])
def test_afd_current_worker_and_backend_maps(file, owner, symbol):
    plan = direct_review_plan("afd-plugin", changed_files=[f"afd_plugin/{file}"])
    route, = plan["knowledge_routes"]
    assert route["owner"] == owner
    assert route["quick_map_status"] == "ok"
    assert symbol in route["quick_map"]


@pytest.mark.parametrize("file", ["request_wire.py", "agent_compat.py"])
def test_jiuwenswarm_e2a_uses_local_adapters_and_pinned_protocol_evidence(file):
    plan = direct_review_plan(
        "jiuwenswarm", title="Fix E2A request metadata", changed_files=[f"jiuwenswarm/common/e2a/{file}"]
    )
    route, = plan["knowledge_routes"]
    assert route["owner"] == "protocols"
    assert route["quick_map_status"] == "ok"
    assert "openjiuwen-e2a" in route["quick_map"]
    assert file in route["quick_map"]
    assert "gateway/app_gateway.py" not in route["quick_map"]
    depth = next(d for d in plan["related_knowledge"]["documents"] if d["feature"] == "e2a")
    assert depth["source_pins"] == ["5d112867e347d43ac5415e09e12031944790eb8b"]
    assert set(depth["available_facets"]) == set(FACETS)
    assert "flow" in depth["included_facets"]


@pytest.mark.parametrize(("file", "owner", "symbol"), [
    ("channels/desktop/gateway_entry.py", "gateway-channels", "agent-gateway"),
    ("server/runtime/a2ui/integration.py", "a2ui", "a2ui/integration.py"),
    ("runtime/symphony/service.py", "symphony-orchestration", "runtime/symphony/service.py"),
    ("extensions_v2/assembly.py", "extensions-plugins", "extensions_v2/assembly.py"),
])
def test_jiuwenswarm_uses_component_specific_maps(file, owner, symbol):
    plan = direct_review_plan("jiuwenswarm", changed_files=[f"jiuwenswarm/{file}"])
    route = plan["knowledge_routes"][0]
    assert route["owner"] == owner
    assert route["quick_map_status"] == "ok"
    assert symbol in route["quick_map"]
    assert "gateway/app_gateway.py" not in route["quick_map"]
    assert all(d["feature"] != "e2a" for d in plan["related_knowledge"]["documents"])


def test_jiuwenswarm_removed_protocol_model_is_not_a_live_feature_entry():
    plan = direct_review_plan("jiuwenswarm", changed_files=["jiuwenswarm/common/e2a/models.py"])
    assert all(d["feature"] != "e2a" for d in plan["related_knowledge"]["documents"])
