"""Run one scheduled improvement slot from the operator's pinned runtime.

The caller supplies the same environment and working directory as the CLI.
Never call another model after an error, interruption or budget deferral.
Only a workflow with no eligible evidence may yield its unused turn.
"""
from __future__ import annotations

import datetime
import json
import subprocess


def run_slot(today: datetime.date, *, invoke=subprocess.run) -> int:
    workflows = ["kb-intake.draft", "workflow-improve.improve.forensics"]
    # Alternate Mondays even across ISO years with 53 weeks.
    if ((today - datetime.date(2026, 12, 28)).days // 7) % 2:
        workflows.reverse()
    # 'evolve run' includes the coordinator cycle. A separate 'cycle'
    # could consume this week's only candidate before the selected workflow.
    steps = [("prepare", ["workflows", "prepare", "--workflow", "all"])]
    steps.extend((name, ["evolve", "run", "--workflow", name]) for name in workflows)
    for step, args in steps:
        result = invoke([".venv/bin/infermatrix-copilot", "improve", *args],
                        capture_output=True, text=True, check=False)
        try:
            data = json.loads(result.stdout)
        except ValueError:
            data = None
        # Never copy model output, environment, or raw errors to the journal.
        record = {"step": step, "rc": result.returncode}
        if "AuthenticationError" in result.stderr:
            record["error"] = "authentication"
        if isinstance(data, dict):
            for key in ("state", "reason"):
                value = data.get(key)
                if isinstance(value, str) and value in {
                    "rejected", "deferred", "disabled", "weekly-candidate-limit",
                    "no-ready-evidence-backed-hypothesis", "generation-interrupted",
                }:
                    record[key] = value
        print(json.dumps(record), flush=True)
        if (step == workflows[0] and result.returncode == 3
                and record.get("state") == "deferred"
                and record.get("reason") == "no-ready-evidence-backed-hypothesis"):
            continue
        if result.returncode:
            return result.returncode if result.returncode > 0 else 1
        if step in workflows:
            if not isinstance(data, dict) or not data.get("state"):
                return 1
            return 3 if record.get("state") else 0
    return 1


if __name__ == "__main__":
    raise SystemExit(run_slot(datetime.date.today()))
