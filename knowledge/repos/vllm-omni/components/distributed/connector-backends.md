---
title: "Connector 后端选择与配置"
created: 2026-07-16
updated: 2026-12-27
type: guide
tags: [vllm-omni, components, distributed]
entry_points: [vllm_omni/distributed/omni_connectors/factory.py, vllm_omni/distributed/omni_connectors/connectors/mooncake_transfer_engine_connector.py, vllm_omni/distributed/omni_connectors/connectors/nixl_connector.py, vllm_omni/platforms/npu/omni_connectors/yuanrong_transfer_engine_connector.py, tests/distributed/omni_connectors/test_nixl_connector.py]
sources: [docs/design/feature/disaggregated_inference.md, docs/design/feature/omni_connectors/, "vllm_omni/distributed/omni_connectors/factory.py", "vllm_omni/distributed/omni_connectors/connectors/mooncake_transfer_engine_connector.py", "vllm_omni/distributed/omni_connectors/connectors/nixl_connector.py", "vllm_omni/platforms/npu/omni_connectors/yuanrong_transfer_engine_connector.py", "tests/distributed/omni_connectors/test_nixl_connector.py"]
---

# Connector 后端选择与配置

## 按部署条件查 factory

`main @ a42ea47c` 的 `vllm_omni/distributed/omni_connectors/factory.py` 注册七个后端和一个兼容名。`connectors/` 包含六个实现，Yuanrong 传输引擎从 NPU 目录导入。设计说明见 `docs/design/feature/omni_connectors/`。运行前按目标平台验证依赖、内存位置、元数据发现与故障清理。

| 注册名 | 选择与核查条件 |
|---|---|
| `SharedMemoryConnector` | 同机共享内存。按当前 platform 的 factory 查具体实现，检查可见范围和完整 key 清理。 |
| `MooncakeStoreConnector` | 使用 Mooncake Store 时检查 master、metadata server、存储和客户端配置。 |
| `MooncakeTransferEngineConnector` | RDMA 或 TCP 直传。`memory_pool_device` 默认 CPU，支持的平台也可选设备池。检查池分配、设备拷贝同步及远端写完成。 |
| `MoriTransferEngineConnector` | 核实 Mori IOEngine、RDMA 设备与网络可达性。 |
| `YuanrongConnector` | 使用 Yuanrong 数据面时，验证客户端与服务端配置。 |
| `YuanrongTransferEngineConnector` | factory 从 `platforms/npu/omni_connectors/` 加载 NPU 实现，单独检查平台依赖。 |
| `NixlConnector` | 跨 stage payload 用 NIXL READ，区分 metadata claim、数据传输和超时后 native 资源的终端释放，见 [DIST-1l2/1l3](rules.md)。 |

兼容名 `MooncakeConnector` 与 `MooncakeStoreConnector` 指向同一构造函数，不重复计数。

评估数据路径时分别追踪 payload 所在设备、序列化、注册池和接收端。性能结论需同硬件、网络、尺寸与并发的实测支撑。deploy 的顶层 `connectors`、stage 的 `input_connectors` / `output_connectors` 和 `extra` 解析见 [Configuration](../configuration/architecture.md)。

## 相关

- 合同与实现边界见 [architecture](architecture.md)；已修产品坑见
  [connector pitfalls](connector-pitfalls.md)。
