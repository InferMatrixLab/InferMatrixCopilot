"""Versioned knowledge identities and conservative Markdown rule references."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import PurePosixPath

from ..knowledge_service.lifecycle import RULE_HEADING


class KnowledgeTraceError(ValueError):
    """Invalid knowledge trace input or unavailable required recording."""


def digest(value) -> str:
    data = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def document_scope(document_id: str, repository: str) -> str:
    """Accept only a relative Markdown path inside general or this repository."""
    if not isinstance(document_id, str) or not document_id or "\\" in document_id:
        raise KnowledgeTraceError("document_id must be a knowledge-relative Markdown path")
    path = PurePosixPath(document_id)
    if path.is_absolute() or any(p in ("", ".", "..") for p in document_id.split("/")):
        raise KnowledgeTraceError("document_id escapes the knowledge root")
    if path.suffix.lower() != ".md":
        raise KnowledgeTraceError("knowledge references must name Markdown documents")
    if document_id in {"AGENTS.md", "README.md", "repos/_index.md"}:
        return "navigation"
    parts = path.parts
    if len(parts) >= 2 and parts[0] == "general":
        return "general"
    if len(parts) >= 3 and parts[:2] == ("repos", repository):
        return repository
    raise KnowledgeTraceError("knowledge document is outside the selected repository scope")


_HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$", re.MULTILINE)
_NUMBERED_ID = r"[A-Z][A-Z0-9_]*(?:-[A-Z0-9_]+)*-\d+[a-z0-9]*"
_RULE = re.compile(rf"^`?({_NUMBERED_ID})`?(?=\s|[—–:：]|$)")
_BULLET = re.compile(rf"^[-*+] [*][*]({_NUMBERED_ID})[ \t]+[—–-][ \t]+\S.*?[*][*]")
_FENCE = re.compile(r"^(`{3,}|~{3,})")


def extract_rule_sections(content: str) -> list[dict]:
    """Identify rule headings and explicit bold rule definitions in lists.

    Offsets are Unicode code points. H1 names the page (often a model number).
    A list definition owns its inline text and indented continuations only.
    Ending at the excerpt boundary never proves a section is complete.
    """
    # Index pages and guides can name models and cite other owners' IDs.
    if front := re.match(r"\A---[ \t]*\r?\n(.*?)^---[ \t]*\r?$", content, re.MULTILINE | re.DOTALL):
        kind = re.search(r"^type:[ \t]*([^\s#]+)", front[1], re.MULTILINE)
        if kind and kind[1].strip("\"'") != "rule":
            return []
    headings = []
    sections = []
    fence = ""
    bullet = None
    offset = 0

    def add(rule_id, start, body_start, end):
        sections.append({"rule_id": rule_id, "start": start, "end": end,
                         "body_start": body_start, "has_body": bool(content[body_start:end].strip()),
                         "closed_by_heading": end < len(content),
                         "section_sha256": digest(content[start:end])})

    for line in content.splitlines(keepends=True):
        stripped = line.lstrip()
        if bullet and stripped == line:
            add(*bullet, offset)
            bullet = None
        marker = _FENCE.match(stripped)
        if marker:
            if not fence:
                fence = marker[1]
            elif marker[1].startswith(fence) and not stripped[marker.end():].strip():
                fence = ""
        elif not fence:
            if match := _HEADING.match(line.rstrip("\r\n")):
                # Use the lifecycle grammar for generated IDs, and keep the
                # shorter colon/bare-ID syntax of older hand-written rules.
                rule_id = ""
                if (canonical := RULE_HEADING.match(line)) and "-" in canonical["rule"]:
                    rule_id = canonical["rule"]
                elif legacy := _RULE.match(match[2]):
                    rule_id = legacy[1]
                headings.append((offset, len(match[1]), rule_id, offset + len(line)))
            elif match := _BULLET.match(line):
                bullet = (match[1], offset, offset + match.end())
        offset += len(line)
    if bullet:
        add(*bullet, offset)
    for position, (start, level, rule_id, body_start) in enumerate(headings):
        if level == 1 or not rule_id:
            continue
        following = next((h[0] for h in headings[position + 1:] if h[1] <= level), len(content))
        add(rule_id, start, body_start, following)
    return sorted(sections, key=lambda section: section["start"])


def knowledge_reference(document_id: str, repository: str, snapshot: str, document_sha256: str,
                        *, rule_id: str = "", section_sha256: str = "") -> dict:
    namespace = document_scope(document_id, repository)
    identity = {"knowledge_namespace": namespace, "document_id": document_id, "rule_id": rule_id,
                "snapshot_id": snapshot, "document_sha256": document_sha256,
                "section_sha256": section_sha256}
    # An excerpt's section hash is evidence about that exposure, not a new
    # rule identity. The versioned document and exact rule ID own the identity.
    identity_fields = {k: v for k, v in identity.items() if k != "section_sha256"}
    return {"knowledge_ref_id": "kr-" + digest(identity_fields)[:32], **identity}
