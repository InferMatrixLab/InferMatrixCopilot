---
title: CI and benchmark validation for GR upgrades
created: '2026-12-08'
updated: '2026-12-31'
type: rule
tags: [vllm-gr, ci]
sources:
- https://github.com/vllm-project/vllm-gr/blob/1be9820b8badae495d3e70fe024c9cf04d24625c/docker/Dockerfile.npu.ci
- https://github.com/vllm-project/vllm-gr/blob/1be9820b8badae495d3e70fe024c9cf04d24625c/tests/e2e/test_beam_search_performance_npu.py
- https://github.com/vllm-project/vllm-ascend/releases
- https://github.com/vllm-project/vllm-gr/blob/main/tests/benchmarks/beam_search/test_compare_recall_baseline.py
- https://github.com/vllm-project/vllm-gr/blob/main/docs/configuration/README.md
- https://github.com/vllm-project/vllm-gr/pull/1220
- https://github.com/vllm-project/vllm-gr/blob/main/docs/contributing/ci/benchmark_acceptance.md
- https://github.com/vllm-project/vllm-gr/blob/main/.github/workflows/pre-commit.yaml
- https://github.com/vllm-project/vllm-gr/blob/main/.pre-commit-config.yaml
---

# vLLM-GR 开发与升级验收

## REV-Static — 提交前静态检查

- **触发** 在 vLLM-GR 提交、修改提交或推送前。
- **必须** 以待提交版本的 CI 和 `.pre-commit-config.yaml` 为准，运行全量静态钩子，覆盖配置的全部 mypy 版本和测试文件。仅跳过 CI 中独立运行的测试钩子。
- **禁止** 用单一 Python 版本或仅检查改动文件的结果代替全量结果。
- **验收** 修复后重跑全量检查，记录失败项和未覆盖范围。对照 [CI 工作流](https://github.com/vllm-project/vllm-gr/blob/main/.github/workflows/pre-commit.yaml) 和 [钩子配置](https://github.com/vllm-project/vllm-gr/blob/main/.pre-commit-config.yaml) 逐项确认所有 mypy 目标均已执行。

## REV-Upgrade — vLLM 版本升级与回滚

- **触发** 升级 vLLM 或变更平台运行时约束。
- **必须** 按[平台规则](../platforms/rules.md)区分目标版本和保留版本，逐项审计补丁、协议字节、slots、IPC 回执与暂停恢复语义。上游已覆盖的实现应删除并同步补丁清单。
- **NPU 选型** 优先参考适配目标 vLLM 版本和硬件的 vllm-ascend 验证组合，不强制与 GPU 的 Torch 版本一致。记录参考版本、差异及目标设备验证结果。缺少匹配版本时说明选型依据。
- **镜像验收** 核对目标架构的构建来源、实装依赖和加载的算子。使用 `--no-deps` 时验证传递依赖已满足，移除失效的冲突豁免。发布分支或回移提交缺少对应的镜像与设备证据时标记为未验证。
- **禁止** 仅修改依赖文件，或把必须配套的执行器和版本约束拆成无法独立回滚的提交。
- **验收** 按[升级 SOP](runtime-upgrade.md)验证干净环境安装、[请求与输出](../serving/rules.md)、[调度协议](../engine-core/rules.md)、[注意力缓存](../attention/rules.md)和 [Worker 回执](../model-runner/rules.md)。确认安装元数据、镜像、运行检查和对应 Worker 能一起回滚。

## REV-RankParity — Beam 逐样本精度验收

- **触发** 运行时或编译配置改变，要求排序输出兼容旧版。
- **必须** 固定模型、样本顺序和请求宽度，记录引擎初始化后的实际配置。按样本比较 Top-K 集合、有序列表、分数和整体 Recall，记录图回放及回退。
- **禁止** 用聚合指标无显著变化证明排序一致，或将局部兼容开关推广为全局默认。
- **验收** 对必须显式设置的开关，比较器应拒绝缺失和相反值。按[对照实验](https://github.com/vllm-project/vllm-gr/pull/1220#discussion_r4977514077)隔离变量复测，若一个开关影响多个算子，不得据此归因到单个算子。分别标明实验版本、最终代码与各自覆盖的样本。

## REV-PerfProof — 性能基线与版本证据

- **触发** 跨版本比较涉及脚本、计时边界、运行方式或目标设备变化，或需要复核单轮超线。
- **必须** 核对硬件、负载、输入指纹、预热、输出物化、解码与同步。保留脚本摘要，同组 A/B 和校准使用相同脚本。跨版本对照时，脚本摘要用于溯源，单凭摘要差异无法判定回退。计时语义改变后更新协议并重新校准。
- **禁止** 直接用候选数据覆盖已审核基线，或对缺少匹配基线的设备宣称性能持平。
- **NPU Beam 门禁** 按[性能测试入口](https://github.com/vllm-project/vllm-gr/blob/1be9820b8badae495d3e70fe024c9cf04d24625c/tests/e2e/test_beam_search_performance_npu.py)区分首轮对已审核基线的比较、多轮候选校准和[配对复测](runtime-upgrade.md)。分别标明参考值、运行方式和结论。候选均值或加测结果不能抵消首轮门禁失败。
- **验收** 按[门禁协议](https://github.com/vllm-project/vllm-gr/blob/main/docs/contributing/ci/benchmark_acceptance.md)分别报告测量故障、无法判定及真实回退。记录全量、复测和最终提交，核对代码树与未覆盖路径。

## GR-DeployCache — 核对服务端编译配置

- **触发** 部署或基准任务修改影响编译图的选项。
- **必须** 将选项合并到实际创建引擎的配置中，保留相邻字段。服务端和离线任务分别重建受影响的 AOT 产物。
- **禁止** 仅修改请求客户端、复用旧图，或把单个部署的选项设为全局默认。
- **验收** 冷启动与缓存重载后读取引擎生效值，用固定样本回放并按 REV-RankParity 核对结果。验证未指定该选项的其他部署仍用原默认值。
