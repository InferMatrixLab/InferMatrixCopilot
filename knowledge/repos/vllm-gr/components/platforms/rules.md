---
title: 模型与后端隔离、运行时兼容和编译策略
created: '2026-12-20'
updated: '2026-12-25'
type: rule
tags: [vllm-gr, execution-platforms]
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/tests/ascend/test_qkv_fusion.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/platforms/npu/qkv_fusion.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/ascend/test_eager_execution.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/ascend/test_acl_graph.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/platforms/npu/kv_cache.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/ascend/test_compilation.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/platforms/npu/compilation.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/platforms/test_runtime_versions.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/platforms/compat.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/v1/worker/test_streaming_constrained_head.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/kernels/test_streaming_constrained_head_gpu.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/models/qwen3.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/platforms/test_runtime_boundaries.py
- https://github.com/vllm-project/vllm-gr/pull/1220
---

# 模型与后端隔离、运行时兼容和编译策略

## REV-Isolate — 推理框架主干与模型、后端隔离

- **触发** 修改共享 Engine、Scheduler、请求入口或 Worker 生命周期时，检查新增导入、判断、默认值和注册副作用。
- **必须** 主干只消费公共契约。模型判断和能力声明放入 `vllm_gr/models/`，模型层不判断设备。由 `vllm_gr/platforms/` 组合能力与设备约束，执行细节归入平台或 `vllm_gr/v1/worker/<backend>/`。部署特例留在对应配置。
- **禁止** 在主干或共享 helper 引入模型类、厂商分支和专用开关。保持代码整洁，复用已有接口，删除失效补丁、临时转发和重复适配。
- **验收** 在无需设备插件的环境执行 [运行时边界测试](https://github.com/vllm-project/vllm-gr/blob/main/tests/platforms/test_runtime_boundaries.py)，确认主干不选择具体模型或设备、模型不引用后端、平台负责准入。扩展扫描范围以覆盖新增共享路径。

## GR-ProjectionPolicy — 直接投影保留模型语义

- **触发** 优化路径绕过 `compute_logits`。
- **必须** 模型层确认实际绑定的方法保留原生语义，平台再按执行路径判断是否支持直接投影。
- **禁止** 用权重形状、dtype、模型配置或另一后端的准入结果推断等价性。
- **验收** 对相同权重分别使用原生实现和覆写缩放或归一化的实现。前者验证优化结果，后者验证原方法被调用且输出未改变。

## GR-ProviderPins — 分别验证运行时提供方

- **触发** 原生与外部插件共用设备类型，但依赖版本独立演进。
- **必须** 从实际选中的提供方解析核心库和插件的配套约束，按声明的版本语义处理本地构建后缀。
- **禁止** 把原生版本检查套到外部插件，或将一次验证通过的组合写成最低支持版本。
- **验收** 各自验证受支持的版本组合，再交叉混装并检查启动错误。版本检查通过后仍需验证插件入口。

## GR-CompileScope — 限制编译干预范围

- **触发** 后端在模型构造期调整 AOT 策略。
- **必须** 同时核对编译模式、目标后端与模块类型，退出构造作用域时恢复临时修改。
- **禁止** 全局关闭编译，或让临时钩子影响后续模型。
- **验收** 覆盖目标模块、其他后端和 Eager。注入加载异常后再次构造，确认默认行为恢复。

## GR-ProfileKV — 隔离临时 KV 探测

- **触发** 图捕获或显存探测临时绑定 KV。
- **必须** 按实际层配置预检整组布局，零块探测使用私有临时页，成功和异常退出时都恢复原绑定。
- **禁止** 以首层布局代表全部层，或允许正式执行沿用零块例外。
- **验收** 混入不兼容层时在首次绑定前失败。在绑定后注入异常，逐层核对原缓存对象与工作区生命周期。

## GR-FusionMatch — 验证融合确实生效

- **触发** 升级改变 QKV 归一化或旋转位置编码的算子图。
- **必须** 用目标版本实际产生的算子、视图和动态维度构造匹配测试，并对照未融合输出。
- **禁止** 仅凭模型能运行或手写旧图能匹配就判定融合有效。
- **验收** 在支持的形状上断言命中目标融合，在不支持的形状上验证安全回退，并核对数值。
