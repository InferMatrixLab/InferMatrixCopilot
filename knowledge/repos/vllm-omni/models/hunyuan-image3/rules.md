---
title: "HunyuanImage3 开发规则"
created: 2026-07-13
updated: 2026-12-27
type: rule
tags: [vllm-omni, models, hunyuan-image3]
sources: [incidents/painterly/_index.md, hf-alignment-pitfalls.md, vllm_omni/diffusion/models/hunyuan_image3/prompt_utils.py, vllm_omni/model_extras/hunyuan_image3.py, vllm_omni/model_extras/registry.py, "PR #6094", "vllm_omni/diffusion/models/hunyuan_image3/hunyuan_image3_transformer.py", "PR #6306", "PR #6102", "PR #6563", "PR #4048", vllm_omni/diffusion/models/hunyuan_image3/pipeline_hunyuan_image3.py, vllm_omni/diffusion/models/hunyuan_image3/hunyuan_image3_tokenizer.py, vllm_omni/diffusion/models/hunyuan_image3/request_layout.py, tests/diffusion/models/hunyuan_image3/test_hunyuan_image3_step_execution.py, tests/diffusion/models/hunyuan_image3/test_image_kv_cache_manager.py, "PR #7021", "PR #6111"]
---

# HunyuanImage3 开发规则

这些规则适用于 HunyuanImage3 的生成、编辑、prompt、AR 采样、AR→DiT 交接、条件图处理和公开入口。只有加粗项目或表格第一列中的 `HY3-数字字母` 是可审计规则 ID；章节标题只是分组，不计入 ID，解释性文字和链接也不计。

## Direct 开发快速入口

- **HY3-0a — 开发阶段按任务选规则。** 开发者只合并下表命中的规则和源码入口，不在编码前手工枚举整页；Direct review 先用 PR title/body 的声明目标选择表格行，再用 pinned diff 验证真实命中范围。任务命中多行时必须取规则与源码并集，不能只选看起来最接近的一行。PR 描述只负责导航，不能作为 finding 证据；独立 reviewer 仍按当前完整 diff 审计 `core` 和所有真实命中组。

| 正在修改什么 | 开发阶段先读 | 第一批 live 源码 |
|---|---|---|
| `task`、`bot_task`、system prompt、prompt token | `core`、`prompt-token`、`public-topology` | `vllm_omni/diffusion/models/hunyuan_image3/prompt_utils.py::build_prompt_tokens`；当前 public dispatcher 到 AR input processor |
| stop token、temperature、top-p、top-k、sampling defaults | `core`、`stop-sampling` | 对应 stage YAML；sampling params 构造点；scheduler 实际读取的 stop 集合 |
| CoT、AR→DiT、stage transition | `core`、`stage-transition` | 官方用户入口；`vllm_omni/model_executor/stage_input_processors/hunyuan_image3.py::ar2diffusion`；当前 topology 的真实阶段合同 |
| 图片数量、多参考图、online/offline | `core`、`public-topology`、`image` | `vllm_omni/entrypoints/openai/api_server.py::edit_images`；live public chat dispatcher；offline example；生产 processor/VAE 路径 |
| `size=auto`、ratio token、batch ratio | `core`、`size-ratio`、`stage-transition` | live public dispatcher；`_extract_ratio_index`；`ar2diffusion`；最终 size consumer |
| alpha、resize/crop、条件 VAE、seed/RNG | `core`、`image`、`randomness` | live public dispatcher；`prepare_seed`、`_encode_cond_image`、`prepare_model_inputs`；AR 模型的 image/VAE owner |
| shared serving 分层和模型 adapter | `core`、`layering`、`public-topology` | live public dispatcher 到 owner adapter；模型 owner 的 `prompt_utils.py` 和 `stage_input_processors/hunyuan_image3.py` |
| `model_extras`、shared task examples、`extra_body`、`ar_input_builder`、tokenizer validator/fallback | `core`、`prompt-token`、`stop-sampling`、`public-topology`、`layering` | `vllm_omni/model_extras/hunyuan_image3.py::{build_ar_stage_inputs,build_x_to_text_prompt,HUNYUAN_IMAGE3_EXTRA_BODY_PARAMS}`；`vllm_omni/model_extras/registry.py::{get_extra_body_params,get_ar_input_builder,get_ar_tokenizer_validator}`；`vllm_omni/entrypoints/openai/serving_chat.py::_get_diffusion_extra_body_params`；`examples/offline_inference/{text_to_image/text_to_image.py,image_to_image/image_edit.py}::_apply_ar_stage_inputs`；`examples/offline_inference/x_to_text/x_to_text.py::main`；`prompt_utils.py::build_ar_prompt_inputs`；`stage_config.py::_build_engine_args` |
| prompt、stop 已对齐后仍有真实 HF 差异 | `core`、`alignment-residual`，再按差异进入 image 或 runtime owner | 对齐后的最小复现；processor 输出；`hunyuan_image3.py::{_parse_and_validate_image_input,_vae_encode}`；router/top-k；实际 TP/paged-KV 边界 |

