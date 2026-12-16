---
title: "vLLM-Router CI"
created: 2026-11-06
updated: 2026-12-16
type: index
tags: [vllm-router, ci]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/bootstrap-upload-steps.yml
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/scripts/upload_pipeline.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/ci_mirror_hardwares.yml
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/helpers/mark.py
---

# vLLM-Router CI

## 什么时候查这里

- 判断某类改动该进 L1 ready、L2 merge 还是 L3 nightly，或核对某个 job 的实际触发条件。
- 发版前确认默认分支上哪条通道的结果才算证据 → 见下面目录里的发布规范。

## 不放什么

- 跨仓库通用的测试选择方法 → [通用 CI](../../../general/ci/_index.md)。
- 具体 job 的历史失败复盘；需要时看对应 Buildkite build。

## 上传条件

三个上传步骤依赖构建组，具体任务还可能受镜像、硬件或变更路径限制。核对方法见下方目录。

| 通道 | 上传条件 | 核对入口 |
|---|---|---|
| L1 ready | 非默认分支，PR 有 `ready` 标签 | `test-ready.yml`，含逐任务路径筛选 |
| L2 merge | 默认分支且 `NIGHTLY != 1`、目标为默认分支的合并队列、非默认分支有 `merge-test` 标签 | `test-merge.yml` |
| L3 nightly | 默认分支且 `NIGHTLY=1`，或非默认分支有 `nightly-test` 标签 | `test-nightly.yml`，再核对任务自身条件 |
| release | 由发布流水线和版本条件决定 | `release-pipeline.yml`，按对应版本核实具体产物 |

## 测试分级标记

Python 测试的 CI 层级、设备和卡数标记见 `pytest.ini`、`tests/python/helpers/mark.py` 和
`tools/pre_commit/check_test_marks.py`。Rust 检查测试目标与 `cpu,ready` 等 feature 的组合。
各硬件预设定义在 `.buildkite/ci_mirror_hardwares.yml`。

## 目录内容

| 遇到什么 | 查看哪里 | 说明 |
|---|---|---|
| 任务依赖、改名与未知变更 | [评审规则](rules.md) | 确认应保留和可跳过的任务 |
| 文档跳过、PR 文件筛选、测试注册和硬件预设 | [CI 调度与筛选](architecture.md) | 追踪实际上传和运行路径 |
| 性能指标、基线重试与产物可比性 | [性能基线](../components/performance/_index.md) | 对照负载和测量条件 |
| 发版门禁、tag/版本一致性、PyPI 与 Docker 发布顺序、发布产物核对 | [发布规范](release-gates.md) | 硬门禁与质量门槛分栏，区分 wheel smoke 与镜像运行证据，含常见失败模式 |
