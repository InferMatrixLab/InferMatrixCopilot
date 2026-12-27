---
title: Historical Rust BeamProc runtime architecture
created: '2026-09-30'
updated: '2026-12-27'
type: architecture
tags:
- vllm-gr
- distributed
sources:
- JiusiServe/vllm-gr@a05103dc16c7b8dfd2213b73c5ee2d4f28cb6fee:rust/beam-proc/src/worker/io_worker.rs
- JiusiServe/vllm-gr@a05103dc16c7b8dfd2213b73c5ee2d4f28cb6fee:rust/beam-proc/src/worker/beam_worker.rs
- JiusiServe/vllm-gr@a05103dc16c7b8dfd2213b73c5ee2d4f28cb6fee:rust/beam-proc/src/main.rs
---

# Historical Rust BeamProc runtime architecture

## Responsibilities and boundary

Historical code at `a05103dc` only. The Rust tree is absent at `044eafd4`. For current reviews use [serving](../serving/architecture.md), [EngineCore](../engine-core/architecture.md) and [worker IPC](../model-runner/rules.md).

The old owner covered the Rust BeamProc process, worker queues, beam decisions, and the BP side of CE and API-server communication.

## Historical entrypoints at `a05103dc`

- `rust/beam-proc/src/worker/io_worker.rs`
- `rust/beam-proc/src/worker/beam_worker.rs`
- `rust/beam-proc/src/main.rs`

## Historical data flow

In the former Rust process, I/O workers decoded CE messages and dispatched them to beam workers. The workers published plans or final results on separate CE reply and API-server delivery channels.

## Direct review map

Historical code at `a05103dc` only. The Rust tree is absent at `044eafd4`. For current reviews use [serving](../serving/architecture.md), [EngineCore](../engine-core/architecture.md) and [worker IPC](../model-runner/rules.md).

Follow `OnlineBeamSearchRequest` through `run_beam_search_async` and inspect `submit_gr_session` for batch admission.

## Historical validation

For changes based on the old tree, check the original Cargo manifest, lockfile, transport selection and partial startup cleanup at the reviewed revision. Record missing native build or test coverage as a validation gap.

See the [owner entry](_index.md) and [component map](../_index.md) for neighboring boundaries.
