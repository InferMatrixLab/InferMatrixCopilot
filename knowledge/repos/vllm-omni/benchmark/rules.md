---
title: "vLLM-Omni Benchmark 规则"
created: 2026-09-05
updated: 2026-12-27
type: rule
tags: [vllm-omni, benchmark]
sources: ["PR #7648", "PR #6817", tests/dfx/perf/scripts/run_benchmark.py, tests/benchmarks/test_omniinteract.py, "PR #7130", "PR #7259", "PR #7624", "PR #7504", "PR #8107", "PR #7312", "PR #6538", "PR #8770", "PR #8645", "tests/dfx/conftest.py", "tests/dfx/perf/tests/test_runner_metadata.py"]
confidence: high
---

# vLLM-Omni Benchmark 规则

只有 `BENCH-数字字母` 是可审计规则 ID。证据口径和远端 scope lock 见
[evidence gate](guides/evidence-gate.md)；模型专有的 MiniCPM-o 行为见
[MiniCPM-o 4.5 rules](../models/minicpm-o-4-5/rules.md)。

## Direct 代码快速入口

| 场景 | 核查入口 |
|---|---|
| 请求并发、吞吐、TTFT | `vllm_omni/benchmarks/` 与 `benchmarks/` 的调用端。记录采样区间和实际完成请求数。 |
| 双工评测 | 对照 [评测规则](rules-duplexeval-judge.md)，区分服务事件、客户端时钟与判分口径。 |
| DFX perf JSON、dataset_name 或参数化 | BENCH-1h，`tests/dfx/conftest.py::load_benchmark_configs` → `tests/dfx/perf/scripts/run_benchmark.py` |
| 性能回归 | [基准测试索引](_index.md) 中的环境、输入集、硬件和基线须可比。 |

## BENCH-1a — perf JSON 的显式 warmup 覆盖必须保留零值

- 触发：新增或修改 `tests/dfx/perf/tests` 的 perf JSON，或修改它传给 benchmark client 的
  warmup 解析。
- 强制：仅在字段缺失时使用 runner 默认值；显式的非负整数（包括 `0`）原样传递到
  client。将测量目标标为冷请求时，在 JSON 明示 `num_warmups: 0`，而不是依赖并发数或
  truthiness 推导。
- 禁止：用 `value or default`、`max(default, value)` 或类似逻辑把显式零值改成默认
  warmup 数。
