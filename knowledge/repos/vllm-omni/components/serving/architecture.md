---
title: "Serving 共享架构"
created: 2026-07-10
updated: 2026-12-27
type: architecture
tags: [vllm-omni, components, serving]
entry_points: [vllm_omni/entrypoints/openai/api_server.py, vllm_omni/entrypoints/openai/live/serving.py, vllm_omni/entrypoints/duplex/openai.py, vllm_omni/entrypoints/openai/realtime/connection.py, vllm_omni/engine/orchestrator.py, vllm_omni/engine/stage_pool.py, vllm_omni/watermarking/base.py, vllm_omni/watermarking/utils.py]
sources: ["PR #5085", "PR #6114", vllm_omni/entrypoints/, vllm_omni/entrypoints/openai/api_server.py, vllm_omni/entrypoints/openai/video_api_utils.py, vllm_omni/engine/orchestrator.py, docs/serving/README.md, docs/serving/full_duplex_api.md, docs/serving/openpi_api.md, docs/serving/realtime_openai_duplex_api.md, docs/serving/streaming_video_output_api.md, tests/entrypoints/openai_api/test_video_server.py, vllm_omni/entrypoints/openai/live/serving.py, vllm_omni/entrypoints/duplex/openai.py, vllm_omni/entrypoints/openai/realtime/connection.py, vllm_omni/engine/stage_pool.py, vllm_omni/watermarking/base.py, vllm_omni/watermarking/utils.py, vllm_omni/engine/duplex/realtime_commands.py]
---

# Serving 共享架构

## 职责和边界

Serving 层把用户输入转换成内部请求，选择 online/offline 执行入口，并把参数交给实际 engine 或 pipeline。它也是 CLI、HTTP 和兼容 API 之间保持行为一致的责任边界。

## 主要源码边界（`a42ea47c`）

- 用户入口：`vllm_omni/entrypoints/` — `omni.py` / `async_omni.py` / `omni_base.py`（offline 与
  async 入口）、`cli/`、`openai/`（OpenAI-compatible API）、`openpi/`、`pd_utils.py`、
  `stage_utils.py`、`client_request_state.py`。
- engine 边界：`vllm_omni/engine/` — `orchestrator.py` + `orchestrator_monitor.py`（阶段编排）、
  `async_omni_engine.py`、`stage_engine_core_client.py` / `stage_engine_core_proc.py`（stage
  engine core）、`stage_pool.py` / `stage_runtime.py`（stage 生命周期）、
  `membership_controller.py`。

Serving 只公开有明确请求语义和下游 consumer 的字段。Sampling dataclass、engine state 或 pipeline state 可以包含 tensor、KV 状态和运行时中间量，但这些内部字段不会因此自动成为请求字段。

Video reference 字节在 `video_api_utils.py` 通过 vLLM `VIDEO_LOADER_REGISTRY` 的
`omni` backend 解码。该 backend 只定义顺序 first-N/last-N 帧索引，`_decode_video_bytes`
将 `max_frames` 映射为 `num_frames`，从 loader metadata 恢复 fps，并将数组转为 RGB
PIL frames。`_decode_video_bytes` 当前固定 `backend="opencv"`，没有开放用户选择 decoder。

## 主要源码和调用入口

- `vllm_omni/entrypoints/openai/`：OpenAI-compatible HTTP 请求解析和响应。
- `vllm_omni/entrypoints/`：其他 online/offline 入口及 engine 边界。
- 请求协议对象：声明字段与兼容扩展的第一层 owner。
- engine、pipeline、prompt 和 sampling 参数：Serving 转换结果的最终 consumer。

## API server 路由与协议 owner

`vllm serve <model> --omni` 的 unified server 是 task route 的装配点，不是模型 capability
registry：每个 route 是否能被当前 model/deploy 使用仍由其 pipeline/adapter 决定。HTTP core 的
task route 是 `POST /v1/chat/completions`、`/v1/audio/speech`、`/v1/audio/generate`、
`/v1/images/generations`、`/v1/images/edits`、`/v1/videos`，以及仅供简单脚本/测试的 blocking
`POST /v1/videos/sync`；health/model discovery 是 `GET /health`、`GET /v1/models`。同一 server
还 owner chat/speech batch、voice CRUD、video job list/get/delete/content 与
`POST /v1/omni/sleep|wakeup`。`POST /v1/completions` 是 inherited vLLM route，能否用于某 task
取决于模型，不是 Omni task endpoint 的替代承诺。

在 `entrypoints/openai/api_server.py` 核对 WebSocket 注册与对应的协议。

