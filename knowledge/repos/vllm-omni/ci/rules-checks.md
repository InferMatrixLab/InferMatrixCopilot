---
title: "合并检查、静态分析与夜间回归"
created: 2026-12-27
updated: 2026-12-27
type: rule
tags: [vllm-omni, ci]
sources: ["PR #8897", "PR #8673", "PR #8871", "docs/contributing/ci/pr_merge_loop.md", ".github/workflows/codeql.yml", "tests/dfx/perf/tests/test_minicpmo_4_5_omni_duplex_eval.json", "tests/e2e/accuracy/omni_duplex_eval/validation.py", "tests/e2e/accuracy/omni_duplex_eval/test_omni_duplex_eval_ci.py"]
---

# 合并检查、静态分析与夜间回归

## VLLM-OMNI-PR8897-MERGE-LOOP — PR 合并资格按当前 tip 核验，区分 CUDA 放行与平台验证

- 触发：修改或引用 `docs/contributing/ci/pr_merge_loop.md`、合并条件、docs-only 跳过记录或回归处置。
- 强制：按 `a42ea47c` 的维护者指南，检查同一 tip 的批准、适用 GitHub checks、CUDA L2 ready 或确有记录的 docs-only 豁免。AMD、NPU、Intel 结果单列诊断。已证实代码缺陷、未解人工阻塞和未通过的必要检查仍会阻塞合并。
- 禁止：把跳过写成通过，拿 CUDA 结果代替其他硬件的正确性证据，或把 L3/L4 当成逐 PR 门槛。审批与合并操作另需授权。
- 验收：按[测试分级](guides/test-tiers.md)核对选择器、标签和实际运行记录。确认 CUDA 合并后回归由该提交引入、排除基础设施与偶发错误，再由维护者按指南回滚并记录检查、归因和后续。合并指南入口、导航和指南中的工作量限制以当前分支为准。^[docs/contributing/ci/pr_merge_loop.md]

<!-- kb:rule status=active since=v0.30.0 -->

## VLLM-OMNI-PR8673-CODEQL-SINGLE-JOB — CodeQL 组合语言扫描同时校验 PR 与定时触发

- 触发：修改 `.github/workflows/codeql.yml` 的分支、并发、权限或语言设置。
- 强制：在 `a42ea47c`，PR 基线匹配 `main` 和 `release/v*`，默认分支每天 UTC 18:00 全扫。只对 PR 取消同组旧任务。`analyze` 在 Ubuntu 上以 `contents: read`、`security-events: write` 运行，一次初始化 `actions,javascript-typescript,python`，随后分析。
- 禁止：沿用历史的仅 main 触发或给组合语言强加 `build-mode`。增补编译语言前需确认实际可分析的源文件与构建条件。
- 验收：检查工作流触发矩阵、权限、三语言列表和单一分析作业，对比普通 PR、release PR 与定时事件。^[.github/workflows/codeql.yml]

<!-- kb:rule status=active since=v0.30.0 -->

## VLLM-OMNI-PR8871-DUPLEXEVAL-CI — Omni-DuplexEval 性能、评判与覆盖分别验收

- 触发：调整 Omni-DuplexEval 夜间配置、基准结果归档或准确率校验。
- 强制：按具体 `tests/dfx/perf/tests/` 配置区分数据集、并发、硬件和评判阶段。在 `a42ea47c` 的 MiniCPM-o 配置中，C1 的 15 条只测性能，C8 的 120 条 `PR_correction` 生成结束后对同一批响应做 VL 评判。要求完整生成、逐会话完成评判、成功率有限且在 [0, 1]。使用 `duplex_eval_accuracy_config` 的旧 66-ID soundtrack 合同另验协议、集合和分数门槛。
- 禁止：仅凭命令退出码通过、将判分时间算入生成耗时、用另一批生成结果判分，或把一种配置的阈值套用到另一种配置。
- 验收：核对性能 JSON、分数文件和错误计数。`tests/e2e/accuracy/omni_duplex_eval/test_omni_duplex_eval_ci.py` 验证不完整结果、无效分数和协议不匹配均失败。CPU 回归不代替真实设备结果。^[tests/dfx/perf/tests/test_minicpmo_4_5_omni_duplex_eval.json] ^[tests/e2e/accuracy/omni_duplex_eval/validation.py]

<!-- kb:rule status=active since=v0.30.0 -->
