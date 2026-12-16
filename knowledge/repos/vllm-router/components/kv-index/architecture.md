---
title: KV 索引与路由架构
created: '2026-12-16'
updated: '2026-12-16'
type: architecture
tags: [vllm-router, components, scheduler]
sources:
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/config/layout_file.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/request_hash.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/layout/restore.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/layout/tests.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/storage/mod.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/storage/source_transaction.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/routing_provider.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/kv_index/observation/mod.rs
- vllm-project/router@c8703ba0c5835e23eae4ff36fd28a845e83e6b6f:src/policies/kv_aware.rs
---

# KV 索引与路由架构

## 职责和边界

KV 索引把[已接入的事件源](../kv-discovery/architecture.md)提供的页面与请求前缀匹配。`KvAwarePolicy` 根据可复用量和实时负载选择 worker。一次缓存查询可以支持某个目标的工作量扣减，候选资格由调度路径单独判断。

## 主要源码和调用入口

- `src/kv_index/config/layout_file.rs` 的 `apply_kv_layout_file` 读取部署声明。`src/kv_index/request_hash.rs` 的 `BlockKeyGenerator` 使用引擎约定的哈希根、分块和前瞻长度，命名 LoRA、图像等输入还需要相应的附加信息。
- `src/kv_index/storage/mod.rs` 的 `KvBlockIndexer` 按缓存身份共享索引。`storage/source_transaction.rs` 以来源为单位更新和读取多个缓存组。`layout/restore.rs` 的 `restore_boundary` 计算各组共同可恢复的 token 边界。
- `src/kv_index/routing_provider.rs` 的 `TieredMatchProvider::matches_with_cache` 将匹配结果与当前查询的 `PlacementEvidence` 交给策略。`src/policies/kv_aware.rs` 通过 `select_worker_inner` 处理普通选择，P/D 分别经 `prepare_prefill_prices` 和 `prepare_decode_prices` 估算。

## 数据怎样流动

1. 按 worker 取得共享输入或逐 worker 的 prompt 列表。批量请求中的各条 prompt 各算一条哈希链。请求内可以复用哈希和匹配结果，复用范围取决于输入、哈希契约及匹配提供者。
2. 布局决定每组的有效页面。全注意力要求从起点连续，滑动窗口要求覆盖目标边界所需的区间。若检查点使边界前移，要在更早的位置重新检查窗口覆盖。
3. 普通选择在持锁后复核 worker 可用性与注册代次，丢弃已撤销的缓存证据。使用缓存扣减进行预留前，`PlacementEvidence::try_pin_all` 尝试获取来源读锁并校验证据。反复失效时，最终尝试按实时负载与完整输入工作量计价。
4. `src/kv_index/observation/mod.rs` 的 `KvRouteAttempt::record_once` 记录实际结果或无法观测的原因。对象释放时补记取消，已完成的观测由原子标记去重。

## Direct review map

- 改动 `src/kv_index/request_hash.rs` 或 `routing_provider.rs` 时，核对根哈希、分块、LoRA、图像身份和 provider。用相同 tokens、不同 provider 的用例检查请求内缓存隔离。
- 在 `src/kv_index/layout/restore.rs` 追踪缓存组边界缩短后的窗口重算。对照 `layout/tests.rs` 的 `sliding_window_is_rechecked_after_checkpoint_rewinds`。在 `storage/source_transaction.rs` 检查同一来源的多组快照一致性。
- 从 `src/policies/kv_aware.rs` 的 `select_worker_inner` 追到 `pin_credit` 和预留。检查亲和命中时有无本 worker 的缓存证据，注册更换或证据撤销后是否重算，区分缺失输入与已知空输入。P/D 还要核对 Prefill 与 Decode 各自的计价与验证分支。

## 怎样验证

在 Router 根目录运行以下测试，检查各命令实际命中用例。

```bash
cargo test --locked --no-default-features --features cpu,ready --lib sliding_window_is_rechecked_after_checkpoint_rewinds
cargo test --locked --no-default-features --features cpu,ready --lib placement_memos_keep_distinct_providers_and_reuse_shared_arcs
cargo test --locked --no-default-features --features cpu,ready --lib churn_fallback_preserves_each_workers_known_input
```

第一项检查回退到较早检查点后窗口缺页时可复用量归零。第二项检查不同 provider 的结果隔离、共享 provider 的重复查询复用。第三项检查注册反复变化时按各 worker 的已知长度预留，缺失输入使用候选中的已知最大值，空输入保留零值，释放后负载归零。
