---
title: 指标与追踪架构
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, debug]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/metrics.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/otel_trace.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/otel_http.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/logging.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/main.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/debug_pause.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/worker_health_metrics.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/otel_disabled_path_test.rs
---

# 指标与追踪

## 职责和边界

对外度量由 `src/metrics.rs` 提供，追踪初始化与出站传播分别在 `src/otel_trace.rs` 和 `src/otel_http.rs`。检查日志时从 `src/logging.rs` 和 crate 根确认活跃实现。调试暂停点 `src/debug_pause.rs` 仅在开启 debug assertions 的二进制中编译。

## 主要源码和调用入口

从 `RouterMetrics::worker_load_key` 找到缓存的 gauge 键，追到 `set_worker_load_by_key` 写入和注册、移除的调用点。追踪从 `prepare_otel`、`activate_otel` 到 `prepare_client_request` 和 `propagate_trace_headers`。

## 数据怎样流动

负载计量以当前在途值设置 gauge，健康值以 0 或 1 表示。追踪开启时从当前上下文注入 HTTP 头。关闭时通过 header 工具转发允许的 W3C 头，连接级声明仍会影响转发。

## Direct review map

- 从 `src/metrics.rs` 追到注册、探活、失败、取消、替换和释放路径。核实每个 rank 的初始值，区分当前量和累计量。检查 URL 变更、动态请求路径和模型名是否导致标签数量随请求持续增长。
- 沿 `src/otel_http.rs` 和 `src/otel_trace.rs` 分别核对启用、关闭和排除路径。检查协议头过滤、重复注入、采样、日志脱敏及退出时的导出行为。避免在 span、日志或标签中暴露鉴权值和提示内容。

## 怎样验证

`cargo test --locked --features cpu,ready --test otel_disabled_path_test` 核对关闭追踪后保留 `traceparent`、`tracestate`、`baggage`，并排除普通自定义头。用 `tests/worker_health_metrics.rs` 的 `registration_exports_each_dp_rank` 和 `health_probes_preserve_thresholds_and_metrics` 核实注册和阈值转换。
