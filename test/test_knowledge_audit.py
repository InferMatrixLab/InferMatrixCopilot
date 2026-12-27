"""End-to-end contracts for packaged rule identity, retrieval and rendered Markdown."""
from __future__ import annotations

import json
from collections import defaultdict

import pytest
from markdown_it import MarkdownIt

from infermatrix_copilot.direct_routing import (
    _direct_knowledge_routes,
    direct_review_plan,
)
from infermatrix_copilot.knowledge_docs import KnowledgeDocs
from infermatrix_copilot.knowledge_service.containment import (
    ContainmentError,
    _verify_context_documents,
)
from infermatrix_copilot.knowledge_service.lifecycle import Page, visible_text
from infermatrix_copilot.knowledge_view import KnowledgeView
from infermatrix_copilot.sdk.v1 import (
    ChangedPath,
    DirectClient,
    DirectReviewRequest,
    RepositoryRef,
)


@pytest.mark.parametrize(("title", "owner"), [
    ("MAGI-2", "model:magi2"),
    ("LTX-2", "model:ltx2"),
    ("Qwen3-Omni", "model:qwen-omni"),
    ("Qwen2.5-Omni", "model:qwen-omni"),
    ("MiniCPMo-4.5", "model:minicpm-o-4-5"),
    ("FastH3", "model:minimax-h3"),
    ("π0", "model:pi0"),
    ("水印", "serving"),
    ("watermarking", "serving"),
])
def test_reviewed_alias_alone_routes_to_readable_owner(title, owner):
    selected = _direct_knowledge_routes("vllm-omni", title=title)["routes"]
    assert [(r["owner"], r["quick_map_status"]) for r in selected] == [(owner, "ok")]


def test_model_path_and_component_can_supplement_an_incomplete_description():
    title = "serving MAGI-20 pi01 xQwen3-Omni"
    paths = ["vllm_omni/engine/arg_utils.py", "vllm_omni/diffusion/models/magi2/layers/cuda/mh_moe.py"]
    result = _direct_knowledge_routes("vllm-omni", title=title, changed_files=paths)
    assert result["status"] == "scope_fallback"
    assert [r["owner"] for r in result["routes"]] == ["model:magi2", "serving", "diffusion"]
    assert [r["owner"] for r in _direct_knowledge_routes("vllm-omni", title=title)["routes"]] == ["serving"]


@pytest.mark.parametrize("title", ["dots.tts", "Dynin-Omni 架构"])
def test_retired_model_uses_removal_rule_and_never_old_architecture(title):
    plan = direct_review_plan("vllm-omni", title=title)
    assert [r["owner"] for r in plan["knowledge_routes"]] == ["configuration"]
    assert "CONF-3e" in plan["knowledge_routes"][0]["quick_map"]
    assert all("/models/" not in item["path"] for item in plan["related_knowledge"]["documents"])


def test_adapter_budget_counts_distinct_owners_and_preserves_scope():
    files = ["afd_plugin/config.py", "afd_plugin/envs.py", "afd_plugin/validation.py",
             "afd_plugin/v1/worker/attention_model_runner.py"]
    plan = _direct_knowledge_routes("afd-plugin", changed_files=files)
    assert [r["owner"] for r in plan["routes"]] == ["plugin-boundary", "attention-runtime"]
    assert [s["changed_files"] for s in plan["scope_validation"]] == [files[:3], files[3:]]


@pytest.mark.parametrize(("repo", "path"), [
    ("vllm-omni", "vllm_omni/entrypoints/openai/api_server.py"),
    ("vllm-gr", "vllm_gr/entrypoints/openai/serving_engine.py"),
])
def test_sdk_delivers_shared_rule_once_at_same_revision(repo, path):
    client = DirectClient(trace_mode="off")
    req = DirectReviewRequest("audit", RepositoryRef(alias=repo), 1, "a" * 40, "serving", "",
                              (ChangedPath(path, "modified"),))
    plan = client.plan(req)
    doc = plan.knowledge_routes[0].document
    assert doc.document_id == plan.knowledge_entry.document_id
    assert doc.sha256 == plan.knowledge_entry.sha256
    assert doc.document_id in plan.navigation_policy["excerpts_in_knowledge_routes"]
    assert plan.knowledge_entry.truncated and not plan.knowledge_entry.excerpt
    assert not doc.truncated
    assert doc.excerpt == visible_text(client._view().path(doc.document_id).read_text(encoding="utf-8"))
    packet = plan.to_dict()
    assert json.dumps(packet).count(json.dumps(doc.excerpt)) == 1
    _verify_context_documents(packet, client._view())
    packet["knowledge_routes"][0]["document"]["excerpt"] = ""
    with pytest.raises(ContainmentError, match="excerpt"):
        _verify_context_documents(packet, client._view())
    packet = plan.to_dict()
    packet["knowledge_entry"]["sha256"] = "sha256:" + "0" * 64
    with pytest.raises(ContainmentError, match="digest"):
        _verify_context_documents(packet, client._view())


