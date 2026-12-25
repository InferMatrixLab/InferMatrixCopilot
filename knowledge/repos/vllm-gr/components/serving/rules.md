---
title: 请求渲染、输入校验与延迟输出
created: '2026-12-25'
updated: '2026-12-25'
type: rule
tags: [vllm-gr, serving]
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/tests/benchmarks/open_one_rec/test_http_client.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/entrypoints/grpc/test_grpc_entry.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/entrypoints/openai/test_openai_beam_params.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/entrypoints/openai/beam_search_patch.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/entrypoints/beam_search/test_beam_search_output_processor.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/entrypoints/beam_search/lazy_output.py
---

# 请求渲染、输入校验与延迟输出

## GR-LazyOutput — 首次读取前可序列化

- **触发** 完整 Beam 输出延迟生成字段，或上游序列类改变槽位布局。
- **必须** 按实际字段描述符选择惰性路径。无兼容槽位时使用普通序列，序列化时保留完整公开字段。
- **禁止** 依赖调用方预先读取惰性字段，或通过进程级补丁改变其他输出。
- **验收** 对未访问任何字段的新结果直接执行 pickle 往返，与先访问再序列化及普通序列的字段值逐项比较。

## GR-RenderArgs — 透传非 Beam 渲染参数

- **触发** 修改共用的请求渲染包装器。
- **必须** 保留原位置参数、关键字参数和返回值，在 finally 中恢复请求级预检状态。
- **禁止** 用旧版固定签名截断新增参数，或让计数请求影响下一次生成。
- **验收** 对非 Beam 计数和生成请求检查 `skip_mm_cache`、`tok_params` 的透传。构造渲染失败后验证下一请求状态干净。

## GR-InputBounds — 校验最终请求内容

- **触发** 入口合并覆盖参数或直接构造引擎请求。
- **必须** 按合并后的宽度和截断后的 token 序列校验预算与模型词表，只有缺省宽度才能取默认值。
- **禁止** 用真假值合并吞掉显式零，或在后续项校验前提交部分批次。
- **验收** 覆盖二次覆盖导致的零宽度、截断边界和末项越界 token，非法批次的提交次数必须为零。
