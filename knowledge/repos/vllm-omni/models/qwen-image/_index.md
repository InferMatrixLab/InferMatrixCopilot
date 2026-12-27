---
title: "Qwen-Image（base/Edit/Edit-Plus/Layered/DMD2 五变体）"
created: 2026-07-21
updated: 2026-12-27
type: index
tags: [vllm-omni, models, diffusion]
sources: ["PR #2783", vllm_omni/diffusion/lora/loader.py, vllm_omni/diffusion/models/qwen_image/, vllm_omni/diffusion/registry.py, tests/diffusion/lora/test_loader.py, "vllm_omni/diffusion/models/qwen_image_21/pipeline_qwen_image_21.py"]
---

# Qwen-Image

以下事实在 `main @ 5d44868e` 复核（源码派生页,尚无本模型的运行经验沉淀）。
同厂牌 AR 侧家族另见 [qwen-omni](../qwen-omni/_index.md)。

## 名称与范围

- `QwenImage21Pipeline` 单列在 `diffusion/models/qwen_image_21/`，后端限制见
  [Cache-DiT 豁免](../../components/diffusion/cache-acceleration.md)。
- `qwen_image/` 下五个 pipeline 的模块映射如下。
  `QwenImagePipeline`→`pipeline_qwen_image`;
  `QwenImageEditPipeline`→`pipeline_qwen_image_edit`;
  `QwenImageEditPlusPipeline`→`pipeline_qwen_image_edit_plus`;
  `QwenImageLayeredPipeline`→`pipeline_qwen_image_layered`;
  `QwenImageDMD2Pipeline`→`pipeline_qwen_image`（与 base 同模块）→ 家族
  目录 `vllm_omni/diffusion/models/qwen_image/`。
- pre/post 绑定不对称：pre 有 edit/edit-plus/layered;post 有
  base/edit/edit-plus（DMD2 复用 base）——**Layered 有 pre 无 post 绑定**,
  layered 输出后处理是否在 pipeline 内完成未在 pin 上追清,评审 layered 输出
  路径改动时先追这条线。
- 单 stage diffusion,引擎默认 stage 配置
  （[Config 组件](../../components/configuration/architecture.md)）。无 deploy YAML。

## 结构与要点

- `Qwen2_5_VLForConditionalGeneration` prompt 编码;**分布式 VAE**
  `DistributedAutoencoderKLQwenImage`（`diffusion/distributed/autoencoders/`,
  少数带 VAE patch-parallel 的家族）;树内 `autoencoder_kl_qwenimage.py`
  （42 KB）。
- 家族专属 `cfg_parallel.py`（`QwenImageCFGParallelMixin`,四个非 DMD2
  pipeline 共用）;DMD2 经 `DMD2PipelineMixin`
  （`pipeline_qwen_image.py:1097`）;prompt 长度校验
  `validate_prompt_sequence_lengths`。
- distilled LoRA 当前由 `QwenImagePipeline` 及继承它的 DMD2 变体接入 `QwenImageLoraLoaderMixin`；支持 key converter、
  packed parameter 与 Diffusers non-unit alpha/rank 缩放。共享 load/unload 门禁见
  [DIFF-2m](../../components/diffusion/rules-lora.md#diff-2m-distilled-delta-必须按真实-parameter-布局可逆合并)；Edit/EditPlus/Layered 未接入，converter map 有名称也不代表 pipeline 拥有 loader mixin。

## 什么时候查这里

- 审查 qwen_image 任一变体的 CFG-parallel、分布式 VAE 或 DMD2 改动——五变体
  共栈,单变体改动先扫其余四个;共享 mixin 见
  [Diffusion 组件](../../components/diffusion/_index.md)。
- 审查 accuracy、regional compile、FlashAttention 确定性或 Edit `txt_seq_lens` 时见

  [Qwen-Image 规则](rules.md)。 新增核对：QWENIMG-1d。

- [Qwen-Image-2.1 能力与 FP8 证据边界](rules-qwen-image-21.md)。
