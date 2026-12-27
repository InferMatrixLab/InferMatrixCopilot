---
title: "vLLM-Omni CI 规则"
created: 2026-08-23
updated: 2026-12-27
type: rule
tags: [vllm-omni, ci]
sources: ['PR #8459', 'PR #7648', 'PR #3422', 'PR #5074', 'PR #5255', 'PR #5310', 'PR #5402', 'PR #5524', 'PR #5543', 'PR #5670', 'PR #5713', 'PR #5780', 'PR #5823', 'PR #5836', 'PR #5957', 'PR #5976', docker/Dockerfile.ci, docker/Dockerfile.xpu, .buildkite/intel/scripts/run-xpu-test.sh, .buildkite/cuda/test-merge.yml, .buildkite/cuda/test-ready.yml, 'PR #5845', 'PR #5872', 'PR #6008', 'PR #6048', 'PR #6056', 'PR #6096', 'PR #6102', 'PR #6202', 'PR #6208', 'PR #6273', 'PR #6293', 'PR #6311', 'PR #6339', 'PR #6343', 'PR #6468', 'PR #6523', 'PR #6613', 'PR #6555', 'PR #6650', .buildkite/common/scripts/run_cov_split.sh, pyproject.toml, tests/helpers/tests/test_mark.py, tools/pre_commit/check_test_marks.py, .buildkite/common/scripts/upload_pipeline.py, .buildkite/cuda/test-nightly.yml, .buildkite/cuda/test-weekly.yml, .buildkite/npu/test-npu-nightly.yml, .pre-commit-config.yaml, tests/helpers/clean.py, tests/helpers/client.py, tests/helpers/mark.py, tests/helpers/runtime.py, tests/helpers/stage_config.py, tests/buildkite/test_upload_pipeline.py, tests/dfx/perf/scripts/run_benchmark.py, tests/dfx/perf/tests/test_minicpmo_4_5.json, tests/dfx/perf/tests/test_minicpmo_4_5_omni_duplex_eval.json, tests/dfx/stability/, tests/e2e/accuracy/minicpmo_4_5/test_minicpmo_4_5.py, tests/e2e/online_serving/helpers/minicpmo_4_5_duplex.py, tests/e2e/online_serving/test_flux_kontext_expansion.py, tests/e2e/online_serving/test_minicpmo_4_5.py, tests/e2e/online_serving/test_minicpmo_4_5_duplex.py, tests/e2e/online_serving/test_minicpmo_4_5_expansion.py, tests/e2e/online_serving/test_qwen_image_expansion.py, tests/e2e/online_serving/test_minimax_h3_dlo_dp2_t2va.py, tests/model_tests/diffusion/diff_model_builders.py, tests/model_tests/diffusion/model_settings.py, tests/model_tests/diffusion/test_alignment.py, tools/nightly/run_nightly_jobs.sh, tools/pre_commit/check_tts_adapter.py, tests/entrypoints/openai_api/test_tts_adapter.py, .buildkite/amd/scripts/bootstrap-amd-omni.sh, .buildkite/amd/test-amd-merge.yml, .buildkite/amd/test-amd-ready.yml, tests/diffusion/distributed/test_tensor_parallel.py, tests/diffusion/offloader/test_diffusion_layerwise_offload.py, 'PR #6704', tests/dfx/perf/tests/test_qwen3_omni_async_chunk.json, tests/dfx/perf/tests/test_qwen3_omni_no_async_chunk.json, 'PR #6743', 'PR #6696', vllm_omni/benchmarks/metrics/metrics.py, vllm_omni/benchmarks/patch/patch.py, tests/benchmarks/metrics/test_metrics.py, tests/benchmarks/patch/test_patch.py, 'PR #6674', docker/Dockerfile.npu, docker/Dockerfile.npu.a3, docker/Dockerfile.npu.ci, docker/Dockerfile.npu.ci.a3, 'PR #6818', 'PR #6830', 'PR #6884', tests/conftest.py, tests/diffusion/attention/test_flash_attn.py, tests/buildkite/test_amd_pipeline.py, tests/e2e/offline_inference/test_qwen3_omni_colocate_async.py, 'PR #6947', 'PR #7118', 'PR #6597', 'PR #7371', 'PR #7534', 'PR #8346', 'PR #8239', 'PR #8528', "tests/dfx/conftest.py", "tests/dfx/perf/tests/test_runner_metadata.py", "tests/dfx/perf/tests/test_baseline_gate.py", "tests/dfx/perf/tests/test_minicpmo_4_5_ready.json", ".buildkite/npu/test-npu-ready.yml", "tests/dfx/perf/tests/test_qwen3_omni_non_full_duplex.json"]
confidence: high
---

