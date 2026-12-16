---
title: Worker 布局插件架构
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, plugin-boundary]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/worker_kv_layout/engine_layout.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/worker_kv_layout/http_endpoint.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/test_worker_kv_layout.py
---

# Worker 布局插件

## 职责和边界

插件为 vLLM HTTP 服务提供 KV 事件源和逐 rank 的可验证布局。它从运行中的 engine 与发布者提取信息，供 Router 建立缓存索引。

## 主要源码和调用入口

`engine_layout.py` 通过 `init_kv_general_plugin` 注册引擎工具，`collect_rank_reports` 整理逐 rank 返回值。`http_endpoint.py` 的 `KvCapabilitiesPlugin.attach_router` 安装 `/kv_routing_capabilities`，并按需补充 `/kv_event_sources`。

## 数据怎样流动

收集时检查 rank 是唯一的非负整数且来源包含 topic。HTTP 层比较实时来源与报告中的 rank 集合、布局 rank 和 publisher topic。成功结果按 rank 排序，携带 schema 版本。重新使用缓存前检查 engine client 实例和当前 topic 映射。

## Direct review map

- 在 `py_src/vllm_router/worker_kv_layout/engine_layout.py` 追踪运行时 block size、混合缓存组、尾部丢弃策略以及未知布局的处理。
- 在 `http_endpoint.py` 验证事件端点已有实现、报告重复、发布者重启和来源短暂失效。核对无可用来源的 404、无效报告或布局冲突的 422，确保恢复后读到新布局。

## 怎样验证

`python -m pytest -q tests/python/test_worker_kv_layout.py`。重点检查 `test_layout_is_checked_against_live_publishers`、`test_unavailable_event_sources_return_404_and_recover` 与 `test_inconsistent_publishers_refused`，覆盖已缓存和首次请求两条路径。
