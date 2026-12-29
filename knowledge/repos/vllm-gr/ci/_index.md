---
title: vLLM-GR CI
created: '2026-12-29'
updated: '2026-12-29'
type: index
tags: [vllm-gr, ci]
sources:
- https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/.buildkite/ci-steps.yml
---

# vLLM-GR CI

## When to use this entry

Check which CI results cover a candidate commit and identify evidence still needed before tagging it.

## Outside this entry

For dependency changes and rollback, use the [runtime upgrade checklist](../components/packaging/runtime-upgrade.md).
For cross-repository test selection, use [general CI](../../../general/ci/_index.md).

## Contents

| Task | Entry | Boundary |
|---|---|---|
| Check release readiness or investigate a missing CUDA or Ascend result | [Release checks](release-gates.md) | Candidate identity, CI coverage and evidence gaps |
