"""Model-name routing for PR learning, alongside component path ownership."""

from __future__ import annotations

import re
from pathlib import PurePosixPath

import yaml

from ..direct_routing import _route_text, model_aliases, model_excluded, model_matches


def model_pages(head: dict[str, str], routes: str | None, repo_dir: str) -> list[dict]:
    data = yaml.safe_load(routes or "") or {}
    if not isinstance(data, dict):
        raise ValueError("model routes must be a mapping")
    spec = data.get("models")
    if spec is None:
        return []
    if not isinstance(spec, dict) or not all(isinstance(spec.get(k), str) and spec[k] for k in ("dir", "page")):
        raise ValueError("model routes need dir and page")
    root, page = spec["dir"].rstrip("/"), spec["page"]
    for path in (root, page):
        if path.startswith("/") or "\\" in path or any(p in ("", ".", "..") for p in path.split("/")):
            raise ValueError("model routes must use safe relative paths")
    if not root.startswith(repo_dir + "/") or not page.endswith(".md"):
        raise ValueError("model rule pages must belong to this repository")
    out = []
    for path in sorted(head):
        if not path.startswith(root + "/"):
            continue
        relative = path[len(root) + 1:]
        name, _, rest = relative.partition("/")
        if rest == page and not model_excluded(spec, name):
            aliases = model_aliases(spec, name)
            out.append({"owner": f"model:{name}", "model_name": name, "path": path,
                        **({"aliases": list(aliases)} if aliases else {})})
    return sorted(out, key=lambda m: (-len(m["model_name"]), m["model_name"]))


def offered_models(head: dict[str, str], routes: str | None, repo_dir: str,
                   paths: list[str], description: str) -> list[dict]:
    out = []
    for model in model_pages(head, routes, repo_dir):
        aliases = tuple(model.get("aliases", ()))
        specific = [p for p in paths if model_matches(p, model["model_name"], aliases)]
        if specific or model_matches(description, model["model_name"], aliases):
            out.append({**model, "prefixes": specific, "specific_paths": specific})
    return out


def _text_models(text: str, models: list[dict]) -> set[str]:
    def compact(name):
        return re.sub(r"[^a-z0-9]", "", name.lower())

    remaining, found = _route_text(text), set()
    # Consume concrete variants before shorter family names, while preserving
    # a separate explicit mention of the family in a shared contract. Equal
    # compact aliases remain ambiguous instead of choosing one arbitrarily.
    names = [(m["owner"], name) for m in models for name in (m["model_name"], *m.get("aliases", []))]
    for length in sorted({len(compact(name)) for _, name in names}, reverse=True):
        matched = [(owner, name) for owner, name in names if len(compact(name)) == length
                   and model_matches(remaining, name)]
        found.update(owner for owner, _ in matched)
        for _, name in matched:
            pattern = r"[^a-z0-9]*".join(compact(name))
            if pattern:
                remaining = re.sub(pattern, " ", remaining)
    return found


def model_scope_valid(owner: str, text: str, paths: list[str], models: list[dict]) -> bool:
    named = _text_models(text, models)
    specific = _text_models("\n".join(paths), models)
    if owner.startswith("model:"):
        if owner not in {m["owner"] for m in models} or specific and owner not in specific:
            return False
        return specific == {owner} or named == {owner}
    # A single-model implementation/contract belongs to that model. Shared
    # contracts covering several models may stay with the component owner.
    return len(specific) != 1 and len(named) != 1


def owner_rule_pages(head: dict[str, str], page: str) -> list[str]:
    """One owner's canonical page and split topics, never another owner."""
    prefix = page.removesuffix(".md") + "-"
    return [p for p in head if p == page or (p.startswith(prefix) and p.endswith(".md")
                                             and "/" not in p[len(prefix):])]


def rule_destination(files: dict[str, str], target: str) -> str:
    """Use the rule entry beside a Direct index or architecture page."""
    path = PurePosixPath(target)
    sibling = str(path.with_name("rules.md"))
    return sibling if sibling in files and not path.name.startswith("rules") else target


def matched_pages(files: dict[str, str], repo_dir: str, paths: list[str],
                  description: str) -> list[str]:
    """Order model and component owners before any context limit is applied."""
    from ..direct_routing import _signal_matches

    routes = files.get(f"{repo_dir}/_routes.yaml")
    models = offered_models(files, routes, repo_dir, paths, description)
    components = []
    for owner in (yaml.safe_load(routes or "") or {}).get("owners") or []:
        target = str(owner["path"])
        if not target.startswith(repo_dir + "/"):
            raise ValueError("owner page must belong to this repository")
        prefixes = tuple(owner.get("scope_prefixes") or ())
        hits = sum(path.startswith(prefixes) for path in paths)
        named = any(_signal_matches(_route_text(description), signal)
                    for signal in owner.get("signals") or [])
        if hits or named:
            components.append((rule_destination(files, target), hits, named))
    components.sort(key=lambda item: (not item[1], not item[2], -item[1]))
    models.sort(key=lambda item: -len(item["specific_paths"]))
    # Alternate to keep a broad model sweep from starving the shared owner.
    pages = []
    for i in range(max(len(models), len(components))):
        if i < len(models):
            pages.append(models[i]["path"])
        if i < len(components):
            pages.append(components[i][0])
    return list(dict.fromkeys(pages))
