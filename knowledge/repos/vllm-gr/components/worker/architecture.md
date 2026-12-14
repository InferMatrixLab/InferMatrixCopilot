---
title: CUDA and Ascend runner execution architecture
created: '2026-12-14'
updated: '2026-12-14'
type: architecture
tags:
- vllm-gr
- components
sources:
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/v1/worker/cuda/v2/gpu_prefill_graph_runner_v2.py
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/v1/worker/npu/v2/acl_graph.py
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/v1/worker/npu/v2/execution.py
---

# CUDA and Ascend runner execution architecture

## Responsibilities and boundary

CUDA and Ascend runner execution for generative recommendation inference under `vllm_gr/v1/worker/`.

## Source and entrypoints

- `vllm_gr/v1/worker/cuda/v2/gpu_prefill_graph_runner_v2.py`
- `vllm_gr/v1/worker/npu/v2/acl_graph.py`
- `vllm_gr/v1/worker/npu/v2/execution.py`

## Data flow

Runner inputs bind request rows and KV slots to device buffers. Capture fixes graph inputs for a bucket. Replay consumes refreshed values and returns outputs for the live rows.

## Direct review map

Trace capture, buffer updates and eager fallback separately. Check actual request counts against padded bucket sizes, reuse after request retirement and evidence of successful replay on each affected backend.

Focused tests: `tests/v1/worker/test_prefill_graph_runner_v2_gpu.py`, `tests/v1/worker/test_ascend_v2_prefill.py`.

## Validation

Match evidence to the reviewed revision and the affected execution path.
See the [owner entry](_index.md) and [component map](../_index.md).
