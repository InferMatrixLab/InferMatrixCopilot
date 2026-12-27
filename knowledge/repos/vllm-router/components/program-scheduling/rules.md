---
title: Program 身份与请求生命周期评审规则
created: '2026-12-16'
updated: '2026-12-27'
type: rule
tags: [vllm-router, components, scheduler]
sources:
- vllm-project/router@12403053983df204b7dfff425ac7e6b0f83035d7:src/routing_key/mod.rs
- vllm-project/router@12403053983df204b7dfff425ac7e6b0f83035d7:src/admission/runtime.rs
- vllm-project/router@12403053983df204b7dfff425ac7e6b0f83035d7:src/admission/scheduler_admission.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/program_scheduling/identity.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/request_identity.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/kv_aware.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:docs/program_scheduling/program-scheduling.md
- https://github.com/vllm-project/router/pull/636
---

# Program 身份与请求生命周期评审规则

## 代码快速入口（Direct）

### RTR-PROGRAM-01 — 按同一优先级解析框架会话头

新增框架会话头时，必须同步 `src/program_scheduling/identity.rs` 的 `may_be_enabled`、`src/routing_key/mod.rs` 的 `consistent_hash_request_key` 与 `src/request_identity.rs` 的 `framework_identity_headers`。仅靠请求头不得绕过默认的 `AgenticContext` 限制。`auto` 下仅比较框架头时按 Claude、Codex、DSH、通用头依次选择，不得跨框架拼接。扩展 `parses_existing_program_identity_contracts` 与 `src/policies/kv_aware.rs` 的 `affinity_key_follows_program_identity_precedence`，混合框架头并用 `HeaderMap::append` 追加不同值，检查 Program、放置键和 KV 亲和均采用同一会话的首值。

### RTR-PROGRAM-02 — 用两轮真实请求验证客户端接入

声称某客户端支持多轮 Program 时，必须说明适配器和实际发送会话头的配置，不得用手工注入或单次 HTTP 200 证明客户端已接入。以 `src/program_scheduling/identity.rs` 的 `two_dsh_turns_resolve_to_same_lead_program` 为单测起点，将 Router 设为 `auto`，用真实客户端连续请求两轮，检查入站会话头相同且两次 `program_admit` 指向同一 Program。DSH 仅传会话头时应解析为 `<session>:lead`，增加用户头不能改变身份。

### RTR-PROGRAM-03 — 取消与重试只结算当前尝试

改动 `src/admission/scheduler_admission.rs` 的 `AdmissionGuard::drop`、`cancel_retained_request` 或 `restart_pd_attempt` 时，必须验证 Program 代次和尝试 ID，重新检查容量。禁止旧请求的取消或迟到完成破坏替换后的状态。用 `cancellation_reports_front_without_touching_new_generation` 核对新代队首仍在，用 `pd_retry_rechecks_capacity_and_fences_old_completion` 验证高占用拒绝重试且新尝试只结算一次。

## 相关入口

[组件架构](architecture.md) · [组件索引](_index.md)
