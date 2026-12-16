---
title: 配置与启动入口
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components, config]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/main.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/unit/test_arg_parser.py
---

# 配置与启动

修改 `src/main.rs`、`src/config/`、`src/lib.rs` 或 Python 启动参数时，从选项定义追到生效的 Router 和 Server 配置。

这些设置影响进程启动、后端选择与所有模型的默认行为。Python 调试模式另见 [MiniLB](../mini-lb/_index.md)。

| 任务 | 入口 |
|---|---|
| 旧位置参数及跨入口数值边界 | [评审规则](rules.md) |
| Rust CLI、Python 参数、PyO3 绑定与校验 | [架构与验证](architecture.md) |
| 核对其他模块的职责 | [组件索引](../_index.md) |

测试入口为 `src/config/validation.rs` 与 `tests/python/unit/test_arg_parser.py`。
