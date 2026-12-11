"""Shared arithmetic and uncertainty reporting for advisory review scores."""

WEIGHTS = {"scope": 15, "correctness": 25, "validation": 20, "claim_evidence": 30, "simplicity": 10}


def add_score_gap(score: dict, gap: str) -> None:
    if gap:
        score["status"] = "provisional"
        score["reason"] = " ".join(filter(None, (score["reason"], gap)))


def summarize_score(dimensions: dict, *, reviewed_head_sha: str, base_sha: str = "", gap: str = "") -> dict:
    points = applicable_weight = 0
    unassessed = []
    for key, weight in WEIGHTS.items():
        if not dimensions[key]:
            dimensions[key] = {
                "rating": 0,
                "assessment_status": "unassessed",
                "reason": "No supported assessment. Counts as zero in the provisional score.",
            }
            unassessed.append(key)
        dimension = dimensions[key]
        dimension["weight"] = weight
        if type(dimension["rating"]) is int:
            applicable_weight += weight
            points += weight * dimension["rating"]
    denominator = 3 * applicable_weight
    score = {
        "total": (200 * points + denominator) // (2 * denominator) if denominator else 0,
        "reason": "",
        "dimensions": dimensions,
        "applicable_weight": applicable_weight,
        "reviewed_head_sha": reviewed_head_sha,
        "base_sha": base_sha,
    }
    add_score_gap(score, gap)
    if unassessed:
        add_score_gap(score, f"Unassessed dimensions counted as zero: {', '.join(unassessed)}.")
    if not applicable_weight:
        add_score_gap(score, "No applicable dimensions.")
    return score
