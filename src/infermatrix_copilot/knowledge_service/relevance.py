"""Deterministic ranking for the bounded windows used in rule drafting."""

from __future__ import annotations

import re
from pathlib import PurePosixPath


def _terms(text: str) -> set[str]:
    # Retain identifiers as well as their constituent words.
    return set(re.findall(r"[a-z0-9_]{3,}|[\u4e00-\u9fff]{2,}", text.casefold())) | set(
        re.findall(r"[a-z0-9]{3,}", text.casefold()))


class RuleQuery:
    def __init__(self, paths: list[str], description: str):
        self.files = {PurePosixPath(p).name.casefold() for p in paths}
        self.terms = _terms(description + "\n" + "\n".join(paths))

    def score(self, text: str) -> int:
        # Exact filenames outweigh generic directory words and common verbs.
        named = set(re.findall(r"[\w.-]+\.\w+", text.casefold()))
        return 10 * len(named & self.files) + len(_terms(text) & self.terms)
