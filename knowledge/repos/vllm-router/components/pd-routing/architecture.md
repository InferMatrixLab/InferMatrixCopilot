---
title: "Prefill 与 Decode 的选择、交接和结算"
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, distributed]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/vllm_pd_router.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/pd_router.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/pd_types.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/pd_program_adapter.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/epd.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/usage_merge.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/usage_stream.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/grpc_pd_routing.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/test_epd_failure_timing.rs
---

# Prefill 与 Decode 的选择、交接和结算

## 职责和边界

`VllmPDRouter` 协调 Prefill 和 Decode，连接器约定决定何时能够确定 Decode 目的地。含媒体的 HTTP Chat 可先执行 Encode。检查调用方是否走静态池、服务发现、Program 调度或 gRPC 分支，各分支拥有不同的准备与交接时机。

## 主要源码和调用入口

- `src/routers/http/vllm_pd_router.rs` 的 `route_chat`、`route_completion` 分流到 HTTP 或 gRPC 路径。`pd_router.rs` 检查阶段候选的可用性、模型与负载统计粒度。`pd_types.rs` 的 `PdLoadManager` 和 `PdAttempt` 管理两阶段的预留和释放。
- `pd_program_adapter.rs` 的 `PdProgramRuntime` 处理 Program 准入，`PdTrackedBody` 跟踪返回流。`epd.rs` 的 `EncoderStage::prepare` 把同一编码器上的图片合批，再按原始内容位置排列传输信息。

## 数据怎样流动

`dispatch_http_pair` 在适用时先进行 Encode，再决定是否使用并发路径。顺序请求先读 Prefill 回复，提取交接参数，再构造 Decode 请求。gRPC 顺序路径使用一次 unary `Generate` 完成 Prefill，随后使用 `GenerateStream` 完成 Decode。响应合并时，从 Prefill 取输入计数，从 Decode 取输出计数。

## Direct review map

- 在 `src/routers/http/vllm_pd_router.rs` 对照 `decode_commit_can_defer` 和 `src/routers/http/pd_router.rs` 的 `decode_policy_can_defer`。检查连接器与策略是否都允许延后决定。允许时，`select_and_commit_decode` 应重新获取可用且模型匹配的候选。NIXL push 已指定的目的地必须保持一致，尤其检查 Prefill 期间新出现的 push 身份。
- 顺序路径检查失败的 Prefill 是否阻止 Decode，Mooncake V2 需要有效交接参数。并发路径检查任一阶段失败时另一阶段的取消和 `PdAttempt` 的结算。`src/routers/http/epd.rs` 中追踪媒体项索引、传输 ID 和 `EcTransferGuard`，核对重复图片和中途断开的清理行为。
- `src/routers/http/usage_merge.rs` 的 `merge_pd_usage` 仅在已有 usage 上合并。采用 Prefill 输入计数后，若 Decode 输出缺失或加法溢出，应移除旧总数。核对 JSON 和 SSE 两条路径，`cached_tokens` 另由 `usage_stream.rs` 处理。

## 怎样验证

- `cargo test --features cpu,ready --test grpc_pd_routing grpc_pd_hands_prefill_kv_params_to_decode` 断言两个阶段的 ID、token 序列和 KV 交接数据一致，Prefill 生成一个 token，Decode 使用客户端预算。
- `cargo test --features cpu,ready --test grpc_pd_routing grpc_pd_mooncake_v2_rejects_missing_handoff_before_decode` 断言返回 502、Decode 收到零次调用且负载为零。
- `cargo test --features cpu,ready --test test_epd_failure_timing` 复查顺序与并发模式下的阶段故障、取消和资源释放。
