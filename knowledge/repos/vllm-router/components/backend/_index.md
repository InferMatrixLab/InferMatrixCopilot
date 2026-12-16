---
title: "Worker 后端与分词入口"
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, serving]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/backend/mod.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/tokenizer/mod.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/grpc_completion_frontend.rs
---

# Worker 后端与分词入口

## 什么时候查这里

检查 `src/backend/`、`src/tokenizer/` 的 worker 协议、请求分词、L0/L1 编码缓存、gRPC 流和 OpenAI 响应转换。输入是请求和模型配置，输出是可供路由的 token 序列或客户端响应。变更影响 Chat、Completion 以及 P/D 的 gRPC 调用。

## 相邻模块

重试与响应体持有的负载见[普通 HTTP 路由](../http-routing/_index.md)，两阶段选点和交接见 [P/D 路由](../pd-routing/_index.md)。

## 目录内容

- [评审规则](rules.md)检查选点输入与派发 token、中止消息和首次有效输出。
- [架构与验证](architecture.md)给出分词、协议转换、首个模型输出的检查点。
- 集成测试入口为 `tests/rust/grpc_completion_frontend.rs`、`tests/rust/tokenizer_cache_integration.rs`。
