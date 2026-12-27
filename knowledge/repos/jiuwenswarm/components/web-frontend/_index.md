---
title: "web-frontend"
created: 2026-10-01
updated: 2026-12-27
type: index
tags: [jiuwenswarm]
sources: [openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/channels/web/frontend/src/App.tsx]
---

# web-frontend

## 代码快速入口（Direct）

`5d112867` · 从 `jiuwenswarm/channels/web/frontend/src/App.tsx` 看界面入口，结合 `services/webHttpClient.ts`、`stores/` 和对应 `features/` 检查网络响应、会话隔离与组件更新。前端构建和实际交互分别验证。

## 专题与历史证据

带原始版本的功能深读和文件卡只适用于所标基线。优先按上述入口核对当前代码。


理解该代码 owner 的职责、接口、配置与相关功能时查这里；通用审查方法不属于本目录。
- [Web 对话与流式状态 功能知识](feature-web-chat.md)
- [Web 页面与功能入口 功能知识](feature-web-navigation.md)
- [智能体资产管理与工作区浏览功能知识](feature-agent-management.md)
- [web-frontend 源码接口与集成边界 01](source-contracts-01.md)
- [scripts](scripts/_index.md)
- [applicationplugins](applicationplugins/_index.md)
- [assets-providers](assets-providers/_index.md)
- [assets-settings](assets-settings/_index.md)
- [components-agentavatar](components-agentavatar/_index.md)
- [components-agentmanagementpanel](components-agentmanagementpanel/_index.md)
- [components-agentpanel](components-agentpanel/_index.md)
- [components-artifactspanel](components-artifactspanel/_index.md)
- [components-assetpublishdrawer](components-assetpublishdrawer/_index.md)
- [components-chatpanel](components-chatpanel/_index.md)
- [components-connectormarket](components-connectormarket/_index.md)
- [components-cronpanel](components-cronpanel/_index.md)
- [components-desktopbrowserpane](components-desktopbrowserpane/_index.md)
- [components-desktoptexteditcontextmenu](components-desktoptexteditcontextmenu/_index.md)
- [components-root](components-root/_index.md)
- [components-fileicon](components-fileicon/_index.md)
- [components-goalbar](components-goalbar/_index.md)
- [components-heartbeatpanel](components-heartbeatpanel/_index.md)
- [components-interactionslot](components-interactionslot/_index.md)
- [components-logindialog](components-logindialog/_index.md)
- [components-logspanel](components-logspanel/_index.md)
- [components-markdownrenderer](components-markdownrenderer/_index.md)
- [components-membertaskdrawer](components-membertaskdrawer/_index.md)
- [components-modelpicker](components-modelpicker/_index.md)
- [components-modelprovidericon](components-modelprovidericon/_index.md)
- [components-personalcontext](components-personalcontext/_index.md)
- [components-sessionsidebar](components-sessionsidebar/_index.md)
- [components-sessionspanel](components-sessionspanel/_index.md)
- [components-skillgraphpanel](components-skillgraphpanel/_index.md)
- [components-skillpanel](components-skillpanel/_index.md)
- [components-switch](components-switch/_index.md)
- [components-teammemberavatar](components-teammemberavatar/_index.md)
- [components-todolist](components-todolist/_index.md)
- [components-toolpanel](components-toolpanel/_index.md)
- [components-updatepanel](components-updatepanel/_index.md)
- [components-form](components-form/_index.md)
- [components-marketplace](components-marketplace/_index.md)
- [components-subagent](components-subagent/_index.md)
- [components-teamarea](components-teamarea/_index.md)
- [components-ui](components-ui/_index.md)
- [config](config/_index.md)
- [features-clawhubsearchmodal](features-clawhubsearchmodal/_index.md)
- [features-onlineskillsearchpanel](features-onlineskillsearchpanel/_index.md)
- [features-skillevolutionmodal](features-skillevolutionmodal/_index.md)
- [features-skillnetsearchmodal](features-skillnetsearchmodal/_index.md)
- [features-sourcemanagermodal](features-sourcemanagermodal/_index.md)
- [features-teamskillshubmodal](features-teamskillshubmodal/_index.md)
- [features-userquestionmodal](features-userquestionmodal/_index.md)
- [features](features/_index.md)
- [features-agentmanagement](features-agentmanagement/_index.md)
- [features-chattimeline](features-chattimeline/_index.md)
- [features-code-mode](features-code-mode/_index.md)
- [features-contextusage](features-contextusage/_index.md)
- [features-free-models](features-free-models/_index.md)
- [features-goalmode](features-goalmode/_index.md)
- [features-modelsetupguide](features-modelsetupguide/_index.md)
- [features-planmode](features-planmode/_index.md)
- [features-rsi](features-rsi/_index.md)
- [features-settings](features-settings/_index.md)
- [features-subagent](features-subagent/_index.md)
- [features-taskasr](features-taskasr/_index.md)
- [features-taskfullduplex](features-taskfullduplex/_index.md)
- [features-tool-events](features-tool-events/_index.md)
- [features-trajectory](features-trajectory/_index.md)
- [features-workspace](features-workspace/_index.md)
- [hooks](hooks/_index.md)
- [i18n](i18n/_index.md)
- [multi-session-dialogs](multi-session-dialogs/_index.md)
- [multi-session-routing](multi-session-routing/_index.md)
- [multi-session-sidebar](multi-session-sidebar/_index.md)
- [multi-session-state](multi-session-state/_index.md)
- [services](services/_index.md)
- [stores](stores/_index.md)
- [styles](styles/_index.md)
- [types](types/_index.md)
- [utils](utils/_index.md)
- [utils-speechdetection](utils-speechdetection/_index.md)
- [连接器市场与 MCP 授权流程功能知识](feature-connectors.md)
- [持续目标与会话控制功能知识](feature-goal-mode.md)
- [计划模式与多入口切换限制功能知识](feature-plan-mode.md)
- [会话产物列表、预览与下载功能知识](feature-artifacts.md)
- [语音输入、回复朗读与停止功能知识](feature-speech-interaction.md)
- [Web 静态入口：产物、接口、配置与验证](knowledge-web-frontend.md) — 说明接口、配置与集成边界，关联源码和维护者文档。
- [Web 对话与流式状态：实现深读](feature-depth-web-chat.md)
- [Web 页面与功能入口：实现深读](feature-depth-web-navigation.md)
- [智能体资产管理与工作区浏览：实现深读](feature-depth-agent-management.md)
- [连接器市场与 MCP 授权流程：实现深读](feature-depth-connectors.md)
- [持续目标与会话控制：实现深读](feature-depth-goal-mode.md)
- [计划模式与多入口切换限制：实现深读](feature-depth-plan-mode.md)
- [会话产物列表、预览与下载：实现深读](feature-depth-artifacts.md)
- [语音输入、回复朗读与停止：实现深读](feature-depth-speech-interaction.md)
- [IDE Webview 会话统计栏与每轮迷你图（chat.html）](feature-chat-session-stats-dashboard.md)
- [代码模式分支选择器（CodeBranchSelector）](feature-code-mode-branch-selector.md)
- [代码模式提交/推送对话框（CodeCommitPushControl）](feature-code-mode-commit-push.md)
- [上下文占用指示器（ContextUsageIndicator：环形触发器/悬浮提示/明细弹层）](feature-context-usage-indicator.md)
- [Vite Dev WS Traffic Logger (/__dev/ws-log)](feature-dev-ws-traffic-logger.md)
- [前端增量 ESLint 门禁（lint-changed.mjs）](feature-frontend-incremental-lint-gate.md)
- [Web 通道本机目录/可执行文件选择器（directory_picker）](feature-web-native-directory-picker.md)
- [会话分享图导出：任务注册表与无头渲染器](feature-share-image-export.md)
- [Web 资产发布流程（prepare/commit/轮询/提交锁）](feature-web-asset-publish-flow.md)
- [Web 前端中英双语 i18n 初始化（jiuwenswarm/channels/web/frontend）](feature-web-i18n-zh-en.md)
- [RSI 自我改进实验页（创建/列表/配置回显）](feature-rsi-experiment-ui.md)

