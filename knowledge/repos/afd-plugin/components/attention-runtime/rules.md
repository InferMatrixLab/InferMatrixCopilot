---
title: "afd_plugin/v1/worker 审查规则：AFD 事务元数据、控制面发送与 runner 生命周期"
created: 2026-09-30
updated: 2026-12-27
type: rule
tags: [afd-plugin]
sources:
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:afd_plugin/v1/worker/attention_metadata.py"
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:afd_plugin/v1/worker/attention_worker.py"
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:afd_plugin/v1/worker/attention_model_runner_v2.py"
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:afd_plugin/v1/worker/npu/attention_model_runner_v2.py"
  - "afd-plugin@4c98691501be37f21735725f7429715ae98b603b:afd_plugin/v1/worker/attention_model_runner_v2.py"
  - "afd-plugin@4c98691501be37f21735725f7429715ae98b603b:afd_plugin/v1/worker/attention_metadata.py"
  - "afd-plugin@4c98691501be37f21735725f7429715ae98b603b:tests/unit/v1/worker/test_model_runner_v2.py"
---

# afd_plugin/v1/worker 审查规则：AFD 事务元数据、控制面发送与 runner 生命周期

`fa25b81a` 下的 CUDA 与 Ascend 均使用 V2。旧版 V1 约束保留原始版本，仅供迁移回溯。参见[当前入口](architecture.md)。

## AFD-I34 — `install_afd_metadata_on_forward_context` 必须复用已有事务并防止重复发送

- `attention_metadata.py` 中，若已有 metadata 且属于 ubatch 子 context，立即返回。子 context 的判定要同时满足 `ubatch_slices is None`、`num_stages > 1` 和 `len(tokens_lens) == 1`。
- 其余情况仅在 `_afd_pending_metadata is None` 时构建新事务。挂到 `additional_kwargs["afd_metadata"]` 后，若 connector 没有 `control_plane` 或已设置 `_afd_suppress_metadata_send`，不得再发送控制信息。
- FULL graph 未预发送且没有 ubatch 切片时，DP 控制使用图描述符的填充 token 数。检查执行和异常退出后旧 pending 不会泄漏到下一个请求。

<!-- kb:rule status=active since=init-9cae2d2ddaae -->

## AFD-I36 — CUDA 与 Ascend V2 必须初始化共享 metadata 状态

- `AFDAttentionModelRunnerV2` 和 `AFDNPUAttentionModelRunnerV2` 都继承 `AFDMetadataProviderMixin`。修改 mixin 前同时核对两个构造函数的预热、捕获、回放、待发送事务和发送抑制状态。
- `_afd_transaction_counter` 从零开始，`build_afd_metadata` 调用 `_next_afd_transaction_id` 消耗事务号。只读检查不可意外创建事务。

<!-- kb:rule status=active since=init-9cae2d2ddaae -->

## AFD-I37 — 先加载模型再建立 connector，异常关闭仍须释放资源

- 两个 V2 runner 都在 `super().load_model` 后检查 `is_initialized`，只初始化一次。GPU 的 `AFDRoutedExpertsConnector` 还需传入模型的 MoE 层索引。
- `shutdown` 的嵌套 `finally` 要覆盖 profiler 和原生清理异常。Ascend 需先处理未完成的 ubatch，再尝试原生清理。最后清空待发送事务并关闭 connector。
- 构造中途失败时，检查已创建的 connector 及原生 runner 的清理。区分构造失败、加载失败和正常关闭的覆盖范围。

<!-- kb:rule status=active since=init-9cae2d2ddaae -->

## AFD-I38 — 使用原生 runner 工厂并限制临时替换的作用域

- CUDA 的 `AFDAttentionWorker.init_device` 先验证协议与角色，把 `get_afd_model_config` 的结果写入 `vllm_config.model_config` 和 `self.model_config`，再委托 `super().init_device()`。通过 `_make_model_runner` 返回 V2 实例。
- 临时替换的实例方法或工厂绑定须在异常时恢复。检查 GPU ubatch 的 `prepare` 及 Ascend `initialize_kv_cache` 的工厂别名，避免后续实例误用前一个请求的状态。

