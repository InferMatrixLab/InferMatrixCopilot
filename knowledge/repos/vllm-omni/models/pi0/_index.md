---
title: "Pi0"
created: 2026-09-04
updated: 2026-12-27
type: index
tags: [vllm-omni, models, diffusion]
sources: [vllm_omni/diffusion/models/pi/pi0/, vllm_omni/deploy/pi0.yaml, "vllm_omni/config/pipeline_registry.py", "vllm_omni/diffusion/registry.py", "vllm_omni/diffusion/models/pi0_pipeline_config.py", "vllm_omni/diffusion/models/pi/pi0/pipeline_pi0.py"]
confidence: high
---

# Pi0

## 正式名称与别名

- 知识树 owner 为 `models/pi0`，上游实现包为 `pi.pi0`。
- `vllm_omni/config/pipeline_registry.py` 把 `pi0` 映射到 `PI0_PIPELINE`，定义见 `diffusion/models/pi0_pipeline_config.py`。
- `vllm_omni/diffusion/registry.py` 把 `Pi0Pipeline` 定位到 `pi.pi0` 下的 `pipeline_pi0` 模块。独立检查注册键和实现路径。

## 源码路径

- `vllm_omni/diffusion/models/pi/pi0/pipeline_pi0.py`
- `vllm_omni/deploy/pi0.yaml`

## 依赖的共享代码模块

- `vllm_omni/diffusion/data.py` → [diffusion](../../components/diffusion/_index.md)
- `vllm_omni/diffusion/request.py` → [diffusion](../../components/diffusion/_index.md)

## checkpoint、尺寸与量化

- `pi0.yaml` 将 π0（Pi-Zero）作为单 diffusion stage 部署，`pipeline: pi0`、`async_chunk: false`、`dtype: float32`。

## 什么时候查这里

只查 Pi0 专有的行为、常量、注册入口和验证合同。

## 不放什么

上面列出的共享模块的执行、调度、加载或 serving 合同属于
[components](../../components/_index.md)，这里只链接不复制；registry 快照和别名
清单见 [模型 catalog](../catalog.md)；一次性历史默认不落盘。

## 目录内容

| 遇到什么 | 查看哪里 |
|---|---|
| 遇到 Pi0 专有的观测预处理、flow-matching、attention、动作输出或 OpenPI parity 问题 | [Pi0 硬门禁规则](rules.md) |
