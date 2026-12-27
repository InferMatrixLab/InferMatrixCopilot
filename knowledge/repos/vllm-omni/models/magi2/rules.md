---
title: "MAGI-2 BF16 routed MoE 规则"
created: 2026-10-06
updated: 2026-12-27
type: rule
tags: [vllm-omni, models]
sources: ["PR #7206", "vllm_omni/diffusion/models/magi2/layers/__init__.py", "vllm_omni/diffusion/models/magi2/layers/cuda/mh_moe.py", "vllm_omni/diffusion/models/magi2/layers/cuda/fused_moe_kernels.py", "vllm_omni/diffusion/models/magi2/layers/musa/mh_moe.py", "tests/diffusion/models/magi2/test_bf16_moe_wiring.py"]
---

# MAGI-2 BF16 routed MoE 规则

## Direct 代码快速入口

| PR 描述信号 | 规则组 | 第一批源码 |
|---|---|---|
| MAGI-2 / magi2 平台分派 | `MAGI2-MOE-1a` | `vllm_omni/diffusion/models/magi2/layers/__init__.py` → `native`、`cuda`、`musa`、`npu` |
| BF16 dispatch、packing/cache、route buffer、reload/device move | `MAGI2-MOE-1a` | `vllm_omni/diffusion/models/magi2/layers/cuda/mh_moe.py::Magi2MultiHeadMoE`；`vllm_omni/diffusion/models/magi2/modeling_magi2.py` 的 weight-loading caller |
| grouped GEMM、SwiGLU7、head/expert routing、launch config | `MAGI2-MOE-1b` | `vllm_omni/diffusion/models/magi2/layers/cuda/fused_moe_kernels.py::invoke_fused_moe_bf16`；`tests/diffusion/models/magi2/test_moe_kernel_contract.py` |

## MAGI2-MOE-1a — Fused BF16 dispatch 必须保留 eligibility 和派生 cache 失效

- 触发：修改 `Magi2MultiHeadMoE._local_forward`、gate/up packing、route buffer 或 checkpoint reload。
- 强制：先查 `layers/__init__.py` 的 native 默认与 CUDA、MUSA、NPU 专用实现。CUDA 和 MUSA 的 BF16 fused 路径要求 eager、`MAGI2_DETERMINISTIC != "1"` 且未在编译。CUDA 还要求至少 4096 tokens，MUSA 无此门槛。未命中该分支时，CUDA/MUSA 仍可经路由排序进入 `triton_mh_moe_forward`。^[tests/diffusion/models/magi2/test_bf16_moe_wiring.py]
- 缓存：gate/up 相邻行打包，按参数身份、storage pointer、可用的 `_version`、device 与 dtype 失效。无 version 的 inference tensor 在显式 reload 时仍须清理。设备迁移或 `_apply` 清派生权重与 route buffer。按上界容量复用或扩容，实际 padded count 留在设备端，超过有效前缀的 block 提前返回。
- 禁止：恢复已移除的 opt-in 环境变量，每次 forward 复制全部 expert 权重，用 `.item()` 读取 padded count，保存派生权重到 checkpoint，或跨 reload 继续使用旧 storage。
- 验收：覆盖 CUDA 4095/4096、MUSA、CPU、非 BF16、deterministic、compile、空输入、inplace/mmap/inference reload、设备移动与 buffer 扩容。用真实 head/expert 数独立量缓存和 packing 成本，区分算子结果与视频 E2E。^[PR #7206]

## MAGI2-MOE-1b — Routed GEMM 必须保持 head 归属、数值与 launch 合同

- 触发：修改 BF16 grouped gate/up、down kernel、routing layout、SwiGLU7 或 launch config。
- 强制：按 local head 加 expert bank offset，gate/up 相邻行配对，FP32 累加后做 clamped SwiGLU7（gate ≤ 7、up 在 [-7, 7]、alpha 1.702、up + 1）。中间结果写 BF16，down 另用 FP32 累加且只乘一次 route weight，再转 BF16，按 top-k 恢复 token/head。
- 启动前检查 BF16 A/B/C、连续输出与路由权重、一维整数路由 buffer、设备一致、非空匹配维度、偶数 gate/up、正 top-k、按 block 对齐的容量和允许的 launch 参数。missing expert 的 down 结果置零，int64 offset 计算前建立越界和 padding mask。
- 禁止：将分段 BF16 舍入说成全程 FP32 或逐位一致，重复加权、混用 head/expert 索引，或用缺失 BF16 atomic add 判定不依赖该操作的路径不可用。
- 验收：覆盖非法参数、非整除 K/N、padding、空输入、missing expert、多 head、top-k、一次加权和 int64 offset。以明确容差对比独立 native/CPU reference，确认实际分派。性能报告保留平台、warmup、cache 与算子边界。^[PR #7206]
