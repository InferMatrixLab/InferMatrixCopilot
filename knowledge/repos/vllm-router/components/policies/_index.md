---
title: 路由策略与会话亲和
created: '2026-12-16'
updated: '2026-12-27'
type: index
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
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/policy_registry_integration.rs
---

# 路由策略与会话亲和

## 什么时候查这里

- `src/policies/` 下的策略工厂和模型注册表为 Regular、Prefill、Decode 选择策略。检查候选排序、负载并列、哈希、轮询或 `cache_aware` 的前缀选择时从这里开始。
- `src/routing_key/mod.rs` 中的 `extract_session_id` 负责普通会话键回退。按下表的会话生命周期区分它与 Program 的框架头。
- `src/request_identity.rs` 解析请求身份，`src/session_affinity.rs` 管理会话绑定，`src/tree.rs` 提供前缀树。它们影响多轮请求能否回到同一个可用实例。

## 目录内容

| 遇到什么 | 查看哪里 |
|---|---|
| 独立策略的会话释放、有效候选和重试排除 | [策略评审规则](rules.md) |
| 路由结果与负载、前缀或会话身份不符 | [策略选择和会话生命周期](architecture.md) |
| `src/policies/kv_aware.rs` 的 KV 命中计分、worker 注册替换 | [组件地图](../_index.md) 中的 kv-index 或 workers |

## 测试入口

`src/policies/cache_aware.rs` 和 `src/session_affinity.rs` 内的单元测试覆盖候选变化、重试和并发结束会话。`tests/rust/policy_registry_integration.rs` 覆盖模型策略映射。
