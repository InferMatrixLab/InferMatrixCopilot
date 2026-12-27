---
title: Worker 就绪、跨进程回执与图回放
created: '2026-12-25'
updated: '2026-12-27'
type: rule
tags: [vllm-gr, execution-platforms]
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/tests/kernels/test_dynamic_beam_gpu.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/platforms/test_worker_readiness.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/v1/worker/readiness.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/v1/engine/test_async_scheduling_scheduler.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/v1/worker/outputs.py
---

# Worker 就绪、跨进程回执与图回放

## Direct review map

- `vllm_gr/v1/worker/outputs.py` defines `GRModelRunnerOutput`. Follow stage, batch and retirement receipts through executor IPC to the scheduler (GR-RunnerIPC).
- Check `vllm_gr/v1/worker/readiness.py` together with `vllm_gr/v1/engine/worker_readiness.py` for mismatched backend reports and failed startup (GR-WorkerReady).
- For captured buffers, use GR-ReplayBounds and [the owner test selectors](_index.md) to compare the same geometry in eager execution and graph replay.

## GR-RunnerIPC — 跨进程保留执行回执

- **触发** 上游输出类改变字段布局或执行器转发 Worker 输出。
- **必须** 转发携带 GR 扩展槽位的原输出对象，确保阶段、批次和回收回执同时到达接收端。
- **禁止** 用 `dataclasses.replace` 仅按继承的数据类字段重建输出。
- **验收** 在派生子进程中同时写入三类回执，经过实际 IPC 后逐项核对内容和请求归属，验证回收只发生一次。

## GR-WorkerReady — 启动报告与失败清理

- **触发** 改变 Worker 初始化、注意力发现或约束后端。
- **必须** 从同一次就绪报告读取实际加载的配置与 Trie 数量，按真实组 ID 和层名解析后端，验证各 Worker 报告一致性。
- **禁止** 按列表位置猜测层归属，或让清理异常覆盖起始 RPC 错误。
- **验收** 错排组顺序仍选中正确层。注入非法映射、数量冲突或 RPC 失败，确认未进入服务、资源已释放且首个错误可见。

## GR-ReplayBounds — 缓存命中仍检查容量

- **触发** 动态 Beam 复用已捕获图的输入缓冲区。
- **必须** 重新绑定前核对页大小、批容量和逻辑长度，更新有效页映射并保持捕获地址稳定。
- **禁止** 只凭 Beam 宽度命中缓存就跳过布局检查。
- **验收** 同宽度下改变页大小或超出容量应在写入前失败。缩短长度后再恢复批次，对照 Eager 检查末页、候选顺序和分数，并确认实际回放。
