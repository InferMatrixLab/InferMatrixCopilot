import asyncio
import subprocess
from types import SimpleNamespace

import pytest

from infermatrix_copilot.engine.steps.review import claim_evidence as evidence


RULE = "**Simplicity is 0/3** if the diff adds or rewrites an explanatory code\ncomment. License headers and directives are exempt."


@pytest.fixture
def records(tmp_path):
    def run(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()

    run("init", "-q")
    (tmp_path / "AGENTS.md").write_text(RULE + "\nA passing review requires results/raw.tsv.\n")
    (tmp_path / "design.md").write_text(RULE)
    (tmp_path / "src").mkdir()
    (tmp_path / "src/app.py").write_text("def value():\n    return 1\n")
    run("add", ".")
    run("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "base")
    base = run("rev-parse", "HEAD")
    (tmp_path / "src/app.py").write_text("def value():\n    # increment value\n    return 2\n")
    run("add", ".")
    run("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "head")
    return evidence.ReviewRecords(tmp_path, run("rev-parse", "HEAD"), base, False)


def claim(status="verified", **changes):
    return {"claim": "Value API", "kind": "source", "status": status, "reason": "Pinned source check.",
            "records": [{"path": "src/app.py", "quote": "return 2"}], **changes}


def ratings(**overrides):
    return [{"dimension": key, "rating": overrides.get(key, 10), "reason": "Observed changed branch.",
             "path": "src/app.py", "quote": "return 2"} for key in evidence.WEIGHTS]


def test_committed_claims_require_real_blob_quotes(records):
    rows = [claim(), claim(records=[{"path": "src", "quote": "return 2"}]),
            claim(records=[{"path": "src/app.py", "quote": "return 3"}]),
            claim(records=[{"path": "../AGENTS.md", "quote": "EXEMPT"}])]
    assert [r["status"] for r in evidence.assess_claims(rows, records)] == ["verified", "unverified", "unverified", "unverified"]
    assert evidence.assess_claims([], records)[0]["status"] == "unverified"


def test_required_artifact_zero_differs_from_unperformed_check(records):
    missing = claim("missing", records=[{"path": "results/raw.tsv", "requirement_path": "AGENTS.md",
                                          "requirement_quote": "A passing review requires results/raw.tsv."}])
    checked = evidence.assess_claims([missing], records)
    assert checked[0]["status"] == "missing"
    score = evidence.score_review(ratings(), checked, records)
    assert score["total"] == 80 and "status" not in score
    assert "assessment_status" not in score["dimensions"]["claim_evidence"]
    for bad in [claim("missing"), claim("missing", records=[{"path": "made-up"}]), claim("unverified")]:
        claims = evidence.assess_claims([bad], records)
        score = evidence.score_review(ratings(), claims, records)
        assert (score["total"], score["status"]) == (94, "provisional")
    records.head = "f" * 40
    assert evidence.assess_claims([missing], records)[0]["status"] == "unverified"


def test_unverified_claim_caps_claim_evidence_and_marks_score_provisional_when_nothing_is_verified(records):
    unchecked = claim(records=[{"path": "src/app.py", "quote": "return 3"}])
    mixed = evidence.assess_claims([claim(), unchecked], records)
    assert [r["status"] for r in mixed] == ["verified", "unverified"]
    score = evidence.score_review(ratings(), mixed, records)
    assert (score["total"], score["reason"]) == (94, "")
    assert score["dimensions"]["claim_evidence"]["rating"] == 7
    assert evidence.score_review(ratings(claim_evidence=1), mixed, records)["total"] == 82
    score = evidence.score_review(ratings(), evidence.assess_claims([unchecked, claim("unverified")], records), records)
    assert (score["total"], score["reason"]) == (94, "Claim verification is incomplete.")
    assert score["status"] == "provisional"
    assert score["dimensions"]["claim_evidence"]["rating"] == 7
    missing = claim("missing", records=[{"path": "results/raw.tsv", "requirement_path": "AGENTS.md",
                                          "requirement_quote": "A passing review requires results/raw.tsv."}])
    score = evidence.score_review(ratings(), evidence.assess_claims([claim(), unchecked, missing], records), records)
    assert (score["total"], score["dimensions"]["claim_evidence"]["rating"]) == (80, 0)
    score = evidence.score_review(ratings(), mixed, records, gap="Part of the investigation was incomplete.")
    assert (score["total"], score["status"], score["reason"]) == (
        94, "provisional", "Part of the investigation was incomplete.")


def test_status_synonyms_keep_the_citation_check(records):
    def check(status, **changes):
        return evidence.assess_claims([claim(status, **changes)], records)[0]["status"]
    assert check("supported") == check("success") == "verified"
    assert check("supported", records=[{"path": "src/app.py", "quote": "return 3"}]) == "unverified"
    assert check("success", records=[]) == "unverified"
    for status in ("refuted", "contradicted", "failed", "Supported", ["supported"], None):
        assert check(status) == "unverified"


@pytest.mark.parametrize(("policy", "cited"), [
    ("We do not require results/raw.tsv.", "require results/raw.tsv."),
    ("We do not require results/raw.tsv.", "We do not require results/raw.tsv."),
    ("We require results/raw.tsv if the optional suite ran.", "We require results/raw.tsv"),
    ("We require results/raw.tsv.old.", "We require results/raw.tsv"),
    ("## Optional validation\nWe require results/raw.tsv.", "We require results/raw.tsv."),
    ("For performance changes only:\n- We require results/raw.tsv.", "- We require results/raw.tsv."),
    ("```text\nWe require results/raw.tsv.\n```", "We require results/raw.tsv."),
])
def test_ambiguous_or_partial_policy_cannot_zero_score_or_block(records, policy, cited):
    (records.repo / "AGENTS.md").write_text(policy + "\n")
    subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                    "commit", "-qam", "policy"], cwd=records.repo, check=True)
    records.head = records.base = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=records.repo, text=True).strip()
    missing = claim("missing", records=[{"path": "results/raw.tsv", "requirement_path": "AGENTS.md",
                                        "requirement_quote": cited}], acceptance_path="AGENTS.md",
                    acceptance_quote=cited)
    checked = evidence.assess_claims([missing], records)
    assert checked[0]["status"] == "unverified"
    assert "acceptance_quote" not in checked[0]
    score = evidence.score_review(ratings(), checked, records)
    assert (score["total"], score["status"]) == (94, "provisional")


