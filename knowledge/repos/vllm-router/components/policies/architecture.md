---
title: 策略选择和会话生命周期
created: '2026-12-16'
updated: '2026-12-27'
type: architecture
tags: [vllm-router, components, scheduler]
sources:
- vllm-project/router@12403053983df204b7dfff425ac7e6b0f83035d7:src/routing_key/mod.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/mod.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/registry.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/factory.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/cache_aware.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/least_load.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/tree.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/session_affinity.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/request_identity.rs
---

# 策略选择和会话生命周期

## 职责和边界

策略接收当前 worker 切片与可选的请求文本、token 或请求头，返回切片中的索引或空结果。调用方据此发出请求并管理负载预留。会话绑定只在适用策略且启用亲和时介入。

## 主要源码和调用入口

- `src/policies/factory.rs` 的 `PolicyFactory::create_from_config` 实例化策略。`src/policies/registry.rs` 的 `PolicyRegistry::on_worker_added` 复用已有模型映射，`on_worker_removed` 在最后一个实例移除时清理对应策略。
- `src/policies/mod.rs` 的 `LoadBalancingPolicy` 定义单池、双池、原子选择与预留接口。核对具体策略的 `needs_headers`、`needs_cache_routing_key` 和 `tracks_request_load` 如何被调用方使用。
- `src/request_identity.rs` 的 `resolve_affinity_identity` 将请求元数据解析成带来源的身份，`src/session_affinity.rs` 的 `pin_key` 将来源、Program ID 和模型编码进键。

## 数据怎样流动

`get_healthy_worker_indices` 依健康状态与熔断器筛选原切片索引。`least_load` 只在最小负载集合中打破平局。`cache_aware` 可先准备前缀匹配，再按选择时的候选与负载提交结果。`SessionAffinity::applies` 将 `kv_aware`、`consistent_hash`、`rendezvous_hash` 和 `sticky_least_loaded` 交给各自的身份或亲和逻辑处理。

## Direct review map

- 排序或重试变更先查 `src/policies/mod.rs`。确认筛选结果使用原切片的下标，Prefill 和 Decode 分别使用对应池的下标。默认 `select_and_reserve` 在同一个选择锁内完成选择和负载递增，检查重写此方法时能否维持并发准入语义。
- 在 `src/policies/cache_aware.rs` 的 `select_prepared` 检查每个健康候选是否都有匹配输入。缺失时按负载选择。只有负载均衡且最佳匹配率严格大于阈值时，才在最佳匹配集合中按负载选取。前缀变更还要检查 `src/tree.rs` 的插入、查询和分裂边界。
- 在 `src/routing_key/mod.rs` 跟踪 `extract_session_id`。先取 `SESSION_HEADER_NAMES` 中首个非空值，缺少时按 `session_params.session_id`、`user`、`session_id`、`user_id` 顺序检查 JSON，只接受非空字符串或数字。对照该模块的 `test_extract_session_id_body_precedence` 和 `test_extract_session_id_value_types`。Program 的 `consistent_hash_request_key` 另有框架头优先级。
- 在 `src/session_affinity.rs` 跟踪 `SessionAffinity::route`、`live_pin` 和 `finish_session`。命中需匹配当前实例并验证可用性。重试排除已绑定 worker 时只绕过本次选择。检查并发初次选择在会话结束后能否意外写回旧绑定，同 URL 换实例后旧会话计数是否隔离。

## 怎样验证

```bash
cargo test --locked --features cpu,ready --lib incomplete_effective_inputs_do_not_claim_a_prefix_hit
cargo test --locked --features cpu,ready --lib retry_exclusion_does_not_move_the_pin
cargo test --locked --features cpu,ready --lib a_worker_replaced_at_the_same_url_does_not_inherit_its_pins
```

依次核对缺输入时选择低负载实例、补全输入后恢复前缀比较，单次重试后的原绑定，以及新实例从零会话开始并重新绑定。
