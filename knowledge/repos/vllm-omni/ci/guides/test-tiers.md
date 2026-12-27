---
title: "测试分级（L1–L5）与 pytest markers"
created: 2026-07-16
updated: 2026-12-27
type: guide
tags: [vllm-omni, ci]
entry_points: [.buildkite/cuda/test-ready.yml, docs/contributing/ci/test_system_overview.md, docs/contributing/ci/test_writing_guide.md, tests/helpers/mark.py]
sources: [docs/contributing/ci/test_system_overview.md, docs/contributing/ci/test_writing_guide.md, "PR #6650", ".buildkite/cuda/test-ready.yml"]
---

# 测试分级（L1–L5）与 pytest markers

以 `a42ea47c` 的 `docs/contributing/ci/test_system_overview.md`、`test_writing_guide.md`
和 `.buildkite/cuda/test-ready.yml` 为依据。先确认实际选择器、运行级别、fixture 和硬件，再判断测试能证明什么。

## 五级定义

| 级别 | 范围 | pytest 分级与资源 | 典型触发 |
|---|---|---|---|
| L1 | 组件逻辑、异常分支 | `core_model and cpu` | PR ready |
| L2 | 模型基础 E2E、需要 GPU 的测试 | `core_model` 与硬件、卡数和领域标记 | PR ready，E2E 可按变更路径过滤 |
| L3 | 重点集成、性能与精度 | `advanced_model` | CUDA merge-test 或合入 main |
| L4 | 全量模型、性能、精度与文档示例 | `full_model` | nightly 或经标签触发 |
| L5 | 长期稳定性 | 核对具体作业选择器 | weekly |

**L2 能不能跑 GPU？** CUDA ready 的 L2 会运行 GPU 模型作业，可使用 dummy 权重或轻量真实模型。
`tests/e2e/online_serving/` 和 `offline_inference/` 验证请求成功及基本输出，例如音频非空、
格式匹配或生成了有效媒体。仅凭这些断言无法证明精度、吞吐或跨平台正确性。

- `core_model` 同时覆盖 L1 与 L2。`cpu` 测试要避免意外启动真实模型和 GPU。
  使用 mock 权重的 runner 仍可能初始化设备，需追到实际 fixture。
- pytest 的 `L4` 表示 NVIDIA L4 型号，`full_model` 才表示 L4 夜间测试级别。
- 按 `source_file_dependencies` 过滤的组须核对 job 是否上传、用例是否实际收集与执行。
  合并放行与平台验证见 [CI 检查](../rules-checks.md)。

## markers（pyproject.toml 定义）

- 分级：`core_model`（L1&L2）、`advanced_model`（L3）、`full_model`（L4）。
- 领域：`diffusion`、`omni`、`tts`、`cache`、`parallel`。
- 平台：`cpu`、`gpu`、`cuda`、`rocm`、`xpu`、`npu`。
- 硬件：SKU 与 `cards_N` card-count markers 均由 `pyproject.toml` taxonomy/`hardware_test` 或
  `hardware_marks` 派生（default `cards_1`）；Buildkite 按 `cards_N` 分区。handwritten SKU marks
  由 `check-mark` pre-commit 拒绝；这是 collection/routing contract，不是 runtime claim。^[PR #6650]
- 其他：`slow`（快速 CI 可跳）、`benchmark`。
- 带 `*` 的平台/硬件/分布式/skipif markers 由 `@hardware_test` 参数化装饰器（或
  `hardware_marks`）**自动添加**，用法：
  `@hardware_test(res={"cuda": "L4", "rocm": "MI325", "npu": "A2"}, num_cards=2)`。

## 相关

- 各级怎样映射到 Buildkite 管线见 [buildkite-structure](buildkite-structure.md)；
  仓库配置坑见 [ci-gotchas](ci-gotchas.md)。
