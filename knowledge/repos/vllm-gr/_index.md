---
title: vLLM-GR repository entry
created: '2026-09-30'
updated: '2026-12-29'
type: index
tags:
- vllm-gr
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/README.md
---

# vLLM-GR repository entry

## When to use this entry

Upstream: [vllm-project/vllm-gr](https://github.com/vllm-project/vllm-gr). Historical adapter identity: `JiusiServe/vllm-gr`; aliases `vllm-gr` and `vllm_gr`.
The online beam path was checked at `044eafd4b4`. Some source links follow `main`. For a review or upgrade, verify dependencies and behavior against the target checkout.
This repository implements generative recommendation inference, including OneRec beam/catalog paths, Pangu passthrough and GPU/NPU execution.

## Outside this entry

Repository-independent review procedures belong to [general review](../../general/review/_index.md).
vLLM-Omni model and diffusion assumptions belong to that repository and do not apply here.

## Contents

| Task | Entry | Boundary |
|---|---|---|
| Select a source owner and focused tests | [Components](components/_index.md) | EngineCore, serving, worker, attention, platforms and packaging |
| Review shared runtime boundaries | [Model and backend isolation](components/platforms/rules.md) | Model capabilities and device policy |
| Check a release candidate before tagging | [CI and release checks](ci/_index.md) | Candidate SHA, CI evidence and missing validation |
| Upgrade vLLM | [Runtime upgrade checklist](components/packaging/runtime-upgrade.md) | Provider constraints, validation and rollback |

Direct owner signals and source scopes are declared in `_routes.yaml`; adapter aliases and briefing live in `adapters/vllm_gr/manifest.yaml`.
