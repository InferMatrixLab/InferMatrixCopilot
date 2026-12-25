---
title: Beam attention runtime entry
created: '2026-09-30'
updated: '2026-12-25'
type: index
tags:
- vllm-gr
- attention-runtime
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/v1/attention/backends/beam_attn_gpu.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/v1/attention/backends/beam_attn_metadata.py
---

# Beam attention runtime

## When to use this entry

GPU/NPU beam attention execution and the metadata that describes ordinary, prefix and suffix query/cache layouts.

Source scopes: `vllm_gr/v1/attention/`.

## Outside this owner

Other source owners are listed in the [component map](../_index.md); repository identity and version constraints belong to the [repository entry](../../_index.md).

## Contents

| Task | Entry | Purpose |
|---|---|---|
| Trace source, data flow and validation | [Architecture](architecture.md) | Source entrypoints and Direct review map |
| Beam 注意力几何缓存 | [Validation rules](rules.md) | GR runtime changes |

Focused tests: `tests/v1/attention/test_beam_attention_metadata.py`.
