---
title: Router 代码模块索引
created: '2026-12-16'
updated: '2026-12-16'
type: index
tags: [vllm-router, components]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/lib.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:.github/CODEOWNERS
---

# Router 代码模块

先在命中模块的 `rules.md` 查触发条件和最小验收，需追踪调用链时查同目录的 `architecture.md`。
若改动跨越多个边界，用[评审清单](../review/checklist.md)核对调用方、状态持有者与最终结果。
GitHub 自动请求的评审人以目标分支的 `.github/CODEOWNERS` 为准。

| 要检查的行为 | 模块入口 |
|---|---|
| 注册、发布者、rank、在线事件与重放恢复 | [KV 事件源发现与订阅](kv-discovery/_index.md) |
| 缓存布局、哈希、存储、可复用前缀与计费 | [KV 索引与路由](kv-index/_index.md) |
| vLLM 引擎的逐 rank 报告与 HTTP 能力端点 | [Worker 布局插件](worker-layout/_index.md) |
| 请求转换、分词、编码缓存、流式响应 | [gRPC 后端与输入准备](backend/_index.md) |
| 分阶段调度、传输、取消及用量合并 | [P/D 与 E/P/D](pd-routing/_index.md) |
| Regular、透明代理、Responses 存储、SSE | [HTTP 转发与响应](http-routing/_index.md) |
| 注册发现、健康检查、负载、熔断和重试 | [Worker 生命周期](workers/_index.md) |
| 策略工厂、候选选择、会话键与回退 | [通用路由策略与亲和性](policies/_index.md) |
| 身份、请求池、准入、TTL、令牌估算与释放 | [Program 调度](program-scheduling/_index.md) |
| Rust CLI、Python 参数、PyO3 绑定与校验 | [配置与启动](configuration/_index.md) |
| 协议解析、鉴权、并发、请求体上限与 WASM | [API 入口与中间件](api/_index.md) |
| Prometheus、日志、OpenTelemetry 和请求上下文 | [指标与追踪](observability/_index.md) |
| 调试模式的 P/D 配对与两种响应路径 | [Python MiniLB](mini-lb/_index.md) |
| 基线、工作负载、重试和测量产物 | [性能基线与对照实验](performance/_index.md) |

CI 上传、打包和发布详见 [CI 入口](../ci/_index.md)。Issue 定级见[仓库入口](../_index.md)。
共享测试、示例和部署脚本需要先核实实际调用的模块。对跨模块改动，核对全部变更文件，
尤其是 Direct 返回的至多三个知识页未覆盖的路径。