- [Chat Session Stats Bar and Per-Turn Mini Charts：实现深读](feature-depth-chat-session-stats-dashboard.md)

- [代码模式分支选择器（初始化/切换/创建分支）：实现深读](feature-depth-code-mode-branch-selector.md)

- [提交/推送对话框（commit、push、commit_push）：实现深读](feature-depth-code-mode-commit-push.md)

- [上下文占用指示器（环形/悬浮提示/明细弹层）：实现深读](feature-depth-context-usage-indicator.md)

- [Vite Dev WS Traffic Logger (/__dev/ws-log)：实现深读](feature-depth-dev-ws-traffic-logger.md)

- [增量 ESLint 门禁（相对基线只报新增诊断）：实现深读](feature-depth-frontend-incremental-lint-gate.md)

- [RSI 自我改进实验页（创建/列表/配置回显）：实现深读](feature-depth-rsi-experiment-ui.md)

- [Session Share-Image Export (Job Registry + Headless Renderer)：实现深读](feature-depth-share-image-export.md)

- [Web 资产发布流程（prepare/commit/轮询/提交锁）：实现深读](feature-depth-web-asset-publish-flow.md)

- [Web 前端中英双语 i18n 初始化：实现深读](feature-depth-web-i18n-zh-en.md)

- [Web 通道本机目录/可执行文件选择器（跨平台后端链）：实现深读](feature-depth-web-native-directory-picker.md)

- [web-frontend 审查规则](rules.md) — 配额导航开关必须走完整 HTML 注入链并清理残留导航。
