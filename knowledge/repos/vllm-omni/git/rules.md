---
title: "贡献者自检与 PR 提交"
created: 2026-12-27
updated: 2026-12-27
type: rule
tags: [vllm-omni, git]
sources: ["PR #8786"]
---

# 贡献者自检与 PR 提交

## VLLM-OMNI-PR8786-INTENT-GATE — 贡献者自检意图门槛：四项人类回答、PR 必要性与 bug fix 真实失败证据

- 触发：以贡献者身份准备、实现或提交自己的 vllm-omni 贡献（按 `.claude/skills/precheck-pr/SKILL.md` 的 `## Contributor intent gate` 在实现前运行，意图或范围变化时提交前复检），或 PR 改动 `.github/PULL_REQUEST_TEMPLATE.md`、`.claude/skills/precheck-pr/SKILL.md`、`CONTRIBUTING.md`、`docs/contributing/README.md` 中该门槛的小节、锚点或入口链接。该门槛只约束贡献者自检：SKILL.md 明确把它限定于 contributor self-review，排除对他人 PR 的独立评审与自动评审选择。
- 强制：四个人类必答问题——想达成什么结果、对该结果杠杆最高的变量、这项工作如何推动该变量、解决谁的客户/用户的哪些需求——须由人类贡献者作答，或附其明确回答的公开安全来源引用；任务或 issue 中已有明确人类回答时直接复用，不让贡献者重复作答；agent 不得自造回答、不得从 diff 推断认可；回答缺失或明显含糊时询问人类并等待，等待期间只可继续只读调查，实现与提交均被阻断。提交前核对 PR 描述按现行模板回答全部四个必答小节：空白小节、未改动的占位注释或 agent 写的猜测都不通过，并阻断提交与 ready-for-review。答案明确后先判断达成结果是否真的需要 PR（优先既有能力、配置、文档、支持性答复或不改动；文档改动本身也可能需要 PR；不需要时停止提交流程并说明更小的下一步；需要时把窄范围与验证计划挂钩到所述结果与变量）。bug fix 须先建立真实失败：记录期望与实际行为、受影响的修订版本（revision）与环境，并附最小复现、失败的回归测试或观测到的失败 trace 之一；失败未确立时报告证据缺口并继续调查，而非宣称已确认修复。自查报告中保留这些回答及其来源。改动上述四个文件时须保留模板四个必答小节、SKILL.md 的门槛小节（锚点 `#contributor-intent-gate`）及 `CONTRIBUTING.md` 与 `docs/contributing/README.md` 指向该锚点的两处链接。
- 禁止：agent 编写、推测或预填意图回答，或让空白小节、未改动的占位注释蒙混过关；把合理诊断或未执行过的复现脚本当作已验证失败证据；未经人类授权把私有任务对话内容复制进公开 issue/PR（意图摘要只能在授权的受众与信息共享范围内分享）；删除或改名必答小节、SKILL.md 门槛小节或锚点导致入口链接失效；把该门槛当作 GitHub/CI 对模板的机械强制，或将它套用于对他人 PR 的独立评审与自动评审选择——SKILL.md 与贡献文档明确排除了这两种用法。
- 验收：贡献者自查时，四个意图问题均有人类回答或公开安全引用并已回答“是否需要 PR”，bug fix 附可核验的失败证据（期望与实际行为、受影响修订版本与环境、最小复现/失败回归测试/失败 trace 之一）；改动四个文件的 PR 中，模板仍含四个带 `Required` 占位注释的小节，SKILL.md 含 `Contributor intent gate` 节，两份贡献文档指向 `#contributor-intent-gate` 的链接有效。^[PR #8786]

<!-- kb:rule status=active since=v0.30.0 -->

## Git、PR 和公开证据

- 业务修改只在专用 worktree 完成；写入前确认 Git root、branch 和与目标 PR 的关系。
- vLLM-Omni commit 使用 DCO sign-off。提交和 push 前重读本节及 [Git/PR 入口](_index.md)。
- PR 前检查相对目标分支的 commit 列表和 diff，避免把历史实验、其他任务或临时 artifact 带入。
- PR body 先定证据合同：小修复写真实最小回归；性能 PR 绑定当前 head、最终 config、正式 result JSON 和 server log；reviewer follow-up 只回答当前仍成立的 thread。
- PR 的测试计划和结果只写语义测试、端到端、远端实测或 CI；lint、compile、diff hygiene 不能充当行为证据。
- 多个候选 PR 必须选唯一 merge vehicle。integration PR 确认后，窄 PR 只作历史参考并及时关闭 superseded 状态。
- 提交 PR 前运行仓库提供的 scope gate；触碰 tests、examples、entrypoints、model executor 或 diffusion 时逐文件说明 owner、必要性和测试绑定。
- 推送前确认 PR head owner、目标 remote 和当前 GitHub/SSH 身份。特定身份拥有的分支只使用 `local/` 中登记并已验证的对应 remote；不得回退到默认 HTTPS 身份或自造分支名。
