---
title: 配置与启动架构
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, config]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/main.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/config/types.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/config/validation.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/lib.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/launch_router.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/router.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:py_src/vllm_router/router_args.py
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:docs/cli_reference.md
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:tests/python/unit/test_arg_parser.py
---

# 配置与启动

## 职责和边界

Rust 二进制与 Python 绑定各自解析参数，再由共享配置校验决定是否允许启动。先在 `docs/cli_reference.md` 查明目标入口公开了哪些开关。

## 主要源码和调用入口

- Rust 的 `src/main.rs` 用 `split_prefill_args_from_others` 处理带可选 bootstrap 端口的 Prefill 参数。核对 `CliArgs::to_router_config` 和 `to_server_config` 对同一字段的消费位置。
- Python 从 `py_src/vllm_router/launch_router.py` 进入 `RouterArgs.from_cli_args`，经 `router.py` 的 `Router.from_args` 转交 `src/lib.rs` 中的 PyO3 构造器。

## 数据怎样流动

`Router.from_args` 在服务发现或 P/D 模式下清空常规 worker 列表，并将策略名转换为 Python 扩展枚举。Rust 入口与 PyO3 的 `start` 各自构造 `RouterConfig`，进入 `validate`，随后调用 `server::startup`。服务端监听参数还要核对 `ServerConfig`。

## Direct review map

- 从 `src/main.rs` 的 CLI 默认值和 `py_src/vllm_router/router_args.py` 的 dataclass、解析器分别追踪。检查旧位置参数、缺省值、前缀开关、合法边界和越界输入。新增字段在 `src/lib.rs` 的签名、转换和启动调用都要有对应值。
- 在 `src/config/validation.rs` 查 `ConfigValidator::validate` 和模式兼容性。验证普通池混用 HTTP 与 gRPC、静态 P/D 参数缺失及服务发现启用时的行为。确认无效输入在启动监听前返回可解释的错误。

## 怎样验证

- `python -m pytest -q tests/python/unit/test_arg_parser.py -k ListenBacklogArg` 核对默认 backlog 为 128、两种参数前缀和越界拒绝。
- `cargo test --locked --features cpu,ready --lib test_validate_rejects_mixed_http_grpc_workers` 验证混合传输配置会被拒绝。
