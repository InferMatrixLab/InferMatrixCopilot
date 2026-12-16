---
title: 指标与追踪入口
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, debug]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/metrics.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/otel_disabled_path_test.rs
---

# 指标与追踪

修改 `src/metrics.rs`、`src/otel_*.rs`、日志或调试观测时，核对记录值、标签生命周期和下游追踪头。

覆盖 Prometheus 抓取与 HTTP 调用链。负载和健康状态的实际归属见 [worker 生命周期](../workers/_index.md)。

| 任务 | 入口 |
|---|---|
| 负载发布、并发替换和被动追踪过滤 | [评审规则](rules.md) |
| Prometheus、日志、OpenTelemetry 和请求上下文 | [架构与验证](architecture.md) |
| 核对其他模块的职责 | [组件索引](../_index.md) |

测试入口为 `tests/worker_health_metrics.rs` 和 `tests/rust/otel_disabled_path_test.rs`。
