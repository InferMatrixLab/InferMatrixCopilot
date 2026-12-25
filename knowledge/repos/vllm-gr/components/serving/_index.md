---
title: OpenAI beam serving entry
created: '2026-09-30'
updated: '2026-12-25'
type: index
tags:
- vllm-gr
- serving
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/entrypoints/openai/serving_engine.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/entrypoints/openai/protocol.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/entrypoints/openai/beam_search_patch.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/entrypoints/openai/completion_batch_patch.py
---

# OpenAI beam serving

## When to use this entry

OpenAI-facing beam request and response handling, API-server final delivery, metrics and cancellation.

Source scopes: `vllm_gr/entrypoints/`.

## Outside this owner

Other source owners are listed in the [component map](../_index.md); repository identity and version constraints belong to the [repository entry](../../_index.md).

## Contents

| Task | Entry | Purpose |
|---|---|---|
| Trace source, data flow and validation | [Architecture](architecture.md) | Source entrypoints and Direct review map |
| 请求渲染、输入校验与延迟输出 | [Validation rules](rules.md) | GR runtime changes |

Focused tests: `tests/entrypoints/openai/test_serving_beam_search.py`, `tests/entrypoints/openai/test_completion_batch_patch.py`, `tests/entrypoints/openai/test_openai_beam_params.py`.
