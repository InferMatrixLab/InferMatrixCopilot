---
title: Program 调度与准入
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, scheduler]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/program_scheduling/identity.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/program_scheduling/scheduler.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/program_scheduling/request_pool.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/program_scheduling/runtime.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/program_scheduling/scheduler_admission.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/program_scheduling/scheduler_lifecycle.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/program_scheduling/scheduler_global.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/test_pd_program_scheduling.rs
---

# Program 调度与准入

## 什么时候查这里

`src/program_scheduling/` 处理显式启用的多轮 Program 调度。请求身份、上下文 token、候选目标和后端观测决定排队或发放 `ProgramDispatch`。这里覆盖 Regular 与 P/D 的准入、队列顺序、重试、Progress TTL 和跨 rank 恢复。

## 目录内容

| 遇到什么 | 查看哪里 |
|---|---|
| 框架头优先级、多轮接入证据、重试与取消 | [Program 评审规则](rules.md) |
| 请求排队不前、同一 Program 跨轮错绑、过期观测或取消后容量异常 | [Program 请求与放置生命周期](architecture.md) |
| HTTP 请求字段映射、流式响应结算、P/D 传输 | [组件地图](../_index.md) 中的 http-routing 或 pd-routing |

## 测试入口

`src/program_scheduling/` 各模块内的测试覆盖状态迁移和并发边界。`tests/rust/test_pd_program_scheduling.rs` 验证多轮 P/D 实际派发到的 rank。
