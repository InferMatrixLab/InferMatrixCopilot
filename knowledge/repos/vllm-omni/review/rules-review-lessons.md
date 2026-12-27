---
title: "vllm-omni review-lessons rules"
created: 2026-10-19
updated: 2026-12-27
type: rule
tags: [vllm-omni]
sources: ["PR #8917", "PR #8910"]
---

# vllm-omni review-lessons rules

## VLLM-OMNI-PR8917-LESSONS-RECORD — Review and issue lessons 记录：≤200 行、Trigger/Check/Evidence 三要素与全部读取入口

- 触发：改动 `docs/contributing/ci/lessons.md`（评审与 issue 教训记录）本身，或其任一入口——`docs/contributing/ci/pr_merge_loop.md` 的 `LESSONS → code regulation + skills` 段、`docs/contributing/ci/.nav.yaml` 的 `lessons.md` 导航项、`.claude/skills/precheck-pr/SKILL.md`（`Contributor intent gate` 节内）与 `.claude/skills/review-pr/SKILL.md`（`Reference guide` 节内）的 lessons 阅读指引、根 `AGENTS.md`、`CLAUDE.md` 的 `@` 导入、`CONTRIBUTING.md` 的指引句；以及新增或修订教训条目（`L0xx`）的变更。
- 强制：主文件保持在 200 行以内且每条教训简洁；每条 `L0xx` 条目必须具备 Trigger（触发场景）、Check（预防性检查）与 Evidence（公开 issue/PR 链接）三要素；事件细节、复现命令与回归结果留在链接的 issue/PR 中而非主文件；重复模式须合并，过时指引须修订且只保留有用的替代链接；新事件须写明失败原因与验证为何漏掉，未知原因记为 unknown；记录跟踪高风险变更模式而非作者黑名单；文件须声明所有种子均为 source-only（公开代码/报告/已接受指引，非独立复现），且该记录不授予发布、运行 CI、合并或扩大监控的任何新权限。入口语义：在任何评审、贡献者自检、代码改动或 issue 分诊前读取相关条目并核验其链接证据；其中“历史示例/相似历史报告不构成新缺陷或新成因证据”的明示表述仅出现在两处——`.claude/skills/review-pr/SKILL.md`（要求对照当前 diff 与修订核验，historical examples are not proof of a new defect）与 lessons.md 自身的 source-only 声明（a similar historical report does not prove a new cause）；precheck-pr 的 SKILL.md（要求对照当前变更核验、只应用相关检查）、根 `AGENTS.md` 与 `CONTRIBUTING.md`（两者均要求对照当前修订核验证据）只规定读取与核验，不含该明示表述。`docs/contributing/ci/pr_merge_loop.md` 的 LESSONS 段链接 `./lessons.md`，要求在应用历史教训前核对链接证据与当前代码。
- 禁止：使主文件超过 200 行，或把事件细节、复现命令、回归结果写进主文件；新增缺少 Trigger/Check/公开证据链接任一项的条目；把 source-only 种子当作独立复现的结论，或凭历史相似报告直接断言新缺陷成因；以作者黑名单代替风险模式跟踪；删除 `Keep this file small` 节、source-only 声明或无新授权声明；移除 pr_merge_loop.md LESSONS 段链接、`.nav.yaml` 导航项、两个 SKILL.md 的读取指引、根 `AGENTS.md`、`CLAUDE.md` 的 `@AGENTS.md`/`@docs/contributing/ci/lessons.md` 导入或 `CONTRIBUTING.md` 指引句中的任一入口。
- 验收：`docs/contributing/ci/lessons.md` 存在且保持在 200 行以内，每个 `L0xx` 条目含 Trigger/Check/Evidence 且 Evidence 为公开链接；`.nav.yaml` 含 `lessons.md` 且 YAML 可解析；`pr_merge_loop.md` 的 LESSONS 段含指向 `./lessons.md` 的相对链接；两个 SKILL.md 各含指向 `../../../docs/contributing/ci/lessons.md` 的相对链接且链接可解析；根 `AGENTS.md` 指向 `CONTRIBUTING.md`、两个技能与 lessons；`CLAUDE.md` 含 `@AGENTS.md` 与 `@docs/contributing/ci/lessons.md`；`CONTRIBUTING.md` 保留 lessons 指引句。^[PR #8917]

<!-- kb:rule status=active since=v0.30.0 -->

## VLLM-OMNI-PR8910-REPLY-CHECKLIST — 多动作评审回复用贡献者自有清单；CUDA L2/Buildkite 结果永远不向贡献者索取

- 触发：改动 `.claude/skills/review-pr/SKILL.md` 的交付指示（多动作合并回复引用 contributor-owned checklist、省略例行流程与维护者 CI 叙述的句子），或 `.claude/skills/review-pr/references/delivery/maintainer-style-study.md`（开头适用范围句，或 `## Consolidated replies with multiple actions` / `### Reviewer CI responsibilities` 两节），或 `docs/contributing/ci/pr_merge_loop.md` 合并循环指南中 consolidated 回复段及其指向 review skill 的链接。
- 强制：多条独立后续动作的合并回复必须用简短行动清单：证据允许时 2-4 项，单项动作可保持一句话，零发现也合法；每个 `- [ ]` 项写成动词加贡献者自有的具体交付物或完成条件，必要理由或证据放在其下；发起前先读既有评论与回复，只保留仍未解决的相关动作，不重复已解决请求；相关修订可链接短 SHA 指向完整 commit。已验证缺陷、证据缺口与可选建议须彼此区分，每个缺陷保留位置、触发、影响与修复方向。不得在给贡献者的回复中添加例行维护者/CI 状态小节、流程解释或编辑历史样板；实质性测试限制仅在与请求或结论相关时简短提及，绝不暗示未发生的评审或验证。评审者 CI 职责：永远不得要求贡献者提供项目的 CUDA L2/Buildkite 结果——维护者负责 CI admission 并检查匹配 head 的结果，这些检查保留在评审记录里而非例行转述给贡献者；须核对实际 label 与运行状态，区分未触发 admission、排队/运行、失败、通过与未知；不得在触发 label 之前（或 `ready` admission 之前）把尚未触发的 L2 结果当前置条件；当前 head 的适用 L2 仍在既有批准/合并门槛处必需（受既有 docs-only 跳过约束）；该节不替代正当的本地回归、复现或配对 A/B 证据，也不授予施加 label、重跑 CI 或启动算力的任何权限；撤回误发的贡献者向 L2 请求只需一行。`docs/contributing/ci/pr_merge_loop.md` 的合并循环段必须保留指向 maintainer-style-study.md `#consolidated-replies-with-multiple-actions` 锚点的链接及上述 CUDA L2 归属语义。
- 禁止：为凑清单数量捏造动作或省略真实 blocker；在贡献者回复中恢复例行 CI/流程叙述或编辑历史样板；要求贡献者提供 CUDA L2/Buildkite 结果，或在触发 label/`ready` admission 之前要求 L2 结果；以该格式为名放宽或绕过既有批准/合并门槛、docs-only 跳过、posting 权限与 label/CI 权限；删除或改写 SKILL.md 的清单引用、两节的清单与 CI 职责语义，或移除合并循环指南中的对应段落与链接。
- 验收：`maintainer-style-study.md` 保留 `Consolidated replies with multiple actions` 与 `Reviewer CI responsibilities` 两节及上述语义，SKILL.md 交付指示引用其 contributor-owned checklist；`docs/contributing/ci/pr_merge_loop.md` 合并循环段含指向该锚点的有效链接并保留“不向贡献者索取 CUDA L2/Buildkite 结果”的语义。^[PR #8910]

<!-- kb:rule status=active since=v0.30.0 -->