- **HY3-0b — 代码地图之后停止读文档。** 开发或 Direct review 打开命中行的第一批源码后就沿 live producer-consumer 调用链实现或审查；只有规则明确链接的官方机制、源码证明跨 owner 或一个具体未知量阻止继续时，才再读一篇 guide 或增加一个 owner，不能预读 incidents/history。

## 审查触发组

独立 reviewer 永远审 `core`，再根据当前 diff 和真实可达路径增加命中的组。组内规则必须全部审计；未命中的组不手工填几十行 `NOT_APPLICABLE`。同一规则可属于多个组，报告中仍只写一行。

| 审查组 | 什么时候触发 | 规则 ID |
|---|---|---|
| `author-routing` | 只供开发者或 Direct reviewer 确认导航和停止阅读，不作为 finding 审计规则 | `HY3-0a`, `HY3-0b` |
| `core` | 每次 HunyuanImage3 代码审查 | `HY3-1f`, `HY3-2g`, `HY3-6a`, `HY3-6j` |
| `prompt-token` | task、bot task、system prompt、模板、token IDs | `HY3-1a`, `HY3-1c`, `HY3-1e`, `HY3-3a`, `HY3-3b`, `HY3-3c`, `HY3-3d`, `HY3-6e`, `HY3-6f` |
| `stop-sampling` | stop、sampling defaults、finish reason | `HY3-1a`, `HY3-1c`, `HY3-1e`, `HY3-3a`, `HY3-3e`, `HY3-6e`, `HY3-6f` |
| `stage-transition` | CoT、AR→DiT、KV 或阶段间字段 | `HY3-1a`, `HY3-1e`, `HY3-1h`, `HY3-1i`, `HY3-1j`, `HY3-2g`, `HY3-6f` |
| `public-topology` | public entry、online/offline、资源获取、topology | `HY3-1b`, `HY3-1d`, `HY3-2a`, `HY3-2c`, `HY3-2e`, `HY3-2f`, `HY3-2g`, `HY3-3f`, `HY3-6b` |
| `layering` | shared serving 或模型 adapter 分层 | `HY3-1g`, `HY3-2f`, `HY3-6i` |
| `image` | 图片数量、processor、VAE、条件图 | `HY3-2b`, `HY3-2c`, `HY3-2d`, `HY3-5a`, `HY3-5b`, `HY3-5c`, `HY3-6c`, `HY3-6d` |
| `size-ratio` | size=auto、ratio、batch ratio | `HY3-4a`, `HY3-4b`, `HY3-4c`, `HY3-4d`, `HY3-6g` |
| `moe-loader` | `get_expert_mapping`、expert remapping、fused-MoE loader 对接 | `HY3-9a` |
| `randomness` | seed、RNG、复现 | `HY3-5d`, `HY3-5e`, `HY3-5f`, `HY3-6h` |
| `alignment-residual` | prompt、token、stop 已验证后仍有真实输出差异 | `HY3-3d`, `HY3-5b`, `HY3-7a`, `HY3-7b`, `HY3-7c`, `HY3-7d`, `HY3-7e` |
| `paged-kv` | Hunyuan scheduler-paged KV、Q/K/V layout、prefill/denoise span 或 mixed attention | `HY3-5h`, `HY3-5i` |

## 完整行为链

