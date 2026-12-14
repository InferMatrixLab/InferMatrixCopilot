---
title: GR configuration architecture
created: '2026-12-14'
updated: '2026-12-14'
type: architecture
tags:
- vllm-gr
- config
sources:
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/config/parser.py
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/config/schema.py
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:vllm_gr/config/validation.py
---

# GR configuration architecture

## Responsibilities and boundary

GR configuration for generative recommendation inference under `vllm_gr/config/`.

## Source and entrypoints

- `vllm_gr/config/parser.py`
- `vllm_gr/config/schema.py`
- `vllm_gr/config/validation.py`

## Data flow

The parser maps supplied fields into typed configuration. Validated defaults and explicit overrides reach runner and scheduler initialization.

## Direct review map

Follow a changed field from schema and parsing through validation to its first consumer. Compare omitted values with explicit defaults and invalid combinations across supported platforms.

Focused tests: `tests/config/test_gr_config.py`, `tests/config/test_validate_config.py`.

## Validation

Match evidence to the reviewed revision and the affected execution path.
See the [owner entry](_index.md) and [component map](../_index.md).
