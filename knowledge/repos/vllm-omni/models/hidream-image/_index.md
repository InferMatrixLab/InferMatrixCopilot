---
title: "HiDream-I1（MoE DiT + 四编码器文本栈）"
created: 2026-07-21
updated: 2026-12-27
type: index
tags: [vllm-omni, models, diffusion]
sources: [vllm_omni/diffusion/registry.py, "vllm-project/vllm-omni@44d3ae100afa8411770b8b4d9442318bc5e897b3:vllm_omni/diffusion/models/hidream_image/"]
---

# HiDream-I1 历史实现

`a42ea47c` 已无该目录和注册项。不要以此页判断当前支持。HiDream-O1 另见 [独立入口](../hidream-o1-image/_index.md)。

以下事实在 `main @ 5d44868e` 复核（源码派生页,尚无本模型的运行经验沉淀）。

## 名称与范围

- 正式名称 HiDream-I1,无别名、无变体有据,无 deploy YAML/checkpoint 映射
  记录。diffusion registry：`HiDreamImagePipeline` →
  （`hidream_image`, `pipeline_hidream_image`）,post
  `get_hidream_image_post_process_func`。单 stage diffusion,引擎默认 stage
  配置（[Config 组件](../../components/configuration/architecture.md)）。无 deploy YAML。
- 源码：`pipeline_hidream_image.py`（49 KB）+ `hidream_image_transformer.py`
  （43 KB）。
- 依赖共享模块：[Diffusion 组件](../../components/diffusion/_index.md)。

## 结构与要点

- 四编码器文本栈,**含**（digest 点名的类）`CLIPTextModelWithProjection`、
  `T5EncoderModel` 与整个 `LlamaForCausalLM` 附加编码器——重编码器配置,
  显存预算评审时别漏 Llama 编码器。
- transformer 是 routed-MoE feed-forward：`MoEGate`
  `num_routed_experts=4`/`num_activated_experts=2`
  （`hidream_image_transformer.py:347`）;TP 用 `DistributedRMSNorm`。
- `FlowMatchEulerDiscreteScheduler`;CFG-parallel;hub 子目录预取
  （`from_pretrained_with_prefetch`）。

## 什么时候查这里

- 审查 hidream 的 MoE 路由、编码器栈或预取逻辑改动。