- **HY3-1a — 编码前行为表。** 涉及 `task`、`bot_task`、system prompt、stop token 或 AR→DiT 数据时，只填写实际受影响模式和一个默认或相邻 control，并为这些行核对官方主入口；不能为了表格完整横向调查所有模式。

  | 请求模式 | AR prompt/prefix | 阶段跳转 | 最终停止位置 | 交给 DiT 的文本范围 | DiT system prompt |
  |---|---|---|---|---|---|
  | T2T |  | 无 DiT 时写明 |  | N/A 或真实范围 | N/A 或真实值 |
  | I2T |  | 无 DiT 时写明 |  | N/A 或真实范围 | N/A 或真实值 |
  | T2I |  |  |  |  |  |
  | IT2I |  |  |  |  |  |
  | 其他实际支持模式 |  |  |  |  |  |

- **HY3-1b — legacy 只在入口归一化。** 公开 legacy 调用只允许在请求入口做一次显式 normalization，并记录旧字段到新字段的映射。
- **HY3-1c — 内部字段保持正交。** `task` 表示用户要做什么，`bot_task` 表示 AR 怎样生成；进入模型计划后两者不得互相充当默认值。
- **HY3-1d — legacy 有回归证据。** 新旧公开入口各保留一个行为测试。
- **HY3-1e — 单一模型计划。** prompt、stage transition、final stop、CoT 边界和 DiT prompt 必须由同一份模型专属计划导出。每种模式同时写明真实交接机制是 token IDs、decoded text、KV、图片状态、其他 stage state，还是没有下游阶段；字段出现在字典里或没有直接 reader 都不能单独证明对错。
- **HY3-1f — 官方主入口是语义基线。** 对齐官方 `generate_image()` 等真实用户入口，不用绕过阶段跳转的底层 `generate()` 代替。机制解释见 [HF alignment pitfalls](hf-alignment-pitfalls.md)。
- **HY3-1g — 模型语义留在 owner。** shared serving 不实现 HunyuanImage3 状态机，不导入模型 prompt helper，也不堆模型名称分支；它只传通用请求事实并调用模型 owner 暴露的 adapter/capability，模型专属默认值和跳转计划留在 owner。
- **HY3-1h — 行为表逐行验收。** 每行必须同时给出官方源码、vLLM-Omni consumer 和测试证据；受影响行缺少任一项时状态只能是 `implementation draft`。
- **HY3-1i — 先证明阶段合同。** 在要求某段 AR text、KV 或图片被 DiT 直接读取前，必须从官方用户入口和当前 topology 证明该值就是阶段合同的一部分。若 canonical 路径通过其他 state 完成跳转，或当前模式没有 DiT，不能因为搜索不到字段 reader 就报缺 consumer。
- **HY3-1j — finding 必须属于当前 diff。** stage-transition P0/P1 必须给出“当前修改点 → 可达运行路径 → 修改前已有合同 → 用户故障”的完整证据，并核对是否存在另一条 canonical 机制。已有架构疑问、未验证设计偏好或作者任务里的模糊表述只记调查项，不冒充当前 diff blocker。

## 所有公开入口

- **HY3-2a — live 入口清单。** 修改图片数量、prompt、size、seed 或模式前，从 live 源码枚举所有能进入同一模型流程的入口，包括实际存在的 offline example、image generation/edit endpoint、chat endpoint 和内部直调；不能根据当前编辑文件假定只有一个入口。
- **HY3-2b — 图片数量合同。** T2I 接受 0 张参考图，IT2I 接受 1–3 张；不得为了代码兼容给 T2I 伪造 `num_images=1`。
- **HY3-2c — 入口尽早拒绝。** 每个公开入口都在文件读取、URL 获取、解码、resize 和 GPU/VAE 工作前校验图片数量。
- **HY3-2d — 数量边界有入口证据。** 测试覆盖 0、1、2、3、>3，并断言 >3 的拒绝发生在昂贵操作之前。
- **HY3-2e — online/offline 行为一致。** 两条路径共用模型 owner 的 normalization/plan，或用逐字段 parity test 证明一致；helper 返回值测试不能代替公开入口证据。
- **HY3-2f — 新入口不能形成旁路。** 新增入口或调用方式时同步扩展入口矩阵，并用旧入口回归证明新 happy path 没有绕过旧合同。
- **HY3-2g — 核对真实 dispatcher。** 对所有能到达 changed owner 的公开入口和一个默认或相邻 control，写出实际 dispatcher、第一处 decode/load、模型 owner adapter 和最终 consumer；不能枚举仓库全部入口，也不能用 helper 存在代替真实调用。

## Prompt 和 tokenizer

