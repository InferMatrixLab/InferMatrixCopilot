---
title: EngineCore beam scheduling entry
created: '2026-09-30'
updated: '2026-12-14'
type: index
tags:
- vllm-gr
- scheduler
sources:
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/v1/engine/core.py
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/v1/core/sched/beam_async_scheduler.py
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/v1/beam/session.py
---

# EngineCore beam scheduling

## When to use this entry

EngineCore admission, Beam session state, scheduler decisions and KV cache ownership.

Source scopes: `vllm_gr/v1/engine/`, `vllm_gr/v1/core/`, `vllm_gr/v1/beam/`.

## Outside this owner

Other source owners are listed in the [component map](../_index.md); repository identity and version constraints belong to the [repository entry](../../_index.md).

## Contents

| Task | Entry | Purpose |
|---|---|---|
| Trace source, data flow and validation | [Architecture](architecture.md) | Pinned source map and compact Direct review map |

Focused tests: `tests/v1/beam/test_beam_dispatch_session.py`, `tests/v1/core/test_user_kv_cache.py`.
