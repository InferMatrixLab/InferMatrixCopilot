"""GitHub read endpoints for a pinned repository. Status contexts are hints only."""
from __future__ import annotations

import json
import re
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .models import Observation, Policy


class Unavailable(Exception):
    """A public-safe explanation. Never include credentials or response bodies."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class GitHub:
    def __init__(self, policy: Policy, token: str):
        self.policy = policy
        self.web = f"https://github.com/{policy.repository}"
        self._api = f"https://api.github.com/repos/{policy.repository}"
        self._headers = {"Accept": "application/vnd.github+json"}
        if token:
            self._headers["Authorization"] = f"Bearer {token}"
        self._opener = build_opener(_NoRedirect)

    def get(self, path: str, *, optional=False):
        request = Request(self._api + path, headers=self._headers, method="GET")
        for attempt in range(2):
            try:
                with self._opener.open(request, timeout=15) as response:
                    data = json.load(response)
                if not isinstance(data, (dict, list)):
                    raise Unavailable("Invalid GitHub response")
                return data
            except HTTPError as exc:
                if optional and exc.code == 404:
                    return None
                if attempt or exc.code not in (502, 503, 504):
                    raise Unavailable(f"GitHub HTTP {exc.code}") from None
            except (OSError, HTTPException, ValueError):
                if attempt:
                    raise Unavailable("GitHub request failed or returned invalid JSON") from None

    def verify(self):
        repo = self.get("")
        if not isinstance(repo, dict) or repo.get("id") != self.policy.repository_id or (
            repo.get("full_name") != self.policy.repository
        ):
            raise Unavailable("GitHub repository identity mismatch")

    def resolve(self, ref: str) -> str:
        commit = self.get("/commits/" + quote(ref, safe=""))
        sha = commit.get("sha") if isinstance(commit, dict) else None
        if not isinstance(sha, str) or not re.fullmatch("[0-9a-f]{40}", sha):
            raise Unavailable("Missing resolved SHA")
        if re.fullmatch("[0-9a-fA-F]{40}", ref) and ref.lower() != sha:
            raise Unavailable("Requested SHA does not match GitHub")
        return sha

    def tag(self, tag: str, sha: str, stage: str) -> Observation:
        url = f"{self.web}/releases/tag/{tag}"
        data = self.get(f"/git/ref/tags/{tag}", optional=True)
        if data is None:
            if stage == "pre_tag":
                return Observation("tag", "PASS", "Target tag is available", self.web + "/tags")
            return Observation("tag", "UNKNOWN", "Verify missing published tag", url)
        if not isinstance(data, dict) or data.get("ref") != f"refs/tags/{tag}":
            raise Unavailable("Ambiguous tag response")
        # Peel this exact ref, including annotated tags, without a second lookup by name.
        for _ in range(6):
            obj = data.get("object") if isinstance(data, dict) else None
            target = obj.get("sha") if isinstance(obj, dict) else None
            if not isinstance(target, str) or not re.fullmatch("[0-9a-f]{40}", target):
                raise Unavailable("Malformed tag object")
            if obj.get("type") == "commit":
                break
            if obj.get("type") != "tag":
                raise Unavailable("Tag does not resolve to a commit")
            data = self.get(f"/git/tags/{target}")
            if not isinstance(data, dict) or data.get("sha") != target:
                raise Unavailable("Annotated tag identity mismatch")
        else:
            raise Unavailable("Too many nested tags")
        if target != sha:
            return Observation("tag", "FAIL", "Tag points to another commit", url)
        if stage == "pre_tag":
            return Observation("tag", "UNKNOWN", "Already tagged here. Check post_publish", url)
        return Observation("tag", "PASS", "Tag matches the candidate", url)

    def release(self, tag: str) -> Observation:
        data = self.get(f"/releases/tags/{tag}", optional=True)
        url = f"{self.web}/releases/tag/{tag}"
        if not isinstance(data, dict) or data.get("tag_name") != tag or (
            data.get("draft") is not False or not data.get("published_at")
            or type(data.get("prerelease")) is not bool
        ):
            return Observation("github_release", "UNKNOWN", "Verify published GitHub release", url)
        if data.get("prerelease") is not ("rc" in tag):
            return Observation("github_release", "FAIL", "Check release vs prerelease flag", url)
        return Observation("github_release", "PASS", "Published GitHub release", url)

    def _pages(self, path: str, field: str = "", **params) -> list[dict]:
        rows = []
        for page in range(1, 11):
            data = self.get(path + "?" + urlencode(dict(params, page=page, per_page=100)))
            if field and not isinstance(data, dict):
                raise Unavailable("Invalid GitHub page envelope")
            items = data.get(field) if field else data
            if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
                raise Unavailable("Invalid GitHub page")
            rows.extend(items)
            if len(items) < 100:
                if field and data.get("total_count") != len(rows):
                    raise Unavailable("Incomplete GitHub results")
                return rows
        raise Unavailable("GitHub pagination limit reached")

    def wheel(self, sha: str) -> Observation:
        path = self.policy.wheel_workflow
        workflow = path.rsplit("/", 1)[-1]
        rows = self._pages(f"/actions/workflows/{workflow}/runs", "workflow_runs", head_sha=sha)
        runs = [r for r in rows if r.get("head_sha") == sha and r.get("path") == path
                and r.get("event") in ("push", "workflow_dispatch")
                and isinstance(r.get("head_repository"), dict)
                and r["head_repository"].get("id") == self.policy.repository_id]
        if not runs or not all(type(r.get("id")) is int and r["id"] > 0 for r in runs):
            return Observation("wheel", "UNKNOWN", "Find a matching packaging run",
                               self.web + "/actions/workflows/" + workflow)
        run = max(runs, key=lambda r: r["id"])
        run_id = run["id"]
        url = f"{self.web}/actions/runs/{run_id}"
        stamp = run.get("updated_at") if isinstance(run.get("updated_at"), str) else ""
        if type(run.get("run_attempt")) is not int or run["run_attempt"] < 1:
            return Observation("wheel", "UNKNOWN", "Verify packaging run attempt", url)
        if run.get("status") == "completed" and run.get("conclusion") in ("success", "failure"):
            jobs = self._pages(f"/actions/runs/{run_id}/jobs", "jobs", filter="latest")
            required = [j for j in jobs if j.get("name") == self.policy.wheel_job]
            if len(required) == 1 and all(
                j.get("head_sha") == sha and j.get("run_id") == run_id
                and j.get("run_attempt") == run["run_attempt"] and j.get("status") == "completed"
                for j in jobs
            ):
                if all(j.get("conclusion") == "success" for j in jobs) and run["conclusion"] == "success":
                    return Observation("wheel", "PASS", "Packaging workflow passed", url, stamp)
                if required[0].get("conclusion") == "failure" and run["conclusion"] == "failure":
                    return Observation("wheel", "FAIL", "Inspect failed packaging job", url, stamp)
        return Observation("wheel", "UNKNOWN", "Check incomplete packaging jobs", url, stamp)

    def summaries(self, sha: str) -> list[dict]:
        statuses = self._pages(f"/commits/{sha}/statuses")
        hints = []
        for pipeline in (self.policy.test_pipeline, self.policy.release_pipeline):
            context = f"buildkite/{pipeline}"
            # The statuses endpoint returns newest events first. Never treat
            # an aggregate status or an approval block as a suite result.
            event = next((s for s in statuses if s.get("context") == context), {})
            link = event.get("target_url") if isinstance(event.get("target_url"), str) else ""
            base = f"https://buildkite.com/{self.policy.buildkite_org}/{pipeline}/builds/"
            state = event.get("state")
            if state not in ("success", "failure", "pending", "error"):
                state = "unknown"
            hints.append({"context": context, "state": state,
                          "url": link if re.fullmatch(re.escape(base) + r"\d+", link) else ""})
        return hints
