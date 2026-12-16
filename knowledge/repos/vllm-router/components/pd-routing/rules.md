---
title: "P/D 阶段交接与响应规则"
created: '2026-12-16'
updated: '2026-12-16'
type: rule
tags: [vllm-router, components, distributed]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/grpc_pd_routing.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/vllm_pd_router.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/header_utils.rs
- https://github.com/vllm-project/router/pull/358
---

# P/D 阶段交接与响应规则

## 代码快速入口（Direct）

### RTR-PD-01 — 所有 Decode 返回分支都过滤上游头

修改 `src/routers/http/vllm_pd_router.rs` 的 `handle_decode_response` 时，所有返回上游响应体的分支必须经 `preserve_response_headers` 过滤并移除上游 `Content-Length`。禁止在非流式或 logprobs 合并路径把未过滤的原始头返回给客户端。验收用当前 `test_vllm_pd_router` 构造路由器，运行 `test_decode_response_filters_headers_in_every_branch`，确认普通、合并和流式响应均剔除 `Connection`、被点名字段和 `Trailer`，保留两条 `Set-Cookie`。

### RTR-PD-02 — 按原始编码决定能否改写响应体

修改 `finalize_decode_stream` 或 `finalize_decode_body` 时，必须用原始头判断编码，禁止将 gzip 等压缩字节当作明文合并 usage 或 logprobs。验收用 `finalizer_preserves_gzip_passthrough_headers_and_body` 核对成功和错误响应的 gzip 字节与编码不变，用 `finalizer_reconciles_identity_encoded_responses` 确认 `identity` 允许更新缓存计数，重写 JSON 后删除旧编码头，SSE 保留 `identity`。

### RTR-PD-03 — 区分顺序交接和并发派发

修改 gRPC P/D 失败处理时，顺序模式的 Prefill 失败或中止后不能再发 Decode。并发 NIXL push 则必须核对另一阶段的取消和在途负载释放，流已打开时不能仅凭 HTTP 200 判成功。用 `tests/rust/grpc_pd_routing.rs` 的 `grpc_pd_aborted_prefill_skips_decode` 核对零次 Decode，再用 `grpc_pd_nixl_push_decode_stream_failure_cancels_prefill` 核对流内错误和取消。

## 相关入口

[架构与验证](architecture.md) · [组件索引](_index.md)
