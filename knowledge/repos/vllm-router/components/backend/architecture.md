---
title: "Worker 后端与分词架构"
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, serving]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/backend/detect.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/backend/frontend.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/backend/preprocess.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/backend/vllm_frontend.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/backend/encode_cache.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/backend/grpc.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/backend/mod.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/backend/convert.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/tokenizer/cache.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/router.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/grpc_completion_frontend.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/tokenizer_cache_integration.rs
---

# Worker 后端与分词架构

## 职责和边界

`src/backend/detect.rs` 的 `classify_worker_urls` 区分 HTTP(S) 池和 gRPC 池，混合协议会被拒绝。`grpc_connect_uri` 为 tonic 建立连接地址，`@rank` 后缀由 `parse_dp_rank` 提取并单独传递。选点由调用方完成。

## 主要源码和调用入口

- `src/backend/frontend.rs` 的 `EngineFrontend::prepare` 处理 Chat，`prepare_completions` 处理常规 gRPC Completion。P/D 的 gRPC Completion 走 `prepare_grpc_completion` 与 `prepare_token_ids`。
- `src/backend/preprocess.rs` 的 `prepare_http_token_inputs` 为 HTTP 路由准备按 worker 区分的输入。`src/backend/vllm_frontend.rs` 连接 vLLM 的模板与分词接口。通用 `CachedTokenizer` 见 `src/tokenizer/cache.rs`。

## 数据怎样流动

常规 gRPC 请求在选择和重试前生成 `PreparedRequest`。文本依照模型和特殊 token 选项编码，客户端提供的 ID 直接进入截断逻辑。`src/backend/convert.rs` 将请求转换成引擎消息，`GrpcEngineBackend::dispatch_prepared` 调用 `GenerateStream`，按请求形态生成流式或聚合结果。

## Direct review map

- 从 `src/backend/frontend.rs` 的 `prepare` 或 `prepare_completions` 跟到 `src/backend/grpc.rs` 的 `dispatch_prepared`。对比截断后参与前缀选择的 ID 和实际发给 worker 的 ID。`src/routers/http/router.rs` 在常规 gRPC Completion 批量输入进入分词前返回 400，单条文本与单组 ID 均有入口。
- 修改 `src/backend/encode_cache.rs` 时检查模型实例、特殊 token 开关和 `cache_salt` 的隔离，并比较启用与关闭缓存的编码输出。检查 `src/backend/preprocess.rs` 的 HTTP 探测是否共用同一截止时间，延迟返回的渲染结果应按超时处理。
- 检查 `src/backend/mod.rs` 的 `OutputFrameProducer` 和 `OutputFrameConsumer` 是否按相同顺序统计成功数据帧。仅有提示信息或中止消息时应继续等待真实输出。回归入口为 `aborted_response_does_not_notify_first_output` 和 `queued_output_does_not_transition_an_earlier_metadata_frame`。

## 怎样验证

- `cargo test --features cpu,ready --test grpc_completion_frontend grpc_prefix_selection_uses_the_ids_actually_dispatched` 覆盖 Chat、文本和 ID 提示，核对命中 worker 收到的 token 序列及请求结束后的负载。
- `cargo test --features cpu,ready --test tokenizer_cache_integration cached_encodings_match_uncached_including_metadata` 对比首次编码、缓存命中和直接编码的 ID 与元数据。
