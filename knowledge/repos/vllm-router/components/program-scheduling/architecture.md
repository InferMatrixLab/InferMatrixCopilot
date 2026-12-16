---
title: Program 请求与放置生命周期
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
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

# Program 请求与放置生命周期

## 职责和边界

Program 调度器按模型池与 Program 身份保留跨轮状态，决定请求何时可以在哪个目标上运行。HTTP 和 P/D 适配层组织输入并在响应结束时回报用量与结果。调度器据此更新准入状态、资源账目与后续轮次的恢复机会。

## 主要源码和调用入口

以下文件位于 `src/program_scheduling/`。

- `identity.rs` 的 `ProgramIdentity::from_request_with_enable_key` 校验启用条件和身份。限定 `AgenticContext` 时，缺少规范上下文会返回 `Ok(None)`。
- `scheduler.rs` 的 `sync_targets` 同步可用目标，`begin_observation` 和 `apply_observations` 关联同一轮后端指标采集。
- `scheduler_admission.rs` 的 `acquire`、`acquire_synced` 和 `claim_dispatch` 从保留请求走到实际派发。调度策略在这里决定准入，`runtime.rs` 执行状态变更。

## 数据怎样流动

`ProgramRuntime::retain_request` 生成或复用带代次的 `ProgramRef`。`request_pool.rs` 的 `RequestPool` 按同一引用维护 FIFO 队列。调度器选定目标后由 `admit_front` 取出队首，派发携带放置版本与尝试 ID。调用方完成请求后，`scheduler_lifecycle.rs` 更新决策和 TTL。周期检查先处理空闲 Program 的 TTL 与暂停保留期限，再按配置修复容量、调度等待者。

## Direct review map

- 在 `src/program_scheduling/scheduler_admission.rs` 跟踪 `AdmissionGuard::drop` 和 `cancel_retained_request`。取消队首应唤醒同代下一请求并更新其上下文和预算。核对排队取消对已派发轮次的影响。
- 检查 `runtime.rs` 的 `is_live_attempt` 与 `complete_request`。P/D 重试由 `restart_pd_attempt` 复查目标、观测新鲜度、排队数和容量。重试成功后只有新尝试可以结算，迟到完成和重复回调都应被拒绝。
- 检查 `scheduler.rs` 的观测代次。目标删除后即使以同名重新注册，旧采样也应失效。`scheduler_lifecycle.rs` 只对无在途的 Active/Acting 状态执行到期暂停，释放已暂停 Program 还要求等待队列为空。
- 在 `scheduler_global.rs` 的 `schedule_global_waiting` 检查同模型池内可行的本地恢复是否先完成。跨 rank 迁移只考虑有暂停记录的候选，在相同优先层级内按先来先服务排序。

## 怎样验证

```bash
cargo test --locked --features cpu,ready --lib cancellation_reports_front_without_touching_new_generation
cargo test --locked --features cpu,ready --lib pd_retry_rechecks_capacity_and_fences_old_completion
cargo test --locked --features cpu,ready --lib stale_observation_epoch_cannot_cross_remove_and_readd
cargo test --locked --features cpu,ready --lib completion_immediately_pauses_zero_ttl_before_window_is_complete
```

依次检查取消旧代队首后新代请求仍在、旧尝试完成后新尝试仍有效且高占用拒绝重试、重新注册后旧 KV 占用采样被丢弃，以及零 TTL 在统计窗口尚未填满时立即暂停。
