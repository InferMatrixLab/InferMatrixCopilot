---
title: 路由策略与会话绑定评审规则
created: '2026-12-16'
updated: '2026-12-16'
type: rule
tags: [vllm-router, components, scheduler]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/cache_aware.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/session_affinity.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/hash_key.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/sticky_least_loaded.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:docs/program_scheduling/program-scheduling.md
- https://github.com/vllm-project/router/pull/636
---

# 路由策略与会话绑定评审规则

## 代码快速入口（Direct）

### RTR-POLICY-01 — 保留独立策略的会话释放键

修改 `src/policies/hash_key.rs` 的 `SESSION_HEADER_NAMES` 或 `extract_session_id` 时，必须保留既有客户端的释放键。不得将 Program 的框架头顺序直接套到 `sticky_least_loaded`、`consistent_hash` 和 `rendezvous_hash`。仅传 `x-deepseek-harness-session-id` 时，这些策略不得从该头提取会话键。扩展 `src/policies/sticky_least_loaded.rs` 的 `test_finish_session_releases_capacity`，同时传 `session-id: s1` 和 `x-user-id: u1`，确认 `finish_session("u1")` 后目标活跃会话数从 1 降为 0，不能只看 HTTP 成功。

### RTR-POLICY-02 — 选点失败时守住候选边界

修改 `src/policies/cache_aware.rs` 时，缺少健康候选的有效输入不能宣称命中最佳前缀。按 `incomplete_effective_inputs_do_not_claim_a_prefix_hit` 核实负载回退及补齐输入后的选择。涉及会话绑定时，重试排除只影响本次请求，禁止永久移动原绑定或让同 URL 的新实例继承旧绑定。用 `retry_exclusion_does_not_move_the_pin` 和 `a_worker_replaced_at_the_same_url_does_not_inherit_its_pins` 分别核对。

## 相关入口

[组件架构](architecture.md) · [组件索引](_index.md)
