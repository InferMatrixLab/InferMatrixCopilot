---
title: "vLLM-Omni 硬门禁"
created: 2026-07-10
updated: 2026-12-27
type: rule
tags: [vllm-omni]
sources: [ci/guides/test-tiers.md, git/rules.md, benchmark/guides/evidence-gate.md, remote/_index.md]
---

# vLLM-Omni 硬门禁

只在当前任务明确属于 `vllm-project/vllm-omni` 时应用本页。先遵守根目录 `CLAUDE.md` 的通用 P0，再执行这里的仓库专属门禁。其他仓库不得继承本页的模型、远端、测试、PR 或身份假设。

## 1. 开工

1. 确认真实 vLLM-Omni checkout、分支和目标 worktree。主基准 checkout 默认只读，业务修改使用专用 worktree。
2. 写代码前读 [code taste](../../general/review/guides/code-taste.md)。
3. 新模型、新 pipeline、新 public entrypoint 或性能 claim 先读 [mini spec](../../general/planning/guides/mini-spec.md)；涉及模型或 checkpoint 再读 [model adaptation guardrails](review/guides/model-adaptation-guardrails.md)。
4. bug、crash 或行为异常先检查下面的场景触发器；直接匹配时按链接进入 owner。没有直接匹配时才进入 [vLLM-Omni 调试入口](debug/_index.md)，再通过仓库主题、`components/_index.md` 或 `models/_index.md` 确认 owner；不能停在通用规则，也不能先猜 incident 路径。
5. benchmark、profiling、GPU、serving 或远端验证先读 [benchmark 入口](benchmark/_index.md) 和 [远端入口](remote/_index.md)。只有规则明确提示、出现高度相似错误或用户要求历史复盘时才查错题。
6. 当前机器地址、worktree、venv、cache、容器和账号只从 ignored `local/` 获取，并用本轮 live 命令验证。

## 2. 场景触发器

