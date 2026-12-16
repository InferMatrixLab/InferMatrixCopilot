---
title: KV 索引与路由入口
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, scheduler]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/routing_provider.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/storage/mod.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/layout/tests.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/kv_aware.rs
---

# KV 索引与路由

## 什么时候查这里

`src/kv_index/` 的布局、哈希、存储、匹配与观测代码，以及 `src/policies/kv_aware.rs`，共同决定 Regular 和 P/D 请求能复用多少缓存、还需预留多少工作量。输入包括请求 token、缓存身份、候选 worker 和来源快照，输出包括匹配证据、选择结果和负载预留。

## 相关边界

`src/kv_index/source/` 的注册、订阅和重放见 [KV 事件源](../kv-discovery/_index.md)。其他策略与 HTTP 请求转发见[模块地图](../_index.md)。

## 目录内容

| 遇到什么 | 查看哪里 | 验证入口 |
|---|---|---|
| 请求内缓存、回退计价与预留的判定条件 | [评审规则](rules.md) | `RTR-KV-01` 至 `RTR-KV-03` |
| 混合布局、多层缓存匹配、KV-aware 选择与估算回退 | [索引查询与负载预留](architecture.md) | `src/kv_index/layout/tests.rs`、`src/kv_index/routing_provider.rs`、`src/policies/kv_aware.rs` 的单元测试 |
