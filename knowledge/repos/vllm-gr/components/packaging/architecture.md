---
title: Native packaging and validation architecture
created: '2026-09-30'
updated: '2026-12-25'
type: architecture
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

# Native packaging and validation architecture

## Responsibilities and boundary

Platform-dependent installation metadata, native artifact inclusion and the repository validation entrypoints.

## Source and entrypoints

- `setup.py`
- `pyproject.toml`
- `MANIFEST.in`
- `tests/packaging/test_install_metadata.py`
- `.github/workflows/pre-commit.yaml`

## Data flow

Setup selects platform requirements for source and editable installations. Package metadata declares included native artifacts. CI workflows and pre-commit helpers define their own test selectors; verify the final wheel contents and imported runtime independently of source-tree fallbacks.

## Direct review map

- Check [development and upgrade rules](rules.md) for static checks and the [runtime upgrade checklist](runtime-upgrade.md) for provider pins, ranking parity, performance baselines and rollback.

Read `setup.py`, `pyproject.toml`, `MANIFEST.in`, and platform `requirements/` together. Trace each native artifact from its build command to wheel inclusion and the runtime loader. Read `.github/workflows/pre-commit.yaml` and `tools/pre_commit/` for actual selectors. Use an isolated installed-wheel smoke check when native loading or artifact layout changes.

Focused tests: `tests/packaging/test_install_metadata.py`.

## Validation

Use the target head's declared dependency versions and test selectors. Bind evidence to that head; a missing native build or incompatible environment is a validation gap.

See the [owner entry](_index.md) and [component map](../_index.md) for neighboring boundaries.
