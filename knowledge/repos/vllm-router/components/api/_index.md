---
title: API 入口与中间件入口
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, serving]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/server.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/integration/test_rate_limiting.py
---

# API 入口与中间件

从 `src/server.rs` 的 Axum 路由、`src/middleware.rs`、`src/protocols/` 和 `src/wasm_middleware.rs` 检查请求进入路由器之前的行为。

影响推理、管理、探活接口和未命中路径。转发、重试及输出处理见 [HTTP 转发](../http-routing/_index.md)。

| 任务 | 入口 |
|---|---|
| 地址回退、拒绝路径和原始字节 | [评审规则](rules.md) |
| 协议解析、鉴权、并发、请求体上限与 WASM | [架构与验证](architecture.md) |
| 核对其他模块的职责 | [组件索引](../_index.md) |

验证入口为 `src/server.rs` 内联测试、`tests/rust/test_admission_fallback.rs` 与 `tests/python/integration/test_rate_limiting.py`。
