---
title: "E2A 统一请求响应协议实现深读（5d112867）"
created: 2026-10-02
updated: 2026-12-27
type: architecture
tags: [jiuwenswarm]
sources:
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/e2a/request_wire.py:L10-L28
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/e2a/request_wire.py:L35-L58
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:pyproject.toml:L29-L31
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:pyproject.toml:L103-L106
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/e2a/agent_compat.py:L14-L39
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/e2a/agent_compat.py:L27-L39
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:jiuwenswarm/common/e2a/request_wire.py:L16-L24
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:tests/unit_tests/e2a/test_gateway_normalize.py:L135-L153
- openJiuwen-ai/jiuwenswarm@5d112867e347d43ac5415e09e12031944790eb8b:tests/unit_tests/e2a/test_gateway_normalize.py:L156-L173
feature: "e2a"
entry_points: ["jiuwenswarm/common/e2a/request_wire.py", "jiuwenswarm/common/e2a/agent_compat.py"]
source_globs: ["jiuwenswarm/common/e2a/request_wire.py", "jiuwenswarm/common/e2a/agent_compat.py", "jiuwenswarm/common/e2a/__init__.py"]
---

# E2A 统一请求响应协议实现深读（5d112867）

[功能概览](feature-e2a.md) · [协议入口](_index.md)

<!-- kb:depth feature=e2a facet=flow pin=5d112867e347d43ac5415e09e12031944790eb8b sha256=b1adfc7ce8124c432d46fba84cbd0f3d05d5c37617d1f1ace9fd18a483c07a0e -->
**消息到信封**
`message_to_e2a_or_fallback` 先调用 `_wire_message`，将本地方法枚举改为线上的字符串值，再交给 `e2a.gateway_normalize`。普通路径与回退路径复用相同的预处理。

来源：[jiuwenswarm/common/e2a/request_wire.py:L10–L28](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/common/e2a/request_wire.py#L10-L28)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":28,"path":"jiuwenswarm/common/e2a/request_wire.py","sha256":"6429c0e05f251eb1261ad08ea7b14f1146ae97c0d312a925f3b9fd87a4bb650f","start":10}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=e2a facet=api pin=5d112867e347d43ac5415e09e12031944790eb8b sha256=8053bcd4656858d73a6d8150836e3c1514e7533004fb74ae798d707919969fd1 -->
**按字段创建请求**
`e2a_from_agent_fields` 要求以关键字提供 `request_id`。它将 `ReqMethod` 转成枚举值，保留其他输入，并向协议包传递会话、用户、流式标志和元数据。

来源：[jiuwenswarm/common/e2a/request_wire.py:L35–L58](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/common/e2a/request_wire.py#L35-L58)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":58,"path":"jiuwenswarm/common/e2a/request_wire.py","sha256":"f9a8f1cd8051376f4f50e147029684c709d825c8fdb0c2860a417f69de81747d","start":35}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=e2a facet=configuration pin=5d112867e347d43ac5415e09e12031944790eb8b sha256=37588dfd852c6fdd759125238e5df2b31b47fcf1ee0f3bccb3e91725036b201b -->
**包版本**
主依赖及 Harmony 依赖将 `openjiuwen-e2a` 固定为 `agent-protocol` 的 `3d70ab8a` 版本下的 `e2a-python-sdk`，`agent-gateway` 单独固定在 `4ec9dda7`。

来源：[pyproject.toml:L29–L31](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/pyproject.toml#L29-L31), [pyproject.toml:L103–L106](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/pyproject.toml#L103-L106)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":31,"path":"pyproject.toml","sha256":"4c42c286b123d1db183f428ed4e7efad9af68419ba169532d650ea9e131ff12a","start":29},{"end":106,"path":"pyproject.toml","sha256":"cf9bc85d628be4428ce35cabad6441c464605d7f46be2f99ff64ad03010e9f82","start":103}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=e2a facet=dependencies pin=5d112867e347d43ac5415e09e12031944790eb8b sha256=b643285a4a218fed75318de34729976436b4d57ac9ae6f204a93fcf7a68dcb3e -->
**入站转换依赖**
本地 `e2a_to_agent_request` 将非空顶层 `traceparent` 写入复制的 `channel_context` 后转交 `e2a.agent_compat`。返回值中的请求字段用于构建本地 `AgentRequest`。

来源：[jiuwenswarm/common/e2a/agent_compat.py:L14–L39](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/common/e2a/agent_compat.py#L14-L39)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":39,"path":"jiuwenswarm/common/e2a/agent_compat.py","sha256":"b608ece17b178cf4a2e757012e8770d62ef5722cb153c0607ae2ef6dd70844f7","start":14}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=e2a facet=failure_modes pin=5d112867e347d43ac5415e09e12031944790eb8b sha256=91ca2425e4d8fe737a7d70c2a866bb181b2c7e03be60c7041c412a8c75820f26 -->
**未知方法的边界**
`ReqMethod(method)` 抛出 `ValueError` 时保留原字符串。适配层输出扩展方法名并不证明它可以执行，代码注释将分发前的检查交给 Front。

来源：[jiuwenswarm/common/e2a/agent_compat.py:L27–L39](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/common/e2a/agent_compat.py#L27-L39)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":39,"path":"jiuwenswarm/common/e2a/agent_compat.py","sha256":"d369131722c9229e1a531f6502e0035ca0148ff84d711e89fb83c11b71429b3b","start":27}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=e2a facet=tradeoffs pin=5d112867e347d43ac5415e09e12031944790eb8b sha256=7576ff4f8669398887dedad175cacc63d81bdb4656ccc2667dfaf45a86c689b6 -->
**对象复用与隔离**
设计推断（非作者历史意图）：

枚举输入会创建替换了方法字段的消息，其他输入直接传回原对象。这减少了无须转换时的复制，也意味着调用方不能假设每次都会得到独立副本。

来源：[jiuwenswarm/common/e2a/request_wire.py:L16–L24](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/common/e2a/request_wire.py#L16-L24)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":24,"path":"jiuwenswarm/common/e2a/request_wire.py","sha256":"ec30166e9a8365a8a846ec79faa0e2a63a87c9ae027cc9ccfcaf5208c1eaa5c5","start":16}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=e2a facet=validation pin=5d112867e347d43ac5415e09e12031944790eb8b sha256=1f54710bc0cc6b5e39b73ded86b6384f9430f0c874974f1e61a8f3353ce23d87 -->
**请求语义和元数据**
`test_message_to_e2a_or_fallback_basic` 断言请求标识、频道、字符串方法、参数及上下文。另一个测试检查渠道已有标记和旧元数据键能否共同保留。本次未运行上游测试。

来源：[tests/unit_tests/e2a/test_gateway_normalize.py:L135–L153](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/tests/unit_tests/e2a/test_gateway_normalize.py#L135-L153), [tests/unit_tests/e2a/test_gateway_normalize.py:L156–L173](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/tests/unit_tests/e2a/test_gateway_normalize.py#L156-L173)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":153,"path":"tests/unit_tests/e2a/test_gateway_normalize.py","sha256":"86f74a78d187d4d8ccda103290cfe0978ad73d93af26a1d49084ce171b5868e4","start":135},{"end":173,"path":"tests/unit_tests/e2a/test_gateway_normalize.py","sha256":"1a780a765b7f0055c44c63711853965b0d322ef1c6395713a846f554efe0eda5","start":156}],"trace":[],"validation_kind":"automated_runtime"} -->
<!-- /kb:depth -->
