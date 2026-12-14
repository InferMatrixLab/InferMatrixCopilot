# review_scoring.py — Advisory score aggregation

<!-- verified-against: 2026-12-14 -->

Both [Strict review](engine/steps/review.md) and [SDK Direct review](direct_routing.md)
validate or attest their own ratings before calling the shared aggregator.
The aggregator applies the five rubric weights and rounds once to the nearest
integer, with halves rounded up. Only inapplicable dimensions leave the denominator.

An unassessed dimension carries rating zero at full weight and
`assessment_status: "unassessed"`, with a reason and no citation. An
evidence-backed zero retains its original assessment. With no applicable
dimensions the total is zero and the result explains the empty denominator.

Unassessed dimensions and caller-reported review gaps mark the numeric total
with `status: "provisional"` and a reason. Independent gaps accumulate in the
reason. The payload retains the reviewed head and any known base, and the
score does not control review completion, verdict, or publication.

The result carries `score_version`, `rating_max` and a `comment_penalty` in
whole points. V2 accepts integer ratings from 0 through 10. Scope, correctness,
validation, claim evidence and simplicity carry weights 15, 35, 25, 20 and 5.
The total before comment deductions is the weighted mean times ten.
An evidenced redundant ordinary comment costs one point after rounding, at
most once per PR and only with a positive simplicity rating and positive total.
Necessary explanations of design, compatibility or complex algorithms are
exempt. Deletions alone never increase the score.

Legacy Direct requests retain V1 ratings of 0 through 3 and weights 15, 25,
20, 30 and 10. No comment deduction applies in this mode. Callers select the
scale explicitly because low ratings overlap. The SDK's independent
`direct_review_score` helper defaults to V2 and also accepts `score_version=1`.
