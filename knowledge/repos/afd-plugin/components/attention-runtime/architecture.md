---
title: "AFD Attention runtime 架构"
created: 2026-08-06
updated: 2026-12-27
type: architecture
tags: [afd-plugin, components, attention-runtime]
sources:
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:afd_plugin/v1/worker/attention_model_runner_v2.py"
  - "afd-plugin@a432692:afd_plugin/v1/worker/attention_worker.py"
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:afd_plugin/v1/worker/npu/attention_model_runner_v2.py"
  - "afd-plugin@a432692:docs/design/module/attention_runtime.md"
confidence: medium
---

# AFD Attention runtime 架构

## 代码快速入口（Direct）

`fa25b81a` · 先看 `afd_plugin/v1/worker/attention_worker.py` 的角色选择，再读同目录或 `npu/` 的 `attention_model_runner_v2.py`。核对 `attention_metadata.py` 的事务归属、分阶段发送与异常恢复，检查 [运行规则](rules.md) 的版本前提。

## 职责和边界

Attention runtime 拥有外部 API 请求、vLLM scheduler 执行、KV cache、sampling/output、AFD metadata 安装和向 FFN 的 handoff。它消费 [connector](../connectors/architecture.md)、[model integration](../model-integration/architecture.md) 和 [platform](../execution-platforms/architecture.md)；这些低层 owner 不反向依赖 Attention worker。

## 主要源码和调用入口

CUDA 使用 `AFDAttentionWorker` 和 `AFDAttentionModelRunnerV2`，根据模型和传输选用 P2P 或 DeepEP M2N。Ascend 使用 `AFDNPUAttentionWorker` 和 `AFDNPUAttentionModelRunnerV2`，分别核对 CAMP2P、Async CAM 和 Async Mega。各组合的图、DBO 与 gate 限制见[平台矩阵](../execution-platforms/architecture.md)。

## P2P、CAMP2P 与 Async CAM 数据流

```text
scheduled batch
  -> build native attention inputs and pending AFD metadata
  -> install ForwardContext.additional_kwargs["afd_metadata"]
  -> if connector.control_plane exists, send stage DP metadata and graph flags
  -> role-aware Attention layer computation
  -> connector send to FFN and receive matching result
  -> continue layers
  -> native sampling/output
```

同步 P2P/CAMP2P 先经 `AFDControlPlane` 发送 stage-indexed token counts、warmup 和 capture flags，再进入 data plane。CAM async 的 `control_plane` 为 `None`，路由/token metadata 随 dispatch payload 移动，Attention 延后接收 FFN 结果以实现 overlap。

适用双微批的 native DBO 路径中，每个 child forward context 获得 stage-local AFD/DP metadata。正式 graph capture 前 control-plane side effect 必须完成，以免 communication/control work 进入可重放 graph。CAM async 的可选两阶段 MoE pipeline 是 request-boundary 机制，不是 native DBO。

## 怎样验证

先跑 Attention runner 和 NPU runtime 单测。改 metadata/control-plane 时追加 connector 单测；改 graph/ubatch 时追加平台 graph/DBO 测试；改请求或模型路径时追加 GPU/NPU serving、model 和 accuracy E2E。仓库门禁见 [rules](../../rules.md)。
