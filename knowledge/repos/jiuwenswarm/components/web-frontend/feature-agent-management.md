---
title: "智能体资产管理与工作区浏览的职责、接口与配置（历史基线 f0a69728）"
created: '2026-10-01'
updated: 2026-12-27
type: guide
tags:
- jiuwenswarm
sources:
- openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx
- openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts
- openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx
- openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:docs/zh/智能体.md
feature: "agent-management"
entry_points: ["jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx", "jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts", "jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx"]
source_globs: ["jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx", "jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts", "jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentAvatar/index.tsx", "jiuwenswarm/channels/web/frontend/src/components/ChatPanel/MessageItem.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/CatalogPage.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/DefinitionCard.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/DefinitionDetailPage.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/DefinitionFilePreview.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/AgentGroupUploadDialog.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/AgentUploadDialog.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/AgentEditor.tsx", "jiuwenswarm/scripts/generate-agent-folders.js", "jiuwenswarm/scripts/watch-folders.js", "jiuwenswarm/server/runtime/extension_package_manager.py", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/GroupCard.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/GroupCatalogPage.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/AgentGroupDetailPage.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/AgentGroupEditor.tsx", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/AgentGroupMemberPicker.tsx", "jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/agent-group-creator/scripts/register_group.py", "jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/AgentTagPicker.tsx", "jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/agent-creator/scripts/init_template.py", "jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/agent-creator/scripts/register_template.py", "jiuwenswarm/server/runtime/agent_config_service.py", "jiuwenswarm/channels/web/app_web.py", "jiuwenswarm/server/runtime/skill/skill_manager.py", "jiuwenswarm/channels/web/frontend/vite.config.ts", "jiuwenswarm/channels/web/frontend/src/components/ui/useDialogFocusTrap.ts", "jiuwenswarm/channels/web/frontend/src/components/ui/FilePreviewPanel/FilePreviewPanel.css", "jiuwenswarm/channels/web/frontend/src/components/ui/FilePreviewPanel/FilePreviewPanel.tsx", "jiuwenswarm/channels/web/frontend/src/components/ui/FilePreviewPanel/filePreviewShared.ts", "jiuwenswarm/channels/web/frontend/src/components/ui/FilePreviewPanel/FilePreviewTree.tsx", "jiuwenswarm/server/runtime/agent_adapter/interface.py", "jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/plugin-creator/scripts/register_plugin.py", "jiuwenswarm/channels/tui/frontend/src/core/commands/builtins/agents.ts", "jiuwenswarm/channels/tui/frontend/src/ui/app-screen.ts", "jiuwenswarm/channels/web/frontend/src/components/AgentPanel/FileViewer.tsx", "jiuwenswarm/channels/web/frontend/src/stores/agentCatalogStore.ts", "jiuwenswarm/channels/web/frontend/src/stores/agentGroupCatalogSeed.ts", "jiuwenswarm/channels/web/frontend/src/hooks/useWebSocket.ts", "jiuwenswarm/channels/web/frontend/src/features/agentManagement/groupClient.ts", "jiuwenswarm/channels/web/frontend/src/features/agentManagement/port.ts", "jiuwenswarm/channels/web/frontend/src/components/ChatPanel/InputArea.tsx", "jiuwenswarm/channels/web/frontend/src/features/agentManagement/adapter.ts", "jiuwenswarm/channels/web/frontend/src/features/agentManagement/limits.ts", "jiuwenswarm/channels/web/frontend/src/features/agentManagement/tagOptions.ts", "jiuwenswarm/channels/web/frontend/src/features/agentManagement/pendingInstallQueue.ts", "jiuwenswarm/channels/web/frontend/src/features/agentManagement/upload.ts", "jiuwenswarm/channels/web/frontend/src/features/agentIdentity.ts", "jiuwenswarm/channels/web/frontend/src/features/catalogCache.ts", "jiuwenswarm/channels/web/frontend/src/features/equipmentListRequest.ts", "jiuwenswarm/channels/web/frontend/src/features/equipmentMarketplace.ts", "jiuwenswarm/channels/web/frontend/src/features/historyFilePreview.ts", "jiuwenswarm/channels/web/frontend/src/features/agentManagement/selection.ts"]
---

# 智能体资产管理与工作区浏览的职责、接口与配置

> `5d112867` 的核对入口为 [index.tsx](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx)、[client.ts](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts)、[index.tsx](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx)。下文保留 `f0a69728` 的历史证据，不能直接作为当前实现的依据。

本页提供该能力的基本知识与验证入口，固定基线 `f0a69728c96b`。

<!-- kb:knowledge owner=feature-agent-management facet=architecture pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b -->

