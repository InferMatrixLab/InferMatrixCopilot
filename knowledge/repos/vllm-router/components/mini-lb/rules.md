---
title: MiniLB 配对评审规则
created: 2026-12-16
updated: 2026-12-16
type: rule
tags: [vllm-router, review, components, serving]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/mini_lb.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/router_args.py
---

# MiniLB 配对评审规则

## 代码快速入口（Direct）

### RTR-MINI-01 — 保持阶段配对与批内隔离

改动 `py_src/vllm_router/mini_lb.py` 时，`select_pair` 必须从同一 Prefill 条目取得主机和端口。同一项的两阶段共用 bootstrap 数据，不得分别抽取房间号或复用上个请求的数据。用两个受控 worker 比对双方收到的字段，覆盖 `/generate` 批量输入的数组长度与逐项配对，以及 OpenAI 路径的标量和并发请求。

### RTR-MINI-02 — 限制调试模式的有效范围

变更 `MiniLoadBalancer` 初始化时，仅在 P/D 启用且两端池均非空时启动。不得把随机选点结果当作生产策略验证。分别关闭 P/D、清空任一端验证初始化拒绝，使用有效配对再验证实际转发。

## 相关入口

[架构与验证](architecture.md) · [模块索引](_index.md)