def test_comparison_needs_raw_records_from_both_actual_revisions(records):
    def job_revision(job_id):
        return {1: records.head, 2: records.base, 3: records.head}[job_id]
    records.job_revision = job_revision
    records.job_line = lambda job, quote: ("inaccessible", "") if job == 3 else ("verified", quote)
    raw = [{"job_id": 1, "quote": "42 ms"}, {"job_id": 2, "quote": "76 ms", "role": "baseline"}]
    def check(refs, comparison=True):
        return evidence.assess_claims([claim(kind="runtime", comparison=comparison, records=refs)], records)[0]["status"]
    assert check(raw) == "verified"
    assert evidence.assess_claims([claim(records=raw[:1])], records)[0]["status"] == "unverified"
    assert check(raw[:1]) == "unverified"
    assert check(raw[:1], comparison="true") == "unverified"
    assert check(raw, comparison=1) == "unverified"
    assert check([*raw, {"job_id": 2, "quote": "76 ms", "role": "unknown"}]) == "unverified"
    assert check(raw[1:]) == "unverified"
    assert check([{"job_id": 2, "quote": "76 ms"}]) == "mismatched"
    assert check([{"job_id": 3, "quote": "expired"}]) == "inaccessible"
    assert check([{"path": "AGENTS.md", "quote": "requires results/raw.tsv."}]) == "unverified"


