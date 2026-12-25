---
title: EngineCore beam scheduling entry
created: '2026-09-30'
updated: '2026-12-25'
type: index
tags:
- vllm-gr
- scheduler
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/v1/engine/core.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/v1/engine/engine_core_patch.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/v1/engine/wire.py
---

# EngineCore beam scheduling

## When to use this entry

Python EngineCore admission, beam state and cache ownership, scheduler replies, and the CE side of the BeamProc wire boundary.

Source scopes: `vllm_gr/v1/engine/`, `vllm_gr/v1/core/`.

## Outside this owner

Other source owners are listed in the [component map](../_index.md); repository identity and version constraints belong to the [repository entry](../../_index.md).

## Contents

| Task | Entry | Purpose |
|---|---|---|
| Trace source, data flow and validation | [Architecture](architecture.md) | Source entrypoints and Direct review map |
| 批路由、启动协议与调度恢复 | [Validation rules](rules.md) | GR runtime changes |

Focused tests: `tests/v1/beam/test_beam_request_unit.py`, `tests/v1/engine/test_gr_async_scheduler.py`.