- 验收：metadata/unit test 同时断言字段缺失得到默认值、`num_warmups: 0` 仍为零，且负数、
  bool 或非整数被拒绝。 ^[PR #6817]

## BENCH-1b — realtime workload 的完成、artifact 与质量资格分层

- 触发：runner 为 realtime/OmniInteract 一类 workload 增加 PASS/FAIL 断言或汇总字段。
- 强制：先断言计划请求全部完成，再断言 workload 汇总的 total、success、failed 与计划
  一致以及必需 artifacts 完整；把 official manifest eligibility 作为单独报告的质量信号。
  LISTEN-only 合法路径可以没有 response audio 或 transcript chunk。
- 禁止：用 manifest eligibility、非空 WAV 帧数、或是否有回应音频替代 transport/lifecycle
  成功；也不能在 artifact 缺失或 request 失败时继续产出性能结果。
- 验收：完整 lifecycle/artifact fixture 通过；缺 summary、请求计数不符、失败请求或
  `artifacts_complete=false` 的 fixture 必须失败；clipped/cancelled 等不合资格输出仍能被
  报告为本地 lifecycle 成功。 ^[PR #6817]

## BENCH-1c — checked-in 外部 benchmark workload 必须可复现

- 触发：把 Hub dataset 或媒体 archive 写入 checked-in 本地 perf JSON。
- 强制：使用 `org/repo@immutable-revision` 形式的 dataset 标识，固定 subset、请求顺序和
  输出目录；filesystem fallback 同时支持 plain `org/repo` 与带 revision 的路径。
- 禁止：让已提交的性能 workload 跟随 Hub 默认分支，或只测试不带 revision 的 fallback。
- 验收：配置中的 dataset 标识含 revision；fallback unit coverage 覆盖 plain 与 revision
  两种输入；每个固定 subset 的 case 数、并发与 warmup 设置可由 JSON 直接审计。 ^[PR #6817]

## BENCH-1d — omni bench 共享 session 必须有界 per-request total timeout

- 触发：修改 `vllm bench serve` / `benchmarks/patch` 的 `aiohttp.ClientSession`、`--omni-request-timeout-s` 或请求失败记账。
- 强制：默认 per-request `ClientTimeout.total` 为 900s；显式正值覆盖默认；`<= 0` 才恢复 legacy 6h。超时必须经既有 request-func 记为 `failed`，使挂起的 server 结束 run 并写出结果 JSON，而不是占满 concurrency slot。
- 禁止：把 6h 当默认“无超时”；只改打印文案不改 session timeout；用 warmup 成功推断测量请求不会 hang。
- 验收：默认/显式/`<=0` 三态与 session `timeout.total`；对 accept-then-silence 的假 server 断言 `success is False` 且 run 在 deadline 内返回。^[PR #7130]

## BENCH-1e — `/v1/videos` 轮询预算可配置，失败请求必须计入进度与报告

- 触发：修改 diffusion serving benchmark 的 video job POST/poll/cleanup、`--video-job-timeout` 或失败汇总。
- 强制：轮询 deadline 来自 per-request `video_job_timeout`（默认 900s，可 CLI 加大），从 job 创建后起算含排队；仅当 status 仍非 `completed`/`failed` 且超时才判失败。progress/latency 在 cleanup 路径更新，使失败请求也推进进度条；报告打印失败数与样例错误，JSON 写入全部 `request_errors`。
- 禁止：硬编码 600s 后删除仍可能完成的 job；成功路径才 `pbar.update`；只报告成功计数而隐藏失败原因。
- 验收：覆盖默认/加大 timeout、deadline 时已 `completed` 仍取回、混合成功/失败时进度与 `failed_requests`/`request_errors` 一致。^[PR #7259]

## BENCH-1f — realtime 优化复测必须绑定实际加载源码并量化控制漂移

- 触发：修复或 rebase 后重新判断 realtime chunk latency/RTF 是否回归，尤其差值接近噪声时。
- 强制：每个 arm 用独立服务启动并核对实际模块路径、head、依赖和模型 revision；固定
  workload、GPU 拓扑、compile/graph、优化开关及 instrumentation。用 baseline→candidate→
  baseline 控制漂移，逐 arm 独立 warmup，明确 steady chunk 索引条件、样本数与 RTF 的 FPS。
- 禁止：仅设置 PYTHONPATH 就假设从目标 checkout 加载；混用不同 warmup 截断或 FPS 的
  指标；把小于控制漂移的差异称为确定改善/回归；把单次视频哈希相等当作 compiled bitwise
  determinism 或 eager 数值等价证明。
- 验收：产物能追溯各 arm 的真实 source/config/environment，报告候选差值和控制漂移；
  稳态统计可从相同筛选重算，正确性另由对应 parity 测试支持。 ^[PR #7648]

## BENCH-1f2 — benchmark 结果必须始终导出样本计数，包括零

- 触发：修改 `benchmarks/patch` 的 result dict，或 DFX 对 `num_tpot_samples` 等计数字段的读取。
- 强制：`calculate_metrics()` 已经产出的 `num_ttft_samples`、`num_tpot_samples`、`num_itl_samples`、`num_audio_ttfp_samples`、`num_audio_rtf_samples` 必须写入结果，包括 0，且与 percentile 是否被选中无关。JSON 往返后字段仍在。缺键是 `None`，不是 0；DFX 在 finite `mean_tpot_ms` 下仍会因 `isinstance(None, int)` 失败。
- 禁止：只在选中 TPOT/ITL percentile 时写出计数；用均值存在代替样本数字段；改 DFX 判定去迁就缺字段的 JSON。
- 验收：真实聚合加 JSON round-trip，分别覆盖 measured/unmeasured TPOT 与选中/未选中 percentile；省略 `num_tpot_samples` 而保留 finite mean 的结果必须被 baseline 拒绝。^[PR #7624]

## BENCH-1g — duplex/eval 媒体解码必须用捆绑 PyAV，不得依赖 host ffmpeg

- 触发：修改 `omni-duplex-eval` 或同类 benchmark 的视频时长、帧抽取、音频 PCM 解码，或重新引入 `ffmpeg`/`ffprobe` subprocess。
- 强制：媒体路径经 PyAV（`av`）打开/seek/decode/resample；结果不得依赖主机安装的 ffmpeg 版本。帧抽取语义对齐“首个 PTS ≥ 目标时刻”；非 WAV 音频经 `AudioResampler` 并在循环后 `resample(None)` flush 尾部样本。
- 禁止：`subprocess` 调用 host `ffmpeg`/`ffprobe` 作为默认路径；把“本机 ffmpeg 能跑”当作可复现证据；在已知会挂起的旧 HEVC decoder 上无超时地阻塞 generate 阶段。
- 验收：覆盖 duration/JPEG/PCM 合同与失败 raise；至少用曾触发 host ffmpeg 4.4.2 挂起的样本证明不再无限忙等。^[PR #7504]

## BENCH-1h — DFX perf 统一入口必须在参数化前拒绝旧 schema

- 触发：修改 Buildkite perf 命令、`--test-config-file`、JSON 或 pytest 参数化流程。
- 强制：`a42ea47c` 使用 `tests/dfx/perf/scripts/run_benchmark.py`。显式传入路径时只加载该文件，省略时合并 `tests/dfx/perf/tests/*.json`。两条路径都经 `tests/dfx/conftest.py::load_benchmark_configs`，只要任一 `benchmark_params` 字典有 `dataset` 却无 `dataset_name`，就要在参数化前抛出 `ValueError`，报告文件和 case。pytest `-m` 在加载后筛选，不能跳过坏配置。^[tests/dfx/conftest.py] ^[tests/dfx/perf/scripts/run_benchmark.py]
- 禁止：用旧版双 runner 分流、静默过滤，或把通过旧格式检查视为完整 schema 验证。`load_configs` 只负责原始 JSON 解析。
- 验收：显式文件与目录中残留旧 case 都要失败。逐一核对 CUDA、NPU、AMD 的调用、选择器、`BENCHMARK_DIR` 与 artifact 路径，检查实际收集数量。历史 HunyuanVideo 迁移见 PR #8107，当前回归见 `test_runner_metadata.py`。阈值规则见 [OMNI-CI-3a](../ci/rules.md)。^[PR #8107] ^[tests/dfx/perf/tests/test_runner_metadata.py]

## BENCH-1i — startup 与 raw-load 数字必须保持测量边界并拒绝残缺样本

- 触发：修改 MammothModa2 startup/storage benchmark、stage log parser 或 raw safetensors loading诊断。
- 强制：分别报告import、Omni构建、first/subsequent generate与process→first image；保存实际
  script hash、source/config/依赖、线程/cgroup、cache条件与每次fresh-process样本。parallel stage
  intervals可重叠，不能相加；weight-load与model-load差值只是setup估计，缺字段保持未测量。
- 强制：无 `BENCH_JSON` 为incomplete，`--require-complete`使其失败；storage wrapper传播engine
  exit，删除旧summary/当前label旧输出，仅汇总本次成功logs。shard selection必须全匹配且非空。
  raw-loader materialization含page faults/CPU allocation/copy，H2D含GPU allocation；CUDA setup
  和operation warmup在timer外，不能称为disk bandwidth或engine-level read/cast/copy分解。
- 禁止：把requested eviction当保证cold machine/NFS server cache；用一次fixed-seed image equality
  宣称跨prompt/mode质量等价。1Hz device-global GPU采样含其他users且可能漏transient peak，
  process-tree RSS也只是采样；parser first-milestone的stage timeline不证明multi-replica全体时间。
- 验收：覆盖day/year rollover、无completion、engine非零退出、旧log/summary、缺shard/partial
  selection；报告rotated fresh-process重复样本及spread，memory polling另跑。性能结果只适用
  实际hardware/config，CUDA graph memory/headroom和质量另做matched验证。^[PR #7312]

## BENCH-1j — archived baseline 刷新必须绑定明确采样窗口与 workload

- 触发：据nightly archive改DFX perf JSON硬件bucket或调高latency/降低throughput reference。
- 强制：逐metric/hardware/concurrency给出immutable raw-run links、成功数、排除原因、软件/
  workload差异与重算方法；同window nightly等权算术平均，最后一次round，不暗加margin。
  temporary realtime backend与ordinary HTTP Seed-TTS、duplex timing边界不可混用；不同版本/
  性能period分开，并披露选旧window或只有two-night coverage的敏感性限制。
- 禁止：选择性删除慢night或把未知revision的archived均值当fixed-version因果对照；把更新
  reference说成优化目标已达成，或在无consumer时说成active performance regression gate。
- 验收：独立由原始数据重算全部更改值，保持benchmark/deployment/tolerances未改且bucket/
  sweep位置一致；说明完整metric counts/失败数。PR #6538的69值属于历史reference，不能
  推断H100 reference-audio变更解释全部shift或C8 RTF<1目标已实现。^[PR #6538]

## VLLM-OMNI-PR8770-NPU-RECORD-SHAPES — NPU profiler 必须显式转发 torch_profiler_record_shapes

- 触发：改动 `vllm_omni/platforms/npu/profiler.py` 中 `NPUOmniProfiler._create_profiler` 传给 `torch_npu.profiler.profile(...)` 的参数集合，特别是 `record_shapes` 一项的取舍。
- 强制：该调用必须保留 `record_shapes=profiler_config.torch_profiler_record_shapes` 的显式转发。依据 PR #8770 随该行新增的代码注释：缺省此参数时 NPU profiler 会静默忽略 `torch_profiler_record_shapes=True`。
- 禁止：从 `_create_profiler` 删除 `record_shapes` 转发，或将其改为不读取 `profiler_config.torch_profiler_record_shapes` 的常量，使该配置项重新被静默忽略。
- 验收：`vllm_omni/platforms/npu/profiler.py` 的 `_create_profiler` 中，`torch_npu.profiler.profile(...)` 调用包含 `record_shapes=profiler_config.torch_profiler_record_shapes`。^[PR #8770]

<!-- kb:rule status=active since=v0.30.0 -->

## VLLM-OMNI-PR8645-DUPLEXEVAL-BENCH — Omni-DuplexEval 并入 bench serve：独占 run 目录、计时后评分与取消语义

- 触发：改动 `vllm_omni/benchmarks/duplex/omni_duplex_eval_serving.py`、`omni_duplex_eval_runner.py`、`omni_duplex_eval_judge.py`，或 `vllm_omni/entrypoints/cli/benchmark/`（cli_args.py / serve.py）中 `omni-duplex-eval` 数据集与 `--duplex-eval-*` 旗标在 `vllm bench serve` 的接线，或 `tests/benchmarks/duplex/test_omni_duplex_eval_serving.py` 与 `docs/cli/bench/serve.md` 的对应小节。
- 强制：`--duplex-eval-response-root` 仅是父目录，每次调用必须在其下创建独占 `run-*` 子目录（使并发/QPS 扫描不覆盖旧结果），实际路径写日志并存入保存结果的 `omni_duplex_eval.response_root`；只有成功的测量会话在基准计时结束后发布 `<split>/<id>.json` 与 `<id>.meta.json` 工件，工件错误记入 `omni_duplex_eval` 摘要而不丢弃服务测量。可选评分（`--duplex-eval-evaluate` 及 judge 旗标）复用既有独立评测器且必须在性能计时结束后运行，按 total/evaluated/skipped/failed 报告覆盖：零 evaluated 记为 `failed` 而非合法准确率，warmup 永不评分，judge 失败不得使已完成的性能测量作废。会话语义：一个视频即一个会话/请求；正常 barge-in 取消是回合结局而非样本失败，其已收集文本仍可交给 judge；关闭会话前排空观察到的活跃响应，关闭边界产生的响应记入元数据 `unfinished_response_ids`，由结果的 `omni_duplex_eval.published_with_unfinished_responses` 计数、非零时告警；服务器错误、失败响应与排空/关闭超时仍使样本失败。媒体准备在各并发槽的 worker 线程内懒惰执行并在请求完成时释放解码输入，参考音频只编码一次共享；准备不计入单会话时延但计入总时长与吞吐；`--omni-request-timeout-s`（默认 900 秒）只覆盖准备后的完整会话。
- 禁止：把工件直接写入 response-root 根层或复用/覆盖既有 `run-*` 目录；在计时结束前评分、给 warmup 评分，或把零 evaluated 报成有效准确率；因 judge 失败丢弃性能结果；把正常 barge-in 取消计为样本失败；在事件循环上同步解码全部媒体或令驻留解码片段数突破 `--max-concurrency`。
- 验收：`tests/benchmarks/duplex/test_omni_duplex_eval_serving.py` 通过；同一 response-root 下重复调用生成互不相同的 `run-*` 目录；保存结果含 `omni_duplex_eval.response_root`、带覆盖计数的 `omni_duplex_eval.accuracy` 与 `published_with_unfinished_responses` 字段。^[PR #8645]

<!-- kb:rule status=active since=v0.30.0 -->
