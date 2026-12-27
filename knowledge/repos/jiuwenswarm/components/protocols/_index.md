---
title: "protocols"
created: 2026-10-01
updated: 2026-12-27
type: index
tags: [jiuwenswarm]
sources: [openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/e2a/request_wire.py]
---

# protocols

## 代码快速入口（Direct）

`5d112867` · `openjiuwen-e2a` 提供 `e2a.models` 与协议编解码。出站读 `jiuwenswarm/common/e2a/request_wire.py`，确认 `ReqMethod` 转成字符串且调用方消息未被改写。入站读 `agent_compat.py`，核对非空顶层 `traceparent` 优先以及扩展方法名保留。检查 `tests/unit_tests/e2a/test_gateway_normalize.py` 的往返断言。A2A 的 Gateway 接入在外部 `agent-gateway`，ACP 客户端从 `jiuwenswarm/acp/provider.py` 进入。

## 专题与历史证据

带原始版本的功能深读和文件卡只适用于所标基线。优先按上述入口核对当前代码。


理解该代码 owner 的职责、接口、配置与相关功能时查这里；通用审查方法不属于本目录。
- [E2A 统一请求响应协议 功能知识](feature-e2a.md)
- [A2A 接入与 AgentCard 功能知识](feature-a2a.md)
- [ACP 与 stdio 桥接 功能知识](feature-acp.md)
- [jiuwenswarm-common](jiuwenswarm-common/_index.md)
- [jiuwenswarm-gateway](jiuwenswarm-gateway/_index.md)
- [E2A 统一请求响应协议：实现深读](feature-depth-e2a.md)
- [A2A 接入与 AgentCard：实现深读](feature-depth-a2a.md)
- [ACP 与 stdio 桥接：实现深读](feature-depth-acp.md)
- [jiuwenswarm/common/e2a：E2A 统一请求/响应协议组件知识](knowledge-protocols.md)
