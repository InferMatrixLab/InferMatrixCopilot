---
title: "旧版存档（移除前）· Dynin-Omni（三 stage 全 LLM_GENERATION,远程代码为主）"
created: 2026-07-21
updated: 2026-12-27
type: index
tags: [vllm-omni, models]
sources: ["vllm-project/vllm-omni@3f94c417be88b9dfb4397b86fa3c99db6c4789dd:vllm_omni/model_executor/models/dynin_omni", "vllm-project/vllm-omni@3f94c417be88b9dfb4397b86fa3c99db6c4789dd:vllm_omni/deploy/dynin_omni.yaml", "vllm-project/vllm-omni@3f94c417be88b9dfb4397b86fa3c99db6c4789dd:vllm_omni/config/pipeline_registry.py", "PR #7655"]
---

# 旧版存档（仅适用于 `6a03e45c3` 之前）· Dynin-Omni

> 上游 `6a03e45c3`（2026-09-20）已删除此模型。当前查询转至 [CONF-3e 清理条件](../../components/configuration/rules.md#conf-3e-已删除的-dotstts-与-dynin-omni-不得残留注册面)。
> 以下只供核对旧版本的拓扑、配置及测试，不可用于推荐现有模型或部署。^[PR #7655]

以下事实在 `main @ 5d44868e` 复核。

## 名称与范围

- 代码/pipeline 标识 `dynin_omni`;checkpoint 组织为 snu-aidas
  （`snu-aidas/Dynin-Omni` 来自 examples README,YAML 不 pin）。AR registry:
  `DyninOmniForConditionalGeneration` →（`dynin_omni`, `dynin_omni`,同名类）;
  **无 diffusion registry 入口**。
- 入口路径：拓扑 `vllm_omni/model_executor/models/dynin_omni/pipeline.py`
  （注册于 `vllm_omni/config/pipeline_registry.py`）;stage 分发壳
  `dynin_omni.py`;三个 stage 实现 `dynin_omni_token2{text,image,audio}.py`
  + 共享设施 `dynin_omni_common.py`;桥
  `vllm_omni/model_executor/stage_input_processors/dynin_omni.py`;deploy
  `vllm_omni/deploy/dynin_omni{,_ci,_multiconnector}.yaml`。
- pipeline key `dynin_omni`：三 stage 链,**全部 LLM_GENERATION、全部
  `engine_output_type="latent"`、全部 `final_output=True`**——stage 0
  token2text（`owns_tokenizer=True`,`final_output_type="text"`,
  `custom_process_next_stage_input_func=token2text_to_token2image_full_payload`）
  → stage 1 token2image（`input_sources=(0,)`,`final_output_type="image"`,
  入 `token2text_to_token2image`、出
  `token2image_to_token2audio_full_payload`）→ stage 2 token2audio
  （`input_sources=(1,)`,`final_output_type="audio"`,入
  `token2image_to_token2audio`）。**唯一冻结拓扑,无 think/单 stage 变体**
  ——变化只来自按请求任务路由与三份 deploy。
- 依赖共享模块：worker-connector 全载荷数据面
  （`OmniConnectorModelRunnerMixin`）、
  [Config 组件](../../components/configuration/architecture.md)。

## 目录内容

| 遇到什么 | 查看哪里 | 说明 |
|---|---|---|
| detok_id 协议、远程代码机器、IPC 陷阱 | [architecture](architecture.md) | 数据流与 reviewer 陷阱 |

## 配置与 checkpoint 差异

- 模型逻辑几乎全是 **checkpoint 内远程代码**（LLaDA 系 LM、采样函数、
  MAGVITv2 图像 VQ、EMOVA speech tokenizer、s2u vendor 树）——树内只是编排 +
  兼容 shim（pin 上 token2text 侧 4 个 transformers≥5 shim,token2audio 侧
  另有 tied-weights shim）;`trust_remote_code: true` 是承重配置。
- 三份 deploy：默认（单卡,显存 0.5/0.1/0.1——stage 0 持 LM,stage 1/2 只
  懒加载各自的 VQ/语音解码模型）;
  `dynin_omni_ci.yaml`（**显式 pin `pipeline: dynin_omni`,防 model_type
  自动探测失配**;L4 级显存）;`dynin_omni_multiconnector.yaml`
  （定义 Mooncake/Yuanrong/SHM 三种连接器,但 stage 间 output/input 链接
  **显式只接 `mooncake_connector`**——Yuanrong/SHM 定义了但未接线;此文件
  `trust_remote_code: false` 与家族要求矛盾,pin 上无解释——评审改这份
  YAML 时先澄清）。

## 什么时候查这里

- 审查 dynin_omni 的 stage 交接、远程代码加载或 transformers 升级兼容;
  transformers 升级 PR 把本家族当高危回归点。
- 语义验收见 [model-validation](../../review/guides/model-validation.md)。
