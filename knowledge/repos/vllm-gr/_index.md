---
title: vLLM-GR repository entry
created: '2026-09-30'
updated: '2026-12-14'
type: index
tags:
- vllm-gr
sources:
- vllm-project/vllm-gr@6c375e169da6d59fe9077cd89086e4cbd204347a:README.md
---

# vLLM-GR repository entry

## When to use this entry

Repository: `vllm-project/vllm-gr`. The legacy `JiusiServe/vllm-gr`, `vllm-gr` and `vllm_gr` aliases remain supported.
Default branch: `main`. Source map baseline: `6c375e169da6d59fe9077cd89086e4cbd204347a`.
For review, use the trusted GR checkout's `.agents/skills/vllm-gr-pr-review/SKILL.md`.
Check dependencies and runtime contracts at the reviewed head. Older component
pages are pinned to earlier trees and may describe retired transports.

## Outside this entry

Repository-independent review procedures belong to [general review](../../general/review/_index.md).
vLLM-Omni model and diffusion assumptions belong to that repository and do not apply here.
This map describes the pinned main branch; new transports and APIs must be verified from the reviewed head.

## Contents

| Task | Entry | Boundary |
|---|---|---|
| Select a source owner and focused tests | [Components](components/_index.md) | Beam scheduling, runners, platforms, operators, configuration, constraints, serving and packaging |

Direct owner signals and source scopes are declared in `_routes.yaml`; adapter aliases and briefing live in `adapters/vllm_gr/manifest.yaml`.
