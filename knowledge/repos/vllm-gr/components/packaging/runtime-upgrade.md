---
title: vLLM-GR 版本升级 SOP
created: '2026-12-20'
updated: '2026-12-31'
type: guide
tags: [vllm-gr, ci]
sources:
- https://github.com/vllm-project/vllm-gr/blob/1be9820b8badae495d3e70fe024c9cf04d24625c/docker/Dockerfile.npu.ci
- https://github.com/vllm-project/vllm-gr/blob/1be9820b8badae495d3e70fe024c9cf04d24625c/docs/getting_started/installation/npu.md
- https://github.com/vllm-project/vllm-gr/blob/1be9820b8badae495d3e70fe024c9cf04d24625c/tests/ascend/test_npu_worker_lifecycle.py
- https://github.com/vllm-project/vllm-gr/blob/1be9820b8badae495d3e70fe024c9cf04d24625c/tests/e2e/test_beam_search_performance_npu.py
- https://github.com/vllm-project/vllm-ascend/blob/c6768860a2f346b9c19cb39276fe46f91b7ee665/.github/vllm-release-tag.commit
- https://github.com/vllm-project/vllm-gr/pull/1430
- https://github.com/vllm-project/vllm-gr/pull/1439
- https://github.com/vllm-project/vllm-gr/blob/main/docs/design/patch_inventory.yaml
- https://github.com/vllm-project/vllm-gr/pull/1220
---

# vLLM-GR 版本升级 SOP

从[主干隔离规则](../platforms/rules.md)和[升级验收规则](rules.md)开始。复制下列清单到升级 PR，标明未验证项和回滚负责人。

## 1. 准备基线
- [ ] 在新旧推理环境分别保存 `python -m pip freeze --all`、`python -m pip inspect`、`python -m pip check` 的输出及退出状态。记录 GR、vLLM 和自定义算子提交，区分基础镜像标签、多架构索引摘要、目标架构 manifest 摘要和最终镜像摘要。确认旧镜像可拉取，分享前去除凭据及私有地址。
- [ ] 记录自定义算子 wheel 和进程实际加载的共享库（如 `custom_ops_lib*.so`）的路径及 SHA256。即使包版本相同，摘要不同时也要核对补丁、工具链与目标 SoC。做单变量对照前固定同一份算子产物，否则单列差异。
- [ ] 按平台和 Provider 列出 vLLM、Torch、插件、驱动、镜像和 wheel，区分实测组合与最低要求。明确哪些平台维持旧版。
- [ ] 固定模型版本、样本 ID 和顺序、输入指纹、设备、请求参数及计时边界。保存旧版有序候选、分数、Recall、延迟和生效配置，确认每张目标卡有已审核基线。

