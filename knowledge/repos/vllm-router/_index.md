---
title: "vLLM Router 仓库知识入口"
created: 2026-11-10
updated: 2026-12-16
type: index
tags: [vllm-router]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/lib.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:pyproject.toml
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.github/CODEOWNERS
---

# vLLM Router 仓库知识入口

## 仓库和适用范围

- 上游仓库：`vllm-project/router`。PyPI 包 `vllm-router`，Python 模块 `vllm_router`，console
  script 与 Rust 二进制都叫 `vllm-router`；默认分支 `main`，tag 形如 `v0.1.17`。
- Direct SDK 接受适配器登记的 `vllm-router`、`vllm_router`、`router` 和 `vllm-project/router`。
- 代码评审基线为 `main@c8703ba0`。先核对 PR 实际 head 和变更路径。
  Issue 分诊、CI 与发布各有独立入口，历史发版事实见发布页所列版本。

## 什么时候查这里

- 按改动范围定位 Router 代码路径、调用方、行为约束和对应测试。
- 用户给出 `vllm-project/router`、`vllm-router` 或 `router`，需要映射到本目录。
- 为该仓库的 issue 选择致命、高、中、低。
- 判断本仓库怎么发版：tag 形态、版本号要同步哪几份文件、PyPI/镜像产物哪些是硬门禁。
- 区分 L1 ready / L2 merge / L3 nightly 与 `release` 四条 Buildkite 通道的适用范围。

## 不放什么

- 换仓库仍然成立的方法放 [general](../../general/_index.md)，包括通用的发版、CI 和 DI 口径。
- 其他仓库的调度实现、模型或 CI 经验。
- 单次 issue 的调查时间线、PR 复盘和评测记录。
- 机器地址、queue 凭据、本地 checkout 路径 → Git 忽略的 `local/`。

## 目录内容

| 遇到什么 | 查看哪里 | 说明 |
|---|---|---|
| 评审应核对哪些契约与证据 | [代码评审](review/_index.md) | 先确认触发条件，再核对跨模块行为 |
| PR 改动涉及哪些源码入口、运行约束与测试 | [代码模块](components/_index.md) | 按实现职责查评审规则或架构页 |
| 变更文件怎样命中评审知识 | [Direct 路由](_routes.yaml) | 模块标识、路径前缀及检索信号 |
| 给 `vllm-project/router` 的 issue 定级或打标 | [issue 分级规则](bug/rules.md) | 致命 / 高 / 中 / 低；先看影响，再看特性 |
| 查看本仓库的 Bug 主题入口 | [bug](bug/_index.md) | 只路由到分级规则 |
| 发版门禁、tag 与版本号同步、PyPI/Docker/GitHub Release 产物核对和常见失败 | [发布规范](ci/release-gates.md) | `release-pipeline.yml` 真实执行的门禁 + 发布前质量门槛 |
| L1/L2/L3 通道、pytest marker、GPU preset、nightly 与 release 的分工 | [CI 入口](ci/_index.md) | 只写本仓库相对通用 CI 的差异 |

## 评审时的版本与证据

评审前固定目标分支、merge base 与 PR head。对照该版本的源码、协议和测试核实知识页。
CI 结果须匹配评审版本。需要按 Router 量表评分时，从可信目标版本读取
`.agents/skills/review-pr/references/review-score.md`，标注量表和证据缺口。
