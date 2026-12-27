---
title: OpenAI beam serving architecture
created: '2026-09-30'
updated: '2026-12-27'
type: architecture
tags:
- vllm-gr
- serving
sources:
- vllm-project/vllm-gr@044eafd4b45520968e91e1a48be2eeee464c7347:vllm_gr/entrypoints/openai/serving_engine.py
- vllm-project/vllm-gr@044eafd4b45520968e91e1a48be2eeee464c7347:vllm_gr/entrypoints/beam_search/protocol.py
- vllm-project/vllm-gr@044eafd4b45520968e91e1a48be2eeee464c7347:vllm_gr/entrypoints/beam_search/__init__.py
- vllm-project/vllm-gr@044eafd4b45520968e91e1a48be2eeee464c7347:vllm_gr/entrypoints/beam_search/client.py
---

# OpenAI beam serving architecture

## Direct review map

- At `vllm_gr/entrypoints/openai/serving_engine.py`, validate the beam configuration, reject empty and encoder-decoder input, and check the session's data-parallel rank. Copy parameters before setting `ignore_eos=True`.
- Follow `OnlineBeamSearchRequest` to `run_beam_search_async` in `vllm_gr/entrypoints/beam_search/__init__.py`. Expect one terminal output per input, in order. Trace the streaming response wrapper separately.
- In `beam_search/client.py` check transport acceptance before cancellation, the owning session ID, and release of terminal sessions versus abort of unfinished sessions. Verify [focused tests](_index.md) and [serving rules](rules.md).

## Data flow

The online client prepares and submits the batch through the engine interface. [EngineCore](../engine-core/architecture.md) owns admission. Preserve the frontend request ID and the selected rank through final delivery. Recheck runtime signatures at the reviewed revision.
