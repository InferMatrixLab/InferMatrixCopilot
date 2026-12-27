---
title: EngineCore beam scheduling architecture
created: '2026-09-30'
updated: '2026-12-27'
type: architecture
tags:
- vllm-gr
- scheduler
sources:
- vllm-project/vllm-gr@044eafd4b45520968e91e1a48be2eeee464c7347:vllm_gr/v1/engine/core.py
- vllm-project/vllm-gr@044eafd4b45520968e91e1a48be2eeee464c7347:vllm_gr/v1/engine/worker_readiness.py
- vllm-project/vllm-gr@044eafd4b45520968e91e1a48be2eeee464c7347:vllm_gr/v1/beam/admission.py
- vllm-project/vllm-gr@044eafd4b45520968e91e1a48be2eeee464c7347:vllm_gr/v1/worker/outputs.py
---

# EngineCore beam scheduling architecture

## Direct review map

- `vllm_gr/v1/engine/core.py` constructs `GREngineCore` with resolved GR config and selects the scheduler before starting the core. Follow `_bind_gr_runtime` through `worker_readiness.py` and verify cleanup on failed startup.
- In `submit_gr_session` trace validation and prompt preprocessing for every member before `scheduler.gr_batch_admission`. Verify admission, rejection, immediate abort and the first member's error channel. See [focused tests](_index.md).
- Trace stage, batch and retirement receipts in [the worker IPC rules](../model-runner/rules.md). Inspect the [scheduler checks](rules.md) before changing session retirement.

## Data flow

The core validates runtime and device configuration, copies mutable request data and clears native stop-token handling for GR members. The scheduler owns batch admission and session retirement. Inspect `vllm_gr/v1/engine/wire.py` for serialized request types and [serving](../serving/architecture.md) for final delivery.
