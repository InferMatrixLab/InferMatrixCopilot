---
title: "MOSS-TTS 规则"
created: 2026-09-02
updated: 2026-12-06
type: rule
tags: [vllm-omni, models, model-executor]
sources: ["PR #5635", "PR #6908", vllm_omni/model_executor/models/moss_tts/modeling_moss_tts_codec.py, vllm_omni/model_executor/models/moss_tts/audio_tokenizer.py, "PR #6241", "vllm_omni/model_executor/models/moss_tts/modeling_moss_tts_local.py", "vllm_omni/model_executor/models/moss_tts/modeling_moss_tts_local_depth.py", "vllm_omni/model_executor/models/moss_tts/modeling_moss_tts_talker.py", "PR #6543", "PR #4982", vllm_omni/entrypoints/openai/tts_adapters/moss_tts.py, vllm_omni/entrypoints/openai/serving_speech.py, vllm_omni/model_executor/models/moss_tts/reference_encoder.py, vllm_omni/model_executor/models/moss_tts_nano/modeling_moss_tts_nano.py, tests/entrypoints/openai_api/test_tts_adapter.py, tests/entrypoints/openai_api/test_serving_speech.py, tests/model_executor/models/moss_tts/test_reference_encoder.py, "PR #7885", "PR #8463", "PR #8447", "PR #9905"]
confidence: high
---

# MOSS-TTS 规则

只有 `MOSSTTS-数字字母` 是可审计规则 ID。

## Direct 代码快速入口

| PR 描述信号 | 规则 | 第一批源码 |
|---|---|---|
| codec v1/v2、`number_channels`、missing weights | `MOSSTTS-1a` | `modeling_moss_tts_codec.py::MossTTSCodecDecoder._build_codec` → Stage-1 weight loader |
| codec-v2 NPU RoPE、`npu_rotary_mul`、GPT-J pairs | `MOSSTTS-1b` | `audio_tokenizer_v2.py::apply_rope` |
| `_ProjectedTransformer`、`in_proj`/`out_proj`、Identity | `MOSSTTS-1a` | `audio_tokenizer.py::_ProjectedTransformer` → codec checkpoint parameter names |
| online request `seed`、adapter additional information、Nano/Local/Delay/Realtime reproducibility | `MOSSTTS-3a` | `tts_adapters/moss_tts.py::_MossTTSAdapterBase.build` → variant model seed/RNG consumer |
| Nano checkpoint 名称、Hub 改名或 consumer-device 示例 | `MOSSTTS-3b` | Hub 模型元数据 → `moss_tts_nano/pipeline.py` → `deploy/moss_tts_nano.yaml` |
| reference audio cache、single-flight、micro-batch、TTSD 两 speaker | `MOSSTTS-4a` | `reference_encoder.py::MossReferenceEncoder` → `serving_speech.py::_encode_moss_references` |

## MOSSTTS-1a — codec 代际与 module topology 必须由 checkpoint 原始结构决定

- 触发：MOSS Stage-1 codec config 解析、v1/v2 类选择、vendored tokenizer module 或
  checkpoint missing/shape-mismatch validation。
- 强制：先用 `MossAudioTokenizerV2Config.get_config_dict(codec_path)` 读取 raw config；只有
  raw `number_channels >= 2` 才尝试 v2 config/model。字段缺失按 `1` 判为 v1，直接使用
  `MossAudioTokenizerConfig`/`MossAudioTokenizerModel`，不能让两代共享的 `model_type` 或 v2
  config 的默认双通道值替 checkpoint 决定代际。
- 强制：v2 config/model 构造失败时记录异常并显式回退 v1；raw config 读取本身在选择前完成，
  其失败不得伪装成某一代成功。`_ProjectedTransformer` 的 `in_proj` 仅在
  `input_dimension != d_model` 时为无 bias `Linear`，否则为 `Identity`；`out_proj` 对
  `output_dimension != d_model` 使用同一规则。module topology 与 checkpoint parameter 集必须一致。
- 禁止：总是先实例化 v2 来“探测”版本；用偶然通过的 frame-rate validation 证明类正确；
  dimensions 相等时额外创建 checkpoint 不含的 learned projection，或无条件用 Identity
  丢掉 dimensions 不等时的权重。