## 职责与边界

当前 Web App 装配 AgentManagementPanel，提供智能体及团队资产的目录、详情、创建与安装等视图；client.ts 负责请求和响应归一化。文档中的工作区文件浏览对应 AgentPanel 的目录树与预览实现，它与资产配置编辑是不同边界，是否挂载该旧浏览入口需沿宿主 App 核对。

源码与文档：[jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx:L1–L1693](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx#L1-L1693)；[jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts:L1–L372](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts#L1-L372)；[jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx:L1–L528](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx#L1-L528)；[docs/zh/智能体.md:L1–L443](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/docs/zh/%E6%99%BA%E8%83%BD%E4%BD%93.md#L1-L443)。

<!-- kb:knowledge owner=feature-agent-management facet=api pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b -->

## 接口与调用入口（API）

资产客户端使用 agent_templates.list、show、file.list、file.read、create、update、delete、import_local、install 与 uninstall 等请求。团队资产另由 group client 管理，面板通过 onUseAgent 与 onUseAgentGroup 将选择交给宿主；工作区浏览组件的 sessionId 与文件路径不是模板资产的 id。

源码与文档：[jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx:L1–L1693](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx#L1-L1693)；[jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts:L1–L372](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts#L1-L372)；[jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx:L1–L528](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx#L1-L528)；[docs/zh/智能体.md:L1–L443](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/docs/zh/%E6%99%BA%E8%83%BD%E4%BD%93.md#L1-L443)。

<!-- kb:knowledge owner=feature-agent-management facet=configuration pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b -->

## 配置入口与生效条件

资产编辑使用 AgentDraft 和 AgentGroupDraft 等数据结构，连接、技能和 MCP 选项属于资产定义输入而非任意全局环境变量。目录视图含安装状态与 pending 队列；原工作区浏览组件只预览支持的文件类型并过滤忽略目录，身份和配置文件内容仍以实际工作区为准。

源码与文档：[jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx:L1–L1693](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx#L1-L1693)；[jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts:L1–L372](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts#L1-L372)；[jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx:L1–L528](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx#L1-L528)；[docs/zh/智能体.md:L1–L443](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/docs/zh/%E6%99%BA%E8%83%BD%E4%BD%93.md#L1-L443)。

<!-- kb:knowledge owner=feature-agent-management facet=tradeoffs pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b -->

## 设计取舍

**设计推断**：目录、详情和安装队列分层便于管理远端与本地资产，代价是缓存、安装状态和真实可用能力必须同步。工作区文件浏览与可安装模板不是同一类数据；上游智能体文档仍描述浏览页，当前主 App 已装配资产管理页，知识使用时需处理这处文档与界面的版本差异。

源码与文档：[jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx:L1–L1693](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx#L1-L1693)；[jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts:L1–L372](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts#L1-L372)；[jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx:L1–L528](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx#L1-L528)；[docs/zh/智能体.md:L1–L443](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/docs/zh/%E6%99%BA%E8%83%BD%E4%BD%93.md#L1-L443)。

<!-- kb:knowledge owner=feature-agent-management facet=features pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b -->

## 数据流与关联功能

选择资产从目录进入详情，再经宿主回调用于对话或团队；创建、更新、导入和安装通过版本化请求返回状态。工作区预览用于查看身份、记忆和运行文件，与模型设置、会话管理及技能安装有各自归属，不能把资产被列出解释成所有依赖已准备好。

源码与文档：[jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx:L1–L1693](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx#L1-L1693)；[jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts:L1–L372](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts#L1-L372)；[jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx:L1–L528](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx#L1-L528)；[docs/zh/智能体.md:L1–L443](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/docs/zh/%E6%99%BA%E8%83%BD%E4%BD%93.md#L1-L443)。

<!-- kb:knowledge owner=feature-agent-management facet=validation pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b -->

## 怎样验证

检查智能体与团队目录、详情、创建编辑和安装卸载的状态一致性，覆盖 pending 安装与连接依赖。使用资产后核对宿主选中项和实际装配；若启用工作区浏览则检查目录过滤、预览与 session 归属。这些是建议验收步骤，本页未记录上游测试已执行。

源码与文档：[jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx:L1–L1693](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentManagementPanel/index.tsx#L1-L1693)；[jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts:L1–L372](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/features/agentManagement/client.ts#L1-L372)；[jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx:L1–L528](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/channels/web/frontend/src/components/AgentPanel/index.tsx#L1-L528)；[docs/zh/智能体.md:L1–L443](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/docs/zh/%E6%99%BA%E8%83%BD%E4%BD%93.md#L1-L443)。
