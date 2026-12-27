---
title: "Mage-VL 离线调用路径"
created: 2026-09-05
updated: 2026-12-27
type: architecture
tags: [vllm-omni, models, model-executor]
sources: [recipes/Microsoft/Mage-VL.md, examples/offline_inference/mage_vl/end2end.py, tests/examples/offline_inference/test_mage_vl.py]
confidence: high
entry_points: [examples/offline_inference/mage_vl/end2end.py, tests/examples/offline_inference/test_mage_vl.py]
---

# Mage-VL 离线调用路径

`examples/offline_inference/mage_vl/end2end.py` 负责检查本地 Mage 仓库、媒体文件与依赖，
再为 Microsoft 的参考脚本构造命令。图像、视频和连续片段的参数分别核对。
流式片段需要额外依赖 `mamba_ssm`。codec 与逐帧输入的依赖不同，按
`recipes/Microsoft/Mage-VL.md` 校验。离线入口不包含常驻服务或会话管理。
旧实验服务只适用于 `44d3ae10`，见该版 `vllm_omni/experimental/fullduplex/mage_vl/`。
