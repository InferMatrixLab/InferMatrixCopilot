---
title: "agents-team"
created: 2026-10-01
updated: 2026-12-27
type: index
tags: [jiuwenswarm]
sources: [openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/paths.py]
---

# agents-team

## 代码快速入口（Direct）

`5d112867` · 团队会话先查 `docs/zh/AgentTeam.md` 的第 2.6 节和 Q6，核对本地与分布式模式。技能发现按 `jiuwenswarm/common/paths.py` 分开租户工作区、项目和包内资源。按 `jiuwenswarm/agents/harness/team/` 实现检查权限、成员资源和工作流恢复。

## 专题与历史证据

带原始版本的功能深读和文件卡只适用于所标基线。优先按上述入口核对当前代码。


理解该代码 owner 的职责、接口、配置与相关功能时查这里；通用审查方法不属于本目录。
- [多智能体团队协作 功能知识](feature-team.md)
- [跨进程分布式 Team 功能知识](feature-distributed-team.md)
- [人类团队成员与人工协作 功能知识](feature-human-team.md)
- [SwarmFlow 工作流与 HITL 功能知识](feature-swarmflow.md)
- [任务规划与 Todo 功能知识](feature-planning.md)
- [子代理派发与验证 功能知识](feature-subagents.md)
- [技能安装、挂载与发现 功能知识](feature-skills.md)
- [团队技能与能力复用 功能知识](feature-swarm-skills.md)
- [Skill Hub 与市场流通 功能知识](feature-skill-hub.md)
- [长期记忆 功能知识](feature-memory.md)
- [对话后自动记忆 功能知识](feature-auto-memory.md)
- [任务经验检索与沉淀 功能知识](feature-task-memory.md)
- [浏览器服务与网页工具 功能知识](feature-browser-tools.md)
- [多模态理解与媒体配置 功能知识](feature-multimodal.md)
- [JiuwenMemory 进程内 SDK 接入功能知识](feature-jiuwen-memory-sdk.md)
- [图片生成与产物落盘功能知识](feature-image-generation.md)
- [群聊数字分身与 owner 权限功能知识](feature-digital-avatar.md)
- [agents-team 源码接口与集成边界 01](source-contracts-01.md)
- [code-prompt](code-prompt/_index.md)
- [code-rails](code-rails/_index.md)
- [code](code/_index.md)
- [code-tools](code-tools/_index.md)
- [common-auto-harness](common-auto-harness/_index.md)
- [common-auto-memory](common-auto-memory/_index.md)
- [common](common/_index.md)
- [common-memory](common-memory/_index.md)
- [common-plugins](common-plugins/_index.md)
- [common-prompt](common-prompt/_index.md)
- [common-rails](common-rails/_index.md)
- [common-recommendation](common-recommendation/_index.md)
- [common-rsi](common-rsi/_index.md)
- [common-tools](common-tools/_index.md)
- [team](team/_index.md)
- [team-a2x](team-a2x/_index.md)
- [team-handlers](team-handlers/_index.md)
- [team-rails](team-rails/_index.md)
- [work-prompt](work-prompt/_index.md)
- [work-rails](work-rails/_index.md)
- [swarm](swarm/_index.md)
- [swarm-providers](swarm-providers/_index.md)
- [Code harness：静态提示词、计划审批与观测开关](knowledge-agents-team.md) — 说明接口、配置与集成边界，关联源码和维护者文档。
- [多智能体团队协作：实现深读](feature-depth-team.md)
- [跨进程分布式 Team：实现深读](feature-depth-distributed-team.md)
- [人类团队成员与人工协作：实现深读](feature-depth-human-team.md)
- [SwarmFlow 工作流与 HITL：实现深读](feature-depth-swarmflow.md)
- [任务规划与 Todo：实现深读](feature-depth-planning.md)
- [子代理派发与验证：实现深读](feature-depth-subagents.md)
- [技能安装、挂载与发现：实现深读](feature-depth-skills.md)
- [团队技能与能力复用：实现深读](feature-depth-swarm-skills.md)
- [Skill Hub 与市场流通：实现深读](feature-depth-skill-hub.md)
- [长期记忆：实现深读](feature-depth-memory.md)
- [对话后自动记忆：实现深读](feature-depth-auto-memory.md)
- [任务经验检索与沉淀：实现深读](feature-depth-task-memory.md)
- [浏览器服务与网页工具：实现深读](feature-depth-browser-tools.md)
- [多模态理解与媒体配置：实现深读](feature-depth-multimodal.md)
- [JiuwenMemory 进程内 SDK 接入：实现深读](feature-depth-jiuwen-memory-sdk.md)
- [图片生成与产物落盘：实现深读](feature-depth-image-generation.md)
- [群聊数字分身与 owner 权限：实现深读](feature-depth-digital-avatar.md)
- [Dynamic Memory CLI：SQLite UT 记忆库与发布/构建流水线](feature-dynamic-memory-cli.md)
- [read_pdf：分页 PDF 文本读取工具（feature-pdf-reading-tool）](feature-pdf-reading-tool.md)
- [DesignRail SDD 状态机（Spec-Driven Development）](feature-sdd-design-rail.md)
- [SessionMessagingToolkit 跨会话消息六工具](feature-session-messaging-toolkit.md)
- [user_todos Personal Per-Channel Todo Tool](feature-user-todos-tool.md)
- [MCP Free/Paid Search Tools with Trusted-Search Provenance Lease](feature-web-search-tools.md)
- [小艺手机工具 — 设备闹钟 CRUD（create/search/modify/delete_alarm）](feature-xiaoyi-alarm-crud.md)
- [Xiaoyi 设备日历日程工具（create/search_calendar_event）](feature-xiaoyi-calendar-tools.md)
- [小艺拨打电话工具 (call_phone)](feature-xiaoyi-call-phone-tool.md)
- [小艺收藏工具（query/add/delete_collection）](feature-xiaoyi-collection-tools.md)
- [search_contact 设备联系人搜索工具（feature-xiaoyi-contact-search）](feature-xiaoyi-contact-search.md)
- [设备定位工具 get_user_location（feature-xiaoyi-location-tool）](feature-xiaoyi-location-tool.md)
- [小艺备忘录工具（create_note / search_notes / modify_note）](feature-xiaoyi-note-tools.md)
- [小艺图库工具：search_photo_gallery / upload_photo (photo_tools.py)](feature-xiaoyi-photo-gallery-tools.md)
- [时间戳转北京时间工具 (convert_timestamp_to_utc8_time)](feature-xiaoyi-timestamp-utc8-tool.md)
- [A2X Registry Client SDK — 同步/异步镜像式服务注册客户端](feature-a2x-registry-client-sdk.md)
- [mcp_exec_command 跨平台命令执行工具](feature-command-execution-tool.md)
- [LLM Wiki 知识库（wiki_ingest/query/lint 子代理）](feature-llm-wiki-knowledge-base.md)
- [generate_video / check_video_status 提交后轮询的视频生成工具](feature-video-generation-tools.md)
- [推送记录持久化与查询：pushdata_manager 与 view_push_result](feature-xiaoyi-pushdata-store-and-viewer.md)
- [小艺保存到手机工具（save_media_to_gallery / save_file_to_file_manager）](feature-xiaoyi-save-to-phone-tools.md)

