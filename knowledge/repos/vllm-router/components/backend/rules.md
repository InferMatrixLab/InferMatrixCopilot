---
title: "后端输入与首次输出评审规则"
created: '2026-12-16'
updated: '2026-12-16'
type: rule
tags: [vllm-router, components, serving]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/backend/preprocess.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/rust/grpc_completion_frontend.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/backend/grpc.rs
- https://github.com/vllm-project/router/pull/596
---

# 后端输入与首次输出评审规则

## 代码快速入口（Direct）

### RTR-BACKEND-01 — 仅在首次有效输出时通知

修改 `src/backend/grpc.rs` 的 `notify_first_output` 时，必须在设置 `first_output_seen` 和调用回调前排除 `FinishReason::Aborted`。禁止把携带 token 的中止消息算作首次输出，或为此修改流式路径共用的 `has_generated_output`。验收时用 `aborted_response_does_not_notify_first_output` 独立构造含 token ID 和正计数的中止消息，确认标志未置位且回调为零。用 `prompt_info_does_not_count_as_generated_output` 确认提示信息不触发，重复有效输出仅通知一次。

### RTR-BACKEND-02 — 对齐选点输入和实际派发的 token

修改 `src/backend/preprocess.rs` 或 gRPC 编码时，必须核对不同 worker 的有效输入、批内边界和截断。不能在分词、模板选项或特殊 token 不等价时复用另一候选的前缀。用 `http_inputs_keep_prompt_boundaries_and_require_exact_render_for_options` 验证有选项时的渲染要求，用 `grpc_prefix_selection_uses_the_ids_actually_dispatched` 比对命中目标和实际 ID。

## 相关入口

[架构与验证](architecture.md) · [组件索引](_index.md)
