---
title: "Async chunk（跨 stage 分块流式）"
created: 2026-07-16
updated: 2026-12-27
type: guide
tags: [vllm-omni, components, distributed]
entry_points: [vllm_omni/distributed/omni_connectors/model_runner/omni_connector_payload_transport.py, vllm_omni/worker/omni_connector_model_runner_mixin.py, vllm_omni/config/stage_config.py, vllm_omni/deploy/qwen3_omni_moe.yaml, tests/worker/test_omni_connector_mixin.py]
sources: [docs/design/feature/async_chunk.md, vllm_omni/distributed/omni_connectors/adapter.py, "vllm_omni/distributed/omni_connectors/model_runner/omni_connector_payload_transport.py", "vllm_omni/worker/omni_connector_model_runner_mixin.py", "vllm_omni/config/stage_config.py", "vllm_omni/deploy/qwen3_omni_moe.yaml", "tests/worker/test_omni_connector_mixin.py"]
---

# Async chunk（跨 stage 分块流式）

官方 spec：`docs/design/feature/async_chunk.md`（`main @ a42ea47c` 复核）；
传输适配层 `omni_connectors/model_runner/omni_connector_payload_transport.py`，
调度侧等待状态机在 [Scheduler](../scheduler/architecture.md) 的
`OmniSchedulingCoordinator`。

- 语义：多 stage pipeline（如 Qwen3-Omni Thinker→Talker→Code2Wav）不等上游 stage
  完整输出，按 chunk 就绪即处理即转发——降低延迟、跨 stage 重叠执行、支持流式
  音频输出；chunk IO（get/put）在后台线程与计算重叠，调度器不因等 chunk 阻塞。
- chunk 大小定义：prefill 段 `chunk_size = num_scheduled_tokens`（chunked
  prefill）；decode 段 `chunk_size = 1`（逐 token 流式）。qwen3-omni 实例：
  Thinker→Talker 逐 decode step（通常 1）；Talker→Code2Wav 积累到
  `codec_chunk_frames`（`deploy/qwen3_omni_moe.yaml` 配 25）再发。首段另查
  `codec_chunk_ramp` 和 `initial_codec_chunk_frames` 的实际优先级；Code2Wav 流式
  解码（支持批推理）。Qwen3-TTS 可 opt-in `codec_chunk_adaptive`：chunk 0 仍使用
  dynamic IC，chunk 1+ 由 host-side、每 request/segment 的 EWMA buffer-feedback 控制；
  fixed `codec_chunk_ramp` 在此模式不生效。segment finish 与 request cleanup 都必须丢弃
  controller state，不能把上一段的 buffer/telemetry 继承到下一段。^[PR #6001]
- 配置：`config/stage_config.py::_resolve_pipeline_async_chunk_enabled` 按实际 topology 解析。
  单 stage 通常关闭；显式声明 `single_stage_async_chunk` 的 pipeline 必须开启。
  多 stage 需跨 stage 边和 async input hook，且 deploy stage 不含原生 KV transfer 配置；
  满足条件时缺省开启，可显式关闭。历史 diffusion 案例见 [ci-gotchas](../../ci/guides/ci-gotchas.md)。

- 性能：spec 附 E2E/TTFT/TPOT/TTFP/RTF/ITL 实测表（并发 1/4/10 × code2wav batch
  1/64 等组合）——引用数字前以当前版本原文为准。

## 相关

- 阈值变差对精度断言的影响（async_chunk 模式阈值 0.65 案例）见
  [accuracy-attribution](../../ci/guides/accuracy-attribution.md)。
