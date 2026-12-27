---
title: "Speech 输出、采样率与音频水印规则"
created: 2026-09-05
updated: 2026-12-27
type: rule
tags: [vllm-omni, components, serving]
sources: ["PR #6553", docs/serving/speech_api.md, vllm_omni/entrypoints/openai/audio_utils_mixin.py, vllm_omni/entrypoints/openai/protocol/audio.py, vllm_omni/entrypoints/openai/serving_speech.py, vllm_omni/entrypoints/openai/tts_adapters/base.py, vllm_omni/entrypoints/openai/tts_adapters/qwen3_tts.py, tests/entrypoints/openai_api/test_audio_format.py, tests/entrypoints/openai_api/test_serving_speech.py, tests/e2e/online_serving/test_qwen3_tts_customvoice_expansion.py, "PR #7499", "PR #6487", "vllm_omni/engine/stage_pool.py", "vllm_omni/watermarking/base.py", "vllm_omni/watermarking/utils.py", "tests/engine/test_orchestrator.py", "tests/watermarking/test_base.py"]
confidence: high
---

# Speech 输出、采样率与音频水印规则

## SERV-9b — speech `sample_rate` 必须由 adapter capability 限定

- 触发：public speech request `sample_rate`、TTS adapter capability、audio encoding 或 streaming output。
- 强制：protocol 只接受 positive int；是否支持由 adapter capability 决定。Qwen3-TTS 只接受 `{8000,24000}`，
  omitted 使用 native 24k，其他 adapter 对 supplied value reject。Qwen non-streaming encoding 前 resample；
  batch default 可被 item override。streaming 只支持 mono integer downsample，保持 persistent filter state、
  source-rate consistency 与 flush tail，target header/meta 只在 audio 后发出且 first audio 必须有 source sr。
- 禁止：upsample、16k/stereo/general adapter support，或据 server-side resampling 声称降低模型生成 latency/cost。
- 验收：Qwen native/8k、other adapter reject、batch override、streaming chunk continuity/tail/source mismatch/
  first-audio source-sr failure。CPU/DSP 与单一 expansion fixture 不证明跨硬件音质、TTFB 或带宽收益。^[PR #6553]

## SERV-9c — 稀疏音频非流式累积必须走 adapter OutputPolicy，不得按模型名分支

- 触发：新增/修改 TTS adapter 的非流式输出、`OutputPolicy.accumulate_nonstreaming`，或 `serving_speech._generate_audio_bytes` 对 per-step delta 的拼接。
- 强制：MOSS-TTS-Nano、Gepard 等 `async_chunk=false` 的稀疏音频模型由 adapter 在 `PreparedRequest.output_policy` 声明 `accumulate_nonstreaming`。serving 用 `request_id` 键存 policy，仅非流式路径在准备成功后写入，并在累积器 `pop` 消费；优先使用 FINAL_ONLY 已拼接波形，否则 `torch.cat` delta。streaming 永不读写该表。
- 禁止：在 `serving_speech.py` 增加 Gepard/MOSS 等模型名分支；在可失败步骤前写入 policy 导致泄漏；让并发请求共享可变 policy 槽位。
- 验收：adapter 设/不设 flag 的非流式拼接与 sentinel-only final；并发非流式隔离；streaming 路径无 policy 条目。^[PR #7499]

## SERV-9d — speech 非合同异常必须映射为 HTTP 500 InternalServerError

- 触发：修改 `OmniOpenAIServingSpeech.create_speech` 的通用异常处理、`create_error_response` 的默认 type/status，或 API server 把 `ErrorResponse` 转成 HTTP。
- 强制：CUDA OOM、codec/`RuntimeError` 等非请求合同失败必须显式 `err_type="InternalServerError"` 与 `HTTPStatus.INTERNAL_SERVER_ERROR`。`ValueError` 保持既有 HTTP 400 / `BadRequestError`；`EngineGenerateError` / `EngineDeadError` 仍向全局 Omni 异常处理器传播，`TTSGenerationError` 保持独立的 500 路径。API 包装层按 `ErrorInfo.code` / `type` 透传，不得把所有 `ErrorResponse` 压成 400。
- 禁止：通用 `except` 省略 type/status，从而默认成 400；把 OOM 或内部 codec 失败写成客户端坏请求。
- 验收：CPU mock 分别断言 OOM 与 unexpected `RuntimeError` 得到 500/`InternalServerError`，并参数化覆盖 API 包装对 400 与 500 的透传。^[PR #6487]

## SERV-9e — 音频水印按请求隔离，失败、取消与结束都要清理

- 触发：修改 `Watermarker`、AudioSeal、`watermarking` 输出路径或 `StagePool` 的输出、终止与取消逻辑。
- 强制：`Watermarker.watermark` 按 `request_id` 复用同一请求的分块状态。`_watermark` 或
  `_validate_output` 未成功时弹出并关闭该请求的状态。正常终态显式 `discard_request_state`。
  `watermark_outputs` 捕获 `WatermarkFailureError` 后清除该请求的各模态状态并报告失败 ID。
  `StagePool` 在 strict 下把这些请求的输出替换为终态错误，非 strict 下保留输出，不得声称水印已成功。
- 禁止：让不同请求共享可变状态，取消时在后台线程完成前回收资源，或把未预期的任意异常吞成普通水印失败。
- 验收：`tests/watermarking/test_base.py` 覆盖交错请求、正常结束、失败清理。`tests/engine/test_orchestrator.py`
  覆盖按请求选择、严格模式的局部失败和取消等待。^[vllm_omni/watermarking/base.py] ^[vllm_omni/watermarking/utils.py] ^[vllm_omni/engine/stage_pool.py]