# vLLM-Omni CI 规则

按标题编号核对规则。分级见[测试说明](guides/test-tiers.md)，合并与夜间门禁见[检查规则](rules-checks.md)。

相关专题：[CI 并行测试与 engine fixture 合同](rules-test-fixtures.md)（`OMNI-CI-2b`, `OMNI-CI-2c`, `OMNI-CI-2d`, `OMNI-CI-2h`）。

## Direct 代码快速入口

| PR 描述信号 | 规则 | 第一批源码 |
|---|---|---|
| Buildkite 失败日志与运行时差异 | `OMNI-CI-4a` | 失败路径对应源码与测试 |
| 新模型、nightly、CUDA/NPU、硬件 marker、镜像升级 | `OMNI-CI-1a` | `.buildkite/**` → `pyproject.toml` markers → 目标 e2e/accuracy test |
| regression/guard、route census、middleware、mutation test | `OMNI-CI-1b` | 公开 app/handler → guard test；先证明旧实现会失败 |
| `NIGHTLY`/`WEEKLY`/`NON_CRITICAL`、L1/L2/L4/L5、coverage、scheduled bootstrap | `OMNI-CI-1c` | `upload_pipeline.py` → bootstrap YAML → ready/merge/nightly/weekly YAML → coverage helper |
| Qwen3-TTS Base/CustomVoice ready/merge collection 或 source dependencies | [OMNI-CI-1d](rules-tts.md#omni-ci-1d-qwen3-tts-base-的-dummy-ready-oracle-与-real-weight-merge-coverage-必须分离) | CUDA/AMD ready+merge YAML → Qwen3-TTS e2e markers |
| pre-commit、SPDX、shellcheck、stability marker | `OMNI-CI-2a` | `.pre-commit-config.yaml`、`.buildkite/**`、`tools/**` |
| xdist、共享 worker、helper 拆分/启动回滚、下载 fixture、进程池、后台 retry 回归 | `OMNI-CI-2b`、`OMNI-CI-2h` | `tests/conftest.py`、`tests/helpers/{client,clean,runtime,stage_config}.py`、`tests/model_tests/**` |
| 重模型 cold start、共享 engine/server fixture、sleep/wake | `OMNI-CI-2c` | `tests/entrypoints/test_omni_sleep_mode.py`、OmniServer fixture scope/lock |
| diffusion tiny builder、model settings、alignment exclusion、重模型 OOM | `OMNI-CI-2d` | `tests/model_tests/diffusion/{diff_model_builders,model_settings,test_alignment}.py` → common offline tests |
| perf baseline、hardware label、DFX result artifact、--assert-baseline、--require-baseline | `OMNI-CI-3a` | `tests/dfx/conftest.py`、`tests/dfx/perf/scripts/run_benchmark.py`、`tests/dfx/perf/tests/**`、[BENCH-1h](../benchmark/rules.md) |
| ASR transcript、文本相似度或词汇归一化 | `OMNI-CI-3d` | `tests/helpers/media.py::{preprocess_text, cosine_similarity_text}` → `tests/helpers/tests/test_media.py` |
| Qwen3-TTS perf/CI task↔checkpoint 配对、Base speaker-embedding miss-EOS retry | [OMNI-CI-3g](rules-tts.md)、[OMNI-CI-3f](rules-tts.md) | `tests/dfx/perf/tests/**` TTS JSON → serving validation；`test_qwen3_tts_speaker_embedding` |
| scheduled CUDA mirror secret env、`HF_TOKEN` alias、GPU preset expansion | `OMNI-CI-1f` | `upload_pipeline.py` GPU preset expansion → pod env / step commands |
| AMD/ROCm CI timeout、quarantine、diagnostic hang、memory assertion、Qwen3-TTS argv 或 Qwen3-Omni sleep/abort control plane | [OMNI-CI-2f](rules-amd.md#omni-ci-2f-amd-ci-stabilization-必须保留有界执行与测量信号)、[OMNI-CI-2g](rules-amd.md) | `.buildkite/amd/**` → `tests/buildkite/test_amd_pipeline.py` / `ci/qwen3_omni_moe_colocate_async.yaml` → target test |

## OMNI-CI-1a — 硬件 lane 必须真实收集并执行目标路径

- 触发：增加模型、硬件路径、nightly/ready/merge lane，或升级运行时/镜像。
- 强制：硬件 helper 从 `pyproject.toml` 派生 platform/SKU/`cards_N`，default 为 `cards_1`；Buildkite
  selector 按 cards count 切分，直接写 SKU marker 被 pre-commit 拒绝。^[PR #6650]
- 强制：CUDA `MIRROR_HW` 只接受 empty/unset 或不分大小写的 `b200`，否则 upload fail；NPU 忽略它。
  省略 preset 时从 `-m` 推导：unset 匹配 H100/L4（两者都有时取 H100），b200 只匹配显式 B200；
  多个正 `cards_N` 取最大值，正 marker 优先于 negation，只有负 card marker 时取该 chip 最大已有
  preset，匹配 chip 却没有任何 card marker 才 fail。显式 preset 优先；b200 跳过 H100/L4 preset，
  不匹配 B200 marker 的 inferred step 也 omit，且 selector 不重写原 `-m`。^[PR #5543]
- 强制：资源数、pytest marker、pipeline 路由和共享 stage registry 同步；必需依赖、模型初始化
  或 collection 失败必须让 job 失败，并证明目标测试数大于零且原失败在对应硬件消失。默认
  `prepend` import mode 下，whole-tree collection 遇到同名叶子目录时，所有中间父目录必须用
  `__init__.py` 保持规范限定包名，不能让不同子树都退化成同一个顶层包。
- 禁止：初始化失败后 skip-green；用 CPU 静态检查代替 CUDA/NPU 执行；只改模型目录而漏掉
  共享 registry/路由；把临时硬件硬编码留到合并。marker 名不等于实际硬件：某目录只有
  `core_model and cpu` lane 时，GPU-dependent case 也应使用该 lane selector，再用 CUDA
  availability skipif 作硬件门；标成无人选择的 `cuda` 会得到零 collection。
- 验收：当前 head 按真实 lane 的 whole-tree/marker scope 记录硬件、依赖版本、collection 数和
  执行结果，而非只收目标测试文件；同名叶子包必须解析为不同规范名（如
  `tests.e2e.accuracy.minimax_h3` 与 `tests.diffusion.models.minimax_h3`）。注入缺
  `__init__.py`、缺依赖、坏 registry 或错误 marker 时 lane 必须红。 ^[PR #3422]
  ^[PR #5310] ^[PR #5524] ^[PR #5543] ^[PR #5780]
  ^[PR #5872] ^[PR #6048] ^[PR #6096] ^[PR #6102]

MiniCPM-o online suite 的具体矩阵必须从 server args 读取：core 只跑 async chunk，expansion
分别跑 sync/async，duplex 又有自己的共享 server fixture。marker 与 parametrization 只能证明
collection 意图；没有实际 runtime 结果时，不能证明目标硬件行为。模型专属 fixture 合同见
[MCPMO-5b](../models/minicpm-o-4-5/rules.md#mcpmo-5b-online-serving-ci-必须显式区分-chunk-模式与-duplex-fixture-语义)。^[PR #6056]

MiniMax-H3 的 DLO DP2 ready smoke 同样必须把 YAML 注册和实际 runtime 证据分开：`h100_2`、
selector、90-minute timeout 与 explicit dependencies 只证明该 job 的配置。用例以 TP=1/DP=2
的 DLO server 发起两条并发 T2VA sync request，并检查 MP4 的 geometry/FPS 和非空可解码 audio；
PR 报告的 collection=1 和 local two-card B300 184.97 s 是该精确 workload 的作者报告，不能
提升为 Buildkite H100 pass、通用并发可靠性或性能 gate。^[PR #6555]

- 一个文件同时含 CPU unit 与真实 GPU kernel 时，tier/modality 可以 module-level，但 `cpu`
  只给 CPU case；GPU case 用硬件 helper，避免 module `cpu` 把它们送进 Simple shards。专用
  AR paged-attention GPU lane 设置 `VLLM_OMNI_AR_FA_REQUIRED=1`：缺可用 FlashAttention 必须
  fail，optional local run 才可 skip。READY/MERGE ROCm lane 保持相同完整数值矩阵，CUDA merge
  保留对应 lane；job-local AITER/Torch extension cache 和内层 timeout 留出 step cleanup 窗口。
- 验收对 whole-file 按实际 CPU/GPU selectors 分别 collection，CPU 不收 GPU case、GPU 不收
  CPU case；required backend 不可用必须红，不能以所有 GPU case skip 换绿。PR #8346 的精确
  matrix 为 57 CPU/16 GPU，数字只资格化该 head，不是未来固定 census。^[PR #8346]

## OMNI-CI-1b — 回归 fence 必须锚定可观察合同且非空转

- 触发：新增 bug regression、API guard、route census 或 middleware fence。
- 强制：从 assembled app/公开 handler 观察行为，只改变目标变量；必需 state 不仅检查存在，
  还要检查非 `None`。测试须在旧实现或代表性 mutation 上失败，在修复后通过。mock engine
  自己抛出的异常只能证明 route 不吞异常；真实 backend 状态与 HTTP mapping 必须另由 live
  server 触发生产操作验证，不能把 mock-authored type/message 当成 backend contract。
- 禁止：绑定可搬迁私有符号或单个 router；用恒真类型断言、错误参数的提前失败、宽泛
  `>=400`、不同文本或长度冒充目标分支证据。
- 验收：mutation 分别置空 wiring、移除目标 route/method、绕过 inner middleware，fence 均失败；
  route census 覆盖应用实际暴露的 HEAD/OPTIONS 和依赖 state key。异常路径分别用 CPU mock
  证明 route propagation，并用 live assembled app 触发真实 backend condition、核对结构化
  status/body 与失败后的 state。 ^[PR #3422] ^[PR #5074] ^[PR #5670] ^[PR #5713] ^[PR #6202]

## OMNI-CI-1c — scheduled lane 与 coverage owner 必须按完整 gate 矩阵验证

- 触发：修改 Buildkite bootstrap 的 branch/env/PR-label 条件、L1/L2/L4/L5 workload 归属、
  `--e2e` 上传、coverage helper，或 docs/skip-mark-only 的 scheduled escape hatch。
- 强制：`main + NIGHTLY=1` 只拥有 L4 nightly；`main + WEEKLY=1` 上传 L5 weekly，且为
  CUDA ready/merge 加 `--e2e` 跑完整 L2/L3 E2E 与 per-mode coverage；
  `main + NON_CRITICAL=1` 只上传 weekly 的 non-critical E2E group。普通 main merge 与
  非 main PR labels 必须继续走各自 gate，NPU scheduled nightly 不隐式上传 ready。
  docs-only/skip-mark-only diff 可以跳过默认 CI，但不能吞掉这些 main scheduled lane。
- coverage 所有权：CUDA/AMD ready/merge 的 L1 pytest 不附带 `--cov`；weekly CPU job 对
  `tests/ -m 'core_model and cpu'` 生成合并报告。`run_cov_split.sh` 只在
  `WEEKLY=1 && BUILDKITE_BRANCH=main` 拆分 offline/online coverage 与 artifact；其他调用
  必须保持一次 combined pytest、无 coverage。为 whole-tree collection 移动测试或延迟导入
  example 时，仍须保持原 marker 与测试语义。
- 禁止：把 `nightly-test` label 当 weekly CPU coverage gate；让 `NIGHTLY=1` 顺带占用
  L2/L3；用 pipeline 已上传推断嵌套 group 一定执行；通过 `pytest --collect-only | grep ...`
  枚举文件却不传播 collection 失败或不检查结果非空。PR #6311 的旧 weekly TTS 动态循环曾有
  这个 fail-green 缺口；当前显式 family inventory 与失败传播见下述 PR #8239 合同。
- 验收：对 docs-only、CI-level-only、普通 main、三种 schedule env、CUDA/NPU 与每个 PR label
  逐项渲染 bootstrap，并断言 child upload、`--e2e` 和 group-level `if`；coverage helper 分别
  验证 weekly-main 拆分上传与其他环境 combined/no-cov。任何动态 collection 都要让 import
  error、零 selection 和单文件失败使 job 红。^[PR #6311]

- 长 TTS weekly sweep 可按模型 family 拆分为有界 step，保持一文件一 pytest process、原
  env/selector/run-level；显式 file list 循环累积任何失败并最终非零退出。新增文件要审计全部
  family inventory，不能保留旧 collect-only pipeline 的 fail-green 行为。
- tier/cadence 迁移按 case 而非整个 module：MiniCPM continuous-window 为 full_model，在 CUDA/
  NPU duplex nightly 跑并从 broad sweep 排除，另两 window case 仍 advanced_model；π0.5 标 slow
  后属于 weekly YAML 的 `NON_CRITICAL=1` group，不能仅凭文件名声称 `WEEKLY=1` 会执行它。
  验收同时渲染 group `if`、marker 与去重路径；静态 wiring 不提供 full-checkpoint pass。^[PR #8239]

## OMNI-CI-2a — CI 工具、schema 和 hook 是可复现供应链

- 触发：修改 pre-commit/Buildkite schema、下载 lint 工具、SPDX/import 检查或 stability marker。
- 强制：固定工具版本并校验摘要；声明本地与 CI 强制 hook 矩阵；路径跨 Windows/POSIX
  归一化；源码头使用项目 SPDX 标识且覆盖 `.sh`；marker 参数 shell-quote 并有明确默认值。
- CI 测试插件若与既有环境依赖不兼容，必须在受影响 lane 精确 pin 到已验证版本，并记录失效
  的解析版本、冲突符号/依赖和解除条件；不能把 lane 的临时 pin 误写成运行时支持或项目依赖合同。
- 禁止：下载浮动 `stable`；让 rebase 静默回退 hook/marker；未引用包含 `: ` 的 YAML command；
  用测试名后缀代替硬件 marker。
- 验收：当前 main schema/pre-commit、DCO 和 marker collection 通过；篡改摘要、Windows 路径、
  shell header 或非法 stability 参数分别被对应 gate 拒绝。 ^[PR #3422] ^[PR #6273]
  ^[PR #6293] ^[PR #6303] ^[PR #6343]
- pre-commit ratchet 不能把债务下降当成 hook 失败：`actual > budget` 才返回 1，
  相等静默通过，
  `actual < budget` 必须返回 0 并打印收紧上限的 reminder。passing hook 需 `verbose: true`
  才能让提示可见；hook 的 `files` 还必须包含 checker 自身，使 budget 修改也会
  触发审计。下降后未及时收紧会留出 slack，被检测分支只要不超旧上限就可
  回增；直接提高 budget 也只会通过并打印 slack notice，所以“上限只能下降”仍由
  reviewer 审核。手写 repo-wide constant 还使 verdict 受 merge order 影响，不是
  merge-base-relative 合同。
  现有 unit test 另外直接断言 count 等于 budget，所以下降但未改 constant 时 hook 会通过，
  而该 test 若被收集仍会失败；两者应统一为同一非递增语义。^[PR #6008]

## 构建产物与 release rebase

镜像与checkout版本、容器startup资源、辅助grader负载、Python支持范围及无VCS wheel合同，
见[构建与版本规则](rules-build-compatibility.md)（`OMNI-CI-2e`, `OMNI-CI-2j`, `OMNI-CI-2k`）。

## OMNI-CI-3a — DFX baseline artifact 与性能回归 gate 是两个合同

- 触发：修改 perf JSON 的 `baseline`、硬件 label/marker、benchmark result schema，或修改性能阈值断言。
- 强制：TPOT 只接受 finite positive value；`openai-chat-omni` 的 client receive interval 只要有一个
  finite positive sample 就保持 client timing，不得由 server 覆盖。只有选择 TPOT/ITL percentile 时才请求
  stage metrics，且 client 没有正 interval、最终 `output_tokens > 1` 时才读取 latest cumulative Stage 0。
  Stage-0 `num_tokens_out` 必须是正数且与最终累计 usage completion-token count 精确相等：长度恰为
  `output_tokens - 1` 的 finite/nonnegative ITL 且总和为正时使用 exact ITL；否则只接受 positive finite
  Stage-0 TPOT，并按 decode interval 投影 `text_latency`。两者都无效则 unavailable；不得混合来源、
  使用其他 stage、混合 cumulative snapshots、制造 zero 或接受 NaN。native-duplex 的最后回退仅在
  `text_latency > ttft > 0` 时用 latency fallback。native duplex 累加 segment counts，chat cumulative
  snapshots 替换；configured mean TPOT baseline 需 positive sample count 和 finite aggregate。JSON 仍非 strict，NaN gap 未闭合。^[PR #6696] ^[PR #6818]
- 验收：覆盖 `openai-chat-omni` 只在 TPOT/ITL 被选择时 opt in stage metrics；首个 SSE bundle 全部
  token 时用 count-matched Stage-0 exact ITL 恢复；client 有正 interval 时即使 Stage 0 不同也保持
  client；另需覆盖 count mismatch、缺失/非法 Stage 0、zero-only ITL 与 TPOT-only weighted fallback，且
  无有效样本不能让 baseline 通过。PR #6818 新增测试只直接覆盖前三项中的 opt-in、bundle recovery 与
  client precedence，不证明其余负向分支或跨平台性能。^[PR #6818]
- 强制：先检查 `tests/dfx/perf/scripts/run_benchmark.py` 的命令与 `tests/dfx/conftest.py` 的
  `resolve_baseline_for_sweep`。非空配置采用 `{hardware: {metric: threshold}}`，硬件键来自
  `pyproject.toml` 的 `[hardware-resource]`。各 hardware bucket 非空，metric 值可为 scalar 或按
  sweep 顺序排列的 list。runner 按 `sweep_index` 解析，结果保留各硬件的当步值。逐项核对
  `request_rate` / `max_concurrency` 的顺序与长度，缺索引或越界会失败。^[tests/dfx/conftest.py]

| 作业参数 | 性能阈值行为 |
|---|---|
| 两个开关都未给 | 默认不执行性能阈值比较。仍须检查完成数、数据集断言、必要指标和 artifact。 |
| `--assert-baseline` | 用结果的 `Hardware` 选择当步 baseline。缺少 baseline、为空或无匹配硬件时告警并跳过比较。 |
| `--require-baseline` | 启用相同比较，缺失或未匹配时直接失败。 |

- 硬件优先精确匹配。无精确 bucket 时 `910B` / `910B4` 可用 `A2`，`910` 可用 `A3`。
  无论标记如何，实际命中但为空或格式错误的 bucket 都不能通过断言。GPU 分配、JSON 的
  `hardware_marks` 和结果 `Hardware` 分开核实。
- `metric_lower_is_better` 按名称判定方向。默认容差 10%，吞吐、QPS、FPS 下降或延迟、
  memory、RTF 上升严格超出容差才失败。单个 `benchmark_params` 可用 `baseline_tolerance`
  设置 [0, 1) 内的有限值，0 表示不加裕量。指标缺失、非有限值、负值、未展开的 list、
  未知或冲突方向均需失败。只在 Buildkite 环境下所有测试失败均属纯阈值回退时，pytest
  session 才将普通测试失败码改成 42。^[tests/dfx/perf/scripts/run_benchmark.py] ^[tests/dfx/conftest.py]
- 验收：覆盖无开关、可选与强制比较、硬件别名及未匹配、sweep、边界容差、无效样本和混合失败。
  请求成功、报告上传和阈值通过分别记录。^[tests/dfx/perf/tests/test_baseline_gate.py] ^[PR #5402] ^[PR #5845]

### 按当前作业和配置核对（a42ea47c）

- MiniCPM-o 4.5 的 CUDA 与 NPU ready 都传 `--assert-baseline`。`test_minicpmo_4_5_ready.json`
  为 Seed-TTS English，text+audio、关闭 thinking、启用 TTS template。并发与请求数分别为
  (1,10)、(8,80)、(16,160)，`baseline: {}` 是有意留空，当前这两条作业会告警并跳过阈值比较。
  旧 (1,10)、(4,40) 阈值不可复用。CUDA 资源为 `h100_1`，NPU 为 `a3_npu_2`，JSON 每例
  `num_cards: 1`。触发范围查对应 YAML 的 `source_file_dependencies` 及展开结果。
  perf 不覆盖 offline、非流式文本内容断言或图像/视频/音频输入，保留各自功能测试。^[PR #6079]
- MiniCPM-o 4.5 的 CUDA 和 NPU nightly 均有带 `--assert-baseline` 的双卡作业，按
  `test_minicpmo_4_5.json` 与 `test_minicpmo_4_5_omni_duplex_eval.json` 中实际命中的
  case 和 bucket 判定，不能沿用早期单 H100 配置。^[PR #5524]
- Qwen3-Omni 的 NPU nightly 中 `test_qwen3_omni_async_chunk.json` 和
  `test_qwen3_omni_no_async_chunk.json` 以 `-m npu` 运行，未加阈值开关。CUDA 与 NPU
  的 `test_qwen3_omni_non_full_duplex.json` 另有带 `--assert-baseline` 的作业。
  每个文件可含多个带 mark 的 case，逐条核准 `-m`、`-k` 和硬件，改 workload 后需重新测量。
  保留文本并发、音频流、非法 `audio.format` 返回 400 等各自的功能覆盖。^[PR #6570]
- Talker 可自由生成到停止 token 时，音频时长影响端到端耗时，评估音频速度应关注
  `mean_audio_rtf`，纯文本另查 `mean_e2el_ms`。历史 `bbb3ae01` 示例中，采集 e2el 并不代表
  将其选为门禁指标。当前比较由 runner 在测试期间执行，须核对每个 case 的实际 metric。
  ^[PR #6743]

## OMNI-CI-3b — patched upstream benchmark 必须保持参数与 output subtype 兼容

- 触发：upstream `benchmarks/serve.py` 增参，或 Omni 聚合字段只存在于扩展 output subtype。
- 强制：patched copy 逐版本同步公开参数及控制流；background probe 从独立的最小请求生成，主 workload
  完成后显式停止。Omni-only duplex metrics 用 tolerant attribute reads 聚合，plain-vLLM output 缺字段
  等价于空集合，不能抹掉已经成功的主结果。
- 禁止：以“看似无关”删除 upstream 新参数；把 probe 混入 throughput/latency 主样本；直接读取扩展字段
  导致普通 backend 的结果整体 fallback 成 completed=0。
- 验收：签名/控制流与 pinned upstream 对照；probe rate 0 与正值覆盖启动/停止；plain 与 Omni output
  混合列表都保留完成数，只有存在时才写 duplex metrics。^[PR #5976]

## OMNI-CI-3c — XPU release image 从同版 upstream target 构建

- 触发：升级 XPU vLLM/torch/Inductor 镜像，或为 compiler 故障改变 model/stage eager gate。
- 强制：从精确 release tag 的 upstream `Dockerfile.xpu` 构建 `vllm-openai` target 后再叠 Omni；torch、oneCCL、
  triton-xpu 成套 pin。v0.27 使用 triton-xpu 3.7.2并保留 upstream oneCCL。
- 强制：新 API 未支持时用平台 gate 保留 eager。PyTorch 2.13 XPU Dynamo 的 duplicate-handler
  workaround 只覆盖 Qwen2.5 Thinker/Talker 和 Qwen3 shared code predictor，不得扩展成全局
  XPU eager。
- 禁止：用旧 Omni base target 冒充新版 upstream、卸掉 oneCCL 只补 triton，或以 CUDA
  通过外推 XPU。
- 验收：核对 image provenance、XPU import/startup，以及这三条路径 compile 未被调用而
  其他模型保留原能力。^[PR #5957]

## OMNI-CI-3d — ASR 文本比较先归一化已证实的等价词形

- 触发：修改 ASR transcript 与期望文本的相似度评分，或修改其词汇归一化表。
- 强制：在 n-gram 余弦评分前，仅对有复现证据的等价词形做大小写无关、词边界保护的
  归一化；回归测试同时断言预处理结果相等和最终相似度合同。
- 禁止：降低相似度阈值来吞掉格式差异；把已证实的转写缩写差异宣称为模型音质回归；
  未经证据把其他模型的转换表或推测词形并入共享评分器。
- 验收：`"eight kilohertz"` 与 `"8 kHz"` 归一化后一致，且
  `cosine_similarity_text(...)` 约等于 `1.0`；焦点 helper 回归测试在 CPU 上通过。
  ^[PR #6947]

## OMNI-CI-1f — scheduled CUDA mirror jobs 的 secret env 必须避开 Buildkite 同名覆盖

- 触发：修改 CUDA mirror hardware preset、scheduled build env、Hugging Face token 注入，或 `upload_pipeline.py` 对 GPU preset 的 command expansion。
- 强制：Kubernetes secret 不得直接以 `HF_TOKEN` 注入 CUDA pod env；必须使用 collision-proof alias，并在 job shell 开头恢复导出到 `HF_TOKEN`，这样 scheduled build 级 env merge 也不会把 secret-backed token 覆盖成空值或低权限值。该恢复只适用于实际消费 HF_TOKEN 的 CUDA mirror preset；NPU lane 保持原合同。
- 强制：preset expansion tests 必须同时断言 pod env 中存在 alias、不再存在裸 `HF_TOKEN`，并验证 L4/H100/B200 全部 CUDA mirror preset 的 commands 都 prepend 同一恢复语句；非 CUDA preset 不得无故注入该 wrapper。
- 禁止：依赖 Buildkite/Kubernetes 的 env merge 顺序碰巧正确；只修一个 GPU family；或把本地 shell/export 成功外推为 secret 已进入 pod env。
- 验收：render 后的每个 CUDA mirror step 都保留 secret alias 和 runtime export，scheduled build 的同名 `HF_TOKEN` 不再导致 gated-model jobs 401；NPU steps 的 env 与 commands 保持不变。^[PR #7118]

## OMNI-CI-4a — CI 修复以失败 job 和实际运行时闭环

- 触发：Buildkite 失败但 build JSON 的 jobs/steps 为空，或本地通过而硬件 lane 失败。
- 强制：从 build 的 `data/steps`、`data/jobs` 定位实际失败 job，检查分页与日志截断；
  使用 job 返回的 `base_path` 加 `/log` 读取日志，按首个根因归并 shard。记录失败 head、
  Torch/平台版本，与本地 import/version 预检对照，再运行对应路径。
- 禁止：把空 metadata 当作没有失败；把新版运行时通过当作旧版 CI 已修复；把 skipped
  当作执行通过，或用 CUDA 结果宣称 ROCm 已验证。临时绕过硬件探测只可用于已经证明
  运行时可用的隔离验证，不能取消生产测试门禁或隐藏 skip 原因。
- 验收：修复绑定当前 head，明确本地实际执行数、skip 与平台边界；重触发后核对新 build
  的 SHA 和状态。queued/running 只能报告已触发，不能报告 CI 通过。 ^[PR #7648]

## OMNI-CI-1g — PR 与 post-merge L3 必须按 registry 做 diff 过滤

- 触发：修改 `ci_source_file_dependencies.yml`、`upload_pipeline.py`、merge bootstrap 或 pipeline 的 `source_file_dependencies`。
- 强制：key/list 由 registry 展开为路径前缀，按 PR/commit diff 保留命中步骤；无 key 的步骤保留，上传前剥离 uploader-only 字段。模型路径用共享 anchor，job key 另列自己的脚本/pytest 路径，不从 command 猜。PR-label 与 post-merge main L3 都过滤；仅显式 `--all`/`--e2e`（scheduled nightly/weekly）保留全量。无 job-key 命中时，被上传的 pipeline YAML 或 `source_filter_fallback` 命中可 keep-all；已有 job-key 命中时正常过滤优先。
- 禁止：仅因 `BUILDKITE_BRANCH=main` 就 keep-all；普通 main merge bootstrap 默认传 `--all`；把未注册 key 交给 Buildkite，或用旧模型族 label 代替有效 tier label。
- 验收：覆盖 key 展开/未注册拒绝、无关 diff 丢弃、无 key 保留、fallback 优先级；main 的 `force_all=False/e2e_only=False` 返回 diff，显式全量返回 `None`，普通 merge bootstrap 不带 `--all`。^[PR #6597] ^[PR #7371]

## OMNI-CI-1h — xdist online 测试不得用全局 GPU 占用做跨 worker 屏障

- 触发：修改 `tests/model_tests/diffusion` 等 online/xdist suite、`cleanup_test_environment`，或在并行 worker 上等待“整卡显存回落阈值”。
- 强制：`cleanup_test_environment` 观察的是整卡占用，不是当前 worker 自有分配。在 `is_xdist_worker` 下，online diffusion 等并行 suite 必须禁用/no-op 该全局 cleanup，避免 server teardown 变成跨 worker 屏障；`OmniServer` 仍拆除自己的子进程树。非 xdist 运行保留更广的 cleanup。
- 禁止：在 xdist 下等待 sibling worker 的分配消失才结束 teardown；把全局阈值等待说成单测资源隔离；或删除非 xdist 路径上仍需要的环境清理。
- 验收：xdist worker 断言 cleanup 被 monkeypatch 为 no-op；非 worker 控制路径仍调用真实 cleanup；并行 online lane 不因全局 GPU wait 放大 wall time。^[PR #7534]