def test_scores_reject_hallucinated_citations_and_normalize_with_half_up_rounding(records):
    checked = evidence.assess_claims([claim()], records)
    unsupported = ratings()
    unsupported[1]["quote"] = "invented"
    score = evidence.score_review(unsupported, checked, records)
    assert (score["total"], score["status"], score["applicable_weight"]) == (65, "provisional", 100)
    for bad in (True, -1, 11, 3.5, "3", {}, None):
        assert evidence.score_review(ratings(validation=bad), checked, records)["total"] == 75
    assert evidence.score_review(ratings(claim_evidence="N/A"), checked, records)["total"] == 80
    excluded = evidence.assess_claims([claim("not_applicable")], records)
    assert evidence.score_review(ratings(scope=6), excluded, records)["total"] == 93
    assert evidence.score_review(ratings(scope=0, correctness=0, validation=0, claim_evidence=0,
                                         simplicity=1), checked, records)["total"] == 1


def test_redundant_comments_cost_at_most_one_even_under_legacy_policy(records):
    checked = evidence.assess_claims([claim()], records)
    diff = "diff --git a/src/app.py b/src/app.py\n+++ b/src/app.py\n+    # increment value\n"
    rows = ratings()
    rows[-1].update(comment_penalty=True, policy_quote=RULE, policy_path="AGENTS.md", quote="# increment value")
    score = evidence.score_review(rows * 2, checked, records, diff=diff)
    assert (score["score_version"], score["rating_max"], score["comment_penalty"]) == (2, 10, 1)
    assert score["total"] == 99 and score["dimensions"]["simplicity"]["rating"] == 10
    assert evidence.score_review(rows, checked, records, diff="")["total"] == 100
    assert evidence.score_review(rows, checked, records, diff=diff.replace("+    #", "-    #"))["total"] == 100
    for kind in ("necessary", "design", "compatibility", "complex_algorithm", None):
        rows[-1]["comment_kind"] = kind
        assert evidence.score_review(rows, checked, records, diff=diff)["total"] == 100
    assert not evidence._explanatory_comment("#!/bin/sh")
    assert not evidence._explanatory_comment("# noqa: F821")
    assert not evidence._explanatory_comment('"""Required contract."""')
    assert not evidence._requires_path("Normal reports are required but results/raw.tsv is optional.", "results/raw.tsv")


def test_comment_adjustment_after_na_normalization_and_no_deletion_bonus(records):
    checked = evidence.assess_claims([claim("not_applicable")], records)
    diff = "diff --git a/src/app.py b/src/app.py\n+++ b/src/app.py\n+    # increment value\n"
    rows = ratings(scope="N/A", correctness="N/A", validation="N/A", simplicity=6)
    rows[-1].update(comment_penalty=True, comment_kind="redundant", quote="# increment value")
    assert evidence.score_review(rows, checked, records, diff=diff)["total"] == 59
    assert evidence.score_review(rows, checked, records, diff=diff.replace("+    #", "-    #"))["total"] == 60
    rows[-1]["rating"] = 0
    assert evidence.score_review(rows, checked, records, diff=diff)["total"] == 0


def test_actual_merge_verdict_only_changes_for_cited_acceptance_condition(records):
    ctx = SimpleNamespace(settings=SimpleNamespace(pr_context_source="snapshot"), state={
        "pr_head_sha": records.head, "pr_base_sha": records.base, "task_spec": {"params": {}}})
    raw = claim("missing", records=[{"path": "results/raw.tsv", "requirement_path": "AGENTS.md",
                                     "requirement_quote": "A passing review requires results/raw.tsv."}])
    for policy, state, verdict in [(False, "OPEN", "APPROVE"), (True, "OPEN", "REQUEST CHANGES"),
                                   (True, "MERGED", "FOLLOW-UP REQUIRED (post-merge)")]:
        ctx.state["pr_state"] = state
        if policy:
            raw.update(acceptance_path="AGENTS.md", acceptance_quote="A passing review requires results/raw.tsv.")
        updates = {"review_verdict": "APPROVE", "review_summary": "**Verdict:** APPROVE"}
        asyncio.run(evidence.apply_review_evidence(ctx, {"claim_checks": [raw]}, updates, records=records))
        assert updates["review_verdict"] == verdict
        assert updates["review_summary"].endswith(f"**Verdict:** {verdict}")
        assert "review_score" not in updates


