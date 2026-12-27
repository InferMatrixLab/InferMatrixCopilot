---
title: "AFD compatibility 规则"
created: 2026-08-06
updated: 2026-12-27
type: rule
tags: [afd-plugin, components, compatibility, review]
sources:
  - "vllm-project/afd-plugin@fa25b81a1d96935e7fe9c4ec93343c5e5a5bf545:afd_plugin/compat/vllm.py"
  - "afd-plugin@a432692:AGENTS.md"
  - "afd-plugin@a432692:afd_plugin/compat/**"
  - "afd-plugin@a432692:docs/design/module/compatibility_and_patches.md"
confidence: high
---

# AFD compatibility 规则

这些规则从 [仓库规则](../../rules.md) 迁入最近 owner，保留原有稳定 ID。

## 代码快速入口（Direct）

`fa25b81a` · 先读 `afd_plugin/compat/vllm.py` 的 `TARGET_VLLM_VERSION`，再按 `docs/installation.md` 核实 Ascend 源码。逐个比对 `compat/patches/` 下覆盖的上游签名、启用条件与退出清理，按 AFD-3a、AFD-3b 和 AFD-I5 验收。

## AFD-3a — patch 必须 upstream-first 且可移除

触发：新增 patch、修改已有 patch 或升级 vLLM/vLLM-Ascend。

- 必须记录精确 upstream file/symbol/version/signature，优先复制对应版本函数，并保持签名和返回类型。
- AFD 差异必须用 `# ### PATCH START: ...` / `# ### PATCH END: ...` 标出；函数上方必须说明 patch reason、行为变化和 upstream/移除条件。
- 禁止在便利的全局 hook 中放置本应属于 AFD model、worker 或 connector 的功能。
- 验收：AFD 和 non-AFD 分支、初始化/失败/shutdown 及需要时的 reload/idempotence 都有 focused tests，并写明移除路径。

## AFD-3b — 上游 API drift 必须直接暴露

触发：访问 vLLM/vLLM-Ascend 结构、添加 fallback 或选择 original-function delegation。

- 必须直接访问预期上游函数和字段，让静态检查和原始错误暴露缺失/改名。
- 禁止用宽泛 `getattr`、`hasattr`、`Any`、`object` 或 `_original_*` delegation 掩盖 drift。只有 `AGENTS.md` 明确允许的超大/不适合内联函数例外才可 delegation，且必须就地解释。
- 验收：当前 pinned signature 对齐，故意缺失字段不会被 fallback 吞掉，保存的 original 不会在 reload 时被 wrapper 覆盖。

patch 生命周期见 [architecture](architecture.md)，版本支持声明见 [仓库规则](../../rules.md)。

## AFD-I5 — 升级 vLLM 或 vLLM-Ascend 基线时，需要同步修改多个文件并做完整审计

- 核对 `pyproject.toml` 可选依赖、`afd_plugin/compat/vllm.py` 和 `docs/installation.md`，按 [仓库规则](../../rules.md) AFD-2a 分开检查 CUDA 与 Ascend 的源码配对。
- 逐条核对 `compat/patches/async_dp_engine.py` 等复制实现的上游来源与版本判断。v0.26 coordinator 的精确守卫仅描述历史代码。验证当前版本支持、版本不匹配和缺失元数据三种情况。
- 复核私有 PyTorch、vLLM 符号以及升级后仍需保留的兼容处理，按平台给出单测和设备验证记录。

<!-- kb:rule status=active since=init-9cae2d2ddaae -->

## AFD-I6 — 临时替换上游符号的代码必须在 `finally` 里还原，并登记到兼容文档

- 这类临时替换包括：包装 `create_forward_context`、在 `Worker.init_device()` 期间替换 runner 符号、包装 V2 capture 的输入准备、安装 full-graph replay hook、给 DBO 临时关闭 metadata cache。它们都必须在 `finally` 里恢复符号和 runner 状态，异常路径也要恢复。
- 需要有测试覆盖恢复逻辑和错误路径。参考 `test_attention_model_runner.py` 对 DBO 规避代码的覆盖。
- 新增的这类替换要写进 `docs/design/module/compatibility_and_patches.md` 的 scoped adaptation 列表，否则升级审计会漏掉它。
- 需要在整个进程生效的替换，应放到 `afd_plugin/compat/patches/`，并走 patch 审查流程。反过来，AFD 自己的功能不要借全局 hook 藏进 patch 模块。
- 保存了原函数的 patch，在模块重载时不能用自己的 wrapper 覆盖已保存的原函数。

<!-- kb:rule status=active since=init-9cae2d2ddaae -->
