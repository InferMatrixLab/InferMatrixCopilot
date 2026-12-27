---
title: "模型代码入口与 registry 快照"
created: 2026-07-16
updated: 2026-12-27
type: guide
tags: [vllm-omni, models]
sources: [vllm_omni/model_executor/models/registry.py, vllm_omni/diffusion/registry.py, vllm_omni/config/pipeline_registry.py, vllm_omni/deploy/, "PR #5885", "PR #6354", "PR #6727", "PR #5918"]
---

# 模型代码入口与 registry 快照

本页提供模型描述到代码目录的自动定位入口，不维护逐模型 class 映射。下方计数是
`main @ a42ea47c`（2026-12-27 校验）快照，数字会漂移，不能凭它断言“不支持”。

## Direct 模型代码入口

从 PR title/body 提取模型名、architecture 或 `model_type`，一次性搜索：

1. `vllm_omni/model_executor/models/registry.py::_OMNI_MODELS`
2. `vllm_omni/diffusion/registry.py::_DIFFUSION_MODELS`
3. `vllm_omni/config/pipeline_registry.py::OMNI_PIPELINES`

registry tuple 给出 folder、module 和 class 后，直接进入：

- AR/omni：`vllm_omni/model_executor/models/<folder>/`
- diffusion：`vllm_omni/diffusion/models/<folder>/`

命中 `OMNI_PIPELINES` 时继续打开对应 pipeline 定义，补齐多 stage 的所有模型目录。若正式
名称和目录 slug 不同（如 MiniCPM-o → `minicpmo_4_5`），以 registry 结果为准；若一个
模型同时命中 AR 和 diffusion（如 GLM-Image），两个目录都进入初始 scope。然后再用
changed files 校验是否还跨到 `model_extras/`、`stage_input_processors/` 或 serving
adapter。已有专属知识 owner 可从 [models index](_index.md) 按名称进入。

## 四个注册点与计数

| 注册点 | 位置 | 计数 |
|---|---|---|
| AR/omni 架构 | `model_executor/models/registry.py` `_OMNI_MODELS` | 124 个架构名 / 53 个目标模块 |
| Diffusion pipeline | `diffusion/registry.py` `_DIFFUSION_MODELS` | 109 条 pipeline / 76 个目标模块 |
| Pipeline（model_type） | `config/pipeline_registry.py` `OMNI_PIPELINES` | 122 个 key |
| Deploy YAML | `vllm_omni/deploy/**/*.yaml` | 218 份 |

从 `44d3ae10` 更新至 `a42ea47c`。AR 新增 39、移除 4 个架构，Diffusion 新增 44、移除 1 个，
另有 `Pi0Pipeline` 的模块从 `pi0` 迁到 `pi.pi0`。模块名中的点代表目录层级。
`OMNI_PIPELINES` 新增 65、移除 2 个键。还须检查键对应的实现，例如 `cosyvoice3`
现在由 `resolve_cosyvoice3_pipeline` 选择配置。部署配置新增 134、移除 5 份。
`dots.tts` 和 `Dynin-Omni` 已移除，历史材料不能证明当前可用。新模型先核对上方
三个注册表、部署配置与测试。`MAGI-2` 的专属约束见 [模型入口](magi2/_index.md)。

## 历史变更与适用边界

以下历史增减仅适用于对应 PR，不用于计算当前总量。

