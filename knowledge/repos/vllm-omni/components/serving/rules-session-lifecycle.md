---
title: "Serving session lifecycle 规则"
created: 2026-09-05
updated: 2026-12-27
type: rule
tags: [vllm-omni, components, serving]
sources: ["PR #6537", "PR #6354", vllm_omni/config/stage_config.py, vllm_omni/entrypoints/openai/api_server.py, vllm_omni/engine/duplex/plugin.py, vllm_omni/engine/duplex/session/engine_session.py, "vllm-project/vllm-omni@44d3ae100afa8411770b8b4d9442318bc5e897b3:tests/e2e/features/fullduplex/test_mage_vl_serving.py", vllm_omni/entrypoints/duplex/warmup.py, tests/entrypoints/duplex/test_startup_warmup.py, tests/e2e/online_serving/nemotron_voicechat_realtime_duplex.py, "PR #7363", "PR #7784"]
confidence: high
---

# Serving session lifecycle 规则

## SERV-6h — deferred session cognition 必须保持 input responsiveness、response ownership、worker drain 与 cleanup

- 版本范围：仅用于复核 `44d3ae10` 的历史服务。`a42ea47c` 的 [Mage-VL 离线示例](../../models/mage-vl/_index.md) 没有这条会话路径。
- 触发：Mage-VL 引入的共享 `DuplexAdapter`/`DuplexRuntime` deferred cognition/gate 路径中，修改
  full-duplex barge-in、shared-GPU `asyncio.to_thread` inference、disconnect/explicit close 或 session
  registry teardown。以下取消、epoch 和 acknowledgement 约束不适用于 native MiniCPM-o
  [resident Thinker 路径](../../models/minicpm-o-4-5/rules-duplex.md#mcpmo-4k-resident-interruption)。
- 强制：昂贵的 deferred cognition 必须在 sole input reader 之外运行，完成 watcher 而不是 input
  consumption 才能发起 response；response start/replacement 通过一个 response lock 串行化，新 response
  以 stale epoch 加 cancellation 取代 live response。`response.cancel` 无论有无 in-flight response 都必须
  barge-in 并发出 cancelled acknowledgement。不可取消的 CUDA worker 在 asyncio wrapper cancellation 后仍须
  在 shield 下等待真实退出，且显式处理 `asyncio.CancelledError`，共享 inference lock 在 drain 前不得释放。
  deferred task 必须按 session 追踪；barge-in/disconnect cancel 并 drain，explicit graceful close 才调用
  `flush(session)`，随后 `on_close(session)` 释放 session state。shared lifecycle hook 必须对旧的
  duck-typed adapter 保持 optional/compatible；registry/lifespan close 必须 close runtime 并清空 lease。
- 禁止：在 reader path await gate/model cognition；copy 一份 model-specific serving loop/runtime；把 wrapper
  cancellation 当成 GPU worker 已停止；silent no-op `response.cancel`；遗留 gate task/queue/session map；或把
  Mage-specific flush/response-on-close policy 施加给 generic adapter。
- 验收：two-second synthetic gate 下 `response.cancelled` 在 0.5 seconds 内到达；并发 input/gate completion
  不得创建 duplicate response；cancel/disconnect/close 后无 worker/task、registry lease 或 session-state residue；
  explicit close 可 flush pending gate 再完成 response，disconnect 则 cancel；没有 lifecycle method 的既有
  adapter 行为不变。PR 的 CPU suite 证明 lifecycle contract；报告的 RTX 4090 run 只是 single-run functional
  evidence，不得外推 throughput、latency 或一般 hardware support。^[PR #6537]

## SERV-6i — optional duplex startup warmup 必须闭合 readiness、真实 transport 与 shutdown lifecycle

- 触发：duplex session startup warmup、`warmup_frames` 配置、realtime WebSocket admission，或 API-server
  shutdown 中的 warmup task 管理。
- 强制：以 `a42ea47c` 的 `entrypoints/duplex/warmup.py` 为准。`warmup_frames` 为负才禁用所有预热。
  要求视频输入时，即使设为 0 也运行 `video_turn`，发送一小段非静音音频与一张图。
  其余模型仅在正值时运行 `silent_frames`。
- 单前端先确认 `/health`，使用带 `vllm_omni_warmup=1` 的 WebSocket 连接探测 `/v1/realtime` 并显式关闭会话。
  多前端通过本地引擎逐组探测，仅适用于 `least_sessions`、不支持会话恢复且有容量的前端。
  多前端不允许 WebSocket 以预热标志绕过等待。
- 禁止：探测失败导致永久阻塞、泄漏会话或关闭时遗留后台任务。真实客户端最多等待 180 秒，
  失败记录日志并放行。退出路径应设置完成事件，关闭服务时取消未完成任务。
- 验收：按 `tests/entrypoints/duplex/test_startup_warmup.py` 检查负、零、正帧数与视频要求的组合，
  再验证单前端探测、分组归属、失败释放与等待超时。^[vllm_omni/entrypoints/duplex/warmup.py]

## SERV-6j — 视频预热缓存不得在帧被逐出后回写，取消重启不得插入固定延迟

- 触发：修改 streaming video WebSocket 的 `frame_pil_cache` / prewarm decode、有界
  `frame_buffer` 逐出，或 cancel-then-restart 上一 query 后的等待逻辑。
- 强制：prewarm 完成（成功 PIL 或 `_BAD_FRAME`）写入缓存前，必须再次确认该 b64 仍在
  当前 `frame_buffer`；已逐出则丢弃结果，不得把帧重新插入 cache。取消上一 query 并
  await task/`abort()` 后，不得再 `asyncio.sleep(0.1)`；Orchestrator abort ACK 已是完成
  信号，墙钟等待不是额外 completion 证明。
- 禁止：让 decode 竞态把已逐出帧钉回 cache 造成会话期泄漏；用固定 sleep 冒充 abort
  排空；把去掉 sleep 说成已消除更深的 EngineCore GPU race。
- 验收：`max_frames=1` 下延迟 decode 时，被逐出帧的 PIL 在会话仍打开时可被回收；
  `max_frames=2` 时仍缓存到 teardown。中断连续 query 时记录的 sleep 请求为空，且旧
  generator 关闭与 abort 完成发生在下一次 generate 之前。^[PR #7363]

## SERV-CLIENT-DEFAULTS-1a — duplex client 只在 session.updated 后应用默认值

- 触发：修改 duplex client session_info 或 audio format/sample rate/RMS 默认值。
- 强制：发送 session.update 不预先改本地有效 session；收到 server session.updated 后从确认 payload 更新 flat/nested audio 默认值，失败或 rejected update 保持旧值。
- 禁止：把未确认 patch 当作有效配置，导致 rejected update 后客户端使用服务器未接受的音频格式。
- 验收：覆盖 accepted/rejected update、flat/nested payload 与 format/sample-rate/RMS，断言发送后到 ACK 前有效默认不变。 ^[PR #7784]
