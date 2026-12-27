"""Contained knowledge rule-page discovery and capacity accounting."""

from __future__ import annotations

from pathlib import Path, PurePosixPath

import yaml

from ..sdk.v1.models import (
    InvalidRequestError, KnowledgeCatalogEntry, KnowledgeCurationError,
    RepositoryRef,
)
from .common import (
    _FRONTMATTER, _PAGE_MAX_BYTES, _PAGE_MAX_LINES,
    _RULE_PAGE_NAME,
)


class CatalogMixin:
    def _repo_slug(self, repository: RepositoryRef) -> str:
        alias = repository.alias.strip().replace("_", "-")
        pure = PurePosixPath(alias)
        if (
            not alias
            or pure.is_absolute()
            or len(pure.parts) != 1
            or pure.parts[0] in {".", ".."}
        ):
            raise InvalidRequestError(
                "repository alias must be one knowledge repository slug"
            )
        return alias

    def _document_path(self, document_id: str) -> Path:
        value = str(document_id).strip().replace("\\", "/")
        pure = PurePosixPath(value)
        if not value or pure.is_absolute() or ".." in pure.parts:
            raise KnowledgeCurationError("knowledge document ID is invalid")
        candidate = self._workspace / pure
        if candidate.is_symlink():
            raise KnowledgeCurationError(
                f"knowledge document is a symlink: {pure.as_posix()}"
            )
        path = candidate.resolve()
        try:
            path.relative_to(self._workspace)
        except ValueError as exc:
            raise KnowledgeCurationError(
                "knowledge document ID escapes the workspace"
            ) from exc
        if not path.is_file():
            raise KnowledgeCurationError(
                f"knowledge document is missing: {pure.as_posix()}"
            )
        return path

    def _is_rule_page(self, path: Path) -> bool:
        """A rule page is named ``rules.md`` or ``rules-<topic>.md`` AND
        declares ``type: rule``; a topic page of another type (a guide that
        happens to share the prefix) is never a proposal target."""
        if not _RULE_PAGE_NAME.fullmatch(path.name):
            return False
        return self._declares_rules(path)

    @staticmethod
    def _declares_rules(path: Path) -> bool:
        """Type is enough to reserve IDs, but a write also requires a canonical name."""
        try:
            with path.open(encoding="utf-8") as stream:
                # A global identity scan should not load every guide body.
                if stream.readline(5) != "---\n":
                    return False
                head = "---\n"
                while len(head) < _PAGE_MAX_BYTES:
                    line = stream.readline(_PAGE_MAX_BYTES - len(head))
                    if not line:
                        break
                    head += line
                    if line.rstrip("\n") == "---":
                        break
        except (OSError, UnicodeError) as exc:
            raise KnowledgeCurationError(
                f"knowledge catalog page is unreadable: {path.name}"
            ) from exc
        match = _FRONTMATTER.match(head)
        if match is None:
            return False
        try:
            metadata = yaml.safe_load(match.group("body"))
        except yaml.YAMLError as exc:
            raise KnowledgeCurationError(f"invalid YAML frontmatter: {path.name}") from exc
        return isinstance(metadata, dict) and metadata.get("type") == "rule"

    def _source_routes(self, repository, documents, events) -> tuple[dict[str, list[str]], list[dict]]:
        """Route each source independently before any path or text clipping."""
        repo_dir = "repos/" + self._repo_slug(repository)
        routes = f"{repo_dir}/_routes.yaml"
        if not (self._knowledge / routes).exists():
            return {}, []

        from ..kb_service.init_history_routes import matched_pages, model_pages

        files = {p.removeprefix("knowledge/"): "" for p in documents}
        files[routes] = self._document_path("knowledge/" + routes).read_text(encoding="utf-8")
        owners = {}
        try:
            models = model_pages(files, files[routes], repo_dir)
            for event in events:
                pages = matched_pages(files, repo_dir, [str(p) for p in event.changed_paths],
                                      event.title + "\n" + event.summary)
                owners[event.source_reference.strip()] = [p for p in pages if p in files]
        except (KeyError, ValueError, TypeError, yaml.YAMLError) as exc:
            raise KnowledgeCurationError("invalid knowledge owner routes") from exc
        return owners, models

    def catalog(
        self, repository: RepositoryRef | None = None
    ) -> tuple[str, ...]:
        """Return sorted, relative IDs for allowed owner rule pages: each
        owner's ``rules.md`` entry page and its ``rules-<topic>.md`` topic
        pages (``type: rule``)."""
        return tuple(entry.document_id for entry in self.catalog_entries(repository))

    def catalog_entries(
        self, repository: RepositoryRef | None = None
    ) -> tuple[KnowledgeCatalogEntry, ...]:
        """The catalog with each page's remaining capacity."""
        prefixes = ("knowledge/general/", "knowledge/repos/")
        if repository is not None:
            slug = self._repo_slug(repository)
            prefixes = ("knowledge/general/", f"knowledge/repos/{slug}/")

        entries: list[KnowledgeCatalogEntry] = []
        for path in sorted(self._knowledge.rglob("rules*.md")):
            if path.is_symlink():
                raise KnowledgeCurationError(
                    "knowledge catalog contains a symlinked rules page"
                )
            resolved = path.resolve()
            try:
                document_id = resolved.relative_to(self._workspace).as_posix()
            except ValueError as exc:
                raise KnowledgeCurationError(
                    "knowledge catalog contains an escaping rules page"
                ) from exc
            if not any(document_id.startswith(prefix) for prefix in prefixes):
                continue
            if not self._is_rule_page(path):
                continue
            data = resolved.read_bytes()
            entries.append(KnowledgeCatalogEntry(
                document_id=document_id,
                size_bytes=len(data),
                free_bytes=max(0, _PAGE_MAX_BYTES - 1 - len(data)),
                free_lines=max(
                    0, _PAGE_MAX_LINES - 1 - self._non_empty_lines(data)
                ),
            ))
        if len(entries) > self.max_catalog_pages:
            raise KnowledgeCurationError(
                "knowledge rules catalog exceeds the configured page bound"
            )
        return tuple(entries)

    @staticmethod
    def _non_empty_lines(data: bytes) -> int:
        return sum(
            1 for line in data.decode("utf-8", "replace").splitlines()
            if line.strip()
        )

    @staticmethod
    def _appended_size(section: str, page_data: bytes) -> tuple[int, int]:
        """Bytes and non-empty lines ``apply`` adds for one section: what
        ``_updated_page`` renders, including the newline it first inserts
        when the page does not end with one (the ``updated:`` bump is a
        same-length replacement)."""
        rendered = "\n" + section.rstrip() + "\n"
        normalization = 0 if page_data.endswith((b"\n", b"\r")) else 1
        return (
            len(rendered.encode("utf-8")) + normalization,
            sum(1 for line in rendered.splitlines() if line.strip()),
        )