- **HY3-3a — 官方分段 tokenization。** HunyuanImage3 chat prompt 使用官方分段 tokenization；需要 Token 级对齐时传 `prompt_token_ids`，不得静默退回整串 BPE。
- **HY3-3b — 缺少模型工件就 fail fast。** tokenizer、processor 或模型专属配置缺失时在 owner 边界报出具体缺项，不切到会改变 token 边界的路径。
- **HY3-3c — system prompt 是完整合同。** 类型、正文、尾部换行、normalization 点和 bot prefix 都必须与对应官方入口一致；不得随手 `strip()` 或保留空白，也不得把一个官方入口的 normalization 推广到另一条 token path。差异必须由真实入口和 token IDs 证明。
- **HY3-3d — 使用真实 tokenizer 验收。** 至少一个测试使用真实 tokenizer/processor，并同时断言 token ids、raw prompt、system prompt 和图像占位符数量。格式解释见 [official prompt format](official-prompt-format.md)。
- **HY3-3e — stop 和 sampling 在 owner 构造点确定。** 每个受影响模式列出完整 stop token 集合、finish 边界和 sampling defaults。优先修改 stage config 或受支持的构造 API；构造完成后直接改公开字段时，必须证明 scheduler 内部集合也同步。stop 修复不得顺手改变 temperature、top-p、top-k 或其他无关默认值。
- **HY3-3f — 资源获取服从 topology。** 获取 tokenizer、processor、engine 或 stage resource 前，列出哪些 topology 拥有它、默认 CLI 走哪条 topology，以及不存在时的 owner 路径。至少跑一个默认入口和一个受影响入口；不能因为 AR-first 路径有 stage-0 tokenizer 就让 diffusion-only 路径启动即失败。

## `size=auto` 和 ratio

- **HY3-4a — ratio 来源唯一。** `size=auto` 使用 AR 实际生成的 `<img_ratio_*>` 和官方允许集合；集合按可能不连续处理，不用连续区间、第一张参考图比例或自造 heuristic 代替。
- **HY3-4b — ratio 生命周期完整。** ratio 限制、选择、AR 输出提取、AR→DiT 翻译和最终宽高必须连成一条可追踪链；只在 pipeline 尾部补宽高不算完成。
- **HY3-4c — batch 内逐请求归属。** 每个请求独立拥有 ratio；实现只支持同尺寸 batch 时，在进入 pipeline 前明确拒绝不同 ratio，不默默使用第一个请求的值。
- **HY3-4d — ratio 边界测试。** 至少覆盖一个非连续 token、两个不同 ratio 的请求和缺少 ratio token 的失败路径。

## 条件图和随机数

- **HY3-5a — 保留原生 bucket。** 每张参考图保留自己的 bucket 语义，异构尺寸不得在真实 VAE/ViT 处理前被无条件 `stack`。
- **HY3-5b — 使用生产图像路径验收。** 至少运行一次生产 processor/VAE 路径，fake tensor shape 不算替代证据。
- **HY3-5c — 图像策略精确对齐。** alpha 到 RGB、resize/crop、归一化和 cond VAE posterior 策略逐项核对官方实现，不能用看起来合理的白底或黑底策略代替。
- **HY3-5d — RNG 阶段归属明确。** 编码前写清 request seed 控制 AR sampling、条件 VAE、DiT noise 的哪些阶段以及是否共享 RNG 流。
- **HY3-5e — 不改变官方 RNG 消费顺序。** 不得通过 clone 或局部新建 generator 无意改变官方随机数消费顺序。
- **HY3-5f — seed 端到端验收。** 相同 seed 同时覆盖 online/offline 和条件图路径；只证明 AR seed 或最终 DiT seed 被赋值不算可复现。

## 验收范围和完成状态

- **HY3-6a — 只验收命中维度。** 非琐碎修改只对本轮 `core` 和触发组命中的下表维度标成 `affected`、`unaffected-control` 或 `N/A-with-evidence`；`affected` 行补本次行为证据，且至少选择一个默认或相邻 topology control。未触发的维度不需要为填表而横向调查。
最低验收矩阵的每一行都是独立规则，按适用性逐行报告，不能只报告已经跑通的 happy path。

