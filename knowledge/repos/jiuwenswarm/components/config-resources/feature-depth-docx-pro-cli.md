---
title: "docx-pro Word 文档操作 CLI：实现深读（历史基线 f0a69728）"
created: 2026-10-06
updated: 2026-12-27
type: architecture
tags: [jiuwenswarm]
sources: [openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L404-L421, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_replace.py:L212-L236, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/setup_check.py:L9-L26, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L31-L31, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L174-L179, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L414-L421, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L424-L425, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L141-L171, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L174-L181, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/docx-pro/SKILL.md:L66-L81, openJiuwen-ai/jiuwenswarm@f0a69728c96b5961d993449f1a901cbd2f4dac5b:jiuwenswarm/resources/agent/workspace/skills/docx-pro/SKILL.md:L107-L113]
feature: "docx-pro-cli"
entry_points: ["jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/docx-pro/scripts/docx_pro.py", "jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/docx-pro/scripts/setup_check.py"]
source_globs: ["jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/docx-pro/scripts/docx_pro.py", "jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/docx-pro/scripts/setup_check.py", "jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/docx-pro/scripts/docx_replace.py", "jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/docx-pro/scripts/renderer.py", "jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/docx-pro/scripts/md_export.py"]
---

# docx-pro Word 文档操作 CLI：实现深读

