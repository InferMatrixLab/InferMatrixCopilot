---
title: "AFD plugin 仓库规则"
created: 2026-08-05
updated: 2026-12-27
type: rule
tags: [afd-plugin, review, config, distributed, model-executor]
sources:
  - "afd-plugin@a432692:AGENTS.md"
  - "afd-plugin@a432692:README.md"
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:pyproject.toml"
  - "afd-plugin@a432692:afd_plugin/v1/worker/npu/mla_graph.py"
  - "afd-plugin@a432692:tests/unit/v1/worker/test_npu_mla_graph.py"
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:.github/workflows/pre-commit.yml"
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:docs/installation.md"
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:docs/support.md"
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:afd_plugin/compat/vllm.py"
  - "afd-plugin@a432692:.agents/skills/run-e2e/SKILL.md"
---

# AFD plugin 仓库规则

只在当前任务明确属于 `vllm-project/afd-plugin` 时应用本页。先按 [AFD 入口](_index.md) 确认仓库身份，再结合 [组件 owner](components/_index.md) 读取最近专项页面。插件入口与 patch 的细化规则已分别路由到 [plugin-boundary rules](components/plugin-boundary/rules.md) 和 [compatibility rules](components/compatibility/rules.md)。

## 1. 仓库身份和权威来源

- AFD-1a：review 或 issue 回答前必须确认目标是 canonical `vllm-project/afd-plugin`，不能把 vLLM-Omni 的知识树、模型规则、远端策略或 rebase 假设带入 AFD。
- AFD-1b：AFD 仓库自己的 `AGENTS.md`、`CLAUDE.md`、`.agents/skills/run-e2e/SKILL.md`、CI workflow 和仓库脚本是权威来源；InferMatrixCopilot 只做只读路由、提示和证据组织。
- AFD-1c：默认路径保持只读；不能自动发 PR 评论、push、改 protected branch，不能要求 AFD runtime 行为因为本 adapter 初始化而改变。

## 2. 上游兼容和历史证据边界

- AFD-2a：`fa25b81a` 的 `pyproject.toml` GPU 可选依赖为 `vllm==0.34.0`。Ascend 安装使用 `docs/installation.md` 中的 vLLM `62d4bc3c` 和 vLLM-Ascend `7dcdb690` 源码配对。复核设备时同时记录 CANN、torch 和 torch-npu 版本。不要从安装约束推断设备验证范围。
- AFD-2e：旧 PCP8 recipe 和 v0.26、v0.30 实验只对原版本、模型与拓扑提供证据。对当前版本按 `docs/support.md` 的验证限制和对应设备记录逐项复核。

## 3. Connector、worker 和平台 review

- AFD-3c：`afd_plugin/connectors/`、`afd_plugin/distributed/` 改动必须审 rank 布局、attention/ffn 数量约束、同步/异步语义、端口/host、进程组生命周期、资源 cleanup 和跨 role 同步失败路径。
- AFD-3d：`afd_plugin/v1/worker/`、`afd_plugin/model_executor/` 改动必须审自动 worker 选择、role-specific runner、Attention/FFN 组件加载边界、scheduler-driven FFN fail-fast、CUDA/ACL graph 模式和 DBO/ubatch 条件。
- AFD-3e：`csrc/gpu/`、`csrc/npu/` 改动必须区分 CUDA 与 Ascend CANN/ACLNN toolchain；NPU op 构建只能在明确 Ascend 环境或显式 `AFD_BUILD_ASCEND_OPS=1` 下作为证据。
- AFD-3f：CUDA `P2pNcclAFDConnector` 只允许 eager 或 `FULL_DECODE_ONLY` CUDA Graph；原生 DBO 只允许两个 ubatch。改 graph/DBO 路径时必须证明 Attention 控制面先传 stage metadata、FFN graph key/cache 与 connector state 在 capture/replay 中一致，其他组合必须在运行前拒绝。
- AFD-3g：Ascend `CAMP2pAFDConnector` 的门禁须按模型、TP、图模式核对。`quant_mode=4` 涉及 MXFP8 传输和专用算子，不能用默认路径的设备结果作证。
- AFD-3h：分别检查 Ascend Async CAM 和 Async Mega 的模型、量化、原生 DBO 和图限制。以 [平台矩阵](components/execution-platforms/architecture.md) 为入口，勿把 Attention 侧 DBO 直接套给 FFN。
- AFD-3i：Ascend MLA + 原生 DBO Full Graph 修改必须同时保持两个 ubatch、`FULL_DECODE_ONLY` 和禁用 speculative decoding 的门禁；每个 stage 独立捕获 `GraphParams`，回放前按 layer-major/stage-minor 合并，AFD 上下文外必须回退到上游 resolver。

## 4. 验证和证据

- AFD-4a：CPU-safe 默认检查是 `uv run pytest`、`uv run pytest -q tests/unit -m "not gpu and not vllm_runtime"`、`uv run ruff check .`、`uv run ruff format --check .`；它们不能证明 GPU/NPU runtime、模型精度或性能。
- AFD-4b：GPU/NPU E2E 必须通过 AFD 仓库 `.agents/skills/run-e2e/SKILL.md` 或仓库测试入口运行，记录 backend、设备数、模型路径、vLLM/vLLM-Ascend/CANN/torch 版本、拓扑、connector、graph/DBO/async 配置和 skipped 原因。
- AFD-4c：性能、精度或硬件支持 claim 必须给可复现证据：硬件型号、软件版本、driver/toolchain、rank 拓扑、命令、日志或 pytest node id；CPU import/config smoke 不能替代硬件证据。
- AFD-4d：changed files 没有命中 adapter route 时，必须把 unmatched path 明确留给 host reviewer 继续人工审，不得把它当作已覆盖。
