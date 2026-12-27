---
title: "JiuwenSwarm 仓库审查规则"
created: 2026-09-30
updated: 2026-12-27
type: rule
tags: [jiuwenswarm]
sources:
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:pyproject.toml
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/paths.py
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:docs/zh/AgentTeam.md
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/e2a/request_wire.py
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/e2a/agent_compat.py
---

# JiuwenSwarm 仓库审查规则

## 代码快速入口（Direct）
<!-- kb-init:quick-map -->

| 变更 | 先核对 | 规则 |
|---|---|---|
| 包、依赖、测试环境 | `pyproject.toml`、`uv.lock`、`pytest.ini`、`run_tests.sh` | JIUWENSW-I2、I3 |
| 配置与协议转换 | `jiuwenswarm/common/paths.py`、`jiuwenswarm/common/e2a/` | JIUWENSW-I6、I8 |
| 技能与会话 | `get_project_skills_dirs`、`docs/zh/AgentTeam.md` | JIUWENSW-I10、I11 |
| 跨包契约与中英文文档 | `docs/zh/E2A-protocol.md`、`docs/en/E2A-protocol.md` | JIUWENSW-I12 |

## JIUWENSW-I2 — 代码必须能在 Python 3.11 上运行（支持范围 `>=3.11,<3.15`）

- `pyproject.toml` 在 `5d112867` 声明 Python 3.11–3.14。CI 实际覆盖范围需核对目标分支的作业、解释器与跳过条件。
- 拒绝只有 3.12 及以上才有的语法或 API，例如 PEP 695 的 `type X = ...` 和 `def f[T]()` 泛型语法、PEP 701 的 f-string 内复用同种引号、`itertools.batched`。
- 如果调整了 `pyproject.toml` 里的 Python 版本约束，同步核对测试环境与中英文 FAQ 所写的支持范围。

<!-- kb:rule status=active since=init-f0a69728c96b -->

## JIUWENSW-I3 — 改依赖必须在同一 PR 里同步 `uv.lock`，可选通道的依赖放进 extras

- 仓库用 `uv` 管理依赖（`uv sync`、`uv run pytest`、`uv sync --extra a2a`）。`TESTING.md` 里的 `pip install -e ".[test]"` 只是另一种安装入口，不能成为漏更新锁文件的理由。
- 在 `pyproject.toml` 里增、删、改任何依赖，都要在同一 PR 里重新生成 `uv.lock`。
- `a2ui-agent-sdk` 保持 `==0.2.1` 这种精确锁定。升级时必须在同一 PR 里更新锁文件、跑协议校验测试，并完成 Web 前端的 `npm run build`。
- 只有某个可选通道才用到的依赖（例如 A2A 的 `a2a-sdk`）应放进对应的 extra（`workswarm[a2a]`），不要加进主依赖。

<!-- kb:rule status=active since=init-f0a69728c96b -->

## JIUWENSW-I6 — 改名为 JiuwenSwarm 后不要再引入 `JIUWENCLAW_*`，也不要乱改其他通道的变量名

- v0.2.0 起 JiuwenClaw 升级为 JiuwenSwarm。A2UI 的运行时覆盖项只认 `JIUWENSWARM_A2UI_*`，`JIUWENCLAW_A2UI_*` 从 2026-06-04 起不再兼容。
- 新代码不能把 `JIUWENCLAW_` 前缀当后备来读，也不要新增这个前缀的变量。用户数据目录统一是 `~/.jiuwenswarm/`，例如 `~/.jiuwenswarm/config/.env`。
- 各通道已有自己的变量前缀（`A2A_SERVER_*`、`ACP_GATEWAY_*`、`WEB_HOST`/`WEB_PORT`/`WEB_PATH`），不要为了“统一”去改名，那样会破坏现有部署。

<!-- kb:rule status=active since=init-f0a69728c96b -->

## JIUWENSW-I8 — 区分请求、兼容层和响应的元数据

- 改动出站请求时，从 `request_wire.py` 跟踪 `ReqMethod` 的字符串转换和协议包调用，确认调用方消息不变。
- 入站 `agent_compat.py` 使用非空顶层 `traceparent` 覆盖通道同名值，缺省时沿用通道值。验证扩展方法名在转换后仍可交给 Front 校验。
- 响应自定义字段、通道上下文和 A2A/ACP 投影应沿锁定的 `e2a` 包逐层核实。用 `tests/unit_tests/e2a/test_gateway_normalize.py` 核对身份字段往返，不按原仓库的旧模型猜测字段归属。

<!-- kb:rule status=active since=init-f0a69728c96b -->

## JIUWENSW-I10 — 按工作区、项目和内置资源核对技能可见性

- `jiuwenswarm/common/paths.py` 的 `get_agent_skills_dir` 取工作区下的 `skills/`。默认个人版为 `~/.jiuwenswarm/profile/agent/workspace/skills/`，企业版按 `profile/profile_{tenant_key}/agent/workspace/skills/` 隔离。核对显式租户、上下文租户和默认路径。
- `get_project_skills_dirs` 在项目根解析 `.agents/skills` 和 `.claude/skills`。空项目没有项目根，目录暂不存在时扫描跳过，下次刷新可重新发现。包内资源另查 `get_builtin_skills_dir`。
- 路径存在仅代表发现候选。按团队、角色和成员核对 `skills-visibility.json` 及权限判定，验证已有声明不被错误重置、不同租户不会互相泄漏。

<!-- kb:rule status=active since=init-f0a69728c96b -->

## JIUWENSW-I11 — 区分 Team 会话切换与 SwarmFlow 启停

- `docs/zh/AgentTeam.md` Q6 规定，本地模式允许同频道多个会话并行，切换展示不应中止其他后台任务。分布式模式同频道单活动会话，新建或切换前停止原活动及待启动会话，避免跨会话复用成员连接。
- 按第 2.6 节区分暂停、切换、浏览器关页和 TUI 退出。暂停保留进度，切换清理可续工作流并保留账本，关页不干预后台执行，TUI `/exit` 或双 Ctrl+C 兜底暂停。
- 验证重启后未完成的运行显示“暂停待恢复”，等待 Leader 恢复。分别检查其他并行会话、工作流进度和远端资源。

<!-- kb:rule status=active since=init-f0a69728c96b -->

## JIUWENSW-I12 — 按实际实现所在仓库同步协议说明

- 改本地 E2A 适配时复核 `jiuwenswarm/common/e2a/` 及 `docs/zh/E2A-protocol.md`、`docs/en/E2A-protocol.md`。改外部协议或传输依赖时同时核对锁定版本及调用约定。
- 检查对应中英文文档、示例与导航是否一致。区分历史字段说明和当前实现，禁止把已外迁的实现当作本仓的修改目标。

<!-- kb:rule status=active since=init-f0a69728c96b -->
