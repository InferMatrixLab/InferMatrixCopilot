---
title: 监听与请求准入评审规则
created: 2026-12-16
updated: 2026-12-16
type: rule
tags: [vllm-router, review, components, serving]
sources:
- https://github.com/vllm-project/router/pull/712
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/server.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/middleware.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/test_admission_fallback.rs
---

# 监听与请求准入评审规则

## 代码快速入口（Direct）

### RTR-API-01 — 保留多地址监听回退

修改 `src/server.rs` 中的 `bind_tcp_listener` 时，必须将建 socket、设置选项、绑定和监听的失败限制在本次地址尝试内。不能因第一个地址不可用就放弃后续地址。构造首地址失败、次地址成功的情况并实际连接，另验全部失败会返回错误。

### RTR-API-02 — 验证实际 HTTP 入口

改动提取器、鉴权或请求体限制时，必须通过实际 handler 验证拒绝请求不抵达 worker。不能只验证类型反序列化。用 `completion_handler_preserves_extraction_auth_limits_and_raw_body` 覆盖鉴权失败、格式与大小错误，成功时比对原始请求字节。路径变更另查 `tests/rust/test_admission_fallback.rs` 的全局限制。

## 相关入口

[架构与验证](architecture.md) · [模块索引](_index.md)
