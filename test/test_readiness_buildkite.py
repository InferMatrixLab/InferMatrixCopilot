"""Release checks only consume evidence from complete reads on the selected SHA."""
from urllib.parse import parse_qs, urlsplit

import pytest

from infermatrix_copilot.ci.buildkite import BuildkiteCI
from infermatrix_copilot.release_readiness.buildkite import collect

SHA = "a" * 40
NOW = "2026-12-27T01:00:00Z"


def build(number, **extra):
    return {"number": number, "commit": SHA, "state": "passed", **extra}


def job(key, **extra):
    return {"id": key, "type": "script", "step_key": key, "state": "passed",
            "finished_at": NOW, **extra}


def read(builds, jobs, suites=None):
    def request(method, url, body, raw):
        assert (method, body, raw) == ("GET", None, False)
        path, query = urlsplit(url).path, parse_qs(urlsplit(url).query)
        if path.endswith("/builds"):
            assert query["commit"] == [SHA] and "branch" not in query
            page = int(query["page"][0])
            if page > len(builds):
                return 403, {}
            return 200, builds[page - 1]
        if path.endswith("/jobs"):
            return 200, jobs[int(path.split("/")[-2])]
        return 403, {}

    client = BuildkiteCI("", "org", "pipeline", request=request)
    return collect(client, SHA, suites or {"merge": ["cuda"]})


def test_pages_exact_sha_no_pr_and_separate_suites():
    other = [build(i, commit="b" * 40) for i in range(1, 100)]
    pages = [[*other, build(104, pull_request={"id": "1"})],
             [build(102, branch="release/v1"), build(103, branch="main")]]
    rows = read(pages, {102: [job("cuda")], 103: [job("system")]},
                {"merge": ["cuda"], "nightly": ["system"]})
    assert [r.status for r in rows] == ["PASS", "PASS"]
    assert rows[0].url == "https://buildkite.com/org/pipeline/builds/102#cuda"
    assert rows[1].timestamp == NOW


def test_pr_merge_queue_and_wrong_sha_cannot_qualify():
    builds = [build(1, commit="b" * 40), build(2, pull_request={"id": "1"}),
              build(3, merge_queue={"base_branch": "main"})]
    assert read([builds], {})[0].status == "UNKNOWN"


@pytest.mark.parametrize("latest", [[], [job("bootstrap")], [job("cuda")]])
def test_no_filling_holes_from_older_build(latest):
    rows = read([[build(1), build(2)]], {2: latest}, {"merge": ["cuda", "npu"]})
    assert rows[1].status == "UNKNOWN"
    assert "/builds/2" in rows[1].url


def test_retry_chain_and_explicit_failure_with_missing_step():
    current = job("cuda", id="retry", state="failed")
    old = job("cuda", retried=True, retried_in_job_id="retry")
    rows = read([[build(7, state="failed")]], {7: [current, old]}, {"merge": ["cuda", "npu"]})
    assert [r.status for r in rows] == ["FAIL", "UNKNOWN"]
    assert rows[0].url.endswith("/builds/7#retry")
    current["state"], old["state"] = "passed", "failed"
    assert read([[build(7)]], {7: [old, current]})[0].status == "PASS"


@pytest.mark.parametrize("jobs", [
    [job("cuda", state="skipped")], [job("cuda", type="trigger")],
    [job("cuda", retried=True, retried_in_job_id="lost")],
    [job("cuda", retried=True, retried_in_job_id="cuda"), job("cuda", id="other")],
    [job("cuda", id=None)],
    [job("cuda", id="a"), job("cuda", id="b")],
    [job("cuda", parallel_group_total=2)], [job("cuda", matrix={"gpu": "l4"})],
    [job("cuda", finished_at=None)], [job("cuda", state="running")],
])
def test_unverified_script_or_matrix_never_passes(jobs):
    assert read([[build(3)]], {3: jobs})[0].status == "UNKNOWN"


def test_incomplete_pagination_and_unreadable_jobs():
    full = [build(i) for i in range(1, 101)]
    for pages in ([full], [full, full], [[build(1)]]):
        assert read(pages, {1: None})[0].status == "UNKNOWN"


def test_passed_job_in_unfinished_build_is_not_a_final_result():
    assert read([[build(1, state="running")]], {1: [job("cuda")]})[0].status == "UNKNOWN"


def test_truncated_job_response_marks_only_unresolved_suite_unknown():
    from http.client import IncompleteRead

    def request(method, url, body, raw):
        assert method == "GET" and body is None
        if "/builds?" in url:
            return 200, [build(1), build(2)]
        if "/builds/2/jobs" in url:
            return 200, [job("cuda", state="failed")]
        raise IncompleteRead(b"")

    rows = collect(BuildkiteCI("", "org", "pipeline", request=request), SHA,
                   {"merge": ["cuda"], "nightly": ["npu"]})
    assert [r.status for r in rows] == ["FAIL", "UNKNOWN"]
