---
title: "Serving duplex 编排规则"
created: 2026-09-05
updated: 2026-12-02
type: rule
tags: [vllm-omni, components, serving]
sources: ["PR #6529", vllm_omni/engine/orchestrator.py, tests/engine/test_orchestrator_segment_stage_keying.py, tests/engine/test_orchestrator_stage_input_bridge.py, "PR #8489", "PR #11312", vllm_omni/engine/duplex/session/manager.py, tests/engine/duplex/test_session_manager.py]
confidence: high
---

# Serving duplex 编排规则

## SERV-6g — orchestrator streaming segment state 必须按 stage key 隔离

- 触发：orchestrator streaming state、stage metrics、final-output routing、next-stage bridge 或 duplex
  output context 修改。
- 强制：每个 stage 独立拥有 `finished`、`token_ids` 与 `output_metadata`；写入和所有 consumer 都以
  显式 `stage_id` 选择该 slot，未上报的 stage 返回 fresh empty state，不能共享 mutable metadata。
  `new_prompt_len_snapshot` 仍是 request-level，因为它只由不按 stage 读取的 input-bridge context
  消费。
- 禁止：用 request-global flat segment slot 让 diffusion/raw-output poll 覆盖另一 stage；调用 duplex
  context 时省略 stage ID；把 request-level prompt-length snapshot 误迁入 stage slot。
- 验收：多 stage 交错上报 boundary，逐 stage 验证 metrics、final-output、bridge 与 duplex context
  只见自身 token/metadata；覆盖 missing-stage fresh state 与不会经过 raw-output loop 的 diffusion
  branch。^[PR #6529]

## SERV-6k — model-specific duplex harness 必须共享同一有界输出 buffer

- 触发：修改 `OpenDuplexSessionMessage` 合同、generic Harness字段或PersonaPlex/Nemotron harness。
- 强制：从manager使用的同一 `DuplexSessionRuntimeConfig` 派生max_pending_output_bytes/events，
  创建单个 `DuplexOutputBuffer`，将同一object传给open message和Harness供event drain；构造
  扩展后的Harness用显式keywords，保持production `output_buffer` 必填。
- 禁止：将required参数改成optional/default来掩盖stale tests；open和drain使用不同buffer，
  或复制一套与manager不一致的limits；用旧positional field顺序让queue/buffer错位。
- 验收：generic与两model-specific runner suites使用相同公开open/drain合同，旧代码重现fixture
  error/失败后修复通过；核对正常events与teardown，test-only修复不证明新模型或全transport能力。
  原source在同allocation A/B得到64通过；目标CI证据仍须按真实source/hardware单独资格化。^[PR #8489]

## SERV-6l — native duplex admission 等待真实释放，不把 terminal event 当作空闲容量

- 触发：修改 native `DuplexSessionManager` 的 admission、关闭回收、Stage 0 窗口释放、补偿 close，或解释 MiniCPM-o 并发补位失败。适用于含 #11312 的版本。
- 强制：容量计入 active runner、仍持有资源的 closing session 和已预留的 in-flight open。terminal event 可以在首次清理失败后发出，不等于 Stage 0 资源已释放。达到上限且存在 closing session 时，新增等候者只在现有等候数小于 closing session 数时排队，单次最多 15 秒；清理重试真正释放名额后唤醒并重新检查上限。补偿 close 标记仍在控制队列中的 open 为已放弃，并唤醒正在等候容量的同一 open；两者都应在预留资源前停止。如果 open 已通过容量检查并进入 admitting，不能假设 close 会阻止随后建立 Stage 0 请求或启动 runner；应完成 teardown 并归还真实占用的资源和名额。无等候名额或超时后仍满，则保持 retryable `resource_exhausted`；单独保留 stage/replica 可用性检查。
- 禁止：提前释放或借用 closing 的名额、增加配置容量来掩盖清理延迟、把无 closing 的真饱和改为无条件等待，或把服务端等候与客户端收到 retryable pre-admission 错误后重连混作同一机制。
- 验收：在固定 session cap 下模拟 Stage 0 首次释放超时，断言 replacement 必须等到资源真的释放才成功；覆盖等候上界、到期仍满、补偿 close 在排队/等候时阻止预留、在已进入 admitting 时最终归还名额与 duplicate open 隔离。#11312 的 120/120 是作者在两张 L20X 上对指定 C8 工作负载的结果，不证明清理不再超时、其他设备达到阈值或任意并发都能完成。^[PR #11312]
- 版本证据：[合入树的容量等候与唤醒](https://github.com/vllm-project/vllm-omni/blob/35a84d83987a68253c4be747bf693878c6b187db/vllm_omni/engine/duplex/session/manager.py#L663-L702)、[合入树的 open recheck 与错误](https://github.com/vllm-project/vllm-omni/blob/35a84d83987a68253c4be747bf693878c6b187db/vllm_omni/engine/duplex/session/manager.py#L742-L758)、[排队与等候的补偿 close](https://github.com/vllm-project/vllm-omni/blob/35a84d83987a68253c4be747bf693878c6b187db/vllm_omni/engine/duplex/session/manager.py#L255-L285)、[已进入 admitting 的资源预留与回收](https://github.com/vllm-project/vllm-omni/blob/35a84d83987a68253c4be747bf693878c6b187db/vllm_omni/engine/duplex/session/manager.py#L755-L803)、[超时补偿与替补入场回归](https://github.com/vllm-project/vllm-omni/blob/35a84d83987a68253c4be747bf693878c6b187db/tests/engine/duplex/test_session_manager.py#L1665-L1695)。
