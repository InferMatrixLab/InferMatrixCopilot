---
title: "JiuwenSwarm 仓库经验入口 — architecture"
created: 2026-09-30
updated: 2026-12-27
type: architecture
tags: [jiuwenswarm]
sources: [openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/app.py, openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:pyproject.toml]
---

# JiuwenSwarm 进程与组件入口

核对版本 `5d112867`。发行名为 `workswarm`，Python 源码目录仍为 `jiuwenswarm/`。
`jiuwenswarm/app.py` 启动 AgentServer 与独立包中的 `agent_gateway.app_gateway`。
`pyproject.toml` 分别固定 `agent-gateway` 和 `openjiuwen-e2a` 的版本。
当前仓库负责接入与本地兼容。核对外部协议字段、编解码或 IM 连接实现时，须同时检查锁定的依赖。

## 代码快速入口（Direct）

| 任务 | 先读 | 需要核对 |
|---|---|---|
| 网关和频道 | [接入边界](components/gateway-channels/_index.md) | 启动、配置、Web 与外部传输 |
| E2A、A2A 和 ACP | [协议](components/protocols/_index.md) | 请求编码、上下文还原、依赖版本 |
| A2UI | [界面协议](components/a2ui/_index.md) | 服务端校验与前端渲染 |
| AgentServer | [运行时](components/agent-server-runtime/_index.md) | 服务生命周期与请求适配 |
| Team、技能、记忆 | [智能体](components/agents-team/_index.md) | 会话隔离和路径解析 |
| 自动演进 | [Auto Harness](components/auto-harness/_index.md) | 调度与失败恢复 |
| Web | [前端](components/web-frontend/_index.md) | 网络请求与会话展示 |
| 实例、环境和资源 | [默认配置](components/config-resources/_index.md) | 初始化与运行时覆盖 |
| 沙箱、TUI 与 SDK | [子包](components/subpackages/_index.md) | 子包边界和兼容性 |
| 测试与发布 | [仓库规则](rules.md) | `pytest.ini`、`run_tests.sh`、`pyproject.toml` 与 `uv.lock` |

## 版本边界

旧版 `f0a69728` 的进程内 Gateway、E2A 模型、技能资源布局和源码行段只解释原快照。
原文件卡记录源码接口，旧行为不得据此作为当前门禁。跨版本查证先按上表定位边界，再核对目标提交的实际调用方。