| path | owner/协议边界 |
|---|---|
| `WS /v1/audio/speech/stream` | incremental text → speech audio |
| `WS /v1/video/chat/stream` | video frames → text/audio |
| `WS /v1/realtime` | 按 query 和部署能力路由，条件见下文 |
| `WS /v1/live/sessions` | 原生双工 Live API，见 `openai/live/serving.py` |
| `WS /v1/realtime/video` | JSON control 加 binary fragmented MP4 (`m4s`) |
| `WS /v1/realtime/robot/openpi` | MessagePack with NumPy extension，不是 OpenAI Realtime JSON |

`/v1/realtime?duplex=1` 显式请求双工。无可用 handler 时服务返回 `unsupported` 并以 1008 关闭。
省略参数且已配置 handler 时优先走双工。多进程门禁、显式关闭和普通 Realtime 的 VAD 设置见
[SERV-RT-1a、1b](rules-realtime-openai.md)。`/v1/live/sessions` 需要模型与部署同时声明
`live_session_config` 且仅使用单个 API 进程，不能作为任意旧客户端的替代地址。

`/v1/duplex` 已移除。`v0.34.0` 的 Realtime 别名客户端可按 `docs/serving/full_duplex_api.md`
切换到 `/v1/realtime?duplex=1` 并保留其他查询参数。更早的 `44d3ae10` 原生客户端还需转换事件，
`engine/duplex/realtime_commands.py` 不接受 `session.create`（`unknown_event`）。
独立服务与统一服务的路由表分别验证。静态注册和协议测试不证明真实模型或硬件行为。

## 音频水印与请求生命周期

输出进入 `engine/stage_pool.py` 的水印路径时，按请求策略和 modality 决定是否交给
`watermarking/utils.py`。`Watermarker` 在同一请求的多个 chunk 之间保留状态。
检查跨请求隔离、终态和异常清理时见 [SERV-9e](rules-speech-output.md)。

## 请求参数怎样流动

```text
声明请求字段 ----------------\
flattened client extras --------\
raw nested compatibility --------+-> 未修改请求的来源快照
canonical / legacy containers ---/             |
                                               |-> 当前 RFC slice 的来源校验
                                               |      |-> normalized model extra_args
                                               |      \-> bounded consumer view
                                               |
                                               \-> 既有 pure / mixed dispatcher
                                                      |-> prompt / control
                                                      |-> AR metadata
                                                      \-> diffusion sampling params
```

来源信息只能在冲突检查之后丢弃。Request-extra slice 在 serving 对请求写回默认值、preprocess、decode 和 dispatcher 分支之前产出两个不同用途的结果：模型专属字段进入 normalized `extra_args`；common sampling 字段和既有 service controls 进入限定字段的 consumer view。Pure、mixed 和 AR sampling 路径只消费这个 view，不再读取 raw extras。

字段 owner 必须互斥。若 registry 声明字段与既有 service control 重名，例如 `negative_prompt`，该字段仍参与跨来源冲突检查，但只由 service-control consumer view 持有，不能同时作为 model `extra_args` 再登记一次。未知 root 字段按公开合同忽略或拒绝，不能因为与内部状态同名而被当成已支持字段。

逐 stage 用户 overrides、topology、模型能力和部署/YAML stage defaults 有各自既有 owner；除非目标 RFC 明确改变这些合同，request-extra normalization 不应把它们收进新的全请求 compiler。Single owner 的含义是“当前 slice 的语义只有一个 owner”，不是“所有相邻职责必须合并成一个对象”。

## 调查顺序

1. 从用户实际入口确认请求字段和默认值。
2. 沿解析后的请求对象确认字段没有丢失或改义。
3. 用 server log 或真实请求证明命中了预期 engine/pipeline。
4. 只有字段已经正确到达模型层后，才把问题下钻到 component 或 model。

## 不在这里决定的事情

Serving 层不应该偷偷修正模型算法、制造静默 fallback，或用入口默认值掩盖下游配置错误。

源码目录会随版本演进，具体 owner path 在改代码前必须以目标仓库当前版本为准。

## 怎样验证

1. 为当前 RFC slice 实际接受的声明字段、flattened、nested 和 canonical/legacy container 维护可执行的来源矩阵；未被 slice 拥有的逐 stage、topology、capability 和 server defaults 明确标为不在范围内。
2. 重复的已消费字段必须产生可观察的 4xx；不重叠字段必须保留。
3. 每条生产 dispatcher 用真实请求对象断言 normalization boundary 只运行一次、失败发生在 preprocess/decode/engine 前，并以 root control + nested extras 断言最终 consumer。
4. 增加一个内部同名字段反例，防止内部 schema 扩张公开 API；helper mock 不能代替生产入口证明。
