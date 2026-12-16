---
title: Buildkite 任务筛选评审规则
created: 2026-12-16
updated: 2026-12-16
type: rule
tags: [vllm-router, review, ci]
sources:
- https://github.com/vllm-project/router/pull/683
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/test-ready.yml
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/scripts/changed_files.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.buildkite/scripts/upload_pipeline.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/buildkite/test_upload_pipeline.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/buildkite/test_skip_docs.py
---

# Buildkite 任务筛选评审规则

## 代码快速入口（Direct）

### RTR-CI-01 — 按任务实际依赖核对保留和跳过

修改 `source_file_dependencies` 时，沿任务命令、运行时入口和断言输入检查范围，禁止用同名目录或硬件类型猜测依赖。例如 H100 混合缓存任务依赖日志、请求 ID 和协议字段。通过 `test_ready_upload_filters_h100` 对照 `src/logging.rs`、`src/middleware.rs` 应保留及相似目录 `kv_aware_backup/` 应跳过。任务定义和测试表必须一起核对。

### RTR-CI-02 — 未知变更保留任务，非法配置明确失败

修改路径过滤时，重命名要覆盖旧路径和新路径，不能把无法取得的差异当作空改动。用 `test_code_renamed_into_docs` 和 `test_unknown_base` 验证。`--filter-pr-changes` 对非 PR 构建保留任务并说明原因。用 `test_render_rejects_invalid_source_file_dependencies` 验证空列表、空白项或错误类型会使渲染失败。

## 相关入口

[架构与验证](architecture.md) · [模块索引](_index.md)
