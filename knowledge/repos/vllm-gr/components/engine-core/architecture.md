---
title: EngineCore beam scheduling architecture
created: '2026-09-30'
updated: '2026-12-14'
type: architecture
tags:
- vllm-gr
- scheduler
sources:
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/v1/engine/core.py
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/v1/core/sched/beam_async_scheduler.py
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/v1/beam/session.py
---

# EngineCore beam scheduling architecture

## Responsibilities and boundary

EngineCore admission, Beam session state, scheduler decisions and KV cache ownership.

## Source and entrypoints

- `vllm_gr/v1/engine/core.py`
- `vllm_gr/v1/core/sched/beam_async_scheduler.py`
- `vllm_gr/v1/beam/session.py`

## Data flow

Admission associates requests with Beam sessions. The scheduler selects work for a step and consumes the resulting parent rows and scores. A session can span multiple steps while its active rows and cache ownership change.

## Direct review map

Follow admission in `vllm_gr/v1/engine/`, scheduling in `vllm_gr/v1/core/sched/` and session updates in `vllm_gr/v1/beam/`. Check per-request row offsets during reorder and verify KV references after completion, abort and reuse. For user-history residency, inspect `vllm_gr/v1/core/user_kv_cache.py` and the disabled path.

Focused tests: `tests/v1/beam/test_beam_dispatch_session.py`, `tests/v1/core/test_user_kv_cache.py`.

## Validation

Use the target head's declared dependency versions and test selectors. Bind evidence to that head; a missing native build or incompatible environment is a validation gap.

See the [owner entry](_index.md) and [component map](../_index.md) for neighboring boundaries.
