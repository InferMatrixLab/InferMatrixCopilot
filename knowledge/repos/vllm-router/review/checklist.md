---
title: Router 跨模块评审清单
created: 2026-12-16
updated: 2026-12-16
type: guide
tags: [vllm-router, review]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.agents/skills/review-pr/SKILL.md
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.agents/skills/review-pr/references/router-checks.md
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.agents/skills/review-pr/references/review-score.md
---

# Router 跨模块评审清单

只检查变更实际可达的分支。以固定的 base、merge base、head 和完整 diff 确认范围。
标题、PR 正文和历史评论只能提供线索。先读命中模块的评审规则，再沿调用链补查受影响的边界。
Direct 最多返回三个主页面，跨模块时同时核对 `scope_validation` 指出的其他路径。

## 从变化的行为出发

| 触发条件 | 跟踪到哪里 | 需要说明的证据 |
|---|---|---|
| 新参数、协议或入口 | [启动配置](../components/configuration/rules.md) → [请求准入](../components/api/rules.md) | 从既有调用方式、缺省值和非法输入追到实际生效值或拒绝响应 |
| 缓存布局、事件或命中声明 | [引擎报告](../components/worker-layout/rules.md) → [事件订阅](../components/kv-discovery/rules.md) → [计价](../components/kv-index/rules.md) | 逐 rank 核对布局、来源、匹配范围与派发时的有效输入，区分预测与后端观测 |
| 增删实例、选点或会话 | [实例池](../components/workers/rules.md) → [策略](../components/policies/rules.md) → [Program](../components/program-scheduling/rules.md) → [指标](../components/observability/rules.md) | 对照重试、同址替换及迟到完成前后的候选、绑定、在途量和发布值 |
| 传输、分阶段请求或流式响应 | [后端](../components/backend/rules.md) → [P/D](../components/pd-routing/rules.md) → [HTTP](../components/http-routing/rules.md) | 核对真实上游请求、首个可见输出、错误传播与断开后的取消。区分顺序和并发路径 |
| 仅调试模式可达 | [MiniLB](../components/mini-lb/rules.md) | 指明实际运行的入口与策略，界定证据范围 |
| 性能声明或 CI 选路 | [性能](../components/performance/rules.md) → [CI](../ci/rules.md) | 核实负载、环境和完成数是否可比，对照当前 head 的实际测试选择和执行结果 |

## 如何给出结论

对每条发现，给出本次引入的变更位置、可达条件、可观察影响和最小验证。区分作者提供的结果、
CI 实际运行和评审者复验。确认断言能区分修复前后，不能将模拟转发当成真实设备或后端证据。
无发现时仍注明影响结论的验证缺口。合并准备度与发现分别说明。

需要按 Router 标准评分时，读取可信目标分支的 `.agents/skills/review-pr/references/review-score.md`。
标明量表、版本及证据缺口。版本过期或缺少重要变更时暂缓总分。分数不替代人工审批。
