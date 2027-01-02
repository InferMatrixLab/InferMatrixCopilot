---
title: "Diffusion 测试替身与类型契约"
created: 2026-10-06
updated: 2026-12-21
type: rule
tags: [vllm-omni, components, diffusion]
sources: ["PR #8418", "PR #8591", "PR #12233", "PR #12646"]
confidence: high
---

# Diffusion 测试替身与类型契约

## DIFF-FIXTURE-1a — streaming executor 替身须保留实际消费的状态与类型

- 触发：修改 `_PipelineBackedEngine`、executor liveness watcher 或 streaming output 测试的 payload/queue helper。
- 强制：替身提供被实际路径读取的 `is_dead` 初值、failure callback 与 health-check 接口，保留已有 streaming 断言和 CPU collection。修复类型收窄时先绑定 `dict.get()` 结果再 `isinstance`，非 dict payload/metadata 仍返回空 dict；queue 构造的类型参数与其真实输出一致。
- 禁止：遗漏 watcher 读取的属性；以删除 streaming 断言、改 CI 路由或跳过变更文件 mypy 解决 fixture 失败；由这次类型改写推断其他合法写法一概错误。固定 `is_dead=False` 只覆盖存活路径，不能证明 fatal teardown 已被测试。
- 验收：目标 streaming module 的 `core_model and cpu` pytest 与变更文件 mypy 门禁通过；若同时宣称死亡处理 coverage，另使替身进入死亡分支并断言 `DIFFUSION_PROC_DEAD` 与 teardown。^[PR #8418]

## DVAE-MOCK-1 — distributed VAE 替身提供实际被消费的 CPU group

- 触发：修改 Distributed VAE batch/patch parallel 测试或 group coordinator mock。
- 强制：当代码读取 cpu_group 时，mock 与 device_group 一同提供它；已有 CPU gloo WORLD 测试使用已初始化的 dist.group.WORLD，保留原 collectives 与分片数值断言。
- 禁止：只模拟 device_group 让新 CPU collectives 报属性错误；以绕过 collective 或删除断言修 fixture。
- 验收：目标 batch_parallel 和 Kandinsky patch-parallel 用例通过 CPU gloo 初始化、执行与 teardown；未运行的其他模块不宣称已验证。 ^[PR #8591]

## DIFF-FIXTURE-1b — TP cache vote 的 CPU group 与真实分歧

- 触发：在 `ExactProjectionCache.project()` 或同类 TP cache 命中投票中，把 accelerator collective 改为 `GroupCoordinator.cpu_group` 上的 host collective；本条是审查条件，不表示该路径已合入或部署。
- 强制：为 CPU/Gloo 分支显式构造 CPU 投票 tensor（例如 `torch.tensor([int(hit)], device="cpu", dtype=torch.int32)`），不要依赖进程或 `torch.device(...)` 上下文的默认 device。若保留 accelerator fallback，则另查其设备与 group 是否匹配；所有 rank 在相同阶段执行相同 collective，只有全员命中才复用缓存。
- 验收：先用非 CPU 默认 device（例如 `meta`）验证送入 CPU group 的 tensor 仍为 CPU；再用有界双 rank Gloo 用例，经真实 `project()` 预热仅一个 rank，断言首轮实际投票为一命中一未命中且两侧重算，随后全命中才复用。直接写内部 cache key 或 mock collective 不能单独证明实际分歧、对称参与或不挂起。性能和设备侧同步收益须另用对应硬件测量。
- 依据：[PyTorch v2.9.0 device context](https://github.com/pytorch/pytorch/blob/v2.9.0/torch/utils/_device.py#L99-L103) 只为未显式指定 device 的构造补默认值；[vLLM v0.35.0 CPU group](https://github.com/vllm-project/vllm/blob/v0.35.0/vllm/distributed/parallel_state.py#L503-L527) 展示传统 group 创建路径。Diffusion 候选实例：[Omni #12233 @ 84b64e5c](https://github.com/vllm-project/vllm-omni/pull/12233/commits/84b64e5c9329989e2392911b15fdcca09c94fff6)、[Omni #12646 @ 83114f6a](https://github.com/vllm-project/vllm-omni/pull/12646/commits/83114f6a0b4e4106c282747185a00a97e8dc6766)。