- 验收：覆盖 raw config 字段缺失/单通道/v2 双通道、v2 构造失败回退、equal/unequal input
  与 output dimensions，并断言 model class、projection 类型、参数名、weight completeness 和
  forward shape。PR 只提供 Ascend NPU 手工 load/audio 验证，未新增这些自动化回归。 ^[PR #5635]

共享 loader 的 dtype/config 最小读取合同见
[Model Executor rules](../../components/model-executor/rules.md)。

## MOSSTTS-1b — codec-v2 NPU RoPE 必须显式往返 GPT-J 与 NeoX pairs

- 触发：codec-v2 `apply_rope`、time-before-heads broadcast、NPU kernel 或 RoPE table 变更。
- 强制：保留 GPT-J interleaved pairs。NPU 从 `freqs*ts` 建 `cos_d2`/`sin_d2`、duplicate halves至 NeoX width，将 q/k 经 view-transpose-reshape-contiguous 变为 NeoX，分别 lazy-import `torch_npu.npu_rotary_mul`，再 inverse-permute 为 contiguous GPT-J；保持 time-before-heads shape/broadcast。non-NPU 保持 eager FP32 GPT-J；NPU import/kernel failure fail closed，无 recoverable fallback。
- 禁止：直接给 kernel interleaved/noncontiguous input、改 pairing、只转 q/k 一侧，或改变 CPU/GPU path。
- 验收：真实 NPU parity 与 non-NPU fallback 不变；target 无自动测试，只有作者 910B2C 观察，不能外推质量/性能。^[PR #6908]

## MOSSTTS-2a — Local talker 异步输出必须保持固定 shape 和 prefill 边界

- 触发：修改 MOSS-TTS Local talker 的 `make_omni_output`、`compute_logits`、`preprocess`、async chunk 或 CUDA Graph/async schedule。
- 强制：只有在每个 request row 保持固定 shape 且状态更新可在 eager 阶段完成时启用 `use_async_omni_output`；`make_omni_output` 必须按原 batch 顺序保留每个 request 的 code row，包括全 `audio_pad_token_id` 的 stop row，并逐行生成 `_batch_should_continue`，再由 CPU 侧 `talker2codec_raw_async_chunk` 过滤全 pad row。`_omni_is_prefill` 为真时即使 span 只有一个 token 也必须走 embedding prefill，不生成 MTP/audio 输入，并保持 `ref_offset` 与 audio state 的既有更新语义。
- 禁止：在 GPU 上使用 `codes[should_continue]` 或其他会发现动态输出 shape 的 boolean indexing；在模型侧提前丢弃全 pad row；仅凭 `span_len` 判断单 token prefill；或在 async output 模式下延迟仍会被下一步覆盖的模型状态更新。
- 验收：mixed batch 同时覆盖有效 row 与 stop row，断言 row 数、shape、原 batch 对齐和 `_batch_should_continue` 值，并确认下游只过滤全 pad row；单 token prefill 断言 embedding 结果、无 `mtp_inputs` 且不推进 audio generation；async output/graph 路径验证不存在 host 动态 shape discovery，状态与输出均可正确交付。 ^[PR #6241]

## MOSSTTS-2b — Local sampler 与 Depth RoPE cache 必须保持直接路径及数值边界

- 触发：修改 MOSS-TTS Local 的 `_sample_token`、Local Depth attention RoPE、`torch.compile`/CUDA Graph capture，或为这些优化增加运行时开关。
- 强制：在 `_run_prefix` 编译或 talker capture 前，为每个 Local Depth attention 预先构造位置 `0..n_vq-1` 的非持久 RoPE cache（当前 Local v1.5 为 `0..11`），执行时只切片并让较短序列复用既有 allocation；compact top-k 必须在保留的 sorted candidates 上完成 nucleus filtering、softmax 和 multinomial，再将 compact index 映射回原始词表。
- 禁止：在每个 depth step 内重复执行 `arange`/`einsum`/`cos`/`sin`，在 captured body 中构造或替换 cache，或用环境变量把这些直接实现伪装成可选路径；不得声称 compact sampler 与宽度 1024 的 multinomial 在 seed 或 bit 上等价，也不得忽略 top-k 边界 ties 的有限精度差异。
- 验收：RoPE 测试与参考公式数值一致，较短 slice 保持 cache storage；capture 前确认完整 cache 已物化且执行体只使用切片。采样测试断言结果属于 retained top-k、极小 `top_p` 选择 argmax，并在无 ties 时核对分布语义；质量或回归记录必须明确 compact width 改变 RNG 映射后的非 seed/bit-equivalence 边界。 ^[PR #6241]

## MOSSTTS-3a — 请求 seed 先在 adapter 构造 additional information，再判定模型 consumer

- 触发：修改 MOSS-TTS OpenAI adapter、speech request seed propagation、`additional_information`，
  或宣称任一 MOSS 变体的 request-seed 可复现性。
- 强制：`_MossTTSAdapterBase.build()` 在 shared speech path 将 request seed 写入
  `SamplingParams` 之前，优先把显式 `request.seed`（包括 `0`）写为 `tts_params["seed"]`；
  request 未提供 seed 时才回退 stage-0 sampling default。分别追踪 consumer：Nano 从该
  additional information 读取 seed；Local 经 `tts_local_seed` 和逐请求 generator；Delay 和
  Realtime 需要各自的 request-scoped RNG/generator plumbing 才能获得模型侧效果。
- 禁止：用 truthiness 丢弃 `seed=0`；把 adapter 的 shared contract test 当作 full-family
  end-to-end reproducibility 证据；把 Local 的既有路径说成此 adapter 修复；或忽略 Nano 以
  global torch RNG 在并发请求间互相重置的限制。
- 验收：对 `MossTTSAdapter` 与 `MossTTSNanoAdapter` 都覆盖 `seed=0`、非零 request seed
  覆盖 stage default，且 request 缺省时回退 default；模型级结论分别验证 consumer。Nano 的
  当前只支持串行：`moss_tts_nano.yaml` 设 `max_num_seqs: 1`，模型构造时拒绝其他值。
  早期 `max_num_seqs: 4` 不是当前配置。若未来支持并发，需另证远端进程级状态安全与异 seed 隔离。
  ^[PR #6543] ^[PR #9905]

## MOSSTTS-3b — Nano checkpoint 名称以 Hub 解析为准

- 触发：Nano 的 HF checkpoint ID、示例命令或模型名不一致。
- 证据边界：2026-12-06 查询 Hugging Face Models API，`OpenMOSS-Team/MOSS-TTS-Nano` 与
  `OpenMOSS-Team/MOSS-TTS-Nano-100M` 均解析到公开的 `OpenMOSS-Team/MOSS-TTS-Nano-100M`，
  当时两者的 commit 均为 `06763950eac213fec40672af7aed85b025716a59`。见 [旧名称 API](https://huggingface.co/api/models/OpenMOSS-Team/MOSS-TTS-Nano)、
  [当前名称 API](https://huggingface.co/api/models/OpenMOSS-Team/MOSS-TTS-Nano-100M) 与
  [固定 checkpoint](https://huggingface.co/OpenMOSS-Team/MOSS-TTS-Nano-100M/tree/06763950eac213fec40672af7aed85b025716a59)。
- 审查：仓内 grep 只能说明示例使用哪个拼写，不能证明 Hub ID 不存在或权重不同。针对未固定
  的模型名重新确认 Hub 解析结果；网络、权限或 revision 不明时标为未验证，不把拼写差异
  单独升级成 blocker。不要把仓名相同视作任意 revision 等价。
- 验收：Hub 一致性只回答 artifact identity，不证明下载后推理通过。部署、请求中的 served
  model 名称、硬件/显存与文档引用的 recipe 是否落在同一 PR head 需要各自核对。
  当前 upstream `6793dedca` 的 Nano launcher 使用旧拼写；pipeline 明确指定 `moss_tts_nano.yaml`。

## MOSSTTS-4a — reference encoder 必须保持内容、slot 与 flight identity

- 触发：修改 MOSS `reference_encoder.py`、reference-audio speaker/code cache、
  `serving_speech.py` 的 MOSS reference handoff，或 reference preprocessing/batching。
- 强制：server 只惰性构造一个 `MossReferenceEncoder`；在 model package 从 processor 推导
  `n_vq` 和 working sample rate，Local reference encode 固定为 24 kHz，而不是其 48 kHz
  output rate。anonymous clip 必须 resolve 后才选 speaker-code cache key，优先使用 resolved
  waveform artifact key、缺失时回退 resolve identity，并以 MOSS variant 与 `n_vq` namespace。
  cache 内只在 code 值可容纳时 compact 为 int32；每个 caller 都得到不 alias cache 的独立 int64
  tensor。
- 强制：named key 只能是 normalized uploaded `voice_name` 加 positive `created_at`，并且只用于
  该 uploaded voice 自己的 reference；placeholder/unregistered/inline voice 必须 content-addressed。
  TTSD 的 slot 0 才可用 named key，slot 1 必须 anonymous；`ref_audio_cache_key` 与
  `ref_audio_2_cache_key` 必须按 slot 保存，不能按 concurrent completion order 保存。
- 强制：同一 cold reference 的 concurrent miss 必须 join 一个 shielded flight；flight slot 只能由
  task completion callback 以 identity guard 回收，不能因 creator waiter cancel/return 而撤销。
  cold encode 在有界 coalescing window/max batch 内合批；每 clip prep failure 独立，batch forward
  failure 必须回退为逐项 encode，不能让一个坏 clip poison 同批请求。
- 禁止：两个 TTSD reference 都按 request voice key；将 raw locator 当成跨 locator content
  identity；cache key 与 flight key 对 voice case 使用不同 normalization；向 caller 返回 cache
  storage；串行 encode TTSD 两 reference；或在 creator exit 时 cleanup flight。
- 验收：CPU tests 覆盖相同 content 的不同 locator 只 encode 一次、re-upload 的 `created_at` 只
  invalidate named voice、default/inline voice 不 collide、caller mutation 不改 cache，以及 out-of-
  range code 保持 int64。并发 tests 覆盖同 ref 只 resolve/encode 一次、creator cancellation 后
  later waiter 仍 join 已有 flight、distinct refs 在 bounded batch 内执行、prep failure 与 batch
  fallback 只影响失败 clip。TTSD test 必须用 uploaded voice 加不同双 reference，断言 codes 不同、
  两个 cache salt 保持 slot order，并证明二者进入同一 batch window。PR 的 A/B 只支持此
  preprocessing 的 content-addressed/single-flight/micro-batch/TTSD pair-encode 性能结论；同路径
  warm-hit parity 属于既有 speaker cache，不能归因于本规则。^[PR #4982]

## MOSSTTS-4b — reference waveform LRU 必须缓存自有 float32 数组并释放完成批次

- 触发：修改 `serving_speech` 的 `_ref_audio_resolve_cache`、`_finalize_fetched_ref_audio`、MOSS reference-encoder 数组/list 解析器，或 idle drainer 对完成 batch 的持有。
- 强制：共享 resolve LRU 只存 owned、C-contiguous `float32` 数组，容量按 `nbytes` 记账；finalize 必须 `copy=True` 切断对更大 decode 缓冲的 view。list 接口仅在调用边界临时 `.tolist()`，不得保留第二份 list 缓存。server-side encoder 走 array resolver；tensor 构造仍 copy，隔离缓存数组。drainer 在 `finally` 中丢弃已完成的 `first`/`jobs` 引用后再等待下一项。
- 禁止：把 `list[float]` 作为长期缓存存储；让完成 batch 在等下一队列项时继续持有；调用方原地 mutate 缓存数组。
- 验收：覆盖数组所有权、list 兼容路径、cache hit 不保留第二 list，以及 completed-batch 生命周期释放。^[PR #7885]


## MOSS-REF-BACKEND-1a — reference attention 必须按平台保持 kernel keyword 与返回合同

- 触发：修改 MOSS reference encoder 的 local-window varlen attention 或 ROCm backend dispatch。
- 强制：NVIDIA 使用 vLLM FlashAttention 并传 fa_version；ROCm 优先 AITER、仅 ImportError 时回退 upstream flash_attn，均不传 NVIDIA 专有 fa_version。AITER 且 grad enabled 且 Q/K/V 任一 requires_grad 时请求 return_lse=True；统一解包 tuple 的 attention tensor。
- 禁止：在 ROCm 无条件导入 NVIDIA extension；把 AITER 的 LSE keyword 传给 upstream fallback；在 inference/graph path 额外分配 LSE，或改变 causal window 与 padded-query mask。
- 验收：覆盖 NVIDIA、AITER grad/inference 和 upstream fallback 的调用参数/返回类型；两种 FA version 的窗口 SDPA parity、padded-row zeroing 与 valid causal prefix 不受未来 padding 污染都必须保持。^[PR #8463]


## MOSS-REF-TEST-1a — Unix socket 测试必须使用短路径并按 fixture 生命周期释放

- 触发：MOSS shared reference encoder 测试创建 ref-encoder.sock，或修改共享目录 fixture。
- 强制：为 socket 使用独立短 TemporaryDirectory(prefix="moss-ref-")，与 pytest 嵌套 tmp_path_factory 路径脱钩；fixture 在 context 内 yield，使目录覆盖 client/host 使用期；保留跨 encoder single-flight 与相同 artifact/key/音频断言。
- 禁止：把 socket 放到可能超过 AF_UNIX 限制的深层 pytest 目录；仅缩短路径就削弱共享/cleanup 断言，或把测试修复宣称为 production 行为变化。
- 验收：在深层 pytest base dir 的 CPU/ROCm lane 跑 test_shared_reference_encoder.py 与 test_inline_reference_shared_across_encoders，确认无 AF_UNIX path too long 且原断言成立。^[PR #8447]
