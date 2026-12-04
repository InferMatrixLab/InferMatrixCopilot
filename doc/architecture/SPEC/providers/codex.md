# providers/codex.py —— 规范

<!-- verified-against: 2026-12-01 -->

`LOC ~197 · harness transport（ChatGPT 订阅） · refactor-status: ok`

## 职责
在 ChatGPT 订阅认证下，通过 `codex` CLI 跑完**一整个** agent step。

## 功能
`codex exec`，用 MCP override 指向工具桥，按事件流解析最终文本与用量，并以 OS 级只读
沙箱作为容纳控制。

## 公开契约
`CodexTransport`（`auth_gap`、`subscription_billing`、`run_session`、`complete`）、`spec = PROVIDERS["codex"]`。
subscription_billing 只认可当前 CLI 明确报告 ChatGPT 登录、默认 openai provider 且无
活动 profile 或 provider/base-url 覆盖的环境。API-key 登录、配置或检查失败均不能用于订阅无限模式；
布尔状态不代表已测得零费用。
配置读取、登录探测和实际执行使用同一 `sanitized_env()` 与有效 HOME；被过滤的
`CODEX_HOME` 不得使检查与执行落在不同认证目录。
`supports_native_events = True`；`complete(native_event_sink=...)` 将 `_run` 解析的全部
JSONL 事件按原顺序封装为 `{"type": "native.codex.event", "payload": 原事件}` 后交给归档器。
事件在进程退出或超时后批量转发，属于缓冲归档，不是运行期间的实时流；最终文本和用量解析保持一致。

## 不变量（**C1**、**C2**）
- **控制手段是沙箱，不是工具列表。** Codex 无法关闭自己的原生 shell，所以容纳靠 OS 级的
  `--sandbox read-only`。因此沙箱内**较宽的读取是可能且被接受的**；沙箱保证的是
  **什么都写不出去**。
- 经桥的工具调用仍然过 `tools.dispatch`；沙箱是**纵深防御，不是替代**。
- `_tool_activity` 是尽力而为的活动日志，**明确不是审计** —— 强制点是沙箱。
  不要让调用方把它当审计用。
- `complete()` 在一个空的临时 cwd 里无工具运行，所以一次性调用**根本够不到仓库**。
- `auth_gap()` 如实报告当前认证缺口；离线测试不代表调用环境已经通过原生预检。

## 边界 —— 不属于这里
不发明沙箱策略（CLI 的 flag 就是契约）；不编造用量。

## 依赖（允许）
stdlib + `.base` + `..agent_loop.AgentOutcome` + `..llm` 的类型。

## 测试
`test_provider_codex.py` 使用离线假 CLI，覆盖完整事件归档、工具事件、最终回复及用量。
实际环境的原生预检与运行结果由各批次报告记录。

## 重构备注
**不要**把 `_tool_activity` "改进"成审计：`providers/audit.py` 的存在正是为了那些没有
OS 级控制可用的后端；把两者混同，会模糊掉"当前实际生效的是哪一类控制"——
而这正是 RUN_REPORT 要披露的事实。

## 2026-09-28
`complete()` 接受 `effort`（推理强度）：codex 以 `-c model_reasoning_effort="<effort>"` 生效并校验取值；其他 transport 接受并忽略（模型 id 已决定推理预算）。

## 2026-09-30
`complete()` 接受并忽略 `max_budget_usd`；`stops_at_spend` 为 False（CLI 无花费阈值）。

## 2026-10-28 子进程受停机路径管理

会话经 `base.run_harness_cli` 拉起 codex CLI（而非 `subprocess.run`）：子进程在调用期间注册到 `engine.lifecycle` 的子进程表，引擎的
SIGINT/SIGTERM 优雅停机会终止该会话及其 MCP bridge 后代；会话超时杀整棵
后代树后再抛 `TimeoutExpired`（语义不变：空文本、`truncated`、refusal）。
