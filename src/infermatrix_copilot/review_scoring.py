"""Shared arithmetic and uncertainty reporting for advisory review scores."""

_LEGACY_WEIGHTS = {"scope": 15, "correctness": 25, "validation": 20, "claim_evidence": 30, "simplicity": 10}

WEIGHTS = {"scope": 15, "correctness": 35, "validation": 25, "claim_evidence": 20, "simplicity": 5}
RATING_MAX = 10


def _scale(score_version: int) -> tuple[dict[str, int], int]:
    if type(score_version) is not int or score_version not in (1, 2):
        raise ValueError("score_version must be 1 or 2")
    return (_LEGACY_WEIGHTS, 3) if score_version == 1 else (WEIGHTS, RATING_MAX)


def redundant_comment(row: dict) -> bool:
    """The reviewer attests redundancy separately from the structural rating."""
    return (row.get("comment_penalty") is True and row.get("comment_kind", "redundant") == "redundant"
            and isinstance(row.get("path"), str) and bool(row["path"].strip()))


def add_score_gap(score: dict, gap: str) -> None:
    if gap:
        score["status"] = "provisional"
        score["reason"] = " ".join(filter(None, (score["reason"], gap)))


def summarize_score(dimensions: dict, *, reviewed_head_sha: str, base_sha: str = "", gap: str = "",
                    score_version: int = 2, comment_penalty: bool = False) -> dict:
    weights, maximum = _scale(score_version)
    points = applicable_weight = 0
    unassessed = []
    for key, weight in weights.items():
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
    denominator = maximum * applicable_weight
    total = (200 * points + denominator) // (2 * denominator) if denominator else 0
    simplicity = dimensions["simplicity"]["rating"]
    penalty = int(score_version == 2 and comment_penalty and type(simplicity) is int and simplicity > 0 and total > 0)
    score = {
        "score_version": score_version,
        "rating_max": maximum,
        "comment_penalty": penalty,
        "total": total - penalty,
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


def direct_review_score(dimension_ratings, *, reviewed_head_sha: str = "", gap: str = "",
                        score_version: int = 2) -> dict:
    """Total host-attested ratings in the Strict `review_score` shape.

    Direct has no checkout, so the ratings and their citations stay the host's
    claim. The provider computes a provisional total for unassessed dimensions
    or an incomplete review. V2 uses 0..10 ratings. For archived 0..3 ratings
    pass score_version=1. No review context is issued or validated here.
    """
    weights, maximum = _scale(score_version)
    comment_penalty = False
    rows = dimension_ratings if isinstance(dimension_ratings, (list, tuple)) else ()
    dimensions = {}
    for key in weights:
        candidates = [
            row for row in rows
            if isinstance(row, dict) and row.get("dimension") == key
            and isinstance(row.get("reason"), str) and row["reason"].strip()
            and (type(row.get("rating")) is int and 0 <= row["rating"] <= maximum or row.get("rating") == "N/A")
        ]
        assessed = [row for row in candidates if type(row["rating"]) is int]
        if key == "simplicity":
            comment_penalty = any(redundant_comment(row) for row in assessed)
        chosen = min(assessed, key=lambda row: row["rating"]) if assessed else next(iter(candidates), None)
        dimension = {}
        if chosen is not None:
            dimension = {"rating": chosen["rating"], "reason": chosen["reason"].strip()}
            if isinstance(chosen.get("path"), str) and chosen["path"].strip():
                dimension["path"] = chosen["path"].strip()
        dimensions[key] = dimension
    return summarize_score(dimensions, reviewed_head_sha=reviewed_head_sha, gap=gap,
                           score_version=score_version, comment_penalty=comment_penalty)
