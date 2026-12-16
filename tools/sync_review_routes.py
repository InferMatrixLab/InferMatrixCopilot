"""Sync an opt-in adapter's module paths and fallback routes from its owner table.

Run from the checkout with the package installed. Only the marked block is
generated. Add or remove modules explicitly with their risk and wave first.
"""

import argparse
from pathlib import Path, PurePosixPath

import yaml

from infermatrix_copilot.kb_service.init_coverage import load_owners

BEGIN = "# BEGIN managed review routes\n"
END = "# END managed review routes\n"


def render(manifest: str, routes: str) -> str:
    """Preserve adapter policy and metadata. The knowledge table owns the paths."""
    if manifest.count(BEGIN) != 1 or manifest.count(END) != 1:
        raise ValueError("expected one managed review routes block")
    before, rest = manifest.split(BEGIN)
    block, after = rest.split(END)
    data = yaml.safe_load(block)
    if not isinstance(data, dict) or set(data) != {"modules", "review_routes"}:
        raise ValueError("only modules and review_routes may be managed")
    owners = load_owners(routes)
    original = yaml.safe_load(manifest)
    repo = PurePosixPath(original["knowledge"]["repo_subdir"])
    if any(not PurePosixPath(o.path).is_relative_to(repo) or ".." in PurePosixPath(o.path).parts
           for o in owners):
        raise ValueError("all review documents must belong to the adapter's knowledge slice")
    paths = {o.owner.replace("-", "_"): list(o.prefixes) for o in owners}
    modules = data["modules"]
    if not owners or len(paths) != len(owners) or set(paths) != set(modules) or not any(paths.values()):
        raise ValueError("declare exactly one adapter module per owner, with explicit policy")
    for name, spec in modules.items():
        spec["local_paths"] = paths[name]
    rows = [
        {"prefix": prefix, "owner": owner.owner, "doc": owner.path}
        for owner in owners for prefix in owner.prefixes
    ]
    lines = [yaml.safe_dump({"modules": modules}, sort_keys=False).rstrip(), "", "review_routes:"]
    for row in rows:
        item = yaml.safe_dump(row, default_flow_style=True, sort_keys=False, width=4096)
        lines.append("  - " + item.strip())
    updated = before + BEGIN + "\n".join(lines) + "\n" + END + after
    if yaml.safe_load(updated) != {**original, "modules": modules, "review_routes": rows}:
        raise ValueError("rendered manifest does not preserve the adapter contract")
    return updated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--write", action="store_true", help="apply the update instead of checking")
    args = parser.parse_args()
    source = args.manifest.read_text(encoding="utf-8")
    repo = PurePosixPath(yaml.safe_load(source)["knowledge"]["repo_subdir"])
    if len(repo.parts) != 2 or repo.parts[0] != "repos" or repo.name == "..":
        parser.error("expected a knowledge slice under repos/")
    routes = Path("knowledge") / repo / "_routes.yaml"
    updated = render(source, routes.read_text(encoding="utf-8"))
    if source != updated:
        if not args.write:
            parser.error("adapter paths are stale, use --write to sync")
        args.manifest.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
