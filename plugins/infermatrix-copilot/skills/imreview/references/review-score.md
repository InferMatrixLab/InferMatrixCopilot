# Advisory review score V2

Score every review after the normal review, unless the user asks to omit the
score. Use the same pinned evidence and give each gap a single primary dimension.
Decide applicability from scope, claims and governing requirements before
examining the available artifacts.

| Dimension | Weight | Assess |
| --- | ---: | --- |
| Scope and intent | 15 | Fit to the accepted goal, boundaries and affected entry points. |
| Correctness and safety | 35 | Reachable behavior, compatibility, resource ownership and failure handling. |
| Validation | 25 | Coverage of changed paths by relevant tests, CI and runtime checks. |
| Claim evidence | 20 | Actual outputs and comparable raw records supporting applicable claims. |
| Simplicity | 5 | Necessity of abstractions, reuse and avoidable state or duplication. |

Use integer ratings from 0 to 10 for applicable dimensions. Anchor 10 at matching
evidence across the applicable checks, 8 at a minor limitation, 7 at a bounded gap, 3 at a material gap
with some support and 0 at no usable support or a confirmed material contract
violation. Use intermediate ratings when the evidence warrants them. Use `N/A`
only for dimensions outside scope. Give an in-scope, unassessed dimension zero at full weight
and label it **unassessed (scored as 0/10)**. Explain the gap and leave its
evidence citation blank.

* Give Claim evidence **0/10** when any required output or raw benchmark record
  is confirmed missing or tied to the wrong run. If a required record is
  inaccessible to the reviewer, retry existing links or seek verification by
  an authorized reviewer. Mark the dimension unassessed at full weight and
  the total provisional even if the numeric floor reaches the gate. Summary metrics, hashes
  and green CI cannot fill that gap. An unverified claim caps this rating at
  7/10. Mark the total provisional when no applicable claim could be verified
  because checks were incomplete.
* Assess structural simplicity independently of comments. Never award points
  just for deleting code. Explain the specific reduction in complexity or risk.
  Comments never zero simplicity. Necessary explanations of design decisions,
  compatibility constraints or complex algorithms are exempt, as are license
  headers, shebangs, tool directives and required docstrings.

Compute `100 × sum(weight × rating) / (10 × sum(applicable weights))` and
round once to the nearest integer, with halves up. For redundant ordinary
comments introduced by this diff, cite the line and explain the redundancy.
Deduct at most **1/100** once per PR after rounding, only if simplicity has a
positive rating. Keep the total at or above zero.

With all other ratings at 10, missing required claim evidence yields **80/100**.
A docs-only change with no applicable claim and the same remaining ratings
yields **100/100** over 80 applicable weight points. If no dimensions apply,
report provisional **0/100** with zero applicable weight and explain why.

Mark the numeric total provisional if the snapshot is stale, any applicable
dimension is unassessed, or a material part of the diff could not be reviewed.
Name the reason. Report the reviewed base/head (or local snapshot), total,
applicable weight, each rating with its evidence source when available, any
comment deduction and the highest-priority remaining action. Keep repository
review and campaign verdicts independent of the numeric score.

Open the score with one line after the findings.

```text
Advisory score · NN/100 (applicable weight N/100)
Advisory score · NN/100 (provisional: reason) (applicable weight N/100)
```

Use the second form whenever the score is provisional.


On follow-up, compare the actual delta against each measured path. Cite
the original revision and preserve verification for equivalent claims,
inputs and methods. Request only checks invalidated by a specific change.
Recheck conflicts on the pinned base and head with `git merge-tree` and
retire clean conflicts. Keep CI gates separate from ratings. Queue time
alone costs no points. Verify triggers before treating a job as missing.
Read absent paths at their pinned revisions before marking material gaps
unassessed. Accept existing regression coverage when the same test
reproduces the defect before the fix and passes afterward without weaker
assertions. Tie each deduction to a concrete impact and minimal remedy.
