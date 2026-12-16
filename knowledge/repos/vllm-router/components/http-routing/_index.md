---
title: "普通 HTTP 路由入口"
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, serving]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/factory.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/router.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/data_connector/responses.rs
---

# 普通 HTTP 路由入口

## 什么时候查这里

检查 `src/routers/` 的模式选择、常规请求代理、头部转发和 SSE 解析，以及 `src/data_connector/` 的响应存储接口。请求按模型进入 worker 池，返回状态、响应头和流式或普通响应体。变更影响 Chat、Completion、Responses 和透明代理。

## 相邻模块

分词和 gRPC 适配见[后端](../backend/_index.md)，Prefill 与 Decode 的交接和 usage 合并见 [P/D 路由](../pd-routing/_index.md)。

## 目录内容

- [评审规则](rules.md)核对双向头部过滤和透明响应。被动追踪见[可观测性](../observability/_index.md)。
- [架构与验证](architecture.md)说明重试、原始请求体和输出检测。
- 聚焦测试在 `src/routers/http/router.rs`、`src/routers/http/completion_output.rs` 和 `src/data_connector/response_memory_store.rs` 的测试模块。