| 规则 ID | 维度 | 最低用例 |
|---|---|---|
| **HY3-6b** | 入口 | offline、image endpoint、chat endpoint、内部直调中实际存在的路径 |
| **HY3-6c** | 图片数量 | T2I 0；IT2I 1、2、3、>3 |
| **HY3-6d** | 图片内容 | 异构尺寸、带 alpha 图片 |
| **HY3-6e** | 模式 | 每个受支持的 `task × bot_task` 组合及一个非法组合 |
| **HY3-6f** | Prompt | 真实 tokenizer、system prompt、阶段跳转、CoT 截断 |
| **HY3-6g** | 输出尺寸 | 显式 size、`auto`、batch 不同 ratio、缺 ratio |
| **HY3-6h** | 随机数 | online/offline 同 seed；AR、cond VAE、DiT 各阶段归属 |
| **HY3-6i** | 分层 | shared serving 没有 HunyuanImage3 状态机或模型 helper import |

- **HY3-6j — draft 只绑定受影响证据。** 受影响行所必需的正式行为测试无法运行且没有等价 CPU/CI/真实 artifact 证据时标记 `implementation draft`；不受影响或已有充分替代证据的行不阻止窄修改完成，lint、格式、编译和 mock smoke 不冒充受影响行为证据。

## 对齐后仍有差异时再升级

- **HY3-7a — 残余差异才触发精度链。** 只有真实 tokenizer、prompt tokens、stop 和 sampling 已经验证，且同一输入仍有可复现差异时，才进入 `alignment-residual`；不能在首轮为了保险遍历所有精度实现，也不能在仍有 prompt 错误时把问题归因给浮点噪声。
- **HY3-7b — 先查 processor 和版本兼容。** 对比官方与当前 processor 的返回类型、list/tensor 形状、special token 和 Transformers 主版本差异；兼容分支必须由真实返回值触发，不能凭版本号猜。
- **HY3-7c — 再查 VAE 前的 dtype 边界。** 条件图像素保持官方精度直到真实 VAE 边界；逐点比较进入 VAE 前的 tensor，不能用最终图片“看起来差不多”替代。
- **HY3-7d — 再查 router 和 top-k 精度。** 输出前缀已对齐后才核对 MoE router、top-k、softmax 和 reduction dtype；只提高某一层精度必须有 logit/token 差异证据，不能全模型盲目 fp32。
- **HY3-7e — 最后区分可修差异和架构差异。** 已关闭 processor、VAE 和 router 等可修边界后，再评估 TP、paged KV、fused kernel 和 reduction order；没有证据不得承诺 bit-exact，也不能用“架构噪声”掩盖仍可修的差异。

