---
title: 启动参数与绑定评审规则
created: 2026-12-16
updated: 2026-12-16
type: rule
tags: [vllm-router, review, components, config]
sources:
- https://github.com/vllm-project/router/pull/712
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/main.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/lib.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/router_args.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/router.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/unit/test_arg_parser.py
---

# 启动参数与绑定评审规则

## 代码快速入口（Direct）

### RTR-CONFIG-01 — 保留已有位置参数

给 `RouterArgs` 或 `src/lib.rs` 中的 PyO3 构造器增加可选参数时，必须保留旧位置及默认值，禁止把新字段插到已有位置参数之间。对照 `tests/python/unit/test_arg_parser.py`，用变更前已有字段作锚点，分别构造旧式 Python 和原生调用并核对绑定结果。不要把新参数永远排在最后写成断言。

### RTR-CONFIG-02 — 验证数值能到达实际使用方

数值选项要在 Rust CLI、Python 两种前缀和启动调用中保持相同的有效区间和默认行为。禁止先做窄化转换再验证。以 `listen_backlog` 为例，按 `cli_listen_backlog_default_and_range` 与 `TestListenBacklogArg` 核实默认 128、合法边界 1 和 2147483647，拒绝 0 和 2147483648，并追到 `ServerConfig`。

## 相关入口

[架构与验证](architecture.md) · [模块索引](_index.md)
