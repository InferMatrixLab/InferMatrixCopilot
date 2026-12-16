---
title: 性能基线与对照实验入口
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, benchmark]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/e2e/perf/baseline.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/unit/test_perf_wave_publication.py
---

# 性能基线与对照实验

修改 `tests/python/e2e/perf/` 的场景、阈值、重试或报告，或变动 `benches/` 中的请求基准时，检查测量口径。

覆盖 gRPC、编码缓存与路由策略实验的证据。硬件任务是否入队由 [CI](../../ci/_index.md) 决定。

| 任务 | 入口 |
|---|---|
| 失败样本、重试和性能证据边界 | [评审规则](rules.md) |
| 基线、工作负载、重试和测量产物 | [架构与验证](architecture.md) |
| 核对其他模块的职责 | [组件索引](../_index.md) |

CPU 测试入口为 `tests/python/unit/test_perf_baseline.py` 与 `tests/python/unit/test_perf_wave_publication.py`。
