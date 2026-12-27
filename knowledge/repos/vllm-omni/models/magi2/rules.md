---
title: "MAGI-2 MoE 与 mHC 规则"
created: 2026-10-06
updated: 2026-12-27
type: rule
tags: [vllm-omni, models]
sources: ["PR #8510", vllm_omni/diffusion/models/magi2/layers/native/mhc.py, vllm_omni/diffusion/models/magi2/layers/musa/mhc.py, tests/diffusion/models/magi2/test_mhc_stream_contractions.py, "PR #7206", "vllm_omni/diffusion/models/magi2/layers/__init__.py", "vllm_omni/diffusion/models/magi2/layers/cuda/mh_moe.py", "vllm_omni/diffusion/models/magi2/layers/cuda/fused_moe_kernels.py", "vllm_omni/diffusion/models/magi2/layers/musa/mh_moe.py", "tests/diffusion/models/magi2/test_bf16_moe_wiring.py"]
---

# MAGI-2 MoE 与 mHC 规则

## Direct 代码快速入口

| PR 描述信号 | 规则组 | 第一批源码 |
|---|---|---|
| mHC、FP32 收缩、stream-major 布局 | `VLLM-OMNI-PR8510-MHC-FP32-MUSA` | `layers/native/mhc.py` 与 `layers/musa/mhc.py` |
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

## VLLM-OMNI-PR8510-MHC-FP32-MUSA — MAGI-2 mHC 收缩的 MUSA 形态必须保留 einsum 回退、误差界与 stream-major 布局

- 触发：修改 `vllm_omni/diffusion/models/magi2/layers/{native,musa}/mhc.py` 中 `MHCHandler` 的 `apply_pre`、stream mix（`hyper_connect`）、`compute_logits`、`_stream_major_normed` 或 `__init__` 里的平台分派；或改动 mHC stream contraction 的精度、dtype 与内存布局。
- 强制：`a42ea47c` 在 `layers/__init__.py` 选择实现，native 初始化 `fp32_stream_contractions=False`，MUSA 子类初始化为真。仅 MUSA 上 `apply_pre` 与编译态 stream mix 使用 FP32 逐元素乘加，`apply_pre` 输出保持流的输入 dtype；`compute_logits` 按流拆 K 为分批 matmul（`bmm`）加求和，其 dtype 跟随操作数：`_stream_major_normed` 把归一输出 cast 到 `self.dtype`，`bmm` 使用的 `phi_fused` 不做额外 FP32 cast，因此只有这些操作数本身是 FP32 时该 matmul 才是 FP32，不得写成无条件 FP32 matmul。FP32 逐元素形态只接受 exact-shaped `[T, N]` 系数、流 dtype（fp32/bf16/fp16）且不在 autocast 中；该准入不含流数条件，exact-shaped `[T, 1]` 单流系数同样满足 FP32 分支。broadcast 系数、float64、mixed-dtype、autocast、额外 rank 输入必须继续走 einsum 路径并保留其原有错误（mixed-dtype/额外 rank 抛 RuntimeError）。非 MUSA 平台必须与 einsum/matmul 形式逐位一致（rtol=0、atol=0）；共享层 `vllm_omni/diffusion/layers/mhc.py` 不得为此改动，eager MUSA 的 mix 仍走 #7261 的 Triton kernel。
- 强制：编译态下 `_stream_major_normed` 在 `[tokens, streams, hidden]` 视图上做 norm，并以 `as_strided` 钉住 stream-major buffer 的 strides，让 fused norm kernel 自己写出稠密 `[streams, tokens, hidden]` 布局、`bmm` 原地读取；数值型 compile 测试必须钉住 Inductor 确定性（`torch._inductor.config.deterministic` 与 `test_configs.force_filter_reduction_configs`），否则每次编译 benchmark reduction config 会改变位数。
- 禁止：把 MUSA 形态做成唯一路径或改变非 MUSA 数值；把 `compute_logits` 声称或审成无条件 FP32 matmul——其 dtype 由 `self.dtype` 的归一输出与未 cast 的 `phi_fused` 决定；eager 中先把乘积 round 到流 dtype 再求和（乘积必须在 FP32 中形成）；吞掉 einsum 路径对非法输入的报错；给 FP32 分支加入流数排除，或声称/要求单流输入走 einsum 路径——单流只受数值约束，测试不断言其走了哪条分支；用裸 `.contiguous()` 声称已消除 Inductor 下的拷贝（clone 会融合进 reduction 并保持 token-major 布局）；声称端到端 bitwise 一致——生成结果相对 einsum 形态确有差异（视频 PSNR 24.9 dB、音频 37.4 dB），幅度与无关的 SP4xCFG2→SP8xCFG1 切换（24.0 dB、38.0 dB）相当，只能按此格式论证差异可接受。
- 验收：`tests/diffusion/models/magi2/test_mhc_stream_contractions.py` 的 CPU 用例分别实例化 native 与 MUSA handler：非 MUSA 三种流 dtype 下 `apply_pre` 与 einsum、`compute_logits` 与 `flattened @ phi` 参考逐位一致；`is_compiling()` 下 MUSA 的 mix 走 `_mhc_mix_fp32`、其他平台走 `forward_native`；MUSA `apply_pre` 对 FP64 参考满足“一次输出舍入 + 2×项数×2^-24×幅值 + tiny”的界，且与先 round 再求和的结果不逐位相等；broadcast/float64 保持 einsum 数值，单流结果与 einsum 完全一致（仅数值断言，不断言分支），mixed-dtype/额外 rank 仍抛 RuntimeError；`_mhc_mix_fp32` 保留 float64；`compute_logits` 在 FP32 操作数下按流拆 K 并满足同类 FP64 误差界。CPU 用例只证明形态与误差界，不构成真实 MUSA 硬件上的性能或 parity 证据。^[PR #8510]

<!-- kb:rule status=active since=v0.30.0 -->
