"""Offline release readiness contract. No live GitHub, Buildkite or LLM calls."""
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
from shutil import copytree
from urllib.error import HTTPError
from urllib.parse import urlsplit

import pytest
import yaml

from infermatrix_copilot.cli import main
from infermatrix_copilot.config import Settings
from infermatrix_copilot.release_readiness import service
from infermatrix_copilot.release_readiness.buildkite import collect as REAL_COLLECT
from infermatrix_copilot.release_readiness.models import Observation, decide

SHA = "a" * 40
REPO = "vllm-project/vllm-gr"
REPO_ID = 1130355889
STAMP = datetime.now(timezone.utc).isoformat()
TARGET = dict(ref="release/v1.0.0", repo="vllm-gr", version="1.0.0", plan="gr-preflight")
ROOT = Path(__file__).resolve().parents[1]


def run(number=10, **overrides):
    return dict({
        "id": number, "head_sha": SHA, "head_repository": {"id": REPO_ID},
        "path": ".github/workflows/wheel-contents.yml", "event": "push",
        "run_attempt": 1, "status": "completed", "conclusion": "success",
        "updated_at": STAMP,
    }, **overrides)


@pytest.fixture
def inputs(tmp_path, monkeypatch):
    adapter = tmp_path / "vllm_gr"
    copytree(ROOT / "adapters/vllm_gr", adapter)
    path = adapter / "release-policy.yaml"
    policy = yaml.safe_load(path.read_text())
    policy["approval"] = {"sha": SHA, "version": "1.0.0", "max_age_hours": 24}
    path.write_text(yaml.safe_dump(policy))
    settings = Settings(_env_file=None, adapters_dir=tmp_path, github_token="test-only",
                        buildkite_api_token="test-only")
    data = {
        "": {"id": REPO_ID, "full_name": REPO},
        "/commits/release%2Fv1.0.0": {"sha": SHA},
        "/git/ref/tags/v1.0.0": 404,
        "/actions/workflows/wheel-contents.yml/runs": {"workflow_runs": [run()], "total_count": 1},
        "/actions/runs/10/jobs": {"jobs": [
            {"run_id": 10, "name": "archive", "head_sha": SHA, "run_attempt": 1, "status": "completed",
             "conclusion": "success"}], "total_count": 1},
        f"/commits/{SHA}/statuses": [
            {"context": "buildkite/vllm-gr-release", "state": "pending",
             "target_url": "https://buildkite.com/vllm/vllm-gr-release/builds/123"}],
    }

    def read(self, request, timeout):
        assert request.method == "GET" and request.data is None and timeout > 0
        url = urlsplit(request.full_url)
        assert url.scheme == "https" and url.netloc == "api.github.com"
        assert url.path.startswith(f"/repos/{REPO}")
        value = data[url.path.removeprefix(f"/repos/{REPO}")]
        if isinstance(value, int):
            raise HTTPError(request.full_url, value, "private detail", {}, None)
        if callable(value):
            value = value()
        return BytesIO(json.dumps(value).encode())

    def builds(client, sha, steps):
        assert client.pipeline == "vllm-gr" and sha == SHA
        return [Observation(k, "PASS", "ok", "https://buildkite.com/example", STAMP)
                for group in steps.values() for k in group]

    monkeypatch.setattr("urllib.request.OpenerDirector.open", read)
    monkeypatch.setattr(service.buildkite, "collect", builds)
    return settings, data


@pytest.mark.parametrize("repo", ["vllm-gr", "vllm_gr", "JiusiServe/vllm-gr", REPO])
def test_verified_source_and_complete_plan(inputs, repo):
    settings, _ = inputs
    report = service.check(settings, **{**TARGET, "repo": repo})
    assert report["verdict"] == "GO"
    assert report["repository"] == REPO and report["sha"] == SHA
    assert len(report["policy_digest"]) == 64
    assert report["signals"][1]["state"] == "pending"  # publication isn't a precondition
    assert {"l3-npu-e2e", "l4-gpu-kernels", "wheel", "tag"} <= {r["key"] for r in report["checks"]}


