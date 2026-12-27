# Jianghan 阶段交接与远端卫生

## 2026-07-16 入库的历史交接快照

以下数字和待办来自当时的交接记录，私有上游状态未复核。seed、评分、审计或训练文件任一变更即失效。
继续前由本次数据管线负责人比对同一批次的候选 ID、人工评分、审计结果与训练集，重新统计行数并记录复核日期。
评分以用户确认的结果为准。缺少对应批次或无法确认时，保留待复核状态，暂停晋升。

Stage3 narrative seed：

```text
file: data/role/jianghan_narrative_review_seed_v1.jsonl
rows: 6
status: review proposals only
source_kind: original_novel_evidence_manual_proposal
review_score: null
```

audit：

```text
file: data/role/jianghan_narrative_review_seed_v1_audit.json
row_count: 6
output_length_min: 239
output_length_median: 309
<=12_chars_ratio: 0
<=20_chars_ratio: 0
generic_reply_count: 0
hard_stop: none
```

promoted train：

```text
file: data/train/jianghan_stage3_narrative_seed_v1.chat.jsonl
rows: 0
reason: no user review scores have been applied yet
```

该批次尚未应用评分，因此晋升行数为零。未审阅的行不能进训练。

当时的待办，复核当前批次后再决定是否继续

1. 让用户审 `data/role/jianghan_narrative_review_seed_v1.compact.md`。
2. 用 `0001=2,0002=1,0003=0` 形式打分。
3. `review_score = 2` 才能默认 promote 成 gold。
4. 继续构建更大的 original-novel-only Stage3 candidate set。
5. 重新 audit，无 hard stop 后才训练。

## 远端卫生

远端项目文件必须留在用户批准的项目目录下，不要散到 `/root` 或 filesystem root。

远端训练前确认：

```text
review artifacts
train data
eval data
audit report
complete Qwen/Qwen3.5-4B snapshot
```

缺完整 Qwen3.5-4B 权重时，不能用 Qwen2.5 或别的模型代替做质量结论。
