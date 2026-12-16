---
title: "普通 HTTP 请求与响应生命周期"
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, serving]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/factory.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/router_manager.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/header_utils.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/router.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/completion_route.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/completion_output.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/sse.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/data_connector/responses.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/data_connector/response_memory_store.rs
---

# 普通 HTTP 请求与响应生命周期

## 职责和边界

`RouterFactory::create_router` 按模式建立 `Router`、`VllmPDRouter` 或 `OpenAIRouter`。多路由模式由 `src/routers/router_manager.rs` 的 `RouterManager` 协调。先核对目标请求进入的模式和实际模型策略，再判断哪些分支可达。

## 主要源码和调用入口

`src/routers/http/router.rs` 中，`route_chat` 与 `route_completion` 进入带类型的请求路径，`route_completion_raw` 还接收已解析请求对应的原始字节。`route_transparent` 处理透明代理。`src/data_connector/responses.rs` 定义独立的 `ResponseStorage` 接口，常规 `get_response` 和 `cancel_response` 直接向上游发起请求。

## 数据怎样流动

`route_prepared_request` 在请求级保留可复用的输入，`RetryExecutor::execute_response_with_retry` 的每次尝试执行选点并构建 `RequestLoadGuard`，再交给 `send_typed_request`。响应生命周期取决于是否缓冲和是否追踪负载。共享 SSE 边界扫描器 `FrameScanner` 处理跨 chunk 的事件，输出判断由 `CompletionOutputObserver` 执行。

## Direct review map

- `src/routers/http/router.rs` 的 `route_completion_raw` 根据生效的模型策略和节点内 DP 大小决定是否保留原始字节。检查 HTTP、DP=1 且 KV-aware 时 `src/routers/http/completion_route.rs` 的 `forward_request` 能在重试中复用原始内容。若注入了内部 usage 选项，同时检查响应端是否按客户端原始请求返回。
- 追踪每次尝试独有的 `RequestLoadGuard`。检查切换 worker、上游报错、流结束和客户端丢弃响应时的释放路径。其他并发请求持有的负载应继续存在。`src/routers/header_utils.rs` 中检查逐跳头、`Connection` 指定字段和重复的 `Set-Cookie`。
- `src/routers/http/completion_output.rs` 对每个响应单独判断完整 SSE 事件。`echo`、非成功状态、元数据和未结束的片段都不足以证明模型已输出。存储改动沿 `MemoryResponseStorage::store_response` 核对覆盖相同 ID 后旧用户索引的清理。

## 怎样验证

- `cargo test --features cpu,ready --lib completion_retry_reselects_another_worker_and_preserves_active_request` 验证首个 worker 返回 500 后请求切换到另一个 worker，两个请求体相同，后台请求退出后负载归零。
- `cargo test --features cpu,ready --lib output_requires_complete_lf_or_crlf_event_across_every_split` 逐个切分 SSE 数据，核对完整事件出现时才确认输出。
- `cargo test --features cpu,ready --lib test_overwriting_response_id_removes_old_user_index_entry` 验证覆盖 ID 后的用户归属。