def test_shipped_plan_is_read_only_and_provisional(inputs, monkeypatch, capsys):
    settings, _ = inputs
    settings.adapters_dir = ROOT / "adapters"
    settings.buildkite_api_token = ""
    monkeypatch.setattr("infermatrix_copilot.release_readiness.cli.Settings", lambda **kw: settings)
    argv = ["release", "check", "--repo", "vllm-gr", "--ref", TARGET["ref"],
            "--version", "v1.0.0", "--plan", "gr-preflight"]
    assert main([*argv, "--json"]) == 2
    report = json.loads(capsys.readouterr().out)
    assert report["verdict"] == "HOLD"
    assert [r["key"] for r in report["checks"] if r["status"] == "PASS"] == ["wheel", "tag"]
    assert "BUILDKITE_API_TOKEN" in str(report["next_actions"])
    assert main(argv) == 2
    assert "HOLD" in capsys.readouterr().out
    assert main([*argv, "--plan", "../bad"]) == 3
    assert main([*argv, "--stage", "unknown"]) == 3
    assert main([*argv, "--repo", "unknown"]) == 3
    assert main([*argv, "--version", "v1.2.3/dev"]) == 3


def test_ref_move_or_identity_mismatch(inputs):
    settings, data = inputs
    commits = iter([SHA, "b" * 40])
    data["/commits/release%2Fv1.0.0"] = lambda: {"sha": next(commits)}
    report = service.check(settings, **TARGET)
    assert report["verdict"] == "HOLD" and report["sha"] == SHA
    data[""]["id"] = 42
    report = service.check(settings, **TARGET)
    assert report["verdict"] == "HOLD" and not report["sha"]


def test_tag_conflict_and_missing_ci_are_both_reported(inputs):
    settings, data = inputs
    data["/git/ref/tags/v1.0.0"] = {
        "ref": "refs/tags/v1.0.0", "object": {"type": "commit", "sha": "b" * 40}}
    data["/actions/runs/10/jobs"] = 403
    report = service.check(settings, **TARGET)
    assert report["verdict"] == "NO_GO"
    assert {"wheel", "tag"} <= {c["key"] for c in report["checks"] if c["status"] != "PASS"}
    assert "private detail" not in str(report) and "test-only" not in str(report)


@pytest.mark.parametrize("changes", [
    {"head_sha": "b" * 40}, {"event": "pull_request"}, {"head_repository": {"id": 1}},
    {"run_attempt": 2}, {"updated_at": "2020-01-01T00:00:00Z"},
])
def test_unqualified_wheel_cannot_authorize(inputs, changes):
    settings, data = inputs
    data["/actions/workflows/wheel-contents.yml/runs"]["workflow_runs"] = [run(**changes)]
    assert service.check(settings, **TARGET)["verdict"] == "HOLD"


def test_latest_wheel_only_and_no_failed_workflow_without_job_evidence(inputs):
    settings, data = inputs
    response = data["/actions/workflows/wheel-contents.yml/runs"]
    response.update(total_count=2, workflow_runs=[run(), run(12, conclusion="failure")])
    data["/actions/runs/12/jobs"] = {"total_count": 0, "jobs": []}
    assert service.check(settings, **TARGET)["verdict"] == "HOLD"
    data["/actions/runs/12/jobs"] = {"total_count": 1, "jobs": [
        {"run_id": 12, "name": "archive", "head_sha": SHA, "run_attempt": 1, "status": "completed",
         "conclusion": "failure"}]}
    assert service.check(settings, **TARGET)["verdict"] == "NO_GO"


def test_post_publish_source_only_and_tag_already_exists(inputs):
    settings, data = inputs
    tag_sha = "f" * 40
    data["/git/ref/tags/v1.0.0"] = {
        "ref": "refs/tags/v1.0.0", "object": {"type": "tag", "sha": tag_sha}}
    data[f"/git/tags/{tag_sha}"] = {
        "sha": tag_sha, "object": {"type": "commit", "sha": SHA}}
    assert service.check(settings, **TARGET)["verdict"] == "HOLD"
    data["/releases/tags/v1.0.0"] = {
        "tag_name": "v1.0.0", "published_at": STAMP, "draft": False,
        "prerelease": False, "assets": []}
    assert service.check(settings, stage="post_publish", **TARGET)["verdict"] == "GO"
    data["/releases/tags/v1.0.0"]["prerelease"] = True
    assert service.check(settings, stage="post_publish", **TARGET)["verdict"] == "NO_GO"
    del data["/releases/tags/v1.0.0"]["prerelease"]
    assert service.check(settings, stage="post_publish", **TARGET)["verdict"] == "HOLD"


