---
title: 性能基线与对照实验架构
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, benchmark]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/e2e/perf/baseline.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/e2e/perf/README.md
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/e2e/perf/waves.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:docs/benchmarks/router_overhead.md
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/unit/test_perf_baseline.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/unit/test_perf_wave_publication.py
---

# 性能基线与对照实验

## 职责和边界

`tests/python/e2e/perf/` 下的 `grpc/`、`l1_encode/` 和 `router_policy/` 各自定义负载、启动服务并采集指标。Router 自身转发开销的对照方法见 `docs/benchmarks/router_overhead.md`。

## 主要源码和调用入口

按场景检查 `case_loader.py`，用 `waves.py::parse_waves` 核对分波负载。共享的 `baseline.py` 通过 `BaselineConfig.from_case` 读取指标、方向、目标幅度和重试次数，再由 `run_with_baseline` 执行测量。

## 数据怎样流动

基线值为 null 的指标处于停用状态。没有启用指标时只执行一次。比较启用的指标时，需在同一次尝试中满足各项目标。只有 `BaselineRegression` 触发受限重试，功能失败直接向上传播。

## Direct review map

- 对照 `tests/python/e2e/perf/baseline.py` 中的指标路径、单位、方向、边界相等策略和重试条件。逐次核对原始结果，避免把不同尝试的最佳数值拼成一次通过。
- 在场景目录内比对硬件、模型、P/D 拓扑、输入输出长度、缓存状态、并发、预热、成功数和失败数。检查分波产物的名称是否唯一、发布结果能否追溯到相同负载。
- 仅测试 mock worker 转发时，将结论限定在 Router 行为。对真实 KV 命中、TTFT 或端到端吞吐的主张，核对对应运行和可复验的基线。

## 怎样验证

`python -m pytest -q --confcutdir=tests/python/unit tests/python/unit/test_perf_baseline.py`。重点检查 `test_all_metrics_must_exceed_their_targets_in_one_attempt` 和 `test_functional_failure_does_not_retry`。跨波次发布用 `test_perf_wave_publication.py` 的工作负载一致性和新实例重试测试。
