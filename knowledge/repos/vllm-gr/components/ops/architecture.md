---
title: Beam operators architecture
created: '2026-12-14'
updated: '2026-12-14'
type: architecture
tags:
- vllm-gr
- components
sources:
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/ops/rec_constrained_topk.py
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/ops/cuda/beam_radix_topk.py
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/ops/npu/candidate_topk.py
---

# Beam operators architecture

## Responsibilities and boundary

Beam operators for generative recommendation inference under `vllm_gr/ops/`.

## Source and entrypoints

- `vllm_gr/ops/rec_constrained_topk.py`
- `vllm_gr/ops/cuda/beam_radix_topk.py`
- `vllm_gr/ops/npu/candidate_topk.py`

## Data flow

Candidate selection maps logits and constraints to scores and indices. The runner uses parent indices to reorder state for the next step.

## Direct review map

Check ties, invalid candidates, score normalization and per-request offsets against a reference. Trace dispatch into the affected device implementation. Separate isolated kernel timings from full decode measurements.

Focused tests: `tests/kernels/test_beam_radix_topk_gpu.py`, `tests/kernels/test_rec_constrained_topk_npu.py`.

## Validation

Match evidence to the reviewed revision and the affected execution path.
See the [owner entry](_index.md) and [component map](../_index.md).