<!-- kb:rule status=active since=init-9cae2d2ddaae -->

## AFD-I39 — 旧版 V1 专用，`_determine_batch_execution_and_padding` 的 `args` 元组必须和 `_batch_execution_values` 的名称表逐位对齐

- `args` 按位置构造，再由 `_batch_execution_values` 用 `zip(..., strict=False)` 映射成名字。如果上游签名插入或调换了参数，或者这里元组的顺序变了，映射会静默错位（例如把 `num_reqs` 当成 `num_tokens`），不会报错。改其中一处时，要同时改另一处，并对照上游签名核对。
- DP=1 时，`_should_ubatch_single_rank` 必须保留三道守卫：`num_tokens < num_ubatches`、`check_ubatch_thresholds`，以及基于 padded `batch_descriptor.num_tokens` 的 `is_last_ubatch_empty`。DP>1 分支要保留“第一个 ubatch 不能为空”的检查。
- ubatch 只支持 `num_ubatches == 2`，runner 和 worker 都通过 `fail_if_unsupported_ubatching` 检查。
- `_afd_is_graph_replaying` 在这里由 `_is_warmup`、`_afd_is_graph_capturing` 和 `CUDAGraphMode.FULL` 算出，所以调用前这两个标志必须已经设置正确。

<!-- kb:rule status=retired since=init-9cae2d2ddaae retired_at=fa25b81a reason=upstream-removed evidence="vllm-project/afd-plugin@fa25b81a:afd_plugin/v1/worker/attention_model_runner_v2.py" -->

## AFD-I40 — 旧版 V1 专用，V1 `_build_attention_metadata`：先 stage AFD 事务，再临时关闭 `supports_update_block_table`

- `_afd_pending_metadata` 必须在调用 `super()._build_attention_metadata` 之前，用 `ubatch_slices` 和未 padding 的 `num_tokens` 构建好。这样 `_model_forward` 里的 install 会复用这个事务，而不是按 context 的 token 数另建一个。
- 有多个 ubatch 时，要遍历每个 ubatch 的 builder 并关闭 `supports_update_block_table`。只记录原本为 True 的 builder（按 `id` 去重），并在 `finally` 中恢复。漏掉恢复会让之后所有步骤都失去 block-table 快速更新。
- 这是针对 vLLM PR #48659 的临时绕过。升级 pinned vLLM 时应评估能否删除，不要扩大它的作用范围。

<!-- kb:rule status=retired since=init-9cae2d2ddaae retired_at=fa25b81a reason=upstream-removed evidence="vllm-project/afd-plugin@fa25b81a:afd_plugin/v1/worker/attention_model_runner_v2.py" -->

## AFD-I42 — V2 FULL replay hook 只作用于单个 manager 实例、不可重入，且只能在 `_use_afd_execution_context` 内使用

