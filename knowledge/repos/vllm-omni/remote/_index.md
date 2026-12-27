---
title: "vLLM-Omni 远端验证"
created: 2026-07-10
updated: 2026-12-27
type: index
tags: [vllm-omni, remote]
sources: []
---

# vLLM-Omni 远端验证

## 什么时候查这里

- 在远端机器验证 vLLM-Omni 模型、PR、benchmark 或 profiling。

## 不放什么

- 真实服务器地址、账号和本机路径。
- 跨仓库通用的 SSH 和容器方法。

## 目录内容

| 遇到什么 | 查看哪里 |
|---|---|
| 查询仓库专有远端调试入口 | [remote guides](guides/_index.md) |
| 调查远端运行时和验证错误 | [remote incidents](incidents/_index.md) |

## 远端、容器和 GPU

- 远端 key 使用完整 `user@host:port`。先验证 repo、worktree、venv、版本、环境变量和模型 snapshot，再运行 pytest、serve、generate 或 benchmark。
- 共享机器上他人 repo、venv 和 cache 默认只读；需要修改时使用本轮自己的 clone/worktree、venv、cache 和 run directory。
- GPU 或大模型任务启动前记录 `pwd`、磁盘、GPU、`CUDA_VISIBLE_DEVICES`、HF/XDG cache 环境和目标 snapshot 是否存在。
- Hugging Face 加载使用验证过的本地绝对 snapshot，并启用 offline 模式；cache miss、需要下载或需要写他人 cache 时停止。
- SGLang diffusion 任务先跑 diffusion detection preflight，并记录 `sglang`、`torch`、cache、`PYTHONPATH` 和 GPU 环境；判定失败不进入正式运行。
- 安装、下载、编译、serve、generate、pytest 和 sweep 必须在远端自身带 timeout/watchdog、状态文件和日志，不能只依赖本地工具超时。
- 启动服务先验证 CLI，随后同时监控 health、PID 和错误日志；单请求 smoke 通过前不进入 sweep。
- 清理只针对本轮 PGID、run directory 和能够证明归属的进程；禁止宽泛 `pkill -f python`。大目录优先同盘移动到本轮 trash，再异步删除。
- 详细规则见 [live environment](../../../general/remote/guides/live-environment.md)、[HF offline](../../../general/remote/guides/hf-offline-mandatory.md) 和 [remote validation gates](../benchmark/guides/remote-validation-gates.md)。