def test_freshness_unavailable_or_moved_marks_score_provisional(records, monkeypatch):
    ctx = SimpleNamespace(settings=SimpleNamespace(pr_context_source="live"), state={
        "pr_head_sha": records.head, "pr_base_sha": records.base, "task_spec": {"pr": 123, "params": {"include_score": True}}})
    events = []
    ctx.trace = SimpleNamespace(record=lambda event, **details: events.append((event, details)))
    monkeypatch.setattr(evidence, "repo_path", lambda ctx: records.repo)
    raw = {"claim_checks": [claim()], "dimension_ratings": ratings()}
    for sha, warning in [(records.head, ""), (records.base, "The PR head moved."),
                         ("", "The current PR head could not be confirmed.")]:
        monkeypatch.setattr(evidence.fetch, "_resolve_pr_head", lambda *args: ("main", sha, ""))
        updates = {"review_verdict": "APPROVE"}
        asyncio.run(evidence.apply_review_evidence(ctx, raw, updates, records=records))
        score = updates["review_score"]
        assert score["total"] == 100
        assert score["reviewed_head_sha"] == records.head
        assert score["reason"] == warning
        assert score.get("status") == ("provisional" if warning else None)
        assert ("100/100 (provisional:" in updates["review_summary"]) is bool(warning)
        assert updates["review_summary"].endswith("**Verdict:** APPROVE")
    assert events == [("expected_head_mismatch", {"pr": 123, "expected": records.head,
                                                  "actual": records.base, "step": "agent.review_diff"})]

    updates = {}
    asyncio.run(evidence.apply_review_evidence(ctx, {"_assessment_incomplete": True}, updates, records=records))
    score = updates["review_score"]
    assert score["total"] == 0
    assert score["reason"] == (
        "Part of the investigation was incomplete. "
        "Unassessed dimensions counted as zero: scope, correctness, validation, claim_evidence, simplicity. "
        "Claim verification is incomplete. The current PR head could not be confirmed."
    )
    assert "unassessed (scored as 0/10)" in updates["review_summary"]


def test_diffstat_cannot_attest_claim_evidence_rating(records):
    checked = evidence.assess_claims([claim(), claim("unverified")], records)
    proposals = ratings()
    proposals[3].update(path="git diff --stat merge-base..HEAD", quote="src/app.py | 5 ++---")
    proposals.append({
        **proposals[3], "path": "src/app.py",
        "quote": "1 file changed, 2 insertions(+), 3 deletions(-)",
    })
    score = evidence.score_review(proposals, checked, records)
    assert (score["total"], score["status"], score["applicable_weight"]) == (80, "provisional", 100)
    assert score["dimensions"]["claim_evidence"] == {
        "rating": 0, "assessment_status": "unassessed", "weight": 20,
        "reason": "No supported assessment. Counts as zero in the provisional score.",
    }


def test_all_dimensions_inapplicable_produce_provisional_zero(records):
    checked = evidence.assess_claims([claim("not_applicable")], records)
    proposals = [{**row, "rating": "N/A"} for row in ratings()]
    score = evidence.score_review(proposals, checked, records)
    assert (score["total"], score["status"], score["applicable_weight"], score["reason"]) == (
        0, "provisional", 0, "No applicable dimensions.")
    assert all(row["rating"] == "N/A" for row in score["dimensions"].values())


@pytest.mark.parametrize("other", [None, "verified"])
def test_inaccessible_record_is_provisional_even_at_submission_threshold(records, other):
    claims = [claim("inaccessible")]
    if other:
        claims.append(claim(other))
    score = evidence.score_review(ratings(), claims, records)
    assert score["total"] == 80 and score["applicable_weight"] == 100
    assert score["status"] == "provisional"
    assert score["dimensions"]["claim_evidence"]["assessment_status"] == "unassessed"
    assert "existing records" in score["reason"]


@pytest.mark.parametrize("status", ["missing", "mismatched"])
def test_proven_artifact_failure_is_not_erased_by_inaccessible_record(records, status):
    score = evidence.score_review(ratings(), [claim("inaccessible"), claim(status)], records)
    assert score["total"] == 80 and "status" not in score
    assert "assessment_status" not in score["dimensions"]["claim_evidence"]
