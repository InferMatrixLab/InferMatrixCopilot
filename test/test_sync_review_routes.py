"""Route synchronization is opt-in and independent of any particular repository."""

import pytest
import yaml

from tools.sync_review_routes import render

MANIFEST = """\
name: demo
knowledge: {repo_subdir: repos/demo}
# BEGIN managed review routes
modules:
  task_queue: {local_paths: [old/], wave: 2, risk: high}
review_routes: []
# END managed review routes
push: {allowed: false}  # manual policy
"""
ROUTES = """\
schema_version: 1
owners:
  - owner: task-queue
    path: repos/demo/queue/rules.md
    scope_prefixes: [src/queue/, tests/queue/]
"""


def test_sync_updates_both_path_lists_and_keeps_policy():
    synced = render(MANIFEST, ROUTES)
    assert render(synced, ROUTES) == synced
    assert synced.endswith("push: {allowed: false}  # manual policy\n")
    data = yaml.safe_load(synced)
    paths = ["src/queue/", "tests/queue/"]
    assert data["modules"]["task_queue"] == {"local_paths": paths, "wave": 2, "risk": "high"}
    assert data["review_routes"] == [
        {"prefix": prefix, "owner": "task-queue", "doc": "repos/demo/queue/rules.md"}
        for prefix in paths
    ]


def test_sync_rejects_unmanaged_or_inconsistent_input():
    with pytest.raises(ValueError, match="managed review routes"):
        render("name: demo", ROUTES)
    with pytest.raises(ValueError, match="one adapter module"):
        render(MANIFEST, ROUTES.replace("task-queue", "other"))
    with pytest.raises(ValueError, match="knowledge slice"):
        render(MANIFEST, ROUTES.replace("repos/demo", "repos/other"))