## 2. 审计上游差异
- [ ] 按升级规则选择 [vllm-ascend 参考版本](https://github.com/vllm-project/vllm-ascend/releases)，对照对应标签下的依赖与镜像，逐项列出 Torch、torch-npu、CANN、Triton-Ascend 的参考值与拟用值。原生 NPU 后端不引入 vllm-ascend 运行时依赖。
- [ ] 暂无匹配发行版时，从开发分支的 [`.github/vllm-release-tag.commit`](https://github.com/vllm-project/vllm-ascend/blob/c6768860a2f346b9c19cb39276fe46f91b7ee665/.github/vllm-release-tag.commit) 核对适配目标，固定参考提交，区分开发目标与正式发布组合。若需偏离，说明原因并在目标 NPU 验证驱动、Attention 和 ACL Graph 回放。
- [ ] 从镜像构建实际使用的索引检查 Python、ABI、架构与 glibc 匹配的 wheel，记录来源及 SHA256。比较新旧 wheel 的 `METADATA` 和传递依赖，确认专用源与公共源各自能提供哪些构建。
- [ ] 对照 `docs/design/patch_inventory.yaml`，逐项标记删除、迁移或保留。检查私有 API、slots、协议字节、跨进程序列化、启动握手、暂停恢复、失败清理和资源所有权。
- [ ] 核对默认算子、编译开关、KV 布局及图捕获变化。优化路径需证明保留自定义 logits 语义，否则使用模型原路径。

## 3. 迁移与安装
- [ ] 对照安装声明、镜像实装版本和服务导入路径。使用 Triton-Ascend 覆盖包时，先装上游 Triton 和目标 wheel 所需依赖（如 `llnl-hatchet`），最后安装覆盖包。检查 Ascend 后端注册和 `pip check` 结果，核对依赖采集脚本是否仍豁免旧版 NumPy 冲突。
- [ ] 针对目标 wheel 复核补丁上下文，分别检查 Torch 与其他 launcher 最终生效的 `-std=` 参数。若上游已满足 Torch 头文件要求，删除本地 C++20 补丁。在空缓存执行 Torch launcher 冷编译和真实算子测试。
- [ ] 在 vLLM-GR 工作树运行 `python -m pytest -q tests/platforms/test_runtime_boundaries.py` 检查主干隔离。确认新增共享路径也受测试保护。
- [ ] 将依赖锁定、安装元数据、运行时检查、CI 镜像、CLI 补丁和对应 Worker 作为同一回滚单元。更新安装与部署文档，在干净环境验证安装后的 wheel。
- [ ] 合并请求参数后再校验整批输入，显式 0 与缺省分开处理。检查非法 rank、越界 token、生成预算和失败后状态清理。

## 4. 正确性验收
- [ ] 在已分配设备上分别启动新旧原生容器，核对可见卡数量、型号、源码导入路径和实际张量运算。遇到 `EBUSY` 时先区分驱动枚举失败和模型执行失败，检查预约、设备映射、驱动挂载与进程权限。避免将单机特权配置推广为默认。若用 PRoot 运行导出的文件系统，标注运行方式并在原生容器复核性能。
- [ ] 若 Transformers 或 Tokenizers 版本变化，对照特殊标记、清理选项、批量解码及 vLLM 线程池路径。用真实模型比较输入 token 和排名，标明未覆盖的路径。
- [ ] 检查 Host 测试收集、跳过与取消选择情况。覆盖 Offline、HTTP、gRPC，验证首次访问前的序列化、IPC 回执、Eager、编译、动态批次切换、Graph Replay 和回退计数。
- [ ] 记录初始化后的生效配置，逐样本比较 Top-K 集合、排序、分数，再比较 Pass@K 和 Recall@K。发现漂移时单变量复测，变更编译参数后重建 AOT 缓存。

## 5. 性能验收
- [ ] 单轮超线时，在同一物理卡上用相同的运行方式和独立缓存做配对复测。每对分别重建两版引擎，平衡 A→B 与 B→A 的次数。记录顺序、各批次延迟、FULL Decode 回放和回退次数。若仅 B=1 异常，增加 B=1 配对轮次并保留其他批次作对照。
- [ ] 以独立启动的引擎对为单位统计波动，避免将同次启动的连续请求当成独立重复。预热或计时次数不同的加测单列。
- [ ] 对齐硬件、工作负载、输入、预热、重复次数、输出消费和同步边界。保留脚本摘要，同组 A/B 和校准使用相同脚本。计时范围变化时更新协议并重新校准。
- [ ] 保持经审核的阈值。单列通过、真实回退、测试故障、缺少基线。候选基线须经审核，缺基线时标记无法判定。

## 6. 合并和回滚
- [ ] 对发布分支和回移 PR 单独检查 CI 触发条件，将构建与设备结果绑定到对应提交、镜像摘要和硬件。主线通过不能代替发布分支验证。
- [ ] 在 PR 记录全量测试、定向复测和最终 SHA，历史重写后比较 Git tree。对差异涉及的路径补测，列明未重跑的套件、未覆盖硬件、部署变更及回滚步骤。
- [ ] 回滚时同步恢复依赖、对应实现与部署配置，重建受影响的编译缓存并执行冒烟测试。
