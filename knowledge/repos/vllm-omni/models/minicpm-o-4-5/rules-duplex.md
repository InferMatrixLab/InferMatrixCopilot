---
title: "MiniCPM-o 4.5 native duplex 规则"
created: 2026-09-04
updated: 2026-12-01
type: rule
tags: [vllm-omni, models, model-executor]
sources: ["PR #6318", "PR #6346", "PR #6404", "PR #6458", "PR #6619", "PR #6630", "PR #6678", "PR #6626", "PR #6767", "PR #6821", vllm_omni/deploy/minicpmo_4_5.yaml, vllm_omni/model_executor/models/minicpmo_4_5/minicpmo_4_5_omni_tts.py, vllm_omni/model_executor/stage_input_processors/minicpmo_4_5_omni.py, tests/model_executor/models/minicpmo_4_5/test_talker_batching.py, vllm_omni/deploy/minicpmo_4_5_2gpu.yaml, vllm_omni/deploy/minicpmo_4_5_3gpu.yaml, vllm_omni/deploy/minicpmo_4_5_8x4090.yaml, examples/online_serving/minicpmo/realtime_duplex_demo.py, vllm_omni/experimental/fullduplex/client.py, vllm_omni/model_executor/models/minicpmo_4_5/duplex/adapter.py, vllm_omni/model_executor/models/minicpmo_4_5/duplex/session.py, vllm_omni/model_executor/models/minicpmo_4_5/duplex/stage0.py, vllm_omni/entrypoints/duplex/realtime_input.py, vllm_omni/entrypoints/duplex/runtime_adapter.py, vllm_omni/entrypoints/duplex/runtime_bridge.py, vllm_omni/entrypoints/duplex/serving.py, vllm_omni/entrypoints/duplex/session_runner.py, vllm_omni/experimental/fullduplex/video_stacking.py, tests/config/test_config_factory.py, tests/engine/duplex/test_duplex_deploy_config.py, tests/e2e/online_serving/helpers/minicpmo_4_5_duplex.py, tests/e2e/online_serving/test_minicpmo_4_5_duplex_expansion.py, tests/entrypoints/openai_api/test_duplex_handler.py, tests/examples/test_minicpmo_realtime_duplex_simple_demo.py, "PR #6529", vllm_omni/entrypoints/duplex/protocol.py, vllm_omni/entrypoints/duplex/realtime_state.py, tests/entrypoints/openai/test_duplex_protocol.py, "PR #6799", "PR #7416", "PR #8462", "PR #8007", "PR #11293"]
confidence: high
---

# MiniCPM-o 4.5 native duplex 规则

## MCPMO-DUPLEX-TILE-1a — camera token 预算必须与真正 image processor 的 tile 一致

- 触发：修改 native duplex vision tile、first-append prompt reservation 或 processor lookup。
- 强制：从 Stage 0 实际 checkpoint 的 image-processor config 读取正整数
  `scale_resolution`，以平方作为 tile pixels；使用
  `ImageProcessingMixin.get_image_processor_dict(..., local_files_only=True)` 的查找顺序，
  nested `processor_config.json.image_processor` 优先，否则读取 `preprocessor_config.json`。
  不从受 `hf_overrides` 影响的 `hf_config.slice_config/image_size` 推断 processor tile。
- 强制：无可读 processor config、非法 side 或 bool 时保留 `None`，继续 sliced-count
  reservation；不访问网络补取。一个 append 的 vision token count 只计算一次，first-unit
  分支复用它；独立 audio budget 与公开 `duplex_scheduler_token_budget` 合同保持一致。
- 禁止：用 config.json 的较大 tile 缩减真实 processor 的 sliced token 预算；把 missing
  config 视为零 vision tokens；为相同 append 重复 decode base frame。
