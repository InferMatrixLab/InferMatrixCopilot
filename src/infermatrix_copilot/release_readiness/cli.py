"""Read-only release check. No LLM, working tree or write-capable workflow."""
from __future__ import annotations

import argparse
import json
import sys

import yaml

from ..adapters.base import AdapterError
from ..config import Settings, _resource_dir
from .service import check


def render(report: dict) -> str:
    lines = [
        f"{report['verdict']}  {report['repository']}  v{report['version']}  {report['stage']}",
        f"{report['ref']} @ {report['sha'] or 'unresolved'}  {report['checked_at']}",
        f"Plan {report['plan']}  {report['policy_digest']}",
        f"Platforms: {', '.join(report['platforms'])}  Channels: {', '.join(report['channels'])}",
    ]
    for row in report["checks"]:
        lines.append(f"{row['status']:7} {row['key']}: {row['reason']} {row['url']}".rstrip())
    for row in report["signals"]:
        lines.append(f"INFO    {row['context']}: {row['state']} {row['url']}".rstrip())
    lines.extend(f"WARN    {warning}" for warning in report["warnings"])
    lines.extend(f"NEXT    {action}" for action in report["next_actions"])
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="infermatrix-copilot release")
    cmd = parser.add_subparsers(required=True).add_parser("check", help="Inspect a release without writes")
    cmd.add_argument("--repo", required=True)
    cmd.add_argument("--ref", required=True, help="Candidate branch, tag or full SHA")
    cmd.add_argument("--version", required=True, help="X.Y.Z or X.Y.ZrcN")
    cmd.add_argument("--plan", required=True, help="Plan ID from the installed adapter")
    cmd.add_argument("--stage", choices=("pre_tag", "post_publish"), default="pre_tag")
    cmd.add_argument("--json", action="store_true")
    try:
        args = vars(parser.parse_args(argv))
    except SystemExit as exc:
        # argparse uses exit 2 for usage errors. Reserve it for a real HOLD.
        return 3 if exc.code else 0
    as_json = args.pop("json")
    try:
        report = check(Settings(adapters_dir=_resource_dir("adapters")), **args)
    except (AdapterError, OSError, ValueError, yaml.YAMLError):
        # Settings validation errors may contain environment values.
        print("Invalid release configuration. Check repo, ref, version and adapter plan.", file=sys.stderr)
        return 3
    print(json.dumps(report, ensure_ascii=False) if as_json else render(report))
    return {"GO": 0, "NO_GO": 1, "HOLD": 2}[report["verdict"]]
