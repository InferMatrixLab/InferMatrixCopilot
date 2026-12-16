---
title: KV 计价与位置缓存评审规则
created: '2026-12-16'
updated: '2026-12-16'
type: rule
tags: [vllm-router, components, scheduler, review]
sources:
- https://github.com/vllm-project/router/pull/594
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/kv_aware.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/routing_provider.rs
---

# KV 计价与位置缓存评审规则

## 代码快速入口（Direct）

### RTR-KV-01 — 区分缺失输入和空提示

更改 `kv_aware.rs` 的 `prepare_selection` 或注册变动后的回退时，两条路径都要按 worker 饱和累加批量输入。缺失输入按当前健康候选中最大的已知总量计价，不得与显式空 prompt 的零成本混淆。用 `churn_fallback_preserves_each_workers_known_input` 验证同负载下两个可选目标中较短者胜出，再核对强制选中缺失输入、空 prompt、多条 prompt 及全部未知的结果。

### RTR-KV-02 — 回退计价与决策归因

注册反复变化耗尽位置重试后，`select_worker_inner` 必须按实时负载和完整输入计价，不再查索引，不得扣减缓存工作量或记作 `prefix_cost`。核对回执、实际预留、释放归零与唯一一次决策计数。普通回退记 `registration_churn`，保留 `sticky_hit` 和 `placement_pin_failed` 的优先级。

### RTR-KV-03 — 隔离不同提供者的位置查询

改动请求内的位置查询缓存时，必须区分匹配提供者。即使模型、块大小和输入相同，也不得跨提供者复用命中或未命中。用 `placement_memos_keep_distinct_providers_and_reuse_shared_arcs` 核对独立提供者各自查询，同一 `Arc` 的等价查询可复用。

## 相关入口

[架构与验证](architecture.md) · [模块索引](_index.md)