- [A2X Registry Client SDK — mirrored sync/async service registry client：实现深读](feature-depth-a2x-registry-client-sdk.md)

- [mcp_exec_command 跨平台命令执行工具：实现深读](feature-depth-command-execution-tool.md)

- [Dynamic Memory CLI（SQLite UT 记忆库与发布/构建流水线）：实现深读](feature-depth-dynamic-memory-cli.md)

- [LLM Wiki 知识库（wiki_ingest/query/lint 子代理）：实现深读](feature-depth-llm-wiki-knowledge-base.md)

- [分页 PDF 文本读取工具（read_pdf）：实现深读](feature-depth-pdf-reading-tool.md)

- [DesignRail SDD 状态机（Spec-Driven Development）：实现深读](feature-depth-sdd-design-rail.md)

- [跨会话消息 Agent 工具集（SessionMessagingToolkit 六工具）：实现深读](feature-depth-session-messaging-toolkit.md)

- [user_todos Personal Per-Channel Todo Tool：实现深读](feature-depth-user-todos-tool.md)

- [generate_video / check_video_status Submit-then-Poll Video Generation：实现深读](feature-depth-video-generation-tools.md)

- [MCP Free/Paid Search Tools with Trusted-Search Provenance Lease：实现深读](feature-depth-web-search-tools.md)

- [设备闹钟 CRUD 工具（create/search/modify/delete_alarm）：实现深读](feature-depth-xiaoyi-alarm-crud.md)

- [设备日历日程工具（create/search_calendar_event）：实现深读](feature-depth-xiaoyi-calendar-tools.md)

- [小艺拨打电话工具 (call_phone)：实现深读](feature-depth-xiaoyi-call-phone-tool.md)

- [小艺收藏/个人知识库工具 (query/add/delete_collection)：实现深读](feature-depth-xiaoyi-collection-tools.md)

- [设备联系人搜索工具（search_contact）：实现深读](feature-depth-xiaoyi-contact-search.md)

- [设备定位工具（get_user_location）：实现深读](feature-depth-xiaoyi-location-tool.md)

- [小艺备忘录工具 (create_note / search_notes / modify_note)：实现深读](feature-depth-xiaoyi-note-tools.md)

- [小艺图库搜索与照片上传工具 (search_photo_gallery / upload_photo)：实现深读](feature-depth-xiaoyi-photo-gallery-tools.md)

- [推送记录持久化与查询 (pushdata_manager + view_push_result)：实现深读](feature-depth-xiaoyi-pushdata-store-and-viewer.md)

- [小艺保存到手机工具 (save_media_to_gallery / save_file_to_file_manager)：实现深读](feature-depth-xiaoyi-save-to-phone-tools.md)

- [时间戳转北京时间工具 (convert_timestamp_to_utc8_time)：实现深读](feature-depth-xiaoyi-timestamp-utc8-tool.md)
