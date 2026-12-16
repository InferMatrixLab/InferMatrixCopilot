---
title: Python MiniLB入口
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, serving]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/launch_router.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/mini_lb.py
---

# Python MiniLB

检查 `py_src/vllm_router/mini_lb.py` 时，从 `launch_router.py` 的 `mini_lb` 分支追踪请求。

覆盖 Python 调试服务的 `/generate`、聊天和 Completion 请求。Rust 实现见 [P/D 路由](../pd-routing/_index.md)。

| 任务 | 入口 |
|---|---|
| 批量引导字段与调试模式约束 | [评审规则](rules.md) |
| 调试模式的 P/D 配对与两种响应路径 | [架构与验证](architecture.md) |
| 核对其他模块的职责 | [组件索引](../_index.md) |

用 `RouterArgs` 构造单个 P/D 对，分别模拟正常响应、错误响应和取消，按架构页的断言核对。
