---
title: 批路由、启动协议与调度恢复
created: '2026-12-25'
updated: '2026-12-25'
type: rule
tags: [vllm-gr, scheduler]
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/tests/v1/engine/test_async_scheduling_scheduler.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/v1/core/sched/beam_async_scheduler.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/contract/test_upstream_patch_contracts.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/contract/test_engine_core_protocol_contracts.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/entrypoints/openai/test_openai_beam_params.py
- https://github.com/vllm-project/vllm-gr/blob/main/tests/v1/engine/test_gr_async_scheduler.py
- https://github.com/vllm-project/vllm-gr/blob/main/vllm_gr/v1/beam/batch_contracts.py
---

# 批路由、启动协议与调度恢复

## GR-BatchRank — 批路由先校验再登记

- **触发** 数据并行入口按首项选择目标。
- **必须** 拒绝空批。逐项检查 rank 的类型与范围，再比较全批路由，保留显式 0 与未指定的区别。
- **禁止** 先注册首项，或用相等比较接受与整数相等的布尔值。
- **验收** 覆盖后项非法、混合 rank、布尔值和合法零。失败时路由、登记和提交均无副作用。

## GR-Handshake — 协调器握手先于前端就绪

- **触发** 升级改变引擎启动协议。
- **必须** 配置协调器时，收到有效 READY 后才能通知前端。
- **禁止** 把任意回复或套接字已连接视为成功。
- **验收** 注入错误回复并断言未发送前端就绪信号，同时验证有协调器和无协调器的正常启动。

## GR-PauseWire — 保留原生暂停语义

- **触发** 扩展请求类型或迁移暂停与恢复协议。
- **必须** 对照上游枚举检查线路编码唯一性，将原生暂停交回原生处理器并独立透传各重置标志。
- **禁止** 复用上游已占用的编码，或将独立重置选项合成一个布尔值。
- **验收** 经真实编解码路径分别发送原生与扩展消息，核对分派、缓存保留和恢复后的准入行为。

## GR-QueueRestore — 调度中断后恢复队列

- **触发** 调度器暂时隔离等待中的请求。
- **必须** 按队列策略保留一次有效快照，使用维护计数的队列接口恢复仍有效的请求。
- **禁止** 直接改底层容器、重复入队或复活已取消请求。
- **验收** 覆盖 FIFO 与优先级队列，分别正常返回和中途抛错，比较出队顺序、请求集合及计数。
