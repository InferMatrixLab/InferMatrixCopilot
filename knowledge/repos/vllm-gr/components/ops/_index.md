---
title: Beam operators index
created: '2026-12-14'
updated: '2026-12-14'
type: index
tags:
- vllm-gr
- components
sources: []
---

# Beam operators index

## When to use this entry

Use for OneRec Beam changes under `vllm_gr/ops/`. Candidate selection maps logits and constraints to scores and indices. The runner uses parent indices to reorder state for the next step.

## Outside this component

See the [component map](../_index.md) for adjacent owners.

## Contents

| Task | Entry | Focused tests |
|---|---|---|
| Beam operators | [Architecture](architecture.md) | `tests/kernels/test_beam_radix_topk_gpu.py`, `tests/kernels/test_rec_constrained_topk_npu.py` |
