"""Policy, observation and release verdict contracts."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Name = Annotated[str, Field(pattern=r"^[A-Za-z0-9_.-]+$")]


class Approval(BaseModel):
    """A reviewed plan is valid only for one release candidate."""

    model_config = ConfigDict(extra="forbid", strict=True)
    sha: str = Field(pattern=r"^[0-9a-f]{40}$")
    version: str
    max_age_hours: int = Field(gt=0)


class Policy(BaseModel):
    """Read only from the installed adapter, never the candidate checkout."""

    model_config = ConfigDict(extra="forbid", strict=True)
    plan: Name
    repository: str = Field(pattern=r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
    repository_id: int = Field(gt=0)
    platforms: list[Name] = Field(min_length=1)
    channels: list[Literal["github_release"]] = Field(min_length=1)
    approval: Approval | None
    wheel_workflow: str = Field(pattern=r"^\.github/workflows/[\w.-]+\.ya?ml$")
    wheel_job: Name
    buildkite_org: Name
    test_pipeline: Name
    release_pipeline: Name
    steps: dict[Name, list[Name]] = Field(min_length=1)

    @property
    def step_keys(self) -> list[str]:
        return [key for keys in self.steps.values() for key in keys]

    @model_validator(mode="after")
    def validate_steps(self) -> Policy:
        keys = self.step_keys
        if not all(self.steps.values()) or len(set(keys)) != len(keys):
            raise ValueError("expected nonempty suites with unique step keys")
        return self


@dataclass(frozen=True)
class Observation:
    key: str
    status: Literal["PASS", "FAIL", "UNKNOWN"]
    reason: str
    url: str = ""
    timestamp: str = ""

    def check_age(self, approval: Approval | None, now: datetime) -> Observation:
        if not approval or self.status == "UNKNOWN":
            return self
        try:
            age = now - datetime.fromisoformat(self.timestamp)
            if 0 <= age.total_seconds() <= approval.max_age_hours * 3600:
                return self
        except (ValueError, TypeError):
            pass
        return replace(self, status="UNKNOWN", reason="Missing or stale CI timestamp")


def decide(checks: list[Observation]) -> str:
    """Only required checks enter here. Never drop gaps when a gate fails."""
    if any(check.status == "FAIL" for check in checks):
        return "NO_GO"
    if checks and all(check.status == "PASS" for check in checks):
        return "GO"
    return "HOLD"
