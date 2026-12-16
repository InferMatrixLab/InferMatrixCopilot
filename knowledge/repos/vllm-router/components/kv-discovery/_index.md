---
title: KV 事件源发现与订阅入口
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, distributed]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/discovery.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/discovery/registration.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/events/subscriber.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/events/subscriber_tests.rs
---

# KV 事件源发现与订阅

## 什么时候查这里

`src/kv_index/source/` 负责把 worker 元数据、静态端点和实时或重放的事件转换成按实例及 DP rank 隔离的可查询状态。这里的变更影响普通请求与 P/D 请求的缓存命中估算。

## 相关边界

缓存组联合恢复和调度扣减见 [KV 索引与路由](../kv-index/_index.md)。Kubernetes 服务发现及 worker 池管理见[模块地图](../_index.md)。

## 目录内容

| 遇到什么 | 查看哪里 | 验证入口 |
|---|---|---|
| 注册、布局准入与重放的判定条件 | [评审规则](rules.md) | `RTR-KVE-01` 至 `RTR-KVE-03` |
| 注册替换、rank 校验、重放、乱序与过期订阅 | [注册、订阅与事件流](architecture.md) | `src/kv_index/source/discovery/tests.rs`、`src/kv_index/source/events/subscriber_tests.rs`、`src/kv_index/source/binding_tests.rs` |