| 用户提到 | 必读 | 硬约束 |
|---|---|---|
| profiling、trace、Perfetto、Nsight、算子或时序 | [profiling 状态机](benchmark/guides/ar-graph-profiling.md) 和 [benchmark incidents](benchmark/incidents/_index.md) | 默认交付 trace artifact 和质量摘要；benchmark stats 不能冒充 trace |
| graph mode、`enforce_eager=false` | 同上 | trace、目标请求和 server 日志必须证明来自同一轮 graph run |
| e2e、QPS、latency 或性能对比 | [benchmark scope](benchmark/guides/benchmark-scope.md) 和 [evidence gate](benchmark/guides/evidence-gate.md) | 先固定完整 metric contract，再跑正式 sweep |
| CI 红、check fail、CI 炸了 | [外部 CI 自动调查](ci/guides/ci-gotchas.md#4-ci-红时自动调查外部-check) | 自动读取所有失败 job 的真实日志并完成 diff 归因；不能因为是 Buildkite 等外部 provider 就停下来问用户 |
| config、deploy、pipeline、CLI、strict schema、默认 factory 或 direct kwargs | [Configuration 规则](components/configuration/rules.md) | 基础修改执行 `1a`–`1c`；scope 膨胀加 `1d`；strict/value-state 改动加 `1e`–`1f`；rebase/schema 扩张加 `1g`；只有规则无法解释来源加工链时再读配置审计 guide |
| stage config、并行度、设备映射或 worker 启动 | [Model Executor 规则](components/model-executor/rules.md) | 展开最终配置，并在 worker 前验证并行 world size 和可见设备 |
| runner `_preprocess` 生产的逐请求 phase metadata，例如 `_omni_prompt_len`、`_omni_num_computed_tokens`、`_omni_is_prefill`，或由它们决定的 preprocess/MTP 路由 | [Model Executor 规则](components/model-executor/rules.md#runner-到模型的预处理合同) | 先查共享 worker runner 的 producer 和路由，再查具体模型 consumer |
| 模型适配、checkpoint 或 HF 对齐 | [model guardrails](review/guides/model-adaptation-guardrails.md) 和对应模型入口 | plumbing 绿灯不等于语义正确 |
| 共享 diffusion pipeline、denoise loop 或**噪声/采样调度器**接入 | [Diffusion 组件](components/diffusion/_index.md) | 多模型共享代码的结论放 components，单模型问题放 models |
| AR/生成**请求调度**、`OmniARScheduler`、KV transfer 调度面、prefix cache 截断 | [Scheduler 组件](components/scheduler/_index.md) | 请求调度 ≠ diffusion 噪声调度 |
| connector、mooncake、跨 stage 传输损坏或 `Address already in use` | [Distributed 组件](components/distributed/_index.md) | 数据面与端口分配的坑先查这里 |
| deploy YAML/CLI 合并语义、stage 显存预算（`gpu_memory_utilization`/KV pin） | [Configuration 规则](components/configuration/rules.md) | 争议以展开后的最终配置为准（CONF-3a） |
| 对齐 upstream vLLM：rebase、API 漂移、模块波次 | [rebase 主题](rebase/_index.md) | 漂移模式两页 + 工作流 |
| CLI、HTTP、OpenAI-compatible API 或 offline/online 请求行为不一致 | [Serving 组件](components/serving/_index.md) | 先查入口到 engine 的边界，再进模型内部 |
| PR review | 先从 PR title/body 的声明目标命中组件或模型 owner 的快速入口，再用 changed files 和公开入口闭合 scope；owner 不明时才看 [组件职责地图](components/_index.md) 或 [模型列表](models/_index.md) | PR 描述只用于导航、不能证明 finding；命中 owner 后停止文档漫游，绑定当前 head、diff 和真实代码路径 |
| reviewer follow-up 且需要读取或操作 live thread | [Git/PR 入口](git/_index.md) | 绑定当前 head、diff、live review thread 和真实代码路径；不需要 live thread 时不读 |

## VOMNI-BASE-1a — 仓库改动须核实真实代码路径和行为

- Algorithm 决策前先查 upstream 主入口，包括 `modeling_*`、`generation_*`、tokenizer、scheduler、denoising loop、special token、attention mask 和 KV 路径。
- Crash 或 `AttributeError` 不是停止点；必须追到错误类型为什么进入当前路径。
- 仓库场景触发器未直接命中 owner 时，仓库专有 bug 必须完成第二次路由：从 [debug 入口](debug/_index.md) 进入仓库主题，再通过 [组件职责地图](components/_index.md) 或 [模型列表](models/_index.md) 找真实 owner。owner 已有 `rules.md` 时必须读取；没有时以 live 源码为准，复盘确认规则具有复用价值后再补，不为单次 issue 预建目录。
- 新模型的 `0 missing / 0 unexpected`、shape smoke、无 NaN/Inf 和 mock 权重只证明 plumbing；必须补 semantic parity matrix。
- CUDA L2 可使用 GPU 和模型服务。只有声明为 CPU 隔离的测试才禁止设备初始化，详见[测试分级](ci/guides/test-tiers.md)。^[ci/guides/test-tiers.md]
- 新参数必须有单一 owner、公开 contract 和对应测试；禁止用 `dict.get(...) or fallback`、`hasattr`、随手 `getattr(default)` 或 `generator=None` 掩盖新旧路径不一致。
- 用户可见的 API、CLI、日志、文档或输出变更，必须按 [用户可见验收](../../general/docs/guides/user-visible-acceptance.md) 跑真实路径。

## 4. CI、测试和性能证据

- 修改测试至少实跑目标测试文件或目标函数；`compileall`、`ruff` 和 `git diff --check` 不能替代语义验证。
- Python 最后一次改动后运行 touched files 的 `ruff check` 和格式检查，提交前按仓库现有 pre-commit 入口复核。
- benchmark 先固定 workload、版本、指标和配置。按[证据门禁](benchmark/guides/evidence-gate.md)核对实际请求、基线与 trace，缺失指标记 unavailable。

## 5. 远端、容器和 GPU

- 先读[远端检查与清理边界](remote/_index.md)。共享资源默认只读，使用已授权的计算资源，验证本轮环境、离线 snapshot 和任务归属，保留超时和清理证据。

## 6. Git、PR 和公开证据

- 按[贡献者自检](git/rules.md)核验身份、目标分支、DCO、diff 范围和行为证据。评审回复见[评审工作](review/_index.md)。提交、推送与发布各自需要明确授权。
