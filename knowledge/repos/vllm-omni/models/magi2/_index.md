---
title: "MAGI-2 Preview model owner"
created: 2026-10-06
updated: 2026-12-27
type: index
tags: [vllm-omni, models, diffusion]
sources: ["PR #7206", vllm_omni/diffusion/models/magi2/]
---

# MAGI-2 Preview

- MAGI-2 的 routed MoE、BF16 kernel、派生权重缓存和 checkpoint 加载见 [BF16 routed MoE 规则](rules.md)。
- 先从 `diffusion/models/magi2/layers/__init__.py` 确认平台分派。CUDA 路径位于 `layers/cuda/mh_moe.py` 与 `layers/cuda/fused_moe_kernels.py`，权重调用方见 `modeling_magi2.py`。
- EP 与框架通信见 [Distributed](../../components/distributed/_index.md)。其他模型或 attention 实现需各自验证。
