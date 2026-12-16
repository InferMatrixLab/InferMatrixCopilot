---
title: KV 事件源发现与订阅架构
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, distributed]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/discovery.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/discovery/registration.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/discovery/tests.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/binding.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/binding_tests.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/events/decode.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/events/apply.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/events/event_stream.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/events/subscriber.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/source/events/subscriber_tests.rs
---

# KV 事件源发现与订阅架构

## 职责和边界

从 worker 的控制面或静态声明获取事件源，为通过校验的 rank 建立订阅。下游通过 `match_provider_for_worker` 查询可用的缓存位置。事件输入与缓存命中估算的交接点见[索引与路由](../kv-index/architecture.md)。

## 主要源码和调用入口

- `src/kv_index/source/discovery.rs` 中，`KvIndexSupervisor::on_worker_added_with_models` 在异步发现前记录已有 worker 和生命周期。常规安装路径经 `discover` 与启动哈希探测进入 `discovery/registration.rs` 的 `install_observed_worker`。观察模式另走 `observe_worker`。
- 注册时按 rank 核对发布者、哈希算法和缓存布局，在锁内复核旧实例身份。只有成功启动订阅的 rank 才进入 `LayoutWorkerProvider` 的索引表。更换实例时，`SourceLease` 的活动标记和每个 rank 的互斥锁协调退役与写入。

## 数据怎样流动

1. `events/subscriber.rs` 通过 ZMQ SUB 接收实时事件。出现序列缺口时先隐藏受影响来源，按需通过 DEALER 请求重放，暂存同时到达的实时帧。
2. `events/decode.rs` 的 `decode_batch` 解析 MessagePack。`events/apply.rs` 的 `SourceBinding::apply_prepared` 在来源事务中检查预期序号、批次 rank 和预校验结果。检查失败时，部分写入不能形成可见命中。
3. `events/event_stream.rs` 用 `StreamLease` 隔离新旧订阅。重放结束时，订阅器检查连续性、水位及与缓冲实时帧的冲突。恢复后的前缀还受哈希根验证约束。

## Direct review map

- 注册改动从 `src/kv_index/source/discovery/registration.rs` 的 `install_observed_worker` 追到 `publish_registration`。复核探测期间同 URL 被重新注册的情况。检查实时流的端点与 topic 组合唯一，重放端点也需独立。外部 DP 场景分别追踪事件发布 rank、索引查询 rank 和实际请求 rank 的来源。
- 批次改动对照 `src/kv_index/source/events/decode.rs` 与 `apply.rs`。检查缺失或错误的 DP rank、尾随字节和中途非法事件能否泄漏部分命中。
- 在 `src/kv_index/source/events/subscriber.rs` 对照 `ReplayWatermarks` 与 `event_stream.rs` 的租约校验。检查重放提前结束、同序号不同载荷、旧订阅延迟写入及退出。对应回归为 `replay_requires_continuous_history_and_valid_topic_rank_and_payload` 和 `retired_subscriber_cannot_change_replacement_replay`。

## 怎样验证

在 Router 根目录运行以下 Rust 单元测试，核对每个过滤条件都实际选中了测试。

```bash
cargo test --locked --no-default-features --features cpu,ready --lib endpoints_without_a_verified_layout_do_not_create_a_cache_provider
cargo test --locked --no-default-features --features cpu,ready --lib replay_stays_hidden_until_the_verified_watermark
cargo test --locked --no-default-features --features cpu,ready --lib replay_requires_continuous_history_and_valid_topic_rank_and_payload
```

第一项验证只有静态端点、缺少已验证布局时，注册结果的 rank 列表为空，且无缓存键或匹配提供者。第二项核对重放完成前可复用量为零，水位错误时仍为零。第三项通过本地 ZMQ 验证缺帧、错误 topic 或冲突载荷期间不计命中，并在连续重放成功后恢复。
