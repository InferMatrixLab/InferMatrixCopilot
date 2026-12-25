---
title: Beam 注意力几何缓存
created: '2026-12-25'
updated: '2026-12-25'
type: rule
tags: [vllm-gr, attention-runtime]
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/tests/v1/attention/test_beam_attention_metadata.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/v1/attention/backends/beam_attn_metadata.py
---

# Beam 注意力几何缓存

## GR-GeometryCache — 几何缓存命中仍校验查询

- **触发** 复用 Beam 注意力元数据。
- **必须** 校验当前批次的 Beam 查询形状，只有构建需要普通行长度的新布局时才读取精确长度。
- **禁止** 在缓存命中时无条件读取设备序列长度，或对混合批次套用纯 Beam 的长度假设。
- **验收** 对命中和纯 Beam 路径设置禁止读取断言，异常查询仍须被拒绝。对混合批次的未命中路径核对真实长度。
