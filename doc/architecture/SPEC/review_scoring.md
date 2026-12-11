# review_scoring.py — Advisory score aggregation

<!-- verified-against: 2026-12-11 -->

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
