---
title: Worker 注册、健康与负载
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, distributed]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/worker_registry.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/worker.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/retry.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/circuit_breaker.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/core/token_bucket.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/service_discovery.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/vllm_service_discovery.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/integration/test_worker_management.py
---

# Worker 注册、健康与负载

## 什么时候查这里

- `src/core/` 管理注册表、健康与熔断、在途请求计数、限流和重试。Regular 与 P/D 路由从注册表获取候选实例。
- `src/service_discovery.rs` 处理 Kubernetes Pod 事件。`src/routers/http/vllm_service_discovery.rs` 接收 vLLM 的 P/D 实例注册和续期。

## 目录内容

| 遇到什么 | 查看哪里 |
|---|---|
| 初始健康指标、同 URL 替换和并发索引可见性 | [Worker 注册和替换检查](rules.md) |
| 替换或摘除实例后路由到旧地址、负载泄漏、重试次数错误 | [Worker 生命周期与发现](architecture.md) |
| 候选排序、会话绑定或 KV 事件源资格 | [组件地图](../_index.md) 中的 policies 或 kv-discovery |

## 测试入口

`src/core/worker_registry.rs`、`src/core/retry.rs` 和两个发现模块内有回归测试。管理 API 的集成验证见 `tests/python/integration/test_worker_management.py`。
