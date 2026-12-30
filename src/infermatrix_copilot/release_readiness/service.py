"""Pin a candidate, collect read-only signals and produce a replayable report."""
from __future__ import annotations

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime, timezone

import yaml

from ..adapters.base import AdapterRegistry
from ..ci.buildkite import BuildkiteCI, BuildkiteError
from ..config import Settings
from . import buildkite
from .github import GitHub, Unavailable
from .models import Observation, Policy, decide


def _load(settings: Settings, repo: str, plan: str) -> tuple[Policy, str]:
    adapter = AdapterRegistry(settings.adapters_dir).resolve(name=repo)
    if adapter is None or adapter.status != "active":
        raise ValueError("Inactive or unknown adapter")
    # The caller can select a plan by ID, never supply a path or an API host.
    data = (adapter.root / "release-policy.yaml").read_bytes()
    policy = Policy.model_validate(yaml.safe_load(data))
    if policy.plan != plan or not adapter.matches_name(policy.repository):
        raise ValueError("Adapter and release plan do not match")
    return policy, hashlib.sha256(data).hexdigest()


def _observe(key, fetch, *args) -> Observation:
    try:
        return fetch(*args)
    except Unavailable as exc:
        return Observation(key, "UNKNOWN", str(exc))


def _steps(policy: Policy, token: str, sha: str) -> list[Observation]:
    observations = []
    reason = "Configure read access with BUILDKITE_API_TOKEN"
    if token:
        client = BuildkiteCI(token, policy.buildkite_org, policy.test_pipeline)
        reason = "Check Buildkite access and missing or ambiguous runs"
        try:
            observations = buildkite.collect(client, sha, policy.steps)
        except BuildkiteError:
            pass
    # Project onto the plan. Empty, duplicate or partial collections cannot
    # reduce the set of gates that have to pass.
    checks = []
    for key in policy.step_keys:
        matches = [row for row in observations if row.key == key]
        checks.append(matches[0] if len(matches) == 1 else Observation(key, "UNKNOWN", reason))
    return checks


def _actions(checks: list[Observation], policy: Policy) -> list[str]:
    """Group missing jobs by reason without losing the exact steps to verify."""
    actions = []
    jobs = {}
    for row in checks:
        if row.status == "PASS":
            continue
        if row.key in policy.step_keys:
            jobs.setdefault(row.reason, []).append(row.key)
        else:
            actions.append(f"{row.key}: {row.reason}")
    for reason, keys in jobs.items():
        scope = "all planned jobs" if keys == policy.step_keys else ", ".join(keys)
        actions.append(f"Verify Buildkite {scope} ({reason})")
    return actions


def check(settings: Settings, *, repo: str, ref: str, version: str, plan: str,
          stage: str = "pre_tag") -> dict:
    if stage not in ("pre_tag", "post_publish") or not ref.strip() or ref in (".", ".."):
        raise ValueError("Invalid stage or ref")
    number = r"(?:0|[1-9][0-9]*)"
    if not re.fullmatch(rf"v?{number}\.{number}\.{number}(?:rc{number})?", version):
        raise ValueError("Expected a release version or RC")
    version = version.removeprefix("v")
    policy, digest = _load(settings, repo, plan)
    gh = GitHub(policy, settings.github_token)
    sha = ""
    signals = []
    checks = []
    warnings = []
    tag = "v" + version
    try:
        gh.verify()
        sha = gh.resolve(ref)
    except Unavailable as exc:
        checks.append(Observation("candidate", "UNKNOWN", str(exc)))
    else:
        if policy.approval and (policy.approval.sha, policy.approval.version) == (sha, version):
            checks.append(Observation("plan", "PASS", "Plan approved for this SHA and version"))
        else:
            checks.append(Observation("plan", "UNKNOWN", "Confirm scope and approve this SHA and version"))
        if stage == "pre_tag":
            # Independent reads share the pinned SHA. Keep report ordering deterministic.
            with ThreadPoolExecutor(max_workers=3) as pool:
                wheel = pool.submit(_observe, "wheel", gh.wheel, sha)
                steps = pool.submit(_steps, policy, settings.buildkite_api_token, sha)
                summaries = pool.submit(gh.summaries, sha)
                checks.append(wheel.result())
                checks.extend(steps.result())
                try:
                    signals = summaries.result()
                except Unavailable as exc:
                    warnings.append(f"Buildkite status summaries unavailable: {exc}")
        else:
            checks.append(_observe("github_release", gh.release, tag))
        checks.append(_observe("tag", gh.tag, tag, sha, stage))
        # The pinned SHA remains the report subject even when a branch moves.
        try:
            if ref.lower() != sha and gh.resolve(ref) != sha:
                checks.append(Observation("ref", "UNKNOWN", "Ref moved. Recheck its new head"))
        except Unavailable as exc:
            checks.append(Observation("ref", "UNKNOWN", str(exc)))

    now = datetime.now(timezone.utc)
    if stage == "pre_tag":
        checks = [c.check_age(policy.approval, now)
                  if c.key == "wheel" or c.key in policy.step_keys else c for c in checks]
    return {
        "repository": policy.repository, "repository_id": policy.repository_id,
        "ref": ref, "sha": sha, "version": version, "stage": stage,
        "plan": policy.plan, "policy_digest": digest,
        "platforms": policy.platforms, "channels": policy.channels,
        "checked_at": now.isoformat(), "verdict": decide(checks),
        "checks": [asdict(c) for c in checks], "signals": signals, "warnings": warnings,
        "next_actions": _actions(checks, policy),
    }