- **HY3-5g — ImageKVCacheManager 必须可被 paged KV discovery 注册且按最大图输入 profile**
  - 触发：修改 HunyuanImage3 的 `ImageKVCacheManager`、image attention 注册、paged KV role/dtype，或为 `paged_scheduler` 调整启动 memory profile 与参考图数量。
  - 强制：`ImageKVCacheManager` 必须是 `nn.Module` 并以 `forward` 暴露内部 attention，使其出现在 `named_modules()` 而不把 dense cache state 写入 `state_dict()`；内部 attention 必须显式设置 `paged_kv_cache_role="primary"` 与 `paged_kv_cache_dtype=torch.bfloat16`，该 KV dtype 独立于权重加载 dtype。paged 启动 profile 必须经过模型 owner preprocessing，使用 1024x1024、启用 CFG 和 metadata 声明的最大参考图数量，当前 HunyuanImage3 为 3 张；普通 dense warmup 仍保持独立的 512x512、无 CFG 路径。
  - 禁止：保持 cache manager 为普通对象而期待 Worker spec discovery 找到嵌套 attention；把 paged KV 标记省略为默认 dense；只用一张参考图或关闭 CFG 生成 profile 后宣称容量覆盖最大请求；把 Scheduler-only `DiffusionKVRequest` 状态发送到 profile Worker execution。
  - 验收：模型测试断言 manager 是 `nn.Module`、attention identity 可从 `named_modules()` 读回且 `state_dict()` 为空；spec discovery 断言 layer、role、BF16 dtype 与 layout capability；profile 后必须清除 dense `image_kv_cache_map/lens` 再 sizing/physical allocation。^[PR #6094] ^[PR #6563]

- **HY3-8a — HunyuanImage3 硬件优化层必须保持平台回退、checkpoint 与 VAE 内存边界**
  - 触发：修改 HunyuanImage3 的 `layers/`、VAE/DiT `ResnetBlock`/`ResBlock`、patch embedding 相关块、平台分派、VAE 高分辨率内存策略或 cuDNN autotune。
  - 强制：由 `current_omni_platform.is_cuda()` 选择 `nvidia` 实现，其他后端保留 `native` 实现；两套 block 必须保持相同的公开构造与 checkpoint `state_dict` key 布局，NVIDIA 版本只能通过共享融合算子获得加速；高分辨率 VAE 必须由统一 VAE tiling 管理，任何允许 tiling 关闭的入口都要显式定义容量、回退或拒绝策略；`torch.backends.cudnn` 这类进程级标志应在 worker 边界配置，若保留 block 内临时设置则必须证明 forward 不会并发。
  - 禁止：在非 CUDA 平台导入或强制执行 NVIDIA block；把 Triton 可导入等同于所有平台支持；改变 `in_layers`/`out_layers` 等 checkpoint-facing module key；移除逐卷积内存保护后仍让 tiling-disabled 的高分辨率请求无条件执行；或在可能重叠的 forward 中修改进程级 cuDNN 标志。
  - 验收：分别以 native/eager 与 CUDA/NVIDIA 实现覆盖 VAE、DiT 的真实 shape、dtype 和输出误差；验证旧 checkpoint 的 `state_dict` 加载与 key parity；对启用 tiling、关闭 tiling及直接 VAE 入口执行高分辨率容量/失败行为测试，并在并发 worker 或明确串行证明下验证 cuDNN 配置与恢复；性能数字只在固定模型、硬件、并行拓扑和 workload 下复测。^[PR #6306]

- **HY3-8d — Distil CFG 与 MeanFlow 是独立的 HunyuanImage3 diffusion 合同**
  - 触发：修改 `cfg_distilled`、`use_meanflow`、Hunyuan image layout/tokenizer、denoise/step execution、CFG、AR KV reuse，或相关 checkpoint loader。
  - 强制：两个 flag 独立决定 `<guidance>`、`<timestep_r>` placeholder 和对应 embedding；layout 的序列化、tokenizer output、prepared/step kwargs、CFG-parallel split 与 AR-KV truncate 必须完整携带并重基 scatter index。special-prefix 数量由 `num_special_tokens` 统一计算，decode final layer 从该数量之后取 latent，不能假定只有 timestep token。`guidance_emb` 与 `timestep_r_emb` 由外层 `HunyuanImage3Pipeline` 创建、放到 execution device 并加载权重，不由 transformer-core loader 静默跳过。
  - 强制：`cfg_distilled=True` 时 `cfg_factor=1`，guidance 以 `guidance_scale * 1000` 写入 embedding；不得构造 negative prompt/prefill、外部 CFG combine 或 CFG parallel。`use_meanflow=True` 时每个 denoise step 注入 scheduler 的下一 timestep `r`；最后一个 step 的 `r` 必须为零。两项 flag 可以单独开启，不能把 MeanFlow-only 路径误当成 CFG-distil。
  - 禁止：用 `x[:, 1:, :]` 或固定 special-token 个数切 latent；只在 normal loop 而漏掉 step execution；AR prefix 截断后保留绝对 guidance/timestep-r index；漏传任一 embedding/scatter field；把 transformer 的 non-model skip list 当作外层 embedding 的加载路径。
  - 验收：CPU 测试覆盖 guidance/timestep-r 四个 kwargs、1/2/3 special-prefix decode、AR-KV rebasing、MeanFlow-only CFG-parallel split，以及 step execution 的 single-row CFG-distil 和每-step `r`。准确性证据固定模型 artifact、BF16/硬件拓扑、seed、steps、guidance、prompt/reference 和各项 threshold；只报告实际运行的 online/offline/quant case，未运行的 quant 不得外推为通过。^[PR #4048]

- **HY3-5h — paged GQA 必须保留压缩 K/V，dense 路径保持扩展**
  - 触发：修改 HunyuanImage3 的 `ImageKVCacheManager`、Q/K/V head layout，或在 dense 与 Scheduler-managed paged attention 之间切换 GQA 处理。
  - 强制：HunyuanImage3 的 dense 路径继续把 K/V 从 8 个 KV heads 扩展到 32 个 Q heads；paged KV active 时必须保留原生压缩的 32Q/8KV 形状，由 native adapter/backend 消费 `num_heads=32` 与 `num_kv_heads=8`。
  - 禁止：在 paged adapter 中把已经压缩的 K/V 再扩成 Q heads，或为兼容 generic shape 在 adapter 内猜测并折叠重复 head；也不得让 paged 分支改变既有 dense 路径的输出布局。
  - 验收：以实际 32Q/8KV geometry 覆盖 dense 与 paged 两条路径，断言 attention consumer 的 K/V shape 分别为 32 和 8，并覆盖 adapter 的 packed Q/K/V 与 native backend 调用；paged strict-Ulysses 还验证 padding restore 和 required `query_lens/image_mask/position_ids`。^[PR #6102] ^[PR #6563]

- **HY3-5i — paged Hunyuan 只描述模型 layout，runner 驱动请求级 execution**
  - 触发：修改 HunyuanImage3 `ImageKVCacheManager`、`full_attn_spans`、Scheduler-paged prefill/denoise 或 model/runner ownership。
  - 强制：model 仅提供 32Q/8KV Q/K/V layout 与每 sequence 的 `full_attn_spans`；runner 从 Scheduler snapshot 激活 rows。first prefill 写整个 allocated sequence，后续 denoise 只从 prefix offset 写 target；paged forward 前清除 model-owned dense prompt state。
  - 禁止：model 分配 Scheduler blocks、激活 Worker runtime、复用 cross-request prefix，或在 paged path 接受 imported AR KV/negative CFG；不得把 request-mode 覆盖外推为 `denoise_step`、Ring 或 AllGather。
  - 验收：覆盖 full-allocation prefill、prefix-offset target update、32Q/8KV、full-attention spans 与 dense prompt-state clear；正式证据限 GPU/NPU request execution，其他 execution/parallel contracts另测。^[PR #6563]

## HY3-9a — `get_expert_mapping` 只返回上游 flat list，本地 remapping 必须分方法

- 触发：修改 HunyuanImage3 AR 或 DiT loader 的 `get_expert_mapping`、MoE expert params mapping、checkpoint `gate_proj`/`up_proj` remapping，或与 vLLM fused-MoE loader 的对接。
- 强制：公开 `get_expert_mapping()` 必须返回 flat `list[tuple[str, str, int, str]]`（非 MoE 返回 `[]`），供上游 loader 消费；Hunyuan checkpoint 的 `gate_proj`/`up_proj` → `gate_and_up_proj` 分片 remapping 只能放在独立的 `_get_expert_weights_remapping()`，由 `load_weights` 显式取用。AR 与 diffusion transformer 两侧同一合同。
- 禁止：让 `get_expert_mapping()` 再返回 `(mapping, remapping)` 二元组，或把 Omni-local remapping 塞进上游期望的 public API。
- 验收：对 `HunyuanModel` 与 `HunyuanImage3Model` 断言 public mapping 为 flat list、local remapping 字典独立，并覆盖非 MoE 空返回。^[PR #7021]

## HY3-10a — 文本-only chat 必须按请求标为 comprehension，不得走图像 stage 强制

- 触发：修改 HunyuanImage3 AR `sample()`、`engine_output_type="latent"` 的 generation 部署上的 chat completions、`SamplingParams.extra_args["ar_task_mode"]`，或 AR runner 向 custom sampler 转发 `extra_args`。
- 强制：任务模式是 per-request 属性。serving 对 modalities 仅为 text 的 chat 在普通 `SamplingParams` 上 `setdefault("ar_task_mode", "comprehension")`，不覆盖调用方显式值，也不标记 image/audio/video 输出请求。声明 `model_sampler_wants_extra_args` 的模型必须经共享 dispatcher 按 `req_ids` 顺序收到每行 `extra_args`。comprehension 行只做无状态图像脚手架 token 屏蔽（含 `<cfg>`/`<img>`/`<timestep>`/`<joint_img_sep>` 等），禁止 `</think>→<recaption>` 等 generation stage 强制。
- 禁止：仅凭引擎级 `engine_output_type` 让文本答案走图像 stage 转移；把 DiT scaffold token 漏进文本答案；破坏既有两参数 custom sampler 合同。
- 验收：混合 comprehension/generation batch、生产 chat 入口的 text-only 路由、GPU/NPU 转发与未标记行的 generation 行为保持不变。^[PR #6111]
