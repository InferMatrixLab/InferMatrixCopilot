---
title: "HTTP 转发与响应头规则"
created: '2026-12-16'
updated: '2026-12-16'
type: rule
tags: [vllm-router, components, serving]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/header_utils.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/routers/http/router.rs
- https://github.com/vllm-project/router/pull/358
---

# HTTP 转发与响应头规则

## 代码快速入口（Direct）

### RTR-HTTP-01 — 统一过滤发往 worker 的请求头

修改 `src/routers/http/router.rs` 的请求转发时，必须先用 `src/routers/header_utils.rs` 的 `sanitize_request_headers` 或其封装剔除逐跳头和各行 `Connection` 点名的字段，按路径处理鉴权、请求体和 DP rank。禁止分支自建逐跳头清单、透传客户端 `Host` 或将需要保真的 `HeaderMap` 转为字符串对。验收时用当前 `TypedDispatch` 编译并运行 `test_inference_and_get_paths_strip_connection_headers` 和 `transparent_epd_path_sanitizes_client_headers`，核对 GET、推理 POST、启用 EPD 的透明请求均无被点名字段，GET 和 POST 的 worker 收到目标地址对应的 `Host`。

### RTR-HTTP-02 — 透明响应保留端到端字段

修改 `preserve_response_headers` 或透明响应时，必须剔除 `Trailer` 等逐跳头及所有 `Connection` 行按逗号分隔、去空白后不区分大小写精确匹配的字段。禁止按前缀误删、合并重复 `Set-Cookie` 或丢失原样转发的压缩体编码。验收用 `test_preserve_response_headers_skips_connection_named_fields` 核对同前缀字段仍在，用 `test_transparent_response_preserves_encoding_and_filters_connection` 核对两条 Cookie、gzip 标记和原始字节。

## 相关入口

[架构与验证](architecture.md) · [组件索引](_index.md)
