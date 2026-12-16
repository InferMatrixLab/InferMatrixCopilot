---
title: Worker 布局导出评审规则
created: '2026-12-16'
updated: '2026-12-16'
type: rule
tags: [vllm-router, components, plugin-boundary, review]
sources:
- https://github.com/vllm-project/router/pull/688
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/worker_kv_layout/engine_layout.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/worker_kv_layout/http_endpoint.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/test_worker_kv_layout.py
---

# Worker 布局导出评审规则

## 代码快速入口（Direct）

### RTR-LAYOUT-01 — 核对每个引擎的实时发布者

调整 `collect_rank_reports` 或 HTTP 缓存时，逐引擎取得报告并按 rank 和实时 topic 匹配，禁止将首个引擎结果广播到所有 rank。仅同一 engine client 且实时映射未变时复用缓存。用 `test_named_utility_preserves_each_publishers_layout` 核对乱序异构报告。覆盖来源消失返回 404、旧报告与新 topic 冲突返回 422、刷新后恢复。

### RTR-LAYOUT-02 — 导出引擎生效的哈希契约

修改 `_engine_rank_capabilities` 时，必须读取引擎生效的 `VLLM_KV_EVENTS_USE_INT_BLOCK_HASHES` 和 `NONE_HASH`。禁止把整数哈希声明为完整字节哈希或从环境默认值猜测根。分别覆盖未设置与显式空 `PYTHONHASHSEED`，校验导出的 `root_hash` 等于运行时 32 字节根的十六进制值。整数模式或根长度非法时不发布可验证布局。

### RTR-LAYOUT-03 — 核实投机解码的尾部丢弃策略

改动投机解码的尾部丢弃策略时，`_tail_drop_groups` 必须按运行时有效查找组计算，不能把未知策略解释为无需丢弃。用 `test_decode_tail_drop_uses_the_effective_lookup_groups` 和 `test_unknown_speculative_tail_policy_requires_runtime_evidence` 区分实际丢弃、明确跳过和无法验证三种结果。

## 相关入口

[架构与验证](architecture.md) · [模块索引](_index.md)
