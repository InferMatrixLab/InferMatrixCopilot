---
title: Worker 注册和替换检查
created: '2026-12-16'
updated: '2026-12-16'
type: rule
tags: [vllm-router, components, distributed]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/worker_registry.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/worker.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/worker_health_metrics.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tools/pre_commit/check_test_marks.py
- https://github.com/vllm-project/router/pull/274
- https://github.com/vllm-project/router/pull/466
---

# Worker 注册和替换检查

## 代码快速入口（Direct）

### RTR-WORKER-01 — 注册时发布真实健康状态

修改 `src/core/worker_registry.rs` 的 `register` 或健康探测时，必须按含 DP rank 的实际 URL 立即发布 `is_healthy()`，不得等首次状态变化或绕过失败与恢复阈值。用 `tools/pre_commit/check_test_marks.py` 核对 `tests/worker_health_metrics.rs` 的 `cpu,ready` 标记，用 `cargo test --locked --features cpu,ready --test worker_health_metrics` 确认用例实际执行，初始健康与不健康分别导出 1 和 0，各 rank 独立且达到阈值才翻转。

### RTR-WORKER-02 — 同 URL 替换期间保持索引可见

同 URL 替换时，`WorkerRegistry::publish_worker` 必须保持未变化的模型、角色和连接池可见。切换前旧模型仍可路由，不得临时回退全局池或提前开放新模型。按 `src/core/worker.rs` 的 `same_worker_metadata_replacement_keeps_indexes_visible` 和 `model_change_keeps_old_worker_routable_and_counts_admission_during_replacement` 阻塞发布并并发查池，切换后检查旧索引已清理、各新索引只返回当前 `Arc` 一次。

## 相关入口

[组件架构](architecture.md) · [组件索引](_index.md)
