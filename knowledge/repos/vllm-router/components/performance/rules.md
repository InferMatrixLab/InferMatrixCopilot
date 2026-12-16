---
title: 性能采样与基线评审规则
created: 2026-12-16
updated: 2026-12-16
type: rule
tags: [vllm-router, review, components, benchmark]
sources:
- https://github.com/vllm-project/router/pull/609
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:benches/backend/bench_prefix_kvhit.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/test_bench_prefix_kvhit.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/e2e/perf/baseline.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/unit/test_perf_baseline.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/e2e/perf/README.md
---

# 性能采样与基线评审规则

## 代码快速入口（Direct）

### RTR-PERF-01 — 先验证样本完成状态

修改前缀缓存基准的 SSE 采样时，`benches/backend/bench_prefix_kvhit.py` 中的 `post_chat` 必须排除顶层错误、中止和缺少终止标记的样本。有 usage 和 `[DONE]` 也不能把 `finish_reason=abort` 算成成功。用 `test_abort_fails_even_with_usage_and_done` 与 `test_length_is_a_valid_completed_sample` 比较中止与正常达到长度上限的结果。

### RTR-PERF-02 — 同一次尝试满足全部有效指标

修改 `tests/python/e2e/perf/baseline.py` 时，排除未启用的指标，按每个指标方向和等值策略判断。禁止拼接不同轮次的最优值，功能错误不得触发基线重试。用 `test_all_metrics_must_exceed_their_targets_in_one_attempt` 检查轮流达标仍失败，`test_functional_failure_does_not_retry` 检查只执行一次。

### RTR-PERF-03 — 限定性能结论的适用范围

声称性能改善时，核实基线与候选版本、硬件、协议、模型、拓扑、并发、输入输出分布和预热一致。禁止用 mock 转发推断真实后端命中或物理 KV 传输。至少对照同负载下逐次原始指标、完成数与失败数。条件不同或缺少匹配基线时，明确未验证的结论。

## 相关入口

[架构与验证](architecture.md) · [模块索引](_index.md)
