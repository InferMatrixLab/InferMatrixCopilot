---
title: GR platform integration entry
created: '2026-12-01'
updated: '2026-12-25'
type: index
tags: [vllm-gr, execution-platforms]
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/docs/design/module/platform_backend.md
---

# GR platform integration

## When to use this entry

Changes under `vllm_gr/platforms/` affect GR platform discovery, runtime compatibility, worker selection or device-specific request policy. These choices apply to Beam execution on CUDA, Ascend and external platform integrations. Focused tests live in `tests/platforms/`.

## Outside this owner

Worker-owned graphs, resource lifetime and native execution adapters belong to the backend Worker and ModelRunner.

## Contents

| Task | Entry | Purpose |
|---|---|---|
| Trace platform selection and environment validation | [Architecture](architecture.md) | Discovery, configuration and focused platform tests |
| 隔离、版本与编译策略 | [Platform rules](rules.md) | Isolation, projection, provider pins, KV profiling and compilation |
