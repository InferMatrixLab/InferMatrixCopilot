---
title: CI 与打包架构
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, ci]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/pipeline.yml
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/bootstrap-upload-steps.yml
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/scripts/skip_docs.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/scripts/changed_files.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/scripts/upload_pipeline.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/release-pipeline.yml
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/ci_mirror_hardwares.yml
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tools/pre_commit/check_rust_tests.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tools/pre_commit/check_test_marks.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/buildkite/test_skip_docs.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/buildkite/test_upload_pipeline.py
---

# CI 与打包

## 职责和边界

`.buildkite/pipeline.yml` 先判断文档变更，再上传构建和测试入口。GitHub Actions 独立运行仓库配置的检查。核对发布产物时另看[发布规范](release-gates.md)及当前 `.buildkite/release-pipeline.yml`。

## 主要源码和调用入口

`.buildkite/scripts/skip_docs.py` 通过 `changed_files.py` 取可信差异。`bootstrap-upload-steps.yml` 按分支、标签和环境选择流水线。`upload_pipeline.py` 中的 `render` 和 `expand_steps` 处理任务筛选和硬件预设。

## 数据怎样流动

文档跳过需要能解析变更范围。L1 ready 使用 `--filter-pr-changes`，仅在 PR 变更可判定时过滤声明了 `source_file_dependencies` 的任务。路径须精确相等，或依赖以斜杠结尾且为变更路径前缀。筛空的嵌套任务组随之移除。L2 merge 和 L3 nightly 使用各自的上传条件。

## Direct review map

- 从 `.buildkite/pipeline.yml` 追到 `.buildkite/scripts/skip_docs.py`、`.buildkite/bootstrap-upload-steps.yml` 和实际渲染的任务。核对重命名、未知差异、文档与代码混合修改，区分跳过、未调度和已通过。
- 在 `.buildkite/scripts/upload_pipeline.py` 检查依赖路径、嵌套组、镜像和重试覆盖关系。对照 `ci_mirror_hardwares.yml` 复核 GPU 机型和卡数。核实检查针对当前 head。
- 对新测试检查 `Cargo.toml` 的测试目标、feature 组合、`tools/pre_commit/check_rust_tests.py` 和 `check_test_marks.py`。打包变动还应从干净环境测试 wheel 导入、二进制和版本号。

## 怎样验证

`python -m pytest -q --confcutdir=tests/python/buildkite tests/python/buildkite/test_skip_docs.py tests/python/buildkite/test_upload_pipeline.py` 检查差异分类、硬件筛选与错误依赖。执行 `python .buildkite/scripts/upload_pipeline.py .buildkite/test-ready.yml` 在终端查看展开后的配置。
