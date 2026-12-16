---
title: API 入口与中间件架构
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, serving]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/server.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/middleware.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/protocols/validation.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/wasm_middleware.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/lib.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/test_admission_fallback.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/integration/test_rate_limiting.py
---

# API 入口与中间件

## 职责和边界

`src/server.rs` 的 `build_app_with_wasm_middleware` 分组安装受限推理接口、公共接口、管理接口和 worker 路由。核实具体 handler、提取器与路由层在当前版本的组合。旧的 `src/handler.rs`、`src/routes/`、`src/types.rs` 和 `src/utils/` 需要先从 crate 根核实可达性。

## 主要源码和调用入口

以 `/v1/completions` 为例，沿 `v1_completions`、自定义请求提取器和 `authorize_request` 跟到转发。协议对象的校验定义在 `src/protocols/`。对启用 E/P/D 的聊天接口，入口会切换为 `epd_chat_completions`。

## 数据怎样流动

受限路由先通过并发限制，再执行可选的 WASM 请求处理。应用合并各组与 fallback 后统一附加请求体限制、可选日志、请求 ID 和 CORS。配置外部鉴权地址时，校验 Bearer 令牌，先查缓存，再逐个访问验证地址，任一返回 200 即接受。

## Direct review map

- 在 `src/server.rs` 对照 `protected_routes` 与透明代理 fallback 的层次。检查新增接口的鉴权调用位置、无效 JSON、媒体类型、超大请求体和原始请求字节转发。
- 对照 `src/middleware.rs` 的 `concurrency_limit_middleware` 与 `QueueProcessor::run`，检查无队列、队满、等待超时、连接取消后的额度释放。核实 429 与 408 的触发条件及重试头。
- 核对 `src/wasm_middleware.rs` 的 `wasm_on_request_middleware` 和 WIT 接口。验证插件拒绝、改写、超时及超限时是否还会请求下游。

## 怎样验证

- `cargo test --locked --features cpu,ready --lib completion_handler_preserves_extraction_auth_limits_and_raw_body` 检查 400、401、413、415、422 和成功请求的原始字节。
- `cargo test --locked --features cpu,ready --test test_admission_fallback` 检查未命中路径也受到全局限制。集成测试 `test_rate_limit_429_carries_retry_after` 还需可执行的 Router 和 mock worker。
