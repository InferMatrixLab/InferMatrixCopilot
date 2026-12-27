---
title: "Deploy 配置与显存预算案例"
created: 2026-07-16
updated: 2026-12-27
type: guide
tags: [vllm-omni, components, config, ci]
entry_points: [vllm_omni/deploy/voxcpm2.yaml]
sources: ["claude-workflow-starter-private@296ea45", "SK-fix-missing-gpu-memory-utilization-diffusion-stage", "SK-fix-voxcpm2-l4-oom-after-rebase", "vllm_omni/deploy/voxcpm2.yaml", "tests/helpers/stage_config.py"]
---

# Deploy 配置与显存预算案例

本页保留 deploy 配置与显存预算的具体诊断材料；可执行门禁已提炼到
[Configuration rules](rules.md) 的 `CONF-*` 规则。运营 runbook 仍以 rebase-agent
仓库为准。

## 多 stage 共卡的 Bagel 加载期 OOM

历史案例中 `MergedColumnParallelLinear.create_weights` 分配失败。把同卡 stage 的最终预算逐项相加，
可发现 stage 0 使用 45%，stage 1 继承当时缺省的 92%。当时通过给 stage 1 显式分配 50%
使合计预算回到卡容量内。该比例只适用于当时的模型、设备和并发组合。
现行门禁见 [CONF-1a](rules.md#conf-1a-多-stage-共卡时-diffusion-stage-必须显式设-gpu_memory_utilization)。
核对 `tests/helpers/stage_config.py` 与最终展开结果，调整模板后重新生成验证。
^[SK-fix-missing-gpu-memory-utilization-diffusion-stage]

## VoxCPM2 在 L4 上的 decode 峰值

历史案例中 prefill 和图捕获成功，decode 静默 30–60 秒后进程被杀。
先核实容器 OOM 记录，再对比权重加载、free VRAM、缓存上限和 decode 分配。
CFM、VAE、LocDiT 可以使用 KV 记账之外的显存。当前 `vllm_omni/deploy/voxcpm2.yaml`
显式设置 `kv_cache_memory_bytes: 6442450944`（6 GiB）。该值生效时，反复调低
`gpu_memory_utilization` 不会缩小指定的 KV 上限。并发或上下文变动后按 [CONF-2a](rules.md)
重新评估，逐项测量并发、批量 VAE 或缓存容量对吞吐的影响。
^[SK-fix-voxcpm2-l4-oom-after-rebase]

## 配置争议先找字段的实际消费者

- 最终逐 stage 配置与 API 顶层 `speech_cache` 的读取边界见 [CONF-3a](rules.md) 和[配置审计](config-audit-plain-language.md)。
- 并行轴是否接线、标准与 headless 入口的等价性见 [CONF-4a、CONF-4b](rules-parallel-topology.md)。
- 冻结拓扑与部署开关的分工见 [CONF-5a](rules-topology-profiles.md)。

## 相关

- schema 与解析链见 [architecture](architecture.md)；启动期并行度×设备容量验收在
  [Model Executor 规则](../model-executor/rules.md)。