- 验收：processor/config tile 故意不一致、nested config 优先、非法/缺失本地配置、
  首 append 仅一次 base-frame decode 和 audio budget 不变；500×500 的已切片 pair 在
  processor side448/config side560 时仍保留264 tokens，而不是132。^[PR #8462]

## MCPMO-4b — native duplex session update 必须如实拒绝不可重建的上下文

- 触发：运行中更新 MiniCPM-o native duplex 的 `instructions`/native-mode。
- 强制：MiniCPM-o 的 changed `instructions` 由 runtime adapter 返回
  `instructions_update_unsupported`，不能 ACK 成 `session.updated`；serving 层也在 native context
  已锁时拒绝 changed instructions。`native_context_locked` 仅在真实 native append 成功后设置，
  buffered、deferred 或失败 append 不锁。若创建时已给出 `minicpmo45_native_duplex`，后续改变该值
  返回 `native_duplex_mode_update_unsupported`。共享 helper 保持“值改变即错误”的 adapter 边界一致；
  PersonaPlex 的对应 persona/voice 合同见 [PPLEX-1c](../personaplex/rules.md#pplex-1c-persona-与-voice-在-session-创建后不可变)。
- 若以后改为允许任何会影响 `prefill_slots` 或 first-append context-token reservation 的更新，必须先
  重算并验证派生 reservation，再 ACK 并原子提交；资源不足时不得留下部分 mutation。这是现有拒绝
  行为所保留的安全边界，不是本提交新增的可变配置能力。
- 禁止：在 Stage0 已用旧 context 初始化后 ACK 变更；buffer/defer/reject append 提前锁定；用 mode
  flip 绕过锁。
- 验收：覆盖 post-lock changed/unchanged instructions、短 buffer 后 update 再 commit与 mode flip；
  拒绝时不发 runtime `session.update` signal，而 commit 仍可 flush 已缓冲音频。重建
  first-append token/prefill reservation 后允许变更是 PR body
  提到的后续 GPU-validated 工作，非本提交已实现语义。 ^[PR #6318]

## MCPMO-4c — native duplex Talker 必须按 generate_chunk 预算终止

- 触发：修改 MiniCPM-o native duplex Talker 的 `generate_chunk`、codec EOS 或请求级音频状态。
- 强制：每个 native duplex 请求按一次 chunk 的 26 个采样管理状态；adapter 只在 duplex runtime config 将 Talker `min_tokens` 设为 0，保留 chat YAML 的 whole-utterance floor；turn 边界 `min_tokens=0`，中间 chunk `min_tokens=max_tokens=26`，已转发 25 帧后强制下一个采样为 EOS，仅把非 EOS code 交给 Code2Wav。
- 禁止：只依赖 YAML `max_tokens` 维持 turn 边界；改变 chat 的 whole-utterance Talker floor；在中间 chunk 永久屏蔽 EOS；把终止采样再次作为普通 codec frame 输出。
- 验收：覆盖 prefill 边界元数据、step 24/25 的 mask/force EOS、runtime Stage 1 `min_tokens=0`、chat sampling control、simplex 不误触发以及多请求 delta/finished 对齐。^[PR #6346] ^[PR #6619]

## MCPMO-4d — auto-response silence continuation 必须有硬性终止与所有权 fence

- 触发：修改 MiniCPM-o native duplex auto-response 的 silence continuation、`force_listen`、LISTEN 事件或 response close。
- 强制：auto-response 以 64 个 one-second continuation unit 为上限，普通 response 保持 8 个单位上限；前 63 个 auto payload 保持既有语义，第 64 个请求 `force_listen`。边界 LISTEN 不得再走 non-terminal auto reschedule，而必须结束当前 response 并保留 resumable Stage-0 request；模型忽略提示时，下一次 continuation 尝试不得 append，而发出 `response.listen` 与恰好一个 `response.done`。fallback 在跨 `send_json` await 前后必须同时验证 epoch 和 active response owner，防止 barge-in 打开的新 response 被旧 response 的终止路径关闭。
- 禁止：让 auto-response 因 `force_listen` 仅为 logit hint 而无限续跑；在已达边界后继续 append；清除 resumable request；或在 await 后未复核 session/response 所有权即结束 response。
- 验收：覆盖 64 次 append、最后一次 `force_listen`、第 65 次无 append 且仅一次 terminal protocol pair、边界 model LISTEN 的 terminal path，以及 LISTEN send 期间 barge-in/new epoch 不被 stale fallback 关闭。单元覆盖证明协议与 race fence；PR 的 H800 lifecycle run 混合了其他改动且有 `audio_clipped` artifact，不作为音频质量或性能证据。^[PR #6630]
- 已知边界：terminalization 保留 data-plane request，而 `active_response_id is None` 时不走 model-turn owner guard；同一 request/turn 的 late SPEAK 仍可能新建第二个 response。该 reviewer nit 在本提交中未修复，不能把“恰好一个 `response.done`”外推成后续迟到事件也被永久抑制；若补齐，需显式拒绝 bound 后的 late SPEAK 并覆盖回归。^[PR #6630]

## MCPMO-4e — shipping profile 必须共服 chat 与 native duplex

- 触发：修改任一 `minicpmo_4_5*.yaml`、duplex session placement 或 Stage 1 Talker 默认/运行时采样参数。
- 强制：所有 shipping profile 设置 `session_mode=duplex`；shipping profile 省略
  `active_stream_window`，默认 0 的 unlimited path 见 MCPMO-4j。PR #8007 合并的 default
  profile 将 `duplex_session.max_sessions` 与 Stage 0/1/2 `max_num_seqs` 提升至 16，
  2gpu/3gpu profile 仍为 4；8×4090 的 stage capacity 与 default session capacity 保持 1。
  replica overlay 从 base 继承这些字段。YAML 保留 chat 的 Stage 1 `min_tokens=50`，native
  duplex adapter 只在 session runtime config 覆盖为 0；AR stage 保留默认 async scheduler。
  default Talker 的 KV budget 为 4 GiB，因为 physical KV preemption 后的增量 full-attention
  replay 尚不支持，不能仅增加 admission 而忽略实际 KV 容量。^[PR #6767] ^[PR #7416] ^[PR #8007]
- 禁止：恢复独立 `minicpmo_4_5_duplex.yaml`；在 replica overlay 重复并漂移 session 配置；为 duplex 全局关闭 async scheduling；或把 runtime-only floor 写回 YAML 而改变 chat TTS。
- 验收：展开四份 base profile 及三个 replica overlay，断言全部 duplex-enabled、窗口与各 profile 的 session/stage capacity 正确；同一 server 分别验证 `/v1/realtime?duplex=1` 和 chat，前者 Stage 1 看到 `min_tokens=0`、后者仍看到 `50`。删除旧 overlay 是部署文件名迁移，外部显式引用必须同步更新。PR #6767 的 L20X concurrency=4 观察只证明该精确 profile/workload 的 first-packet admission，不构成通用吞吐、延迟或硬件保证。^[PR #6458] ^[PR #6619] ^[PR #6767]

- admission/expiry E2E probe 必须从实际启动的 deploy YAML 经
  `load_deploy_config(...).duplex_session.max_sessions` 取得 admission limit，不能保留
  硬编码容量或在 test helper 重做 YAML merge/default/validation；这样 base-config overlay
  与未声明 `duplex_session` 时的 server 语义保持一致。CPU 守卫至少覆盖 shipping base 的
  显式容量、未声明字段的 default，及一个从 base 继承容量的 overlay；live probe 再验证在
  该 limit 后收到 capacity error。^[PR #6678]

## MCPMO-4f — omni video frame 必须随其关闭的 audio unit 原子进入 Stage 0

- 触发：修改 MiniCPM-o Realtime duplex 的 camera/video append、Stage 0 streaming prefill、vision embedding，或视频 demo/client 的 audio-frame interleave。
- 强制：client 以累计 appended PCM 的 unit boundary 绑定 frame `k`：首个 unit 在约 `1030 ms`（`first_chunk_ms=1035` 对齐 160-sample hop 后），后续每 `1000 ms`；frame 只能附在**关闭 unit `k`**的 append，不能在早期 append 暂存或跨 append carry。视频短于音频时保持最后一帧，单张 still 同样重复。`stack_frames=2` 是 previous+current 的两张图；整个 append 的 `frame_list` 都属于它关闭的一个 unit，顺序为 `<unit>`、每张各自 `<image>` + 64 vision embeddings + `</image>`、再 audio。vision hidden states 在拼入 token embedding 前转为 token-embedding dtype。
- 拒绝：携 frame 但没有关闭 model unit 的 append 必须显式失败，且不推进 `audio_chunk_idx`；不能只丢帧后继续音频。Realtime wire 每 append 最多两张图，stacked composite 不改变一秒 audio cadence。视频 demo 同时传 `--input-wav` 和 `--input-video` 时，外部 WAV 覆盖视频 soundtrack 且决定 frame timeline/duration。
- 验收：覆盖 frame 0 不早于约 1030 ms、每个 frame `k` 绑定其 closing append、无跨 append carry、short/still hold-last、`[f0]`/`[f0,f1]`/`[f1,f2]` stacked 序列、双图 marker/128 embedding 布局、no-unit rejection 不推进 audio index、dtype 对齐，以及 silent video + external WAV。Daily-Omni pack-mode 测试只覆盖数据包装边界，不能替代 Realtime session 或 Stage 0 验证。^[PR #6404]

## MCPMO-4g — native duplex Stage 1 rollover 只重算 Talker context

- 触发：修改 native-duplex Talker 长上下文、`attention_type=sliding_recompute`、async-chunk
  prompt replacement、codec repetition penalty 或 receive-side request registration。
- 强制：sliding recompute 只由 Stage 1 Talker checkpoint/config 的显式
  `attention_type="sliding_recompute"` 启用；native duplex 本身不能覆盖 checkpoint policy。effective
  context limit 取正的 vLLM `max_model_len` 与 TTS `max_position_embeddings` 的较小值；每个新 condition
  必须声明正整数 `next_stage_generation_tokens=26`，fresh/sliding prompt 加 reserve 都不得越界。
- 强制：rollover 仅保留前一 condition、该段已确认且不含 EOS/非法值的至多 25 个 codec ids、当前
  condition；condition sequence 必须单调连续。replacement 在 scheduler thread 原子清空旧 output/KV
  prompt ownership、重建 block hashes 并回到 admission；model 以相同 sequence 验证/replay frozen
  embeddings，repetition penalty 只继承最近 16 个 codes。turn boundary 不得跨 turn recompute。
- 禁止：让 Stage 0 或非显式 Talker 进入 sliding window；从 placeholder/未确认 token 构造 rollover；
  累积全部 codec history；在 receiver thread 直接改 scheduler token counters；异常后跳过已消费 chunk
  继续运行。任一缺失 metadata、跳号、超长、EOS/非法 codec 或 prompt-length mismatch 必须记录为
  receive failure，并由 scheduler 将仍存活 request 置为 `FINISHED_ERROR`。
- 验收：覆盖 first condition、连续 rollover、same-condition replay、turn reset、limit/reserve 边界、
  confirmed-placeholder 裁剪、EOS/非法/跳号/缺 metadata 拒绝、latest-16 penalty 与 cleanup/ID reuse；
  scheduler 必须只处理当前 live request。目标合入的 CPU/unit tests 证明状态机与 fencing；PR 最终
  real-weight E2E 未全绿，不能据此声称音频质量、长会话稳定性或跨硬件支持。^[PR #6626]
- 已知边界：Stage 0 vision encode 失败虽返回 failed prefill 且不推进 `audio_chunk_idx`，但 `preprocess()` 仍可能 fallback 到原 input ids/embeddings；保留的 scheduler span/KV 或 `num_computed_tokens` 是否推进尚未 abort/rollback 证明。另一个 fast/malformed client 的 pending-frame queue 仍未封顶。两者都是未合入 follow-up，不得写成此 frame-binding 修复已解决。此前 NPUGraph / soft-interrupt 范围已从本 PR 移除。^[PR #6404]

## MCPMO-4h — response/playback history 必须由回答它的 input commit 所有

- 触发：native duplex response create/end、input commit、playback ACK、conversation item
  register/delete/truncate 或 auto-response terminal closure。
- 强制：pre-commit 对精确 `item_<response_id>` 的 ACK 预留当前 history position；active zero-audio ACK
  也创建不可见 placeholder。response 完成后的 ACK 在该 slot upsert/extend，未预留 stale ACK 仍返回 typed
  too-late error。partial snapshot 保留到 response inactive 且 playback fully committed；delete 清理
  placeholder、snapshot、marks/truncation state。explicit truncate 与 ACK truncate 施加 monotonic minimum
  cap，later ACK 不得恢复 text/audio。client final input commit 前 checkpoint ACK，commit 后再 ACK draining
  response-local playback；范围仅 MiniCPM native-duplex `ack_only`。
- 禁止：用 global last-assistant buffer 或在新 user item 后 append old assistant；让 later ACK 越过 hard cap；
  把此 ordering fix 外推为通用 realtime/reliability guarantee。
- 验收：zero-audio reserve、partial ACK→commit→response-end→later ACK 原位扩展、unreserved stale reject、
  delete cleanup、两种 truncate cap 与 checkpoint-before-commit 顺序均须覆盖。^[PR #6529] ^[PR #6821]

## MCPMO-4i — full_attention Talker 必须保留上下文直至容量溢出才 rollover

- 触发：修改 MiniCPM-o Talker `attention_type`、Stage 1 streaming session update、`meta.next_stage_prompt_len`、condition sequence metadata，或 shipping `minicpmo_4_5.yaml` 的默认 attention 策略。
- 强制：默认遵循 checkpoint 声明的 `full_attention`；在该模式下，只要「下一 condition + codec-generation reserve」仍落在由 runtime `max_model_len` 与 `tts_config.max_position_embeddings` 导出的有效上限内，就必须保留已累积的 Talker KV/history 并追加；仅在严格溢出时才重建受支持的 one-previous-condition 窗口，释放旧 KV/encoder 与 connector watermark，重置异步 replacement state，并让请求重新进入 admission。精确贴合上限时允许 append，之后继续累积直至下次溢出。显式 `sliding_recompute` 仍在每个 condition 边界重算；正整数 `meta.next_stage_prompt_len` 是 scheduler 的权威 placeholder 长度，合法 Talker condition 即使缺少 legacy `ids.prompt` 也必须先 append 真实 prompt 再推进 sequence/lifecycle。
- 禁止：把无条件 per-condition recompute 当作生产默认；硬编码 `4096` 当作有效上限；在未溢出时丢弃可保留的 Talker history；或把本路径写成已支持物理 KV preemption 后的增量 full-attention replay。
- 验收：覆盖 fit/exact-fit/overflow、producer-owned 与 receiver-owned sequencing 兼容、`next_stage_prompt_len` 驱动的 append，以及显式 `sliding_recompute` 仍按边界重算；不得用 capacity-triggered rollover 的通过外推为已修复无关 perf 回归。^[PR #6799]

## MCPMO-4j — shipping profile 不得再写入正的 active_stream_window

- 触发：修改四份 `minicpmo_4_5*.yaml` 的 `active_stream_window`，或 `ChunkTransferAdapter` 的有界 `_promote_active_streams` 路径。
- 强制：这些 profile 省略该键，使默认 `0` 关闭 limiter，adapter 留在 unlimited path。配置测试断言 `active_stream_window == 0`，而不是 `== max_sessions`。8×4090 的并发上限仍由 stage `max_num_seqs=1` 承担，不靠窗口 1。
- 禁止：为恢复 first-packet 并发把正窗口写回这四份 profile；把窗口等于 session capacity 的旧断言写回测试。任何正值都会离开 unlimited path。
- 验收：四份 base profile 展开后窗口为 0，且默认 serve 不进入 K-bounded promote。^[PR #7416]

## MCPMO-4k Resident interruption

- 触发：在包含 [#11293 合入提交](https://github.com/vllm-project/vllm-omni/commit/3edf4f64367e0729443b7a1e3d9537e2877da013)
  的 runtime 修改 MiniCPM-o native automatic response 的 `response.cancel`、
  `output_audio_buffer.clear` 或显式/音频重叠触发的 barge-in。
- 强制：自动回复支持 resumable request、已有 resident Stage 0 request 且模型提供中断控制时，
  停止旧回复，按输入队列顺序提交 turn-end/forced-listen 控制，保留 request、epoch、有效 Thinker 上下文及未提交的 PCM；#12023 起依 MCPMO-4l 可移除未听 KV 尾部。
  按 response ID/model turn 抑制旧输出，不把整条 epoch 判为 stale。已 drain
  的 output clear 通常只回 ACK；在 #12023 及后续兼容版本中，最近回复仍有 hard-truncate cutoff
  且存在可回滚尾部时，即使已 drain，也回 ACK 并提交 resident 中断控制。无 active work 或
  response ID 不匹配时遵循原取消 guard；上述特例见 MCPMO-4l。
- 禁止：把 `input_audio_buffer.clear` 混成 response cancel，或把 `input.cancel` 当作保留 KV 的操作。
  `input_audio_buffer.clear` 单独丢弃未提交 PCM；显式 `input.cancel` 与有资格但提交中断控制失败的
  会话走 destructive cancel。手动回复及不支持 resumable request 的路径不应用 resident 保留逻辑。
- 验收：覆盖中断控制与前后 input append 的顺序、同 request/epoch 上的旧回复抑制与新回复、
  partial PCM 保留、drained clear ACK，以及控制提交失败后的 destructive fallback。
  参考[协议分流](https://github.com/vllm-project/vllm-omni/blob/3edf4f64367e0729443b7a1e3d9537e2877da013/vllm_omni/engine/duplex/session/runner.py#L2784-L2823)、
  [resident 条件](https://github.com/vllm-project/vllm-omni/blob/3edf4f64367e0729443b7a1e3d9537e2877da013/vllm_omni/engine/duplex/session/runner.py#L2990-L3025)、
  [回退](https://github.com/vllm-project/vllm-omni/blob/3edf4f64367e0729443b7a1e3d9537e2877da013/vllm_omni/engine/duplex/session/runner.py#L1091-L1099)
  与[CPU 场景测试](https://github.com/vllm-project/vllm-omni/blob/3edf4f64367e0729443b7a1e3d9537e2877da013/tests/engine/duplex/test_resident_interruption.py#L154-L222)。^[PR #11293]

## MCPMO-4l — 播放感知回滚按完整单元移除未听尾部

- 触发：包含 [#12023 合入提交](https://github.com/vllm-project/vllm-omni/commit/eda43c0bdbb12ea562d399e6c113f176a86851a0) 的 MiniCPM-o 4.5 native duplex 中，自动回复可恢复、已持有 resident Stage 0 request、模型支持有序中断控制且会话输出音频。可以同时输入音频和视觉；不适用于 Thinker-only，也不能推广到其他适配器。
- 强制：`ModelChannel` 依据分单元账本计算 `rollback_after_seq`。首次播放 ACK 前，已发出的 PCM 算作已听；之后，音频起点严格小于有效播放游标即保留整个单元，不在单元内裁切。最近回复的 hard-truncate cutoff 优先于后到的 ACK，播放检查仍按所属 turn；不能用新 turn 的游标重判已完成旧 turn。此前的中断边界与窗口压缩保护的是保留前缀，不是修改播放游标。窗口驱逐与 worker reanchor 要保留仍可回滚单元的调度和采样检查点，不能以被驱逐后首个驻留单元的历史代替。
- 强制：物理回滚仅适用于允许重放的窗口；内部标记 `session_window_replay=false` 跳过尾部回滚，但不跳过中断控制。有效回滚计划优先原地截断 KV 尾部并复用前缀，不能原地截断时才替换 prompt；没有适用计划时仍走普通 resident 中断。替换可用缓存 embedding 重建前缀并撤销已折入 context 的未听输出。丢弃未听 synthetic silence 单元及其生成历史，恢复回滚边界前的采样历史；仍在窗口内的真实用户输入用缓存的 Stage 0 纯输入 embedding 重放并闭合 LISTEN，不重跑媒体 encoder。缺失计划所需输入或采样历史仅失败当前请求；中断控制提交失败走独立的 destructive fallback。成功中断保留 request 和 epoch，不等于保留全部旧 KV。
- 配置：`silence_continuation_max_lead_units` 省略时，首条 ACK 前不限、之后会话内默认 2；正整数立即生效，`0` 或 `false` 禁用。只在 `response.done` 回 ACK 的客户端不要使用自适应上限。
- 验收：检查分单元 ACK、hard truncate 后 cleared/drained 特例、跨驱逐回滚、真实输入重放与 synthetic silence 丢弃、采样/调度/worker KV 的一致性。连续无中断的性能回放不能代替这些覆盖。见[固定版本设计](https://github.com/vllm-project/vllm-omni/blob/eda43c0bdbb12ea562d399e6c113f176a86851a0/docs/design/fullduplex.md#L1069-L1136)、[账本](https://github.com/vllm-project/vllm-omni/blob/eda43c0bdbb12ea562d399e6c113f176a86851a0/vllm_omni/engine/duplex/session/model_channel.py#L2914-L2987)、[清除分支](https://github.com/vllm-project/vllm-omni/blob/eda43c0bdbb12ea562d399e6c113f176a86851a0/vllm_omni/engine/duplex/session/runner.py#L3313-L3371)及[API 配置](https://github.com/vllm-project/vllm-omni/blob/eda43c0bdbb12ea562d399e6c113f176a86851a0/docs/serving/realtime_duplex_api.md#L1394-L1410)。^[PR #12023]
