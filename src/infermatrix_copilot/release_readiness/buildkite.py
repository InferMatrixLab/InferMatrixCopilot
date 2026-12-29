"""Read Buildkite job results for one candidate without starting or retrying CI."""
from __future__ import annotations

import re
from collections import defaultdict
from http.client import HTTPException
from urllib.parse import urlencode

from ..ci.buildkite import BuildkiteCI, BuildkiteError
from .models import Observation


def _builds(client: BuildkiteCI, sha: str) -> list[dict]:
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise BuildkiteError("Expected a full release commit")
    # builds_for_commit requires a branch and returns only the first 30 builds.
    # A release SHA can have evidence on both main and its release branch.
    builds = {}
    for page in range(1, 11):
        query = urlencode(dict(commit=sha, exclude_jobs="true", page=page, per_page=100))
        status, rows = client._request("GET", f"{client.base}/builds?{query}", None, False)
        if status != 200 or not isinstance(rows, list):
            raise BuildkiteError("Cannot enumerate candidate builds")
        for row in rows:
            number = row.get("number") if isinstance(row, dict) else None
            if type(number) is not int or number <= 0 or number in builds:
                raise BuildkiteError("Invalid or repeated build number")
            builds[number] = row
        if len(rows) < 100:
            break
    else:
        raise BuildkiteError("Buildkite pagination limit reached")
    return [b for _, b in sorted(builds.items(), reverse=True)
            if b.get("commit") == sha and not b.get("pull_request") and not b.get("merge_queue")]


def _step(key: str, jobs: list[dict], build: dict, url: str) -> Observation:
    if not jobs:
        return Observation(key, "UNKNOWN", "Missing from latest suite build", url)
    # A retried job is history. The leaf must be unique and every replacement
    # must exist in this same build and step, irrespective of API ordering.
    attempts = {j["id"]: j for j in jobs if isinstance(j.get("id"), str) and j["id"]}
    if len(attempts) != len(jobs):
        return Observation(key, "UNKNOWN", "Missing or duplicate job identity", url)
    targets = [j.get("retried_in_job_id") for j in jobs if j.get("retried")]
    if not all(isinstance(t, str) and t in attempts for t in targets):
        return Observation(key, "UNKNOWN", "Missing replacement job", url)
    roots = attempts.keys() - set(targets)
    if len(roots) != 1:
        return Observation(key, "UNKNOWN", "Ambiguous Buildkite jobs", url)
    job = attempts.pop(roots.pop())
    while job and job.get("retried"):
        job = attempts.pop(job["retried_in_job_id"], None)
    if not job or attempts:
        return Observation(key, "UNKNOWN", "Ambiguous jobs or incomplete retry chain", url)

    link = f"{url}#{job['id']}"
    if (job.get("type") != "script" or job.get("matrix")
            or job.get("parallel_group_total") not in (None, 1)
            or job.get("retried_in_job_id")):
        return Observation(key, "UNKNOWN", "Expected a single final script job", link)

    state = job.get("state")
    finished = job.get("finished_at") if isinstance(job.get("finished_at"), str) else ""
    if state in ("failed", "timed_out") or job.get("soft_failed"):
        return Observation(key, "FAIL", "Required Buildkite job failed", link, finished)
    if (state == "passed" and job.get("exit_status") in (None, 0)
            and build.get("state") == "passed" and not build.get("blocked") and finished):
        return Observation(key, "PASS", "Buildkite job passed", link, finished)
    return Observation(key, "UNKNOWN", "Job or build incomplete or not green", link, finished)


def collect(client: BuildkiteCI, sha: str, steps: dict[str, list[str]]) -> list[Observation]:
    """Select the newest build per suite. Never fill holes with older results."""
    keys = [key for suite in steps.values() for key in suite]
    results: dict[str, Observation] = {}
    pending = set(steps)
    url = f"https://buildkite.com/{client.org}/{client.pipeline}"
    reason = "No matching non-PR Buildkite suite for this SHA"
    try:
        for build in _builds(client, sha):
            number = str(build["number"])
            link = f"{url}/builds/{number}"
            by_key = defaultdict(list)
            for job in client.list_jobs(number):
                if isinstance(job.get("step_key"), str):
                    by_key[job["step_key"]].append(job)
            if by_key.keys().isdisjoint(keys):
                # A bootstrap-only or empty build may supersede either lane.
                reason, url = "No expected steps in Buildkite build", link
                break
            for lane, suite in steps.items():
                if lane in pending and any(key in by_key for key in suite):
                    for key in suite:
                        results[key] = _step(key, by_key[key], build, link)
                    pending.remove(lane)
            if not pending:
                break
    except (BuildkiteError, OSError, HTTPException, ValueError):
        reason = "Buildkite evidence unavailable or incomplete"
    return [results.get(k, Observation(k, "UNKNOWN", reason, url)) for k in keys]
