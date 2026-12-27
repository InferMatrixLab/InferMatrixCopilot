---
title: "Mage-VL 规则"
created: 2026-09-05
updated: 2026-12-27
type: rule
tags: [vllm-omni, models, model-executor]
sources: [recipes/Microsoft/Mage-VL.md, examples/offline_inference/mage_vl/end2end.py, tests/examples/offline_inference/test_mage_vl.py]
confidence: high
---

# Mage-VL 规则

## Direct 代码快速入口

| PR 描述信号 | 规则 |
|---|---|
| Mage-VL、codec、streaming 或服务支持声明 | `MAGEVL-1a`，查离线 wrapper、recipe 与命令构造测试 |

## MAGEVL-1a — 区分离线流式片段与在线双工服务

- 触发：改动 Mage-VL 媒体输入、外部脚本调用、支持矩阵或服务注册。
- 强制：按 `recipes/Microsoft/Mage-VL.md` 复核 Mage 仓库路径、外部依赖和输入文件，
  区分 codec 与 frames。独立 WebSocket server 和 Python session adapter 已移除。
- 禁止：凭旧 `/v1/mage-vl/duplex` 实验或离线 streaming 命令宣称支持 `vllm serve --omni`。
  若重新引入服务，须另验会话隔离、历史上限、取消与临时媒体释放。
- 验收：运行 `tests/examples/offline_inference/test_mage_vl.py` 验证 codec、streaming 命令；
  硬件验证与性能结论须另附实际运行证据。^[recipes/Microsoft/Mage-VL.md]
