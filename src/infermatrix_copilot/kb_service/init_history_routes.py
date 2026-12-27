"""Model-name routing for PR learning, alongside component path ownership."""

from __future__ import annotations

from pathlib import PurePosixPath

import yaml

from ..direct_routing import (
    _route_text,
    model_aliases,
    model_excluded,
    model_matches,
    text_models,
    validate_model_location,
)


def model_pages(head: dict[str, str], routes: str | None, repo_dir: str) -> list[dict]:
    data = yaml.safe_load(routes or "") or {}
    if not isinstance(data, dict):
        raise ValueError("model routes must be a mapping")
    spec = data.get("models")
    if spec is None:
        return []
    if not isinstance(spec, dict) or not all(isinstance(spec.get(k), str) and spec[k] for k in ("dir", "page")):
        raise ValueError("model routes need dir and page")
    validate_model_location(spec, repo_dir)
    root, page = spec["dir"], spec["page"]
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
    models = model_pages(head, routes, repo_dir)
    named = text_models(description, models)
    paths_by_model = {m["owner"]: [] for m in models}
    for path in paths:
        hits = [m for m in models if model_matches(path, m["model_name"], tuple(m.get("aliases", ())))]
        for owner in text_models(path, hits):
            paths_by_model[owner].append(path)
    out = []
    for model in models:
        specific = paths_by_model[model["owner"]]
        if specific or model["owner"] in named:
            out.append({**model, "prefixes": specific, "specific_paths": specific})
    return out


def model_scope_valid(owner: str, text: str, paths: list[str], models: list[dict]) -> bool:
    named = text_models(text, models)
    specific = text_models("\n".join(paths), models)
    if owner.startswith("model:"):
        if owner not in {m["owner"] for m in models} or specific and owner not in specific:
            return False
        # A source path cannot authorize a different model's named contract.
        if named and owner not in named:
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
