---
title: Python MiniLB架构
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, serving]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/launch_router.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/router_args.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/mini_lb.py
---

# Python MiniLB

## 职责和边界

`launch_router.py` 将调试模式交给 FastAPI 的 `MiniLoadBalancer`。它要求启用 P/D 且两个实例池都非空，并使用随机策略。

## 主要源码和调用入口

`py_src/vllm_router/mini_lb.py` 的 `handle_generate_request` 单独处理生成接口。两个 OpenAI 入口共用 `_forward_to_backend`，经 `select_pair` 取得 Prefill 地址、bootstrap 端口和 Decode 地址。

## 数据怎样流动

OpenAI 路径复制请求，填入 bootstrap 主机、端口和房间号，交给 `generate` 或 `generate_stream`。两个分支都并发发出 P 和 D 请求。普通响应沿用 Decode 状态码。流式分支在返回的迭代器内打开上游连接，按是否请求 logprobs 决定转发或合并。

## Direct review map

- 在 `mini_lb.py` 检查同一请求的两端是否收到相同的 bootstrap 数据，以及多条并发请求能否隔离。对照 `/generate` 与 OpenAI 两种参数形态。
- 分别让 P 或 D 先返回 HTTP 错误，另一端延迟响应。核对客户端实际状态码、响应体、重试头和未完成任务的回收。注意在迭代器启动前发送响应头对错误传播的影响。
- 对照缺少 `return_logprob`、显式 false 和 true，检查空响应、SSE 跨块、终止标记和断开连接。

## 怎样验证

在已安装 Router 的 Python 环境，用下列最小检查验证调试模式的空池拒绝。转发测试需额外使用两个受控 HTTP worker，记录两端收到的请求和客户端观察结果。

```python
from vllm_router.mini_lb import MiniLoadBalancer
from vllm_router.router_args import RouterArgs

try:
    MiniLoadBalancer(RouterArgs(vllm_pd_disaggregation=True, policy="random"))
except ValueError as exc:
    assert "prefill and one decode" in str(exc)
else:
    raise AssertionError("empty P/D pools were accepted")
```
