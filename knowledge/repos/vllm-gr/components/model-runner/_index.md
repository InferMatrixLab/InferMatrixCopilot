---
title: GR Worker and ModelRunner
created: '2026-12-25'
updated: '2026-12-25'
type: index
tags: [vllm-gr, execution-platforms]
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/v1/worker/outputs.py
---

# GR Worker and ModelRunner

## When to use this entry

Use this entry for changes to `vllm_gr/v1/worker/`, executor handoffs and captured inputs. Focused tests include `tests/platforms/test_worker_readiness.py`, `tests/v1/engine/test_async_scheduling_scheduler.py` and `tests/kernels/test_dynamic_beam_gpu.py`.

## Outside this owner

[Platforms](../platforms/_index.md) select backend policy. [EngineCore](../engine-core/_index.md) owns admission and scheduling.

## Contents

| Task | Entry | Purpose |
|---|---|---|
| Verify Worker state across boundaries | [Execution rules](rules.md) | Readiness, receipt transport and replay capacity |
