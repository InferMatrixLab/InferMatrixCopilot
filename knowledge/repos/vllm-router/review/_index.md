---
title: Router 评审入口
created: 2026-12-16
updated: 2026-12-16
type: index
tags: [vllm-router, review]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.agents/skills/review-pr/SKILL.md
---

# Router 评审入口

| 目标 | 入口 |
|---|---|
| 核对跨模块变更、回归证据和评分条件 | [评审清单](checklist.md) |
| 查一个实现的硬约束和回归用例 | [模块索引](../components/_index.md) |
| 核对变更覆盖的 Buildkite 通道 | [CI 索引](../ci/_index.md) |

新增模块时，在最近的模块索引登记规则与架构。单个模块的约束只维护在该模块。
跨模块清单只说明触发条件和核对顺序。仓库入口见[上级索引](../_index.md)。
