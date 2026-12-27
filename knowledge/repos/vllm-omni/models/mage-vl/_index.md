---
title: "Mage-VL 离线示例"
created: 2026-09-05
updated: 2026-12-27
type: index
tags: [vllm-omni, models, model-executor]
sources: [recipes/Microsoft/Mage-VL.md, examples/offline_inference/mage_vl/end2end.py, tests/examples/offline_inference/test_mage_vl.py]
confidence: high
---

# Mage-VL 离线示例

当前 `a42ea47c` 仅保留离线封装。独立 WebSocket 服务和 Python session adapter 已移除。
`--task streaming` 处理的是本地文件的连续片段，不能据此宣称在线双工支持。

| 遇到什么 | 查看哪里 |
|---|---|
| 外部依赖、媒体输入与命令构造 | [离线调用路径](architecture.md) |
| 支持声明、回归范围 | [规则](rules.md) |
