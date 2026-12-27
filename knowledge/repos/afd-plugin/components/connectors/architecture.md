---
title: "AFD connectors 架构"
created: 2026-08-06
updated: 2026-12-27
type: architecture
tags: [afd-plugin, components, connectors, distributed]
sources:
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:afd_plugin/connectors/npu/camp2p/connector.py"
  - "afd-plugin@a432692:afd_plugin/connectors/**"
  - "afd-plugin@a432692:afd_plugin/distributed/**"
  - "afd-plugin@a432692:docs/design/module/connector_contracts.md"
confidence: medium
---

# AFD connectors 架构

## 代码快速入口（Direct）

`fa25b81a` · 从 `afd_plugin/connectors/factory.py` 跟踪 connector 选择。核对 `gpu/p2p.py`、`gpu/deepep_m2n/`、`npu/camp2p/connector.py`、`npu/async_cam.py` 或 `npu/async_mega/` 中实际启用的路径，按角色检查 rank、分组、控制面、载荷及释放。

## 职责和边界

connector owner 负责 lazy factory、connector-owned extra schema、跨 role topology、control/data plane、payload/state 和通信资源生命周期。worker 拥有 connector 对象并调用 `close()`；model 只在当次 forward 中通过 metadata 调用 data-path，不初始化或关闭通信资源。

## 主要源码和调用入口

- `base.py` / `factory.py`：延迟加载 connector class，解析 typed extra config，从 global DP 和 local PCP/TP 坐标解析 role rank。
- `metadata.py`：`AFDControlPayload`、transfer metadata/state/context 和 A2F/F2A payload。
- `gpu/p2p.py`：NCCL data/control group。
- `npu/camp2p/connector.py`：HCCL data groups + Gloo control plane。
- `npu/async_cam.py`：CAM dispatch/combine、pending FIFO 和 connector-driven work items。
- `distributed/**`：AFD process group 和 A/F topology。
- `gpu/deepep_m2n/` 和 `npu/async_mega/` 分别对应 DeepEP M2N 和 Async Mega。模型、传输和图支持见[平台矩阵](../execution-platforms/architecture.md)。

## P2P、CAMP2P 与 Async CAM 的历史拓扑

下表摘自 `a432692` 版本，仅用于追溯该版本的控制与数据流。新版本按 `docs/support.md` 和各 connector 源码确认拓扑。

| Connector | World ordering | Control/step source | 关键拓扑 |
|---|---|---|---|
| `P2pNcclAFDConnector` | FFN 后 Attention | NCCL metadata control plane | `A >= F` 且 `A % F == 0` |
| `CAMP2pAFDConnector` | FFN 后 Attention | Gloo control + HCCL data | `A >= F`，每 ubatch 独立 HCCL group |
| `CAMAsyncAFDConnector` | Attention 后 FFN | CAM dispatch payload/work item | role rank 直接映射，routing metadata 随 payload |

同步路径是 Attention send control metadata，FFN 应用 shape/graph state，然后按 layer/stage 完成 A2F receive、compute、F2A send 和 Attention receive。CAM async 无单独 control plane，Attention 把 routing/token metadata 交给 CAM，FFN 从 connector work item 得到计算输入，Attention 按 stage FIFO 完成延后 receive。

`connector_extra_config` 不是 `AFDConfig` 字段。P2P 只接受空 mapping；CAMP2P 解析 core/gate/quant 选项；CAM async 解析 dynamic quant、Attention ranks-per-DP 和可选 async MoE pipeline。具体支持组合由 [execution-platforms](../execution-platforms/architecture.md) 集中记录。

partial initialization 必须可 close。关闭顺序需释放 pending queue、operator state、communicator 和 connector-owned process group；后台 FFN 计算或通信异常不得被 connector 吞掉。

## 怎样验证

对 factory/schema 改动覆盖 unknown/duplicate/invalid rank 且确保不创建资源。对 concrete connector 同时覆盖初始化、往返 tensor/state、错误、partial cleanup 和 re-init，再跑匹配 GPU/NPU TP 或 async CAM E2E。审查门禁见 [仓库规则](../../rules.md)。
