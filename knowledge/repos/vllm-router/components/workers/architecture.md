---
title: Worker 生命周期与发现
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, distributed]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/worker_registry.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/worker.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/retry.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/circuit_breaker.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/token_bucket.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/service_discovery.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/vllm_service_discovery.rs
---

# Worker 生命周期与发现

## 职责和边界

注册表将 URL、模型、角色和连接方式关联到当前实例。调用方取得候选后，由策略选择实例，转发层持有请求期间的负载预留。令牌桶控制准入速率，worker 负载统计在途请求。

## 主要源码和调用入口

- `src/service_discovery.rs` 的 `handle_pod_event` 按命名空间和 Pod 名跟踪注册，依据就绪状态、选择器、UID、地址与 P/D 角色执行增删。
- `src/routers/http/vllm_service_discovery.rs` 的 `ServiceRegistry::handle_registration_message` 解析上报，按 HTTP 地址分别更新 Prefill 和 Decode 表，`cleanup_expired_instances` 回收过期记录。
- `src/core/worker_registry.rs` 的 `WorkerRegistry::register` 串行化注册变更。`src/core/worker.rs` 的 `Worker::is_available` 同时检查健康状态和熔断器。

## 数据怎样流动

Kubernetes 对已跟踪 Pod 做替换时，先按登记时的 URL 和角色移除旧实例，再添加新实例。添加失败会撤销本次跟踪记录，后续事件可以重试。vLLM 注册消息则走独立的 P/D 实例表，核对注册模式、过期时间和 `get_instance_snapshots` 返回值。

## Direct review map

- 修改 `src/core/worker_registry.rs` 时，沿 `register`、`publish_worker`、`remove_locked` 核对 URL、模型、角色、连接索引和注册顺序。同 URL 直接替换复用 WorkerId，旧实例的在途负载继续计入共享 gauge。先移除再重注册应隔离旧实例迟到的减计数。
- 核对 `src/core/worker.rs` 的 `WorkerLoadGuard` 构造与 Drop。检查取消、失败重试和流式响应提前关闭时，各次预留是否只释放一次。健康探测期间应保留尚由 guard 持有的计数。
- `src/core/retry.rs` 的 `RetryExecutor::execute_response_with_retry` 按调用方提供的 `should_retry` 判断重试。`max_retries.max(1)` 是总尝试上限。最后一次仍可重试时，检查耗尽回调触发一次且返回最后的响应。
- 更改发现逻辑时，检查 `src/service_discovery.rs` 对 Ready 丢失、标签变化、同名 Pod 换 IP 的处理，以及 `src/routers/http/vllm_service_discovery.rs` 对 P/D 续期和 MoRI-IO 模式冲突的处理。

## 怎样验证

在 Router 根目录运行下列 CPU 测试。

```bash
cargo test --locked --features cpu,ready --lib replacement_gauge_counts_both_worker_generations
cargo test --locked --features cpu,ready --lib removed_worker_cannot_publish_after_url_is_registered_again
cargo test --locked --features cpu,ready --lib test_statefulset_pod_replacement_reconciles_new_ip_and_uid
cargo test --locked --features cpu,ready --lib test_execute_response_with_retry_exhausted_hooks
```

前两项分别检查同 URL 替换后的合计负载、摘除后新实例的计数隔离。后两项检查旧地址移除且新 UID 生效，以及重试耗尽时的回调次数和最终状态码。
