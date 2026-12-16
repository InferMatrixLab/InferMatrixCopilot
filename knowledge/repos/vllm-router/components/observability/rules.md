---
title: 指标与追踪评审规则
created: 2026-12-16
updated: 2026-12-16
type: rule
tags: [vllm-router, review, components, debug]
sources:
- https://github.com/vllm-project/router/pull/466
- https://github.com/vllm-project/router/pull/358
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/worker.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/worker_registry.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/metrics.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/otel_http.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/otel_disabled_path_test.rs
---

# 指标与追踪评审规则

## 代码快速入口（Direct）

### RTR-OBS-01 — 注册时发布真实负载

修改 `WorkerRegistry::register` 的负载发布时，注册后必须可读到当前绝对值，不得等首个请求才出现样本，也不能在重复注册时把在途数清零。用 `worker_load_gauge_is_published_at_registration` 验证初始零值和带负载重新注册的值。

### RTR-OBS-02 — 区分原地替换和摘除后重建

同一 URL 原地替换时，必须按序发布新旧两代在途数之和，禁止旧请求迟到释放覆盖新实例的负载。摘除后重新注册则隔离旧写入。在 `src/core/worker_registry.rs` 用 `replacement_gauge_counts_both_worker_generations` 验证旧 1 加新 2，旧请求完成后仍为 2，再用 `removed_worker_cannot_publish_after_url_is_registered_again` 反证旧写入无效。

### RTR-OBS-03 — 被动追踪遵守连接选项

更改 `src/otel_http.rs` 的 `propagate_trace_headers` 时，关闭 OTel 后仍要排除 `Connection` 点名的字段，禁止重新注入被过滤的客户端值。启用 OTel 时使用新上下文。用 `passive_trace_propagation_honors_connection_options` 核对被点名的 `traceparent` 和 `baggage` 消失，`tracestate` 保留。

## 相关入口

[架构与验证](architecture.md) · [模块索引](_index.md)
