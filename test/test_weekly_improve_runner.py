"""Exercise the scheduled wrapper without network, inference, or ledger writes."""
import datetime
import json
import runpy
import subprocess
from pathlib import Path

import pytest

run_slot = runpy.run_path(str(Path(__file__).parents[1] / "scripts/run_weekly_improve.py"))["run_slot"]
MONDAY = datetime.date(2026, 12, 28)


def _stub(outcomes):
    calls = []

    def invoke(cmd, **kwargs):
        calls.append(cmd)
        rc, state = outcomes[len(calls) - 1]
        return subprocess.CompletedProcess(cmd, rc, json.dumps(state),
                                           "AuthenticationError: private" if rc == 1 else "")
    return calls, invoke


@pytest.mark.parametrize("days,first", [(0, "kb-intake.draft"), (7, "workflow-improve.improve.forensics")])
def test_slot_alternates_across_week_53(days, first):
    calls, invoke = _stub([(0, {}), (0, {"state": "adopted"})])
    assert run_slot(MONDAY + datetime.timedelta(days=days), invoke=invoke) == 0
    assert calls[-1][-1] == first
    assert [args[2] for args in calls] == ["workflows", "evolve"]


@pytest.mark.parametrize("phase", [0, 1])
def test_failed_step_stops_and_keeps_nonzero_status(phase, capsys):
    calls, invoke = _stub([(0, {})] * phase + [(1, {})])
    assert run_slot(MONDAY, invoke=invoke) == 1
    assert len(calls) == phase + 1
    log = capsys.readouterr().out
    assert "authentication" in log and "private" not in log


@pytest.mark.parametrize("reason", ["weekly-candidate-limit", "generation-interrupted",
                                    "no-ready-evidence-backed-hypothesis"])
def test_only_no_evidence_can_yield_an_unused_slot(reason):
    calls, invoke = _stub([(0, {}), (3, {"state": "deferred", "reason": reason}),
                           (3, {"state": "rejected"})])
    assert run_slot(MONDAY, invoke=invoke) == 3
    assert len(calls) == (3 if reason.startswith("no-ready") else 2)
