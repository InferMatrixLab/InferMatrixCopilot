---
title: "Scheduler 共享架构"
created: 2026-07-16
updated: 2026-12-27
type: architecture
tags: [vllm-omni, components, scheduler]
entry_points: [vllm_omni/core/sched/omni_generation_scheduler.py, vllm_omni/core/sched/omni_ar_scheduler.py, vllm_omni/core/sched/omni_scheduler_mixin.py, vllm_omni/core/sched/omni_scheduling_coordinator.py, tests/core/sched/test_generation_scheduler_atomic_chunk.py, vllm_omni/core/prefix_cache/interface.py, vllm_omni/core/prefix_cache/manager.py, vllm_omni/core/prefix_cache/controller.py, vllm_omni/worker/prefix_cache.py]
sources: [docs/design/module/ar_runtime.md, docs/design/module/archive/ar_module.md, vllm_omni/core/sched/omni_ar_scheduler.py, vllm_omni/core/sched/omni_generation_scheduler.py, vllm_omni/core/sched/omni_scheduler_mixin.py, vllm_omni/core/sched/output.py, vllm_omni/core/sched/omni_scheduling_coordinator.py, vllm_omni/core/prefix_cache/, vllm_omni/worker/omni_ar_model_runner.py, "tests/core/sched/test_generation_scheduler_atomic_chunk.py", "vllm_omni/core/prefix_cache/interface.py", "vllm_omni/core/prefix_cache/manager.py", "vllm_omni/core/prefix_cache/controller.py", "vllm_omni/worker/prefix_cache.py"]
---

# Scheduler 共享架构

以下事实在 `main @ a42ea47c` 复核；active draft source map 是
`docs/design/module/ar_runtime.md`。继承 classDiagram 与请求流转 flowchart 仅存于
`docs/design/module/archive/ar_module.md`，属于历史叙述，仍须对当前代码复核。

## 继承链（对 vLLM 的扩展方式）

- `OmniARScheduler(OmniSchedulerMixin, VLLMScheduler)` —— `vllm_omni/core/sched/omni_ar_scheduler.py`。
  `schedule()` 调 `super().schedule()` 后，通过 `OmniNewRequestData.from_base()` 保留 base
  dataclass 的每个字段，再附加 `external_req_id`、`additional_information` 与
  `model_intermediate_buffer`；已经是 Omni entry 的 fast path 不重建。异步变体
  `OmniARAsyncScheduler(OmniARScheduler, AsyncVLLMScheduler)`。
- `OmniGenerationScheduler(OmniSchedulerMixin, VLLMScheduler)`
  的 fast path 服务于 code2wav 等非 AR、单步架构。streamed chunk 和 full-payload 输入在
  fast path 中整块调度，余量不足则延后。空批次是否调用基类、超大 chunk 如何报错见
  [SCHED-2b](rules.md)；不能推定预算不足一定回退或每步一定结束请求。

- `OmniSchedulerMixin` 承载两者共享的 Omni I/O 生命周期：初始化 chunk/full-payload
  协调状态、消费 pending input、恢复临时停放队列、无损重包 `NewRequestData`、清理完成
  请求，以及汇总 KV stats/events、finished sets 和 scheduler stats。AR 与 generation
  scheduler 仍各自拥有调度策略和 finished-ID 语义；AR 的 synthetic-abort output 是显式
  本地策略，不能被共享 helper 隐式扩散。

## 跨 stage KV transfer（调度面）

AR scheduler 的 transfer criteria 与 request lifecycle 决定“何时可发/何时已就绪”；
serialized `KVCacheTransferData` 位于
`distributed/omni_connectors/kv_transfer_manager.py`，实际搬运由
[Distributed 组件](../distributed/_index.md)的 connector/KV-transfer 数据面执行。
真实案例（只链接不复制）：
[HunyuanImage3 KV reuse 事故](../../models/hunyuan-image3/incidents/2026-05-13-kv-reuse-orchestrator.md)
中 `omni_ar_scheduler.py` 的 kv_ready 发射与 `_mark_request_for_kv_transfer` 是根因链的一环。

## chunk / full-payload 输入等待

`OmniSchedulingCoordinator`（`omni_scheduling_coordinator.py`）管理
`WAITING_FOR_CHUNK` / `WAITING_FOR_INPUT` 状态转换，判定依据是
`OmniConnectorOutput` 的就绪信号——协调器**不直接**调用 connector 的 put/get
（数据面在 runner 的 `OmniConnectorModelRunnerMixin`，见
[Model Executor](../model-executor/architecture.md)）。模块 docstring 声明它取代了旧
`OmniChunkTransferAdapter` 的调度侧职责。

## Omni tensor prefix cache

prefix 命中时，跨 stage 的逐 token payload 仍需覆盖下游所需的全部行。`core/prefix_cache/` 下，
`interface.py::ModelCachePolicy.from_model` 读取 `requires_full_prefix_cached_hidden_states`
（默认 True）与 `deferred_prefix_cache_mm_keys`。`adapter.py::PrefixCacheSchedulerAdapter`
承接调度事件，`manager.py::OmniPrefixCacheManager` 管理请求与槽位，`controller.py` 负责
staging、异步拷贝与 CPU block pool 提交。runner 侧沿 `runner_mixin.py` 与
`worker/prefix_cache.py::MRv2PrefixCacheMixin` 核实命中、重建及释放。
历史截断案例见 [SCHED-1a](rules.md)，同一步预取重规划见 [SCHED-1c](rules-shared-lifecycle.md)。

## 跨 chunk 状态与请求清理

在目标版本，`OmniGenerationScheduler` 还区分
`retains_state_across_chunks`：等待 connector chunk 的 request 仍占用 model-runner
capacity，并在 full-payload chunk 到达后重新进入可调度队列。AR scheduler 在消费
sampled-token logprobs 前完成 request-local 合同校验；stage-0-final 的普通请求可以
跳过下游 KV，但 companion 等显式带 `omni_force_kv_transfer` 的请求不能走该 shortcut。
这些跨层语义分别见 [scheduler rules](rules.md) 的 `SCHED-5a`–`SCHED-5c`。

## 与 orchestrator 的边界

调度器只负责单 stage 内的请求生命周期与跨 stage 载荷的调度面；逻辑请求在
stage 间的推进、路由与转发属于 `engine/orchestrator.py`
（[Serving](../serving/architecture.md)）。诊断跨 stage 问题时先分清
"调度面（这里）/数据面（distributed）/编排面（serving）"再下钻。

源码会变化，具体类名和行号在改代码前必须以目标仓库当前版本为准。
