---
title: "Distributed 共享架构"
created: 2026-07-16
updated: 2026-12-27
type: architecture
tags: [vllm-omni, components, distributed]
entry_points: [vllm_omni/distributed/omni_connectors/factory.py, vllm_omni/distributed/omni_connectors/connectors/base.py, vllm_omni/distributed/omni_connectors/kv_transfer_manager.py, vllm_omni/distributed/omni_connectors/model_runner/omni_connector_payload_transport.py, vllm_omni/distributed/omni_coordinator/load_balancer.py, vllm_omni/engine/stage_engine_startup.py]
sources: [docs/design/feature/disaggregated_inference.md, vllm_omni/distributed/omni_connectors/connectors/base.py, vllm_omni/distributed/omni_connectors/factory.py, vllm_omni/distributed/omni_connectors/kv_transfer_manager.py, vllm_omni/engine/stage_engine_startup.py, "vllm_omni/distributed/omni_connectors/model_runner/omni_connector_payload_transport.py", "vllm_omni/distributed/omni_coordinator/load_balancer.py"]
---

# Distributed 共享架构

以下事实在 `main @ a42ea47c` 复核；官方叙述见
`docs/design/feature/disaggregated_inference.md` 与 `docs/design/feature/omni_connectors/` 逐后端 spec。

## Connector 合同

`connectors/base.py::OmniConnectorBase` 定义 `put(from_stage, to_stage, put_key, data)` 和
`get(...)`，`supports_raw_data` 默认为 False。分别核对 payload 编码和后端内存池位置。
注册名、兼容 alias 与平台限制统一查 [后端选择矩阵](connector-backends.md)。

## KV 迁移管理面

`OmniKVTransferManager`（`kv_transfer_manager.py`，同文件 `OmniKVCacheConfig`）统一管理跨 stage 的 OmniConnector 与 KV cache 迁移（E/P/D/G 解耦部署中
connector 位于 stage 边界）。调度侧的"何时可发/何时就绪"合同
（`KVCacheTransferData`）在 [Scheduler](../scheduler/architecture.md)；数据面的
runner 挂点在 [Model Executor](../model-executor/architecture.md) 的
`OmniConnectorModelRunnerMixin`。chunk 流式传输的适配层在
`model_runner/omni_connector_payload_transport.py`。

## 协调与负载均衡

`omni_coordinator/`：`OmniCoordinator` 接收 stage 副本事件；`load_balancer.py`
的 `LoadBalancer`（:39）三个实现——`RandomBalancer`（:64）、`RoundRobinBalancer`
（:74）、`LeastQueueLengthBalancer`（:102）——供 stage pool 的副本路由使用。

## ZMQ 路由与端口分配

每个 `(stage_id, replica_id)` 路由需要 3 个端口（handshake/input/output），由
`OmniMasterServer._allocate_route_locked`（`stage_engine_startup.py`）分配。
历史坑：跨路由端口未去重导致 flaky `EADDRINUSE`（详见
[connector pitfalls](connector-pitfalls.md)）。

源码会变化，具体类名和行号在改代码前必须以目标仓库当前版本为准。
