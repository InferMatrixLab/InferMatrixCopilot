---
title: Constraint compilation architecture
created: '2026-12-14'
updated: '2026-12-14'
type: architecture
tags:
- vllm-gr
- components
sources:
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/constraints/artifact_compiler.py
---

# Constraint compilation architecture

## Responsibilities and boundary

Constraint compilation for generative recommendation inference under `vllm_gr/constraints/`.

## Source and entrypoints

- `vllm_gr/constraints/artifact_compiler.py`

## Data flow

Offline compilation converts catalog relations into constraint tables consumed by constrained Beam decoding.

## Direct review map

Check raw input and precompiled document validation separately. Compare table contents and artifact metadata on identical inputs. Offline compilation time and online decode latency need separate measurements.

Focused tests: `tests/constraints/test_artifact_compiler.py`.

## Validation

Match evidence to the reviewed revision and the affected execution path.
See the [owner entry](_index.md) and [component map](../_index.md).
