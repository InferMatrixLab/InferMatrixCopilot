---
title: Native packaging and validation entry
created: '2026-09-30'
updated: '2026-12-31'
type: index
tags:
- vllm-gr
- ci
sources:
- https://github.com/vllm-project/vllm-gr/blob/main/setup.py
- https://github.com/vllm-project/vllm-gr/blob/main/pyproject.toml
- https://github.com/vllm-project/vllm-gr/blob/main/MANIFEST.in
- https://github.com/vllm-project/vllm-gr/blob/main/tests/packaging/test_install_metadata.py
- https://github.com/vllm-project/vllm-gr/blob/main/.github/workflows/pre-commit.yaml
---

# Native packaging and validation

## When to use this entry

Platform-dependent installation metadata, native artifact inclusion and the repository validation entrypoints.

Source scopes: `setup.py`, `pyproject.toml`, `MANIFEST.in`, `requirements/`, `.github/workflows/`, `.pre-commit-config.yaml`, `tools/pre_commit/`, `tests/packaging/`.

## Outside this owner

Other source owners are listed in the [component map](../_index.md); repository identity and version constraints belong to the [repository entry](../../_index.md).

## Contents

| Task | Entry | Purpose |
|---|---|---|
| Trace source, data flow and validation | [Architecture](architecture.md) | Source entrypoints and Direct review map |
| Check static gates, rollback, ranking, deployment caches and performance | [Validation rules](rules.md) | Evidence required for a GR change |
| Plan a vLLM version upgrade | [Runtime upgrade checklist](runtime-upgrade.md) | NPU dependency selection, image and operator provenance, native container checks, paired latency reruns and rollback |

Focused tests: `tests/packaging/test_install_metadata.py`.
