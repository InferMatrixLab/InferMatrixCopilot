# 知识写入入口

本页是**人工写入**知识树的短入口，不承载全部细则。先按任务选一篇专题，不要每次落盘都读完整套规范。

## 先确认你在哪条路径上

先区分提案、校验和发布。目标仓库的维护者可提交 `[Knowledge]` issue，
由本仓库维护者复核归属，再按人工路径处理。

| 路径 | 触发 | 落盘与审批 |
|---|---|---|
| 人工 | 维护者整理规则、拆页或修正 | 按下方流程提交 PR，核对证据与归属 |
| 任务学习 | 已获授权的任务提供证据 | 学习服务生成候选，校验来源、作用域、唯一编号和写入前页面摘要。ReviewBot 导出的本地提案仍需后续审核 |
| 增量服务 | 已订阅的合并 PR、运行经验或巡检 | `kb_service` 依据 adapter 的 `knowledge_lifecycle` 配置提取，经过校准、质量门、暂停与发布队列。配置允许自动合并不能证明已经发布 |
| 历史提取 | 初始化阶段显式启用 PR 历史 | 在固定版本上分职责、分批提取，检查重复、已处理范围及未完成批次，按初始化发布流程审核 |
| 发版同步 | 上游发版或目录变更 | `imupdate` 更新经核实的结构清单、路径与版本，语义和职责归属仍需人工核实。见[发版漂移审计](../contributing/release-maintenance.md) |

运行中的 agent 只能提出经验候选。技能和记忆候选遵循 [写入规范](writing.md)。
以下最短流程适用于人工路径。所有正式知识树变更都运行两个校验器。

现行契约只有四样：本页、[contributing/](contributing/_index.md)、[SCHEMA.md](SCHEMA.md)
和两个校验器。[知识重组计划](../archive/PLAN-knowledge-reorg.md) 是已归档的历史记录，
不是目录契约；批量整理仍按 owner 分批、同义结论 union-first 合并。SCHEMA 只补
frontmatter、标签和溯源元数据，不能据此发明第二套知识结构。

## 正在做什么

| 任务 | 只需继续读 |
|---|---|
| 判断内容放 `general/`、`repos/`、component、model 还是 `local/` | [目录与归属](contributing/layout.md) |
| 新增 `_index.md`、`rules.md`、`architecture.md` 或普通页面 | [页面与索引](contributing/page-rules.md) |
| 从 PR/review 复盘并提炼规则 | [复盘与规则摄取](contributing/incidents.md) |
| 文件太长、目录太挤、dev 要拆前后端或模块/模型长大 | [何时拆分](contributing/scaling.md) |
| 新增、移动、重命名、删除 Markdown，或准备提交 | [同步与校验](contributing/validation.md) |
| 改动 vLLM-Omni 的 owner 页、SHA pin 或 `sources:` | [同步与校验](contributing/validation.md) 的发版审计一节 |

所有专题入口见 [contributing 索引](contributing/_index.md)。

## 最短落盘流程

1. 先确定内容的最近 owner 和目标目录，再选载体：硬门禁进 `rules.md`，稳定职责和数据流进 `architecture.md`，展开方法进 `guides/`。已有文件不能反过来证明 owner。
2. 按上表只选一篇与当前动作匹配的专题；位置不确定时选择 [目录与归属](contributing/layout.md)，不要为了保险横向通读。
3. 写正文，同时更新最近 `_index.md`；父级只增加路由，不复制正文，不预建空目录或占位页面。
4. 用户要求复盘时，动笔前先完成[语义分流台账](contributing/incidents.md#动笔前的语义分流台账)，不能先打开 `rules.md` 再把不适合的内容往外搬。硬门禁进 `rules.md`，稳定职责和数据流进 `architecture.md`，非硬门禁方法进 `guides/`，一次性历史默认不落盘；incident 只有通过三项准入门禁才创建。
5. 对照本页“交付前五项”检查链接、索引、隐私和拆分阈值，然后运行：

```powershell
python knowledge/tools/check_knowledge_tree.py
python knowledge/tools/check_wiki_lint.py
```

## 不能放宽的 P0

- 只保留一套正式知识树，不建 `_private/`、兼容副本或第二套私人索引。
- 机器地址、账号、cache、venv、token、密钥和用户绝对路径只属于 Git 忽略的 `local/`；密码、token 和私钥正文不写入文件。
- 一条知识只有一份正文，其他入口只链接；不复制类似规则。
- 长期知识只写本仓库的 `general/`、`repos/` 和贡献规范，不推进系统、全局或个人 memory。
- 仓库、模块、模型和机器规则不互相继承；当前任务只加载真正命中的 owner。
- 新增、移动、重命名、拆分或删除 Markdown 时，必须在同一修改中更新索引和所有链接。
- PR/review 学习只能落可执行规则：完整 diff、评论、thread、commit 和回放输出只在
  整理时进入 Git 忽略的临时目录；批次结束必须删除。正式树只更新最近 component 或
  model owner 的 rule page（`rules.md` 入口页，或该 owner 已拆出的 `type: rule`
  `rules-<topic>.md` 专题页）及必要索引，不新增 PR case/history/result/incident 页面。
- 非 PR 学习的既有 guide/architecture 继续按原 owner 维护；不得把不同模型、组件、
  benchmark 和 review 内容压成一篇 catch-all 页面。
- 评测 cases、hidden labels、predictions、judgments 和 run reports 属于 `eval/`，
  不得混入产品知识树或 adapter 默认 briefing。

## 交付前五项

- [ ] 位置落在内容的**最近 owner**，owner 证据是稳定边界（源码目录 / 维护职责 /
  测试 / 运行流程），没有把工作主题和代码模块套娃。
- [ ] 最近 `_index.md` 能找到唯一正文，旧路径没有残留有效链接；父级和其他入口只链接，没有复制正文。
- [ ] 语义分流台账已完成；`rules.md` 候选逐条通过 purity audit，方法、架构和历史证据没有混入。
- [ ] 没有公开机器信息、凭据、私人路径或本地临时产物。
- [ ] `python knowledge/tools/check_knowledge_tree.py` 和 `python knowledge/tools/check_wiki_lint.py`
  都通过，并已检查当前完整 diff。