@pytest.mark.parametrize("changes", [
    {"name": "other"}, {"conclusion": "skipped"}, {"run_attempt": None},
])
def test_unrelated_or_skipped_packaging_job(inputs, changes):
    settings, data = inputs
    data["/actions/runs/10/jobs"]["jobs"][0].update(changes)
    assert service.check(settings, **TARGET)["verdict"] == "HOLD"


@pytest.mark.parametrize("path, payload", [
    ("/git/ref/tags/v1.0.0", None),
    ("/git/ref/tags/v1.0.0", {"ref": "refs/tags/v1.0.0"}),
    ("/actions/runs/10/jobs", []),
    ("/actions/runs/10/jobs", 503),
    ("/actions/workflows/wheel-contents.yml/runs", {"total_count": 1, "workflow_runs": []}),
])
def test_malformed_or_incomplete_evidence_cannot_pass(inputs, path, payload):
    settings, data = inputs
    data[path] = payload
    assert service.check(settings, **TARGET)["verdict"] == "HOLD"


def test_advisory_status_unavailable_does_not_block_approved_plan(inputs):
    settings, data = inputs
    data[f"/commits/{SHA}/statuses"] = 403
    report = service.check(settings, **TARGET)
    assert report["verdict"] == "GO" and report["warnings"]


def test_wrong_approved_version_and_sha_cannot_qualify(inputs):
    settings, _ = inputs
    path = settings.adapters_dir / "vllm_gr/release-policy.yaml"
    policy = yaml.safe_load(path.read_text())
    for key, value in (("version", "1.1.0"), ("sha", "b" * 40)):
        approval = {**policy["approval"], key: value}
        path.write_text(yaml.safe_dump({**policy, "approval": approval}))
        assert service.check(settings, **TARGET)["verdict"] == "HOLD"


def test_broken_pagination_or_empty_builds(inputs, monkeypatch):
    settings, data = inputs
    data["/actions/workflows/wheel-contents.yml/runs"]["total_count"] = 2
    assert service.check(settings, **TARGET)["verdict"] == "HOLD"
    data["/actions/workflows/wheel-contents.yml/runs"]["total_count"] = 1
    monkeypatch.setattr(service.buildkite, "collect", lambda *_: [])
    assert service.check(settings, **TARGET)["verdict"] == "HOLD"
    assert decide([]) == "HOLD"


def test_cli_combines_job_failure_with_other_gaps(inputs, monkeypatch, capsys):
    """Exercise both real collectors through their read transports."""
    from importlib import import_module

    _, data = inputs
    # The fixture stubs collect for the decision tests. Use the real implementation here.
    monkeypatch.setattr(service.buildkite, "collect", REAL_COLLECT)
    monkeypatch.setenv("BUILDKITE_API_TOKEN", "test-only")
    monkeypatch.setenv("ADAPTERS_DIR", "/not/an/adapter")
    data["/actions/runs/10/jobs"] = 403

    def read(token, method, url, body, raw):
        assert (token, method, body, raw) == ("test-only", "GET", None, False)
        parsed = urlsplit(url)
        assert parsed.netloc == "api.buildkite.com"
        if parsed.path.endswith("/vllm-gr/builds"):
            return 200, [{"number": 11, "commit": SHA, "state": "failed"}]
        assert parsed.path.endswith("/vllm-gr/builds/11/jobs")
        return 200, [{"step_key": "l3-npu-e2e", "id": "failed-job", "type": "script",
                      "state": "failed", "finished_at": STAMP}]

    monkeypatch.setattr("infermatrix_copilot.ci.buildkite._urllib_request", read)
    assert main(["release", "check", "--repo", "vllm-gr", "--ref", TARGET["ref"],
                 "--version", "1.0.0", "--plan", "gr-preflight", "--json"]) == 1
    report = json.loads(capsys.readouterr().out)
    checks = {c["key"]: c for c in report["checks"]}
    assert report["verdict"] == "NO_GO"
    assert checks["l3-npu-e2e"]["status"] == "FAIL"
    assert checks["l3-npu-e2e"]["url"].endswith("/11#failed-job")
    assert all(checks[k]["status"] == "UNKNOWN" for k in ("wheel", "plan", "l3-gpu-kernels"))
    assert any("l3-npu-e2e" in s for s in report["next_actions"])
    assert "test-only" not in str(report)