PR #5885 adds `MiniMaxH3TextEncoder`, the opt-in `minimax_h3_disaggregated` pipeline key,
and regular/Turbo deployment profiles. It preserves bare H3's fused single-stage fallback;
the split topology is selected only by its explicit deploy config. ^[PR #5885]

PR #6089 新增 `nemotron_labs_voicechat_duplex.yaml`，因此只增加 deploy profile；它没有
增加 AR/diffusion registry architecture 或 `OMNI_PIPELINES` key。PR #6354 将既有 offline、
streaming 与 duplex 三份 Nemotron VoiceChat deploy profile 改为各自的 fast defaults，但未新增 deploy
YAML、模型族、AR/diffusion registry architecture 或 `OMNI_PIPELINES` key。^[PR #6089] ^[PR #6354]

PR #6634 adds Omni-DuplexEval benchmark support without changing the AR registry, diffusion
registry, `OMNI_PIPELINES`, or deploy-YAML inventory. Its MiniCPM-o duplex endpoint is an
evaluation consumer, not a new model registration or deploy profile. ^[PR #6634]

PR #6664 only extends BF16 autocast for MossAudioTokenizer v2 decode on NPU; it does not
change any AR/diffusion registry, `OMNI_PIPELINES`, or deploy-YAML inventory. ^[PR #6664]

当时对比历史快照（`39c16d75`）：AR 架构 88→81，diffusion pipeline 65→64，
OMNI_PIPELINES 57→55，deploy 86→84。PR #6353 删除 AudioX 的 diffusion registry、
processor/extras/recipe/examples/tests，并删除 MammothModa2 Preview/Dev 共用的七个 AR
architecture、两个 pipeline key、两个 deploy YAML 及其 tokenizer/config/AR/DiT/bridge。
因此当时 active owner 与 catalog 不再声明这两个家族；diffusion text-to-audio 的 first-party
示例只剩 Stable Audio，Audex 的 TTA 仍是独立两阶段 autoregressive 路径。^[PR #6353]

PR #6357 删除 `DreamIDOmniPipeline` 和 `MagiHumanPipeline`，以及相应的模型目录、MagiHuman
extras、测试、文档和唯一共享的 `x_to_video_audio` offline 示例；这两个家族不再是当前
first-party 支持，下面的 registry/owner 清单不将其列为 active。两页保留为历史 tombstone，
不得作为可运行支持或能力证据。RFC #5996 最初讨论的是 CI delist；本 PR 的合并代码和 PR
body 明确扩大为完整 first-party 删除。^[PR #6357] ^[Issue #5996]

PR #6694 恢复 MammothModa2-Preview 和 MammothModa2-Dev：七个 AR architecture、
`mammoth_moda2`（AR→DiT）与 `mammoth_moda2_ar`（AR-only）pipeline key，以及对应两份
deploy YAML 回到 active inventory。Preview/Dev 的实现、prompt/extras 与 AR→DiT bridge 共享
`mammoth_moda2` 家族；理解路径使用 AR-only topology，Dev 的 supported-model 表仅声明 AR-only
image understanding。详见 [MammothModa2 owner](mammoth-moda2/_index.md)。^[PR #6694]

PR #6619 删除独立的 `minicpmo_4_5_duplex.yaml`，将 duplex 配置并入全部 shipping MiniCPM-o
profile，因此 deploy inventory 84→83；这是 profile 合并，不是 MiniCPM-o 能力删除。^[PR #6619]

PR #6559 增加 `mimo_audio_5090d.yaml`，使 deploy inventory 83→84；这是 MiMo-Audio 的
社区 1× RTX 5090/5090D 32 GB recipe profile，不增加 registry 架构或 pipeline key，且不构成
其他 Blackwell SKU、online serving、性能或音质的支持证明。^[PR #6559]

PR #4820 将 `WanDMDPipeline` 注册为 Wan2.2 的同实现入口，因此 diffusion pipeline
计数回升至 65；它不是新的模型族或新的 `OMNI_PIPELINES` key。^[PR #4820]

PR #6727 does not change any registry or deploy inventory, but the upstream supported-model
table adds Intel GPU checkmarks for Qwen-Image and Qwen-Image-2512, Krea 2, Wan2.2-VACE,
Boogu-Image, OmniVoice, VoxCPM2, Qwen3-TTS CustomVoice, Ming-omni-tts dense 0.5B,
and Gepard-1.0. This is table-declared Intel GPU support; it is not a claim that
every model has a recipe, an online-serving validation, performance data, or validation on
hardware other than the PR's XPU lane. ^[PR #6727]

SANA-Video 2B 新增 native `SanaVideoPipeline`（T2V）和
`SanaImageToVideoPipeline`（I2V），二者共用 `sana_video` 模型族目录；它没有新增
`OMNI_PIPELINES` key 或 deploy YAML。模型专有的 checkpoint、VAE 和 adapter 边界见
[SANA Video](sana-video/_index.md)。^[PR #5508]

## AR/omni 模型族（53）

ace_music_flash、alpamayo2_edge、alpamayo2_super、audex、audio8_tts、auk、aura_omni、bagel、
breeze_tts_2、chatterbox、confucius4_tts、cosyvoice3、covo_audio、fish_omni、fish_realtime、
fish_speech、gepard、glm_image、glm_tts、haru、higgs_audio_v2、higgs_audio_v3、hunyuan_image3、
indextts2、lfm3_audio、lfm3_omni、magenta_realtime_3、mammoth_moda2、mimo_audio、ming3_audio、
ming3_tts、ming_flash_omni、ming_image、ming_tts、minicpmo_4_5、minimax_h3、minimax_music3、miso_tts、
moss_tts、moss_tts_nano、nemotron_voicechat、omnivoice、personaplex、phonon、qwen2_5_omni、qwen3_omni、
qwen3_tts、response_judge、step_audio2、vibevoice、voxcpm2、voxtral_tts、yue2

## Diffusion 模型族（76）

abot_world、alpamayo2_edge、alpamayo2_super、anima、auk、bagel、boogu_image、causvid_wan、cosmos3、
cosmos3_nano_sim_auto、cosmos3_nano_sim_bimanual、depth_anything_3、diffusers_adapter、dreamzero、
ernie_image、flux、flux2、flux2_klein、flux3、glm_image、gr00t、helios、hidream_o1_image、
hunyuan_image3、hunyuan_video、hy_nomas、internvla_a1、invoker_render、kandinsky6、krea2、kyutai_aura、
lance、lingbot_video、lingbot_world、longcat_audiodit2、longcat_image、longcat_video、ltx2、magi2、
mammoth_moda2、ming_flash_omni、ming_image、minimax_h3、mossimage、motubrain2、nextstep_1_1、omnigen2、
omnivoice、ovis_image、p_image_oss、pan2、physis.h3、physis.ltx、physis.wan、pi.pi0、pi.pi05、praxis1、
qwen_image、qwen_image_21、regenerate_ic、sam3、sam3d_body、sana_video、sana_wm、sd3、sdxl、seedvr2、
sensenova_u1、stable_audio、stable_audio_3、taomate_h3、taomate_r1、video_depth_anything、vidu_s3、
wan2_2、z_image

## OMNI_PIPELINES key（122）

Gr00tN1d7、abot_world、ace_music_v1_flash、alpamayo2_edge、alpamayo2_super、arktts、audex_s2s、
audex_thinker_only、audex_tta、audex_tts、auk、aura_omni、aura_omni_judged、bagel、bagel_single_stage、
bagel_think、bailing_moe_v3_audio、bailing_moe_v3_audio_thinker_only、breeze、causvid_wan、
chatterbox、confucius4、confucius4_tts、cosmos3_nano_sim_auto、cosmos3_nano_sim_bimanual、
cosmos3_nano_sim_transfer、cosmos3_omni_deploy、cosmos3_policy、cosyvoice3、covo_audio、dreamzero、
fish_atd、fish_omni、fish_omni_thinker、fish_qwen3_omni、fish_realtime_duplex、
fish_realtime_duplex_drama3、fish_realtime_duplex_qwen3_tts、gepard、glm_image、glm_tts、
gradium_phonon_tts、haru、higgs_audio_v2、higgs_multimodal_qwen3、hunyuan_image3_ar、
hunyuan_image3_dit、hunyuan_image_3_moe、hunyuan_video_15、indextts2、indextts2_5、invoker_render、
joyai_vl_interaction、joyai_vl_interaction_asr、lance、lfm3_audio、lfm3_audio_text、lfm3_omni、
lfm3_omni_text、lingbot_world、lingv3_tts、longcat_audiodit、magenta_realtime_3、mammoth_moda2、
mammoth_moda2_ar、mimo_audio、ming3_audio_tts、ming3_tts、ming_flash_omni、ming_flash_omni_image、
ming_flash_omni_thinker_only、ming_flash_omni_tts、ming_image、ming_tts、ming_tts_moe、minicpmo_4_5、
minicpmo_4_5_thinker_only、minimax_h3_disaggregated、minimax_h3_disaggregated_decode、
minimax_h3_s0_only、minimax_music3、miso_tts、moss_image、moss_tts_delay、moss_tts_local、
moss_tts_nano、moss_tts_realtime、motubrain2、nemotron_labs_audex、nemotron_labs_voicechat、
nemotron_voicechat、omnivoice、personaplex、physis_h3、physis_ltx、physis_wan、pi0、pi05、qwen2_5_omni、
qwen2_5_omni_thinker、qwen2_5_omni_thinker_only、qwen3_omni_moe、qwen3_omni_moe_resumable、
qwen3_omni_moe_thinker、qwen3_omni_moe_thinker_only、qwen3_tts、qwen3_tts_fused、
realtime_venus_omni、sage_interaction、step_audio_2、step_audio_2_asr、step_audio_2_think、
taomate_h3、taomate_r1、vibevoice、voxcpm2、voxtral_tts、wan2_2、wan2_2_eg、wan2_2_egd、wan2_2_ti2v、
yue2

`diffusers_adapter` 是通用 diffusers 桥；`Gr00tN1d7` 保留其大小写，`qwen3_omni_moe` 是 resolver key。

注意：单 stage diffusion 模型**多数不在** `OMNI_PIPELINES`（引擎为它们生成
默认 diffusion stage 配置,见 [Config 组件](../components/configuration/architecture.md)）;
但存在例外——omnivoice、Gr00tN1d7、lance、dreamzero 等单 stage
家族也有显式 key,勿以"在不在 OMNI_PIPELINES"倒推 stage 数。

## 重派生方法

```bash
python tools/audit_vllm_omni_release.py \
  --from 44d3ae10 \
  --to a42ea47c \
  --repo <vllm-omni-checkout> \
  --mode report-only
```

命令从 Git 对象读取 registry，不 import vLLM；机器基线与完整维护步骤见
`adapters/vllm_omni/release_baseline.yaml` 和
`doc/contributing/release-maintenance.md`。

已有专属沉淀页的模型见 [models/_index](_index.md)；没有专属规则的新家族按实际实现选用
Model Executor 或 Diffusion 共享规则。参照用途见 [reference-models](reference-models.md)。
