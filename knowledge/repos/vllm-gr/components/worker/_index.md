---
title: CUDA and Ascend runner execution index
created: '2026-12-14'
updated: '2026-12-14'
type: index
tags:
- vllm-gr
- components
sources: []
---

# CUDA and Ascend runner execution index

## When to use this entry

Use for OneRec Beam changes under `vllm_gr/v1/worker/`. Runner inputs bind request rows and KV slots to device buffers. Capture fixes graph inputs for a bucket. Replay consumes refreshed values and returns outputs for the live rows.

## Outside this component

See the [component map](../_index.md) for adjacent owners.

## Contents

| Task | Entry | Focused tests |
|---|---|---|
| CUDA and Ascend runner execution | [Architecture](architecture.md) | `tests/v1/worker/test_prefill_graph_runner_v2_gpu.py`, `tests/v1/worker/test_ascend_v2_prefill.py` |