> `5d112867` 的核对入口为 [docx_pro.py](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/docx-pro/scripts/docx_pro.py)、[setup_check.py](https://github.com/openJiuwen-ai/jiuwenswarm/blob/5d112867e347d43ac5415e09e12031944790eb8b/jiuwenswarm/resources/agent/workspace/skills/workswarm-builtin/references/capabilities/docx-pro/scripts/setup_check.py)。下文保留 `f0a69728` 的历史证据，不能直接作为当前实现的依据。

[功能概览](feature-docx-pro-cli.md) · [owner 入口](_index.md)

<!-- kb:depth feature=docx-pro-cli facet=flow pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=c1080cda570a0e6a8024598d70069f41b746b9c94ec70423937b54dfde633102 -->
**main 解析参数并按存在性检查后分发到 args.func 的局部返回**
main 先对 json/md/docx/map 中非空且非 "-" 的路径做存在性检查（缺失则记录并返回 2），否则返回 args.func(args)；分发函数抛 FileNotFoundError/ValueError 时同样记录并返回 2。

来源：[jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L404–L421](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py#L404-L421)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":421,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py","sha256":"b3b576baef96b2810255fffdc6bb8724b7cd4274e631f8337442f44aa94d3045","start":404}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=docx-pro-cli facet=configuration pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=3051f72cb997541fa8ddd9d1f7a4b6a143658baa33d550f731d502bc54df3fa7 -->
**replace_in_docx 的 options 默认值：scope=all、case_sensitive=True、verify=True**
options.get 取默认 scope="all"、case_sensitive=True、dry_run=False、verify=True；scope="body" 时 _target_parts 只保留 REPLACE_BODY_PARTS 内的部件，否则按白名单加 .xml 前缀扩展。

来源：[jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_replace.py:L212–L236](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_replace.py#L212-L236)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":236,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_replace.py","sha256":"d58470a428c4b8fb8273f6568ca9f086d10e10d2eeb61f2c5381694b685f9652","start":212}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=docx-pro-cli facet=dependencies pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=ed773b1e00e9cb74fbbc25ab8854138575f77f3a0ce63a4b407267dc6df7f66a -->
**docx-pro 脚本依赖 python-docx 并提供 setup_check 自检**
设计推断（非作者历史意图）：

setup_check.check 尝试 import docx 与 docx.shared，ImportError/异常时返回 False；docx_pro.py 将脚本目录加入 sys.path（推断：便于导入同目录模块）。

来源：[jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/setup_check.py:L9–L26](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/setup_check.py#L9-L26), [jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L31–L31](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py#L31-L31)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":26,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/setup_check.py","sha256":"a8786044127ec0f66a85c6d43a118502407678141cf074af28d80f72e452836a","start":9},{"end":31,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py","sha256":"dd9a75b6458672f02edb541a314c2e9b50ed2b0dd79d72edcd8161a59be8ce20","start":31}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=docx-pro-cli facet=failure_modes pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=00503c2a2dbc7b3255d0f879e7147450ed066c7a24915ed717d981d5a6ad4036 -->
**cmd_replace 对同路径覆盖返回 2，main 捕获两类异常返回 2**
输出文件绝对路径等于输入时报 "输出文件不得覆盖输入文件" 并返回 2；main 捕获 FileNotFoundError/ValueError 记录 "[错误]" 后返回 2。返回值是局部返回，非进程退出码证明。

来源：[jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L174–L179](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py#L174-L179), [jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L414–L421](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py#L414-L421)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":179,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py","sha256":"33b4e0c2a0ef72097e3e52cce22d84e0620df250dbc5e1dcb912f16f7891a73b","start":174},{"end":421,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py","sha256":"8cd4e00cc21990076e6aa167ade390b2950d8c82c1a2f7c97935099f4d172bb5","start":414}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=docx-pro-cli facet=tradeoffs pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=4fd01f0755b9c74a0d90db79b6917378cabe693afc3bd45b8c9866e3b7a51334 -->
**main 仅捕获分发调用的 FileNotFoundError/ValueError 并返回 2：统一局部返回码，代价是仅凭返回值无法区分错误类型**
设计推断（非作者历史意图）：

main 对 args.func(args) 的返回值原样透传，并仅将 FileNotFoundError 与 ValueError 两类异常记录 '[错误]' 后返回 2。收益是这两类常见错误有统一的局部返回值 2；成本是调用方仅凭该返回值无法区分是缺文件还是非法参数，且其他类型异常不在捕获之列（推断）。此为函数返回值，不构成进程退出码证明（尽管 __main__ 下 sys.exit(main()) 会传递它）。

来源：[jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L404–L421](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py#L404-L421), [jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L424–L425](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py#L424-L425)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":421,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py","sha256":"b3b576baef96b2810255fffdc6bb8724b7cd4274e631f8337442f44aa94d3045","start":404},{"end":425,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py","sha256":"c86a687dc0735836998a4f2d1ad0536d34c088d503731b70989149cd3c97105a","start":424}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=docx-pro-cli facet=api pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=bea2bc3dbe29cce4f0fac6c79b2aad33ce8c6e1179740496dd79adc7364e3a84 -->
**replace 的替换对解析契约与 ValueError→退出码 2 的本地返回**
_load_replace_pairs 接受 --map（JSON 对象、[旧,新] 数组或 {find,to} 项）与成对的 -f/-t，两者可叠加；任一来源格式非法、-f/-t 数量不等、无任何替换对或旧文本等于新文本时 raise ValueError，main 捕获后记日志并本地 return 2。cmd_replace 在解析对之后、调用 docx_replace.replace_in_docx 之前，若输出绝对路径等于输入 docx 的绝对路径同样本地 return 2。

来源：[jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L141–L171](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py#L141-L171), [jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L174–L181](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py#L174-L181), [jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py:L404–L421](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py#L404-L421)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":171,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py","sha256":"06671b477802310605d419d01bba04725f62d61cf4b3ee1208ca9c87c6652a5f","start":141},{"end":181,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py","sha256":"a912ccf05b50d3cc6a6090f4ca3f36b0590bb11aa6de547d869d0ebd7f318586","start":174},{"end":421,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/scripts/docx_pro.py","sha256":"b3b576baef96b2810255fffdc6bb8724b7cd4274e631f8337442f44aa94d3045","start":404}],"trace":[]} -->
<!-- /kb:depth -->

<!-- kb:depth feature=docx-pro-cli facet=validation pin=f0a69728c96b5961d993449f1a901cbd2f4dac5b sha256=2f3e990c1ce6ff52d61310a2298cdb08a241a4c8e8e2484f1cf3d4d49177e841 -->
**SKILL.md 记载的 replace 后验查流程（文档化手动程序，未执行）**
文档中的人工验收步骤（本轮未执行）：

SKILL.md 规定：先以 --dry-run 统计各部件命中次数再实跑，之后确认输出路径与输入不同、命中次数符合预期、日志出现“其余 zip 条目字节级一致: True”、段落数/表格数不变且残留计数为 0（新文本包含旧文本时残留>0 属正常）。这是文档化的手动检查步骤，本次 NOT EXECUTED，不构成任何已通过的测试断言。

来源：[jiuwenswarm/resources/agent/workspace/skills/docx-pro/SKILL.md:L66–L81](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/SKILL.md#L66-L81), [jiuwenswarm/resources/agent/workspace/skills/docx-pro/SKILL.md:L107–L113](https://github.com/openJiuwen-ai/jiuwenswarm/blob/f0a69728c96b5961d993449f1a901cbd2f4dac5b/jiuwenswarm/resources/agent/workspace/skills/docx-pro/SKILL.md#L107-L113)

<!-- kb:depth-proof {"acceptance_mode":"lightweight","basis":"supported","evidence":[{"end":81,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/SKILL.md","sha256":"ee47ebb9b06254a046f89f712af2c79b7248b45c940fb5d1993237375ead824c","start":66},{"end":113,"path":"jiuwenswarm/resources/agent/workspace/skills/docx-pro/SKILL.md","sha256":"7f1b78823e36265f318905c3875ea1f2d69b7656b303ab10cbdf090953cea4a1","start":107}],"trace":[],"validation_kind":"documented_manual"} -->
<!-- /kb:depth -->
