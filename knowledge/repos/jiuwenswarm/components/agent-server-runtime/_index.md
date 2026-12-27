---
title: "agent-server-runtime"
created: 2026-10-01
updated: 2026-12-27
type: index
tags: [jiuwenswarm]
sources: [openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/server/agent_ws_server.py]
---

# agent-server-runtime

## 代码快速入口（Direct）

`5d112867` · 从 `jiuwenswarm/server/agent_ws_server.py` 核对入口和生命周期，在 `jiuwenswarm/server/runtime/agent_adapter/` 查执行和输出转换。会话模式读取 `server/runtime/session/work_mode.py` 与 `runtime/mode_catalog.py`。检查取消后是否仍发出旧会话的输出。

## 专题与历史证据

带原始版本的功能深读和文件卡只适用于所标基线。优先按上述入口核对当前代码。


理解该代码 owner 的职责、接口、配置与相关功能时查这里；通用审查方法不属于本目录。
- [Agent、Code 与 Team 模式 功能知识](feature-modes.md)
- [工具权限与安全治理 功能知识](feature-permissions.md)
- [Agent Loop 与 Rail 装配 功能知识](feature-harness.md)
- [Skill 自演进 功能知识](feature-skill-evolution.md)
- [FACT/TIP 双轨经验 功能知识](feature-ttse.md)
- [Code 模式编码记忆 功能知识](feature-coding-memory.md)
- [上下文压缩与卸载 功能知识](feature-context.md)
- [LSP 代码智能 功能知识](feature-lsp.md)
- [Worktree 隔离工作 功能知识](feature-worktree.md)
- [agent-server-runtime 源码接口与集成边界 01](source-contracts-01.md)
- [control](control/_index.md)
- [control-repositories](control-repositories/_index.md)
- [control-store](control-store/_index.md)
- [front](front/_index.md)
- [gateway-push](gateway-push/_index.md)
- [hooks](hooks/_index.md)
- [personal-context](personal-context/_index.md)
- [rsi](rsi/_index.md)
- [runtime-agent-adapter](runtime-agent-adapter/_index.md)
- [runtime](runtime/_index.md)
- [runtime-attachments](runtime-attachments/_index.md)
- [runtime-debug-trace](runtime-debug-trace/_index.md)
- [runtime-gateway-adapter](runtime-gateway-adapter/_index.md)
- [runtime-harmonyos](runtime-harmonyos/_index.md)
- [runtime-marketplace](runtime-marketplace/_index.md)
- [runtime-mcp](runtime-mcp/_index.md)
- [runtime-session](runtime-session/_index.md)
- [runtime-skill](runtime-skill/_index.md)
- [sandbox](sandbox/_index.md)
- [utils](utils/_index.md)
- [绑定会话的心跳续跑任务功能知识](feature-heartbeat.md)
- [SkillDev 创建、评测与打包边界功能知识](feature-skill-development.md)
- [主动推荐、频率限制与主 Agent 交付功能知识](feature-proactive-recommendation.md)
- [AgentServer WebSocket 边界：Runtime、接口与配置](knowledge-agent-server-runtime.md) — 说明接口、配置与集成边界，关联源码和维护者文档。
- [Agent、Code 与 Team 模式：实现深读](feature-depth-modes.md)
- [Agent Loop 与 Rail 装配：实现深读](feature-depth-harness.md)
- [FACT/TIP 双轨经验：实现深读](feature-depth-ttse.md)
- [Code 模式编码记忆：实现深读](feature-depth-coding-memory.md)
- [上下文压缩与卸载：实现深读](feature-depth-context.md)
- [工具权限与安全治理：实现深读](feature-depth-permissions.md)
- [LSP 代码智能：实现深读](feature-depth-lsp.md)
- [Worktree 隔离工作：实现深读](feature-depth-worktree.md)
- [绑定会话的心跳续跑任务：实现深读](feature-depth-heartbeat.md)
- [SkillDev 创建、评测与打包边界：实现深读](feature-depth-skill-development.md)
- [主动推荐、频率限制与主 Agent 交付：实现深读](feature-depth-proactive-recommendation.md)

- [Skill 自演进：实现深读](feature-depth-skill-evolution.md)
- [Workspace Git Diff 聚合（get_git_diff）与实时监控](feature-workspace-git-diff.md)

- [Workspace Git Diff Aggregation (get_git_diff)：实现深读](feature-depth-workspace-git-diff.md)

- [agent-server-runtime 审查规则](rules.md) — AgentServer 流审计限定请求本地计数，不能改变响应块。