def test_search_prioritizes_current_exact_identifier_but_keeps_history(tmp_path):
    root = tmp_path / "general"
    (root / "incidents").mkdir(parents=True)
    (root / "incidents/old.md").write_text("# L2\n", encoding="utf-8")
    (root / "unrelated.md").write_text("# L20X fail2ban\n", encoding="utf-8")
    (root / "rules.md").write_text("\n" * 14 + "Run L2 here\n", encoding="utf-8")
    paths = [h["path"] for h in KnowledgeDocs(tmp_path).search("L2")]
    assert paths[0] == "general/rules.md"
    assert "general/incidents/old.md" in paths


def test_active_rule_ids_and_markdown_tables_across_packaged_knowledge():
    root = KnowledgeView.current().root
    parser = MarkdownIt().enable("table")
    locations = defaultdict(list)
    broken = []
    for path in sorted([*root.glob("general/**/*.md"), *root.glob("repos/**/*.md")]):
        rel = path.relative_to(root)
        if {"history", "incidents", "results"}.intersection(rel.parts):
            continue
        raw = path.read_text(encoding="utf-8")
        page = Page.parse(raw)
        for rule in page.rules():
            if rule.footer.status == "active":
                locations[rule.rule_id].append(str(rel))
        body = raw[len(page.frontmatter):]
        if "|" not in body:
            continue
        lines = body.splitlines()
        for token in parser.parse(body):
            if token.type != "paragraph_open" or not token.map:
                continue
            for index in range(*token.map):
                line = lines[index].strip()
                if line.startswith("|") and line.endswith("|") and line.count("|") >= 3:
                    broken.append((str(rel), len(page.frontmatter.splitlines()) + index + 1))
    assert not broken
    assert not {key: paths for key, paths in locations.items() if len(paths) > 1}
    assert all(len(locations[f"SANA-1{letter}"]) == 1 for letter in "abc")
    sana = Page.parse((root / locations["SANA-1a"][0]).read_text(encoding="utf-8"))
    by_id = {r.rule_id: r.body_without_footer for r in sana.rules()}
    assert "^[PR #5882]" in by_id["SANA-1c"]
    assert "^[PR #5882]" not in by_id["SANA-1a"]


def test_model_comparison_and_cross_model_sweep_do_not_steal_a_slot():
    models = "vllm_omni/model_executor/models/"
    plan = _direct_knowledge_routes(
        "vllm-omni", title="Enable Qwen3-TTS", body="Qwen3-Omni is outside this PR.",
        changed_files=[models + "qwen3_tts/model.py"],
    )
    assert [r["owner"] for r in plan["routes"] if r["owner"].startswith("model:")] == ["model:qwen3-tts"]
    plan = _direct_knowledge_routes("vllm-omni", title="fix import", changed_files=[
        models + "qwen3_omni/a.py", models + "new_model/b.py",
    ])
    assert not any(r["owner"].startswith("model:") for r in plan["routes"])
    for title, expected in [("fish-qwen3-omni", ["model:fish-qwen3-omni"]),
                            ("fish-qwen3-omni and Qwen3-Omni", ["model:fish-qwen3-omni", "model:qwen-omni"])]:
        routes = _direct_knowledge_routes("vllm-omni", title=title)["routes"]
        assert [r["owner"] for r in routes] == expected


def test_routes_must_not_select_a_different_repository():
    from infermatrix_copilot.direct_routing import _validate_routes

    view = KnowledgeView.current()
    table = "repos/vllm-gr/_routes.yaml"
    foreign = "repos/vllm-omni/models"
    for models in [{"dir": foreign, "page": "rules.md"},
                   {"dir": "repos/vllm-gr/models", "page": "../../other/rules.md"},
                   {"dir": "repos/vllm-gr/models", "page": "rules.md", "aliases": {"m": "bad"}}]:
        with pytest.raises(ValueError):
            _validate_routes({"schema_version": 1, "models": models}, table, view)
    with pytest.raises(ValueError, match="inside its repository"):
        _validate_routes({"schema_version": 1, "owners": [
            {"owner": "worker", "path": foreign + "/magi2/rules.md"},
        ]}, table, view)


def test_three_jiuwen_owners_share_one_checked_document():
    client = DirectClient(trace_mode="off")
    req = DirectReviewRequest("audit", RepositoryRef(alias="jiuwenswarm"), 1, "a" * 40,
                              "test dependency docs", "", ())
    plan = client.plan(req)
    assert [r.owner for r in plan.knowledge_routes] == ["tests-ci", "packaging-deploy", "docs"]
    docs = [r.document for r in plan.knowledge_routes]
    assert len({(d.document_id, d.sha256) for d in docs}) == 1
    assert docs[0].excerpt and not docs[0].truncated
    assert all(not d.excerpt and d.truncated for d in docs[1:])
    packet = plan.to_dict()
    assert json.dumps(packet).count(json.dumps(docs[0].excerpt)) == 1
    _verify_context_documents(packet, client._view())
    packet["knowledge_routes"][0]["document"]["excerpt"] = ""
    with pytest.raises(ContainmentError, match="excerpt"):
        _verify_context_documents(packet, client._view())
