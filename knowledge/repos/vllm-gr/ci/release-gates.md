---
title: vLLM-GR release checks
created: '2026-12-29'
updated: '2026-12-29'
type: guide
tags: [vllm-gr, ci]
sources:
- https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/.buildkite/ci-steps.yml
- https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/.github/workflows/wheel-contents.yml
- https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/tools/ci/run_test_level.sh
- https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/.buildkite/test-npu-ready.yml
- https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/setup.py
---

# vLLM-GR release checks

## Before tagging

Set `GR_REF` to the candidate branch or full commit SHA and `GR_VERSION` to the intended
release version (`X.Y.Z` or `X.Y.ZrcN`). Run the read-only preflight.

```sh
infermatrix-copilot release check --repo vllm-gr --ref "$GR_REF" \
  --version "$GR_VERSION" --plan gr-preflight --stage pre_tag --json
```

The built-in `gr-preflight` plan in `adapters/vllm_gr/release-policy.yaml` is provisional.
It checks the version tag, GitHub Actions Wheel contents and selected Merge and Nightly steps
on `vllm-gr`. The `vllm-gr-release` pipeline summary provides context only. A confirmed
failure of a required check yields `NO_GO`. Otherwise the provisional plan returns `HOLD`,
even when every observed check passed. Only an approved plan with complete evidence could
support `GO`.

Read `checks` for individual results and `next_actions` for follow-up work. Without Buildkite
read access, the corresponding jobs remain unknown even if GitHub reports a successful
pipeline in `signals`.

Record the full commit SHA resolved in `vllm-project/vllm-gr`, the target version and the plan.
If the branch moves, evaluate the new commit separately. A successful PR head or nightly run on
another SHA cannot qualify this candidate. A tag on a different commit is a conflict. If the tag
already points to the candidate, switch to `--stage post_publish` to check the tag and GitHub
Release, including its prerelease flag.

## Investigate coverage gaps

Inspect the target checkout. [Buildkite](https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/.buildkite/ci-steps.yml#L38-L100)
selects Ready, Merge and Nightly by branch, labels and environment. Each can run a different mix
of [test levels](https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/docs/contributing/ci/test_levels.md#L8-L16).
For each required platform and suite, match the job key and final attempt to the candidate SHA.
The following checks help investigate gaps beyond the preflight's selected CI signals.

| Signal | Evidence to check |
|---|---|
| GitHub Actions | [Wheel contents](https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/.github/workflows/wheel-contents.yml#L26-L42) covers CPU packaging. Check device execution separately. |
| L5 stability | [The level runner](https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/tools/ci/run_test_level.sh#L90-L97) can warn and exit successfully with zero tests collected. If L5 is required, confirm actual executions on each requested platform. |
| Ascend Recall | [NPU Ready](https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/.buildkite/test-npu-ready.yml#L46-L61) sets `V1_RECALL_NPU_CALIBRATE=1`. Calibration produces a candidate baseline. To verify a regression gate, look for a [comparison against the reviewed baseline](https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/docs/contributing/ci/benchmark_acceptance.md#L502-L519) on the matching device with calibration disabled. |

## Scope of the decision

Confirm platform coverage, required suites and delivery channels with the GR release owner.
Use the [shared DI guide](../../../general/bug/guides/di-calculation.md) only if GR adopts it.
Router's defect and requirement thresholds do not apply automatically.

GR [derives package versions](https://github.com/vllm-project/vllm-gr/blob/8524ee8d92c59ec0f05918d333e30562bc19c28e/setup.py#L137-L191)
from build inputs including Git metadata and the target device. A development version before
tagging can be expected. After publication, verify the tag target and only the artifacts promised
for that release. A source-only release can omit wheels.
