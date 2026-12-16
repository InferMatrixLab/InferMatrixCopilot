---
title: "Prefill、Decode 与多模态 Encode 入口"
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, distributed]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/vllm_pd_router.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/epd.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/grpc_pd_routing.rs
---

# Prefill、Decode 与多模态 Encode 入口

## 什么时候查这里

检查 `src/routers/http/` 下的 `pd_*`、`vllm_pd_router.rs`、`epd.rs`、`logprobs_merge.rs`、`usage_merge.rs` 和 `usage_stream.rs`。输入是请求、可用阶段池和连接器配置，输出为分阶段派发和客户端响应。影响 HTTP 或 gRPC 的分离部署及带媒体输入的 Encode 流程。

## 相邻模块

引擎消息编码见[后端](../backend/_index.md)，共享 HTTP 头与 SSE 分帧见[普通 HTTP 路由](../http-routing/_index.md)。

## 目录内容

- [评审规则](rules.md)核对顺序和并发交接、Decode 头部过滤及响应体改写。
- [架构与验证](architecture.md)说明阶段准入、KV 交接、取消及用量合并。
- 场景测试入口为 `tests/rust/grpc_pd_routing.rs`、`tests/rust/test_pd_routing.rs` 和 `tests/rust/test_epd_failure_timing.rs`。
