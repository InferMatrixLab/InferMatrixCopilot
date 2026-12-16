---
title: KV 事件源准入与恢复评审规则
created: '2026-12-16'
updated: '2026-12-16'
type: rule
tags: [vllm-router, components, distributed, review]
sources:
- https://github.com/vllm-project/router/pull/688
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/discovery.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/discovery/registration.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/discovery/tests.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/events/event_stream.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/binding_tests.rs
---

# KV 事件源准入与恢复评审规则

## 代码快速入口（Direct）

### RTR-KVE-01 — 分别校验实时流和重放端点

修改事件源注册时，在 `discovery/registration.rs` 发布前按 `(pub_endpoint, topic)` 检查实时流唯一性，单独检查 replay 端点。不同 replay 端口不能隔离相同实时流。用 `source_installation_keeps_live_streams_replays_and_index_targets_independent` 验证不同端点可共用 topic，冲突注册失败且已有来源仍可查询。

### RTR-KVE-02 — 按 rank 核实哈希块大小

变更 `discovery.rs` 的布局校验时，按 rank 核实哈希块大小。静态声明缺值时使用对应引擎的指标，不能用缓存页大小猜测，也不能假设此补全逻辑适用于原生报告。用 `declared_http_layout_uses_the_reported_hash_block_size` 验证指标有效时采用报告值、缺失时不创建缓存键。原生报告与已发现的普通全注意力块大小冲突时应拒绝该布局。

### RTR-KVE-03 — 隔离退役订阅和未完成重放

修改订阅替换或重放时，必须验证当前租约与连续水位，禁止旧订阅写入新来源或部分重放产生可见命中。用 `retired_subscriber_cannot_change_replacement_replay` 及 `replay_stays_hidden_until_the_verified_watermark` 核对旧写入无效、水位错误时零命中、连续补齐后恢复。

## 相关入口

[架构与验证](architecture.md) · [模块索引](_index.md)
