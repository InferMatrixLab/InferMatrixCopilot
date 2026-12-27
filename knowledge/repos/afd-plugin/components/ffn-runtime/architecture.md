---
title: "AFD FFN runtime 架构"
created: 2026-08-06
updated: 2026-12-27
type: architecture
tags: [afd-plugin, components, ffn-runtime]
sources:
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:afd_plugin/v1/worker/ffn_model_runner.py"
  - "afd-plugin@a432692:afd_plugin/v1/worker/ffn_model_runner.py"
  - "afd-plugin@a432692:afd_plugin/v1/worker/ffn_worker.py"
  - "afd-plugin@a432692:afd_plugin/v1/worker/npu/ffn_model_runner.py"
  - "afd-plugin@a432692:docs/design/module/ffn_runtime.md"
confidence: medium
---

# AFD FFN runtime 架构

## 代码快速入口（Direct）

`fa25b81a` · 从 `afd_plugin/v1/worker/ffn_worker.py`、`ffn_model_runner.py` 跟踪远端专家执行。Ascend 另看 `npu/async_ffn_model_runner.py` 和 `npu/async_mega_ffn_model_runner.py`，独立 FFN 服务看 `afd_plugin/ffn_faas/runner.py`。验证输入数量、专家分片、回复和停机。

## 职责和边界

FFN runtime 是 connector-driven 计算 daemon，拥有 empty KV surface、背景循环、FFN compute dispatch、错误传播和 shutdown。它不接收 API 请求，也不允许 native scheduler 调用 `execute_model()` 驱动工作。传输由 [connectors](../connectors/architecture.md) 拥有，EngineCore 改写由 [compatibility](../compatibility/architecture.md) 拥有。

## 主要源码和调用入口

CUDA 的 `AFDFFNWorker` 搭配 `GPUFFNModelRunner` 或 `GPUFFNRoutedExpertsModelRunner`。Ascend 的 `AFDNPUFFNWorker` 继承 `NPUWorker`，同步执行看 `AFDNPUFFNModelRunner`，异步执行分别看 `AsyncNPUFFNModelRunner` 和 `MegaNPUFFNModelRunner`。按[平台矩阵](../execution-platforms/architecture.md)核对各路径的执行模式。

## 数据怎样流动

```text
worker init -> role-aware model -> empty KV surface -> connector init -> daemon

if connector.control_plane exists:
  receive AFDControlPayload -> warm/capture/replay/eager -> receive tensor
else (CAM async on NPU):
  receive connector work item -> build minimal forward context

compute_ffn_output -> send with the same transfer context -> repeat
```

同步 connector 先应用 stage DP metadata 和 graph flags，再按 layer/stage 收取 `AFDA2FTransferPayload`；返回时必须保留 receive 时的 transfer context/state。CAM async 没有 DP-metadata control plane，NPU runner 从 connector work item 得到 layer、token 和 routed/shared payload，并返回 CAM combine 需要的输出。

daemon 捕获原始异常并通过 `raise_ffn_loop_error_if_any()` 向前台暴露。shutdown 先 signal，再关闭 runner-owned profiler 和 connector-owned communication，有界 join 后重新抛出背景错误，最后交回 upstream teardown。

## 怎样验证

运行 FFN runner、NPU runtime 和 EngineCore patch 单测；每次修改 step selection 都要同时覆盖有/无 control plane、背景失败、重入 startup 和 shutdown。传输、graph 或 CAM work-item 变更还需对应 connector/platform unit 与 serving/async CAM E2E。硬门禁见 [仓库规则](../../rules.md)。
