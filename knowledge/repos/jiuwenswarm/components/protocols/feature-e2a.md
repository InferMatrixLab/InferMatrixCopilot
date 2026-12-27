---
title: "E2A 统一请求响应协议与本地兼容层（5d112867）"
created: 2026-10-01
updated: 2026-12-27
type: guide
tags: [jiuwenswarm]
sources:
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/e2a/__init__.py
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/e2a/request_wire.py
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/e2a/agent_compat.py
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:pyproject.toml
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:docs/zh/E2A-protocol.md
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:tests/unit_tests/e2a/test_gateway_normalize.py
feature: "e2a"
entry_points: ["jiuwenswarm/common/e2a/request_wire.py", "jiuwenswarm/common/e2a/agent_compat.py"]
source_globs: ["jiuwenswarm/common/e2a/request_wire.py", "jiuwenswarm/common/e2a/agent_compat.py", "jiuwenswarm/common/e2a/__init__.py"]
---

# E2A 统一请求响应协议与本地兼容层（5d112867）

[实现深读](feature-depth-e2a.md) · [协议入口](_index.md)

<!-- kb:knowledge owner=feature-e2a facet=architecture pin=5d112867e347d43ac5415e09e12031944790eb8b -->

## 协议包和兼容层

请求信封 `E2AEnvelope`、响应 `E2AResponse`、编解码与协议投影由外部 `e2a` 包提供。仓库内的 `common/e2a` 负责转换本地请求方法，并在入站时处理链路上下文。排查信封字段时，先区分本地适配和依赖包的实现。

[jiuwenswarm/common/e2a/__init__.py:L3–L11](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/common/e2a/__init__.py#L3-L11)、[docs/zh/E2A-protocol.md:L10–L17](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/docs/zh/E2A-protocol.md#L10-L17)

<!-- kb:knowledge owner=feature-e2a facet=api pin=5d112867e347d43ac5415e09e12031944790eb8b -->

## 本地调用入口

出站已有消息可交给 `message_to_e2a` 或 `message_to_e2a_or_fallback`，只有字段时使用 `e2a_from_agent_fields`。反向转换由 `e2a_to_agent_request` 返回本地 `AgentRequest`。这些函数的调用约定针对进程内对象，外部接口还要查对应的服务端路由。

[jiuwenswarm/common/e2a/request_wire.py:L16–L58](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/common/e2a/request_wire.py#L16-L58)、[jiuwenswarm/common/e2a/agent_compat.py:L21–L39](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/common/e2a/agent_compat.py#L21-L39)

<!-- kb:knowledge owner=feature-e2a facet=configuration pin=5d112867e347d43ac5415e09e12031944790eb8b -->

## 依赖选择

先核对目标版本的 `pyproject.toml`。普通依赖与 Harmony 依赖均指定了协议包的 Git 修订和子目录，并单独指定 Gateway 修订。更换依赖后需重新核对协议字段、方法映射和测试，不宜直接沿用旧仓库中同名文件的说明。

[pyproject.toml:L29–L31](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/pyproject.toml#L29-L31)、[pyproject.toml:L101–L106](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/pyproject.toml#L101-L106)

<!-- kb:knowledge owner=feature-e2a facet=tradeoffs pin=5d112867e347d43ac5415e09e12031944790eb8b -->

## 兼容新方法

出站方法枚举使用字符串值，入站尝试恢复为已知枚举，未识别的扩展方法仍然保留字符串。这样做能让适配层传递新方法名，但是否允许调用取决于后续分发校验。检查调用方时，需考虑方法既可能是枚举也可能是字符串。

[jiuwenswarm/common/e2a/request_wire.py:L16–L24](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/common/e2a/request_wire.py#L16-L24)、[jiuwenswarm/common/e2a/agent_compat.py:L27–L37](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/common/e2a/agent_compat.py#L27-L37)

<!-- kb:knowledge owner=feature-e2a facet=features pin=5d112867e347d43ac5415e09e12031944790eb8b -->

## 跟踪上下文

跟踪请求时，应同时检查顶层 `traceparent` 和频道上下文。非空顶层值覆盖频道中的同名键，转换前通过复制避免直接改写传入信封。普通消息的元数据合并与这项覆盖规则应分别验证，以免把其他频道字段丢失误诊为链路追踪问题。

[jiuwenswarm/common/e2a/agent_compat.py:L21–L27](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/common/e2a/agent_compat.py#L21-L27)、[tests/unit_tests/e2a/test_gateway_normalize.py:L156–L173](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/tests/unit_tests/e2a/test_gateway_normalize.py#L156-L173)

<!-- kb:knowledge owner=feature-e2a facet=validation pin=5d112867e347d43ac5415e09e12031944790eb8b -->

## 回归入口

查验单测对请求标识、频道、方法字符串和参数的断言。涉及响应流时，再检查事件从 Agent 分块经过协议包到 Web 载荷后，执行标识与会话标识是否保留各自的值。所引测试说明覆盖范围，本次只核对了源码。

[tests/unit_tests/e2a/test_gateway_normalize.py:L135–L153](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/tests/unit_tests/e2a/test_gateway_normalize.py#L135-L153)、[tests/unit_tests/e2a/test_gateway_normalize.py:L26–L44](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/tests/unit_tests/e2a/test_gateway_normalize.py#L26-L44)
