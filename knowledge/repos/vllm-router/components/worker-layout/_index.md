---
title: Worker 布局插件入口
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, plugin-boundary]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/worker_kv_layout/engine_layout.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/test_worker_kv_layout.py
---

# Worker 布局插件

从 `py_src/vllm_router/worker_kv_layout/` 检查模型引擎导出的缓存布局和事件源。

对应运行在 vLLM worker 内的插件。消费端的来源准入和订阅见 [KV 发现](../kv-discovery/_index.md)。

| 任务 | 入口 |
|---|---|
| 逐 rank 报告、哈希契约和尾部丢弃的判定条件 | [评审规则](rules.md) |
| vLLM 引擎的逐 rank 报告与 HTTP 能力端点 | [架构与验证](architecture.md) |
| 核对其他模块的职责 | [组件索引](../_index.md) |

测试入口为 `tests/python/test_worker_kv_layout.py`。
