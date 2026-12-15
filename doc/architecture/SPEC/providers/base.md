# providers/base.py —— 规范

<!-- verified-against: 2026-12-01 -->

`LOC ~234 · provider 层契约 + 子进程环境白名单 + 受管 CLI 子进程 · refactor-status: ok`

## 职责
每个 provider 都要实现的那组契约，以及决定"厂商 CLI 子进程继承什么环境"的安全原语。

## 功能
定义两种 provider kind（`api` —— 无状态 completions，工具循环归**我们的**
`agent_loop`；`harness` —— 自带工具循环的厂商 agent，所以接缝是**一整个 step**）、
请求/用量数据类、带共享二进制解析的 `HarnessTransport` 基类，以及 `sanitized_env()`。

## 公开契约
<!-- default_model: 见 registry 规范的同名不变量 —— 声明在 ProviderSpec 上，由
     Settings.tier_target 解析，transport 只做防御性兜底。 -->
`ProviderSpec`、`AgentSessionRequest`、`SessionUsage`、`HarnessTransport`
（`cli_path`、`require_cli`、`auth_gap`、`run_session`、`complete`）、
`sanitized_env()`、`flatten_messages()`、`run_harness_cli(cmd, *, input, cwd,
env, timeout) -> CompletedProcess`。

## 不变量（**C1**、**C4**、**E2**）
- **环境是白名单，不是黑名单**（`_ENV_KEEP` + `LC_`/`XDG_` 前缀）。厂商 CLI 必须保住
  自己的订阅认证（HOME 状态），但**绝不能继承我们的模型端点**：在这类机器上，被继承的
  `ANTHROPIC_BASE_URL` 指向一个网关，会**悄悄把厂商流量改道**。API key、gh token 和
  `CLAUDECODE` 这类宿主标记，出于同样理由一并丢弃。
- **绝不编造成本。** harness 报用量的方式参差不齐；缺失的数字保持 `0`，`cost_usd`
  保持 `None`，于是 metrics 记来源为 `"subscription"`，而不是发明一个 USD 数值。
- **接缝是一整个 step。** `run_session` 收到的是 `run_agent` **本来会收到的同一个
  prompt 包**（契约 `system` + 渲染后的 dispatch context），所以 harness 跑的是同一场
  评审，而不是另一场。
- `flatten_messages` **只用于无工具**对话 —— 由调用方保证。把带工具的对话拍平会**静默
  丢掉 tool result**。
- `auth_gap()` 返回 `None` 表示"未知或没问题"，**绝不表示"已验证良好"**：没有廉价检查
  手段的 transport，应当让 run **大声失败**，而不是断言一个它并没有测过的就绪状态。

## 边界 —— 不属于这里
不含厂商专属的调用方式（归各 transport）；不含注册表；不为 `api` 解析凭据
（那是 `Settings`）。

## 依赖（允许）
stdlib + `..scopes.ToolScope`；`run_harness_cli` 内**延迟导入**
`..engine.lifecycle`（`register_child`/`unregister_child`）与
`..testing.process_tree.kill_tree`。其余仍是叶子契约模块。

## 扩展点
新的能力标志加进 `ProviderSpec.capabilities`；新的会话上限加进 `AgentSessionRequest`。

## 测试
`test_providers.py`（环境白名单、spec 形状）。

## 重构备注
`sanitized_env()` 和 `push.guard_push`、`scopes` 一样是安全原语 —— 保持它纯粹、无依赖。
**放宽 `_ENV_KEEP` 是一个安全决策，不是便利性决策。**

## 2026-09-28
`complete()` 接受 `effort`（推理强度）：codex 以 `-c model_reasoning_effort="<effort>"` 生效并校验取值；其他 transport 接受并忽略（模型 id 已决定推理预算）。

## 2026-09-30 单次调用花费阈值（不是硬上限）
`complete()` 接受 `max_budget_usd`，类属性 `stops_at_spend`（默认 False）声明 CLI 是否会在本次调用花费达到阈值后**不再发起**
新的 API 请求。越过阈值的那一个请求仍会完成并计费，所以超出量最多一个请求 —— 这是阈值，不是硬上限；
需要硬上限的调用方要预留"阈值 + 单个请求的最坏情况"。不支持的 transport 接受并忽略该参数，调用方必须先检查
`stops_at_spend`（知识服务的 gateway 会拒绝）。不得出现声称能硬性限制单次调用花费的属性。
`max_tokens` 对 CLI transport 不是花费上限。transport 报告的本次花费放在 `Reply.usage["cost_usd"]`（未知时不出现）。

## 2026-10-27 `AgentSessionRequest.read_roots`

会话审计的额外**只读**包含根（rebase module agent 必须读上游 checkout 与
目标 venv）。只放宽读包含判定，不放宽写；cursor 传输把它并进
`audit_events(roots=...)`。

## 2026-10-28 `run_harness_cli`：受停机路径管理的 harness 子进程

`subprocess.run(capture_output=True, text=True, …)` 的等价物，三个 harness
transport（cursor/claude_code/codex）的会话都经它拉起厂商 CLI。与
`subprocess.run` 的差别，也是它存在的理由：

- 子进程在调用期间**注册到 run 的停机路径**（`engine.lifecycle.register_child`，
  返回前 `unregister_child`）：引擎收到 SIGINT/SIGTERM 时，harness 会话及其
  MCP bridge 子进程被按序终止，而不是被孤儿化到 init 上继续持有 run 的工具
  作用域（run-20261027-193251 的第三个缺陷）。
- 超时时 **杀整棵后代树**（`kill_tree`，TERM 5 s → KILL），而非只给 CLI 领导
  进程一个 SIGKILL；随后 `TimeoutExpired` 照常抛出，带部分 stdout。
- `start_new_session=True`：终端的 Ctrl-C 只到引擎，由引擎的处理器按序停会话。
- `stdin` 在 `input is None` 时为 `/dev/null`，不继承引擎的 stdin。
