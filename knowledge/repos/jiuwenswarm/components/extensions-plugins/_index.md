---
title: "扩展与插件机制"
created: 2026-09-30
updated: 2026-12-27
type: index
tags: [jiuwenswarm]
sources: [openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/extensions_v2/assembly.py]
---

# 扩展与插件机制

- [扩展机制与 openYuanRong 集成（jiuwenswarm/extensions/）](jiuwenswarm-extensions.md) — 扩展搜索/发现/加载顺序、registry 单例与槽位替换、hook 分发、应用插件绑定禁用门禁与 HTTP/WS/静态资源挂载约束
- [AgentOS 扩展：AgentOS Router 与 SSH/Token 鉴权](jiuwenswarm-extensions-agentos.md)
- [视频全双工扩展（video_duplex）](jiuwenswarm-extensions-video-duplex.md)

## 代码快速入口（Direct）
<!-- kb-init:quick-map -->

`5d112867` 的扩展装配从 `jiuwenswarm/extensions_v2/assembly.py` 检查事件总线、包和 WebUI。应用市场的实例管理见 `jiuwenswarm/extensions/app_market/app_market/market_service.py`。旧 YuanRong 沙箱配置需按 `jiuwenswarm/common/config.py` 检查迁移提示。

- [视频双工任务与投递规则](rules.md)

## 验证入口

查看 `tests/unit_tests/extensions_v2/test_assembly.py` 和 `tests/unit_tests/test_app_market_runtime.py`。

以下旧版资料按各自标注的版本查阅。

## 专题入口

- [应用插件绑定、前端贡献与资源挂载](jiuwenswarm-application-plugins.md) — 说明 ApplicationPlugin 的 manifest-only 构造、宿主绑定、禁用门、HTTP 资产与 WebSocket 路由；扩展发现和进程生命周期见扩展主页面。

- [扩展与应用插件的设计取舍](design-tradeoffs.md) — 设计选择、收益与代价，以及 API、配置和关联功能入口。
- [生命周期 Hooks 与扩展 功能知识](feature-hooks.md)
- [Application Plugin 与前端贡献 功能知识](feature-applications.md)
- [音视频双工扩展 功能知识](feature-video-duplex.md)
- [extensions-plugins 源码接口与集成边界 01](source-contracts-01.md)
- [agent-client](agent-client/_index.md)
- [agentos](agentos/_index.md)
- [agentos-agentos-router](agentos-agentos-router/_index.md)
- [agentos-auth](agentos-auth/_index.md)
- [sdk](sdk/_index.md)
- [video-duplex-backend](video-duplex-backend/_index.md)
- [video-duplex](video-duplex/_index.md)
- [video-duplex-frontend](video-duplex-frontend/_index.md)
- [生命周期 Hooks 与扩展：实现深读](feature-depth-hooks.md)
- [Application Plugin 与前端贡献：实现深读](feature-depth-applications.md)
- [音视频双工扩展：实现深读](feature-depth-video-duplex.md)
- [AgentOS 沙箱创建与幂等对账（jiuwenswarm agentos_router）](feature-agentos-sandbox-create-lifecycle.md)
- [Voice/Video Duplex Managed Agent Task Service（持久队列、并发与不确定性语义）](feature-video-agent-managed-task-service.md)
- [YuanRong FaaS 函数调用（非流式 + SSE 流式）](feature-yuanrong-faas-invocation.md)
- [jiuwenswarm 扩展与插件：video_duplex 实时音视频 RPC 与 AgentOS Router 客户端](knowledge.md)
- [YuanRong Agent 容器文件传输（上传/下载/列举/建目录）](feature-yuanrong-agent-file-transfer.md)

- [AgentOS 沙箱创建与幂等对账：实现深读](feature-depth-agentos-sandbox-create-lifecycle.md)

- [Voice/Video Duplex Managed Agent Task Service (Durable Queue, Concurrency, Uncertainty Semantics)：实现深读](feature-depth-video-agent-managed-task-service.md)

- [YuanRong Agent 容器文件上传/下载/列举/建目录：实现深读](feature-depth-yuanrong-agent-file-transfer.md)

- [YuanRong FaaS 函数调用（非流式 + SSE 流式）：实现深读](feature-depth-yuanrong-faas-invocation.md)
