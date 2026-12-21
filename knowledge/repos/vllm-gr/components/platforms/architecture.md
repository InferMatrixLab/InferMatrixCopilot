---
title: Platform compatibility architecture
created: '2026-12-14'
updated: '2026-12-14'
type: architecture
tags:
- vllm-gr
- components
sources:
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/platforms/compat.py
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/platforms/ascend/config_compat.py
---

# Platform compatibility architecture

## Responsibilities and boundary

Platform compatibility for generative recommendation inference under `vllm_gr/platforms/`.

## Source and entrypoints

- `vllm_gr/platforms/compat.py`
- `vllm_gr/platforms/ascend/config_compat.py`

## Data flow

Platform selection determines which upstream interfaces and configuration adapters are active for the runtime.

## Direct review map

Compare imported vLLM and vLLM-Ascend versions with the patch targets. Follow version guards to registration and check the patch inventory against live call sites. Check imports on the other backend.

Focused tests: `tests/v1/test_compat_npu.py`.

## Validation

Match evidence to the reviewed revision and the affected execution path.
See the [owner entry](_index.md) and [component map](../_index.md).
