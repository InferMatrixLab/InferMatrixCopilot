---
title: vLLM-GR 版本升级 SOP
created: '2026-12-20'
updated: '2026-12-25'
type: guide
tags: [vllm-gr, ci]
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/docs/design/patch_inventory.yaml
- https://github.com/vllm-project/vllm-gr/pull/1220
---

# vLLM-GR 版本升级 SOP

从[主干隔离规则](../platforms/rules.md)和[升级验收规则](rules.md)开始。复制下列清单到升级 PR，标明未验证项和回滚负责人。

## 1. 准备基线
- [ ] 按平台和 Provider 列出 vLLM、Torch、插件、驱动、镜像和 wheel，区分实测组合与最低要求。明确哪些平台维持旧版。
- [ ] 固定模型版本、样本 ID 和顺序、输入指纹、设备、请求参数及计时边界。保存旧版有序候选、分数、Recall、延迟和生效配置，确认每张目标卡有已审核基线。

## 2. 审计上游差异
- [ ] 对照 `docs/design/patch_inventory.yaml`，逐项标记删除、迁移或保留。检查私有 API、slots、协议字节、跨进程序列化、启动握手、暂停恢复、失败清理和资源所有权。
- [ ] 核对默认算子、编译开关、KV 布局及图捕获变化。优化路径需证明保留自定义 logits 语义，否则使用模型原路径。

## 3. 迁移与安装
- [ ] 在 vLLM-GR 工作树运行 `python -m pytest -q tests/platforms/test_runtime_boundaries.py` 检查主干隔离。确认新增共享路径也受测试保护。
- [ ] 将依赖锁定、安装元数据、运行时检查、CI 镜像、CLI 补丁和对应 Worker 作为同一回滚单元。更新安装与部署文档，在干净环境验证安装后的 wheel。
- [ ] 合并请求参数后再校验整批输入，显式 0 与缺省分开处理。检查非法 rank、越界 token、生成预算和失败后状态清理。

## 4. 正确性验收
- [ ] 检查 Host 测试收集、跳过与取消选择情况。覆盖 Offline、HTTP、gRPC，验证首次访问前的序列化、IPC 回执、Eager、编译、动态批次切换、Graph Replay 和回退计数。
- [ ] 记录初始化后的生效配置，逐样本比较 Top-K 集合、排序、分数，再比较 Pass@K 和 Recall@K。发现漂移时单变量复测，变更编译参数后重建 AOT 缓存。

## 5. 性能验收
- [ ] 对齐硬件、工作负载、输入、预热、重复次数、输出消费和同步边界。保留脚本摘要，同组 A/B 和校准使用相同脚本。计时范围变化时更新协议并重新校准。
- [ ] 保持经审核的阈值。单列通过、真实回退、测试故障、缺少基线。候选基线须经审核，缺基线时标记无法判定。

## 6. 合并和回滚
- [ ] 在 PR 记录全量测试、定向复测和最终 SHA，历史重写后比较 Git tree。对差异涉及的路径补测，列明未重跑的套件、未覆盖硬件、部署变更及回滚步骤。
- [ ] 回滚时同步恢复依赖、对应实现与部署配置，重建受影响的编译缓存并执行冒烟测试。