- hook 只在 `cudagraph_mode == CUDAGraphMode.FULL_DECODE_ONLY` 且 `cudagraph_manager` 存在时启用。它用 `MethodType` 覆盖单个 manager 实例的 `run_fullgraph`，用 `_AFD_FULLGRAPH_HOOK_MARKER` 防止嵌套。退出时恢复之前的实例覆盖，或者 `del` 掉实例属性。不要改成修改类属性。
- replay 的 metadata 先用真实的 `real_tokens`（`scheduler_output.total_num_scheduled_tokens`）构建，再把 `tokens_lens` 改成 padded 的 `desc.num_tokens`；DP 控制同样用 padded 数。`tokens_unpadded_lens` 保持真实值，两者不要合并成一个。
  - 上述构建和发送描述适用于单 stage。v0.30 GPU MRV2 多 stage 的控制已经由 native prepare seam 发布，FULL replay 必须复用，按 [stage metadata 规则](#gpu-mrv2-dbo-stage-metadata--原生-stage-只附加隔离的-afd-元数据) 检查，不能再发送单 stage payload。
- hook 自己只恢复 `_afd_is_graph_replaying`。`_afd_pending_metadata`、`_afd_suppress_metadata_send`、`_is_warmup`、`_afd_is_graph_capturing` 都靠外层 `_use_afd_execution_context` 的 `finally` 恢复，所以不能在这个作用域之外单独使用 hook。

<!-- kb:rule status=active since=init-9cae2d2ddaae -->

## gpu-mrv2-instance-seam — GPU MRV2 prepare 包装只覆盖当前实例并恢复方法

- 触发：修改 v0.30 GPU MRV2 的 `_use_afd_ubatch_preparation` 或接入同一 native `UBatchRunner.prepare` 边界；本节适用于包含该升级实现的 checkout，不扩大 v0.26 基线的支持范围。
- 必须：记录当前实例是否已有 `prepare` 覆盖及原覆盖值，在 `finally` 中恢复原覆盖或删除临时实例属性。委托原绑定方法完成 native 输入切片、Attention metadata 和线程/stream 准备；注释写明缺少回调的原因、上游签名、delegation 例外以及上游提供 prepared-state 回调后的移除条件。
- 禁止：为此替换 runner 类或模块全局函数、复制重写 native 准备逻辑，或把恢复方法覆盖误写成恢复所有 runner 状态。pending metadata 和执行标志仍由外层 execution/capture 作用域恢复。
- 验收：无预存覆盖、有预存覆盖和异常退出都恢复 `prepare`；native 准备仍调用一次，外层状态恢复测试覆盖 pending、suppress 和 capture/replay 标志。

^[PR #424]

<!-- kb:rule status=active since=r2026-10-09 -->

## gpu-mrv2-dbo-stage-metadata — 原生 stage 只附加隔离的 AFD 元数据

- 触发：修改 v0.30 GPU MRV2 的 stage 准备、`install_mrv2_ubatch_metadata`、capture 或多 stage FULL replay。
- 必须：保留 native slices 的传输长度和全 batch 偏移；为每个 stage 克隆 metadata，保留 `stage_idx` 并只附加该 stage 的 `tokens_start_loc`、`requests_start_loc`、`tokens_lens`、`tokens_unpadded_lens`。未填充长度按 `max(0, min(stop, num_tokens_unpadded) - start)` 与真实输入求交。
- 必须：由调用方在微批线程执行前发布完整控制；多 stage FULL replay 核对 pending metadata 存在且 stage 数等于 descriptor 的 `num_ubatches`，然后复用已发布控制。capture 按 `(num_reqs, num_tokens, num_ubatches)` 匹配事件，不匹配或事件数不完整必须报错。
- 禁止：重新切片 native input views、Attention metadata 或 worker contexts；从微批线程发送控制；多 stage replay 再发送旧的单 stage payload。
- 验收：stage metadata 修改互不污染；padding 范围之外的 stage 未填充长度为零；控制发送次数和 descriptor 三个维度的负例都有 focused tests，正常退出和异常退出保留外层状态恢复保证。

^[PR #424]

<!-- kb:rule status=active since=r2026-10-09 -->

## AFD-I43 — NPU Async CAM stage 构建必须把 builder 0 留给全批次，并保持单 stage 的 AFD 事务

- 全批次 metadata 已由 builder 0 构建，并在 stage 执行期间一直存活。因此 Async CAM stage 构建时用 `ASYNC_MOE_STAGE_METADATA_BUILDER_OFFSET + ubid` 选 builder。native DBO（`is_async_moe_stage_build=False`）的 offset 保持为 0。改动 offset 或 builder 的选择方式，会让 stage metadata 覆盖全批次 metadata 正在使用的可复用缓冲。
- `isolate_deepseek_attention_builder_inputs` 只对 async stage 构建调用，而且不能省略，因为多个 stage 的 metadata 会同时存活。
- async 路径必须置 `self.ubatch_slices = None`，并以单 stage（`build` 时传 `None`）构建 `_afd_pending_metadata`。否则 `_model_forward` 会把 stage 切片写进 `forward_context.ubatch_slices`，走上 DBO 路径。

<!-- kb:rule status=active since=init-9cae2d2ddaae -->
