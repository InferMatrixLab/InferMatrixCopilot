"""PR-time worktrees: identity, materialization, and the hold that keeps a live
run's review tree from being removed under it.

A PR review is pinned to the PR head by materializing a detached worktree at
that commit (`engine/steps/pr/fetch.py`). Three properties this module owns,
each of which was previously missing:

* **Identity.** The destination used to be `<repo.name>-pr<pr>`, keyed on the
  checkout's *directory basename* and the PR number. Two runs on one PR at
  different heads collided on that one path, and the materializer force-removed
  whatever it found there — deleting a live review's tree. Two separately
  configured clones whose directories happen to share a basename (a fork and
  its upstream) collided too, and at the same sha the collision was silent: HEAD
  matched, so the tree was reused and one repository's run read the other's
  files. The key is therefore `<name>-<owner8>-pr<pr>-<sha12>`, where `owner8`
  hashes the *canonical checkout path* — a worktree belongs to exactly one git
  repository, and that path is precisely the ownership boundary.

* **Verification.** The name is a fast key, not proof. Reuse additionally
  requires that the tree's `--git-common-dir` resolve to the requesting
  repository's own git dir and that its HEAD equal the sha. The force-remove
  survives only for a path failing one of those — a foreign or torn tree —
  never for another run's live tree at the same identity.

* **Liveness.** A run keeps a shared (`LOCK_SH`) hold on the destination for as
  long as it uses the tree, so a reaper taking `LOCK_EX | LOCK_NB` skips it.
  This is the only liveness signal that works for every caller: `run_status.json`
  exists solely for MCP-reserved runs, so a CLI review is invisible to it.
  Because `--resume` replays a completed step's `state_updates` instead of
  re-running it, the hold cannot live in the fetch step body; it is attached to
  *use* (`steps/_common.py::repo_path`) and is idempotent.
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import Callable

from .. import file_locking
from .lifecycle import register_finalizer

def worktree_root() -> Path:
    """The tool's worktree scratch root (`~/.infermatrix-copilot/runs` is its
    sibling). Resolved per call, not at import, so a test that redirects
    `Path.home()` redirects this too."""
    return Path.home() / ".infermatrix-copilot" / "worktrees"

# `git` runner injected by callers (steps/_common.py::git) so this module stays
# free of subprocess policy and is trivially testable.
GitRunner = Callable[..., "tuple[int, str]"]

# canonical destination -> open fd of its shared hold, for this process
_HELD: dict[str, int] = {}


def canonical(path: Path | str) -> str:
    """`path` with `~` expanded and symlinks resolved — the form every key,
    memo and comparison in this module uses."""
    return str(Path(path).expanduser().resolve())


def owner_tag(repo: Path | str) -> str:
    """Short stable tag for the *repository* a worktree belongs to.

    Hashes the canonical checkout path rather than using its basename, so two
    clones in same-named directories get different tags instead of silently
    sharing a tree."""
    return hashlib.sha256(canonical(repo).encode("utf-8")).hexdigest()[:8]


def dest_for(repo: Path | str, pr: int, sha: str, *,
             root: Path | None = None) -> Path:
    """The worktree destination for `(repo, pr, sha)`.

    Distinct heads occupy distinct paths, so the cross-run force-remove is
    unreachable by construction while same-head reuse — the caching this exists
    for — is preserved."""
    base = Path(root) if root is not None else worktree_root()
    return base / f"{Path(repo).name}-{owner_tag(repo)}-pr{int(pr)}-{sha[:12]}"


def mutable_dest_for(repo: Path | str, pr: int, run_dir: Path | str, *,
                     root: Path | None = None) -> Path:
    """A private mutable PR worktree, keyed to one run rather than one head.

    Report-only rebase changes HEAD locally, so the immutable review-tree key
    cannot be reused: another reader at the original head could see edits.
    The run-directory identity remains stable across resume and distinct from
    every other run of the same PR.
    """
    base = Path(root) if root is not None else worktree_root()
    run_tag = hashlib.sha256(canonical(run_dir).encode("utf-8")).hexdigest()[:12]
    return base / f"{Path(repo).name}-{owner_tag(repo)}-pr{int(pr)}-run{run_tag}"


# Destinations this module produced: immutable `<name>-<owner8>-pr<n>-<sha12>`
# or mutable `<name>-<owner8>-pr<n>-run<run12>`. The
# reaper removes ONLY these. The worktrees root is a shared scratch directory
# that has held other tooling's trees under other naming schemes for a long
# time, and a sweep that deleted anything it found there would destroy work it
# knows nothing about — as one did, before this guard existed.
_MANAGED_DEST = re.compile(r"-[0-9a-f]{8}-pr\d+-[0-9a-f]{12}\Z")
_MUTABLE_DEST = re.compile(r"-[0-9a-f]{8}-pr\d+-run[0-9a-f]{12}\Z")


def is_managed_dest(dest: Path | str) -> bool:
    """Whether `dest` is a worktree this module keys, and may therefore reap."""
    name = Path(dest).name
    return bool(_MANAGED_DEST.search(name) or _MUTABLE_DEST.search(name))


def lock_path(dest: Path | str) -> Path:
    """The lock file guarding `dest`. A sibling, never a file inside the tree:
    `git worktree remove` would take an inside-the-tree lock with it."""
    return Path(str(Path(dest)) + ".lock")


def _open_lock(dest: Path | str) -> int:
    path = lock_path(dest)
    path.parent.mkdir(parents=True, exist_ok=True)
    return os.open(str(path), os.O_RDWR | os.O_CREAT, 0o644)


def touch(dest: Path) -> None:
    """Mark a reused tree as in use NOW, while the exclusive lock is held.

    The reaper removes trees older than the retention window that no run
    holds, and a run takes its shared hold only when a later step first uses
    the tree — so between `materialize` releasing its lock and that hold, an
    old reused tree looked abandoned. A fresh mtime closes that gap: the
    reaper re-reads it under its own exclusive lock before removing."""
    try:
        os.utime(dest)
    except OSError:
        pass  # best-effort; the reaper's lock still guards a held tree


def owned_by(repo: Path, dest: Path, sha: str, git: GitRunner) -> tuple[bool, str]:
    """Whether `dest` is a worktree of `repo` currently at `sha`.

    Both halves matter: the git-dir check catches a tree belonging to a
    different clone that landed on this path, and the HEAD check catches a torn
    or interrupted materialization."""
    same_repo, reason = owned_by_repository(repo, dest, git)
    if not same_repo:
        return False, reason
    code, head = git(dest, "rev-parse", "HEAD")
    if code != 0 or head.strip() != sha:
        return False, f"head {head.strip()[:12] or '?'} != {sha[:12]}"
    return True, "owned"


def owned_by_repository(repo: Path, dest: Path,
                        git: GitRunner) -> tuple[bool, str]:
    """Check Git ownership without requiring an immutable HEAD."""
    code, common = git(dest, "rev-parse", "--git-common-dir")
    if code != 0:
        return False, "not a git worktree"
    # `--git-common-dir` may be relative to `dest`
    common_path = Path(common.strip())
    if not common_path.is_absolute():
        common_path = Path(dest) / common_path
    code, mine = git(repo, "rev-parse", "--git-common-dir")
    if code != 0:
        return False, "requesting repo has no git dir"
    mine_path = Path(mine.strip())
    if not mine_path.is_absolute():
        mine_path = Path(repo) / mine_path
    if canonical(common_path) != canonical(mine_path):
        return False, "worktree belongs to a different repository"
    return True, "owned"


def materialize_mutable(repo: Path, sha: str, dest: Path, git: GitRunner, *,
                        timeout: float = 300.0) -> tuple[bool, str]:
    """Create or reuse one run's private worktree without touching a foreign path.

    A reused tree may have a rebased HEAD; the caller resets it only when the
    checkout step itself is being retried. A completed checkout is replayed
    from the checkpoint on resume and keeps its in-progress work.
    """
    file_locking.require_file_locking()
    fd = _open_lock(dest)
    try:
        if not file_locking.lock(fd, timeout=timeout):
            return False, f"worktree lock busy for {timeout:.0f}s"
        try:
            # A symlink to the source checkout passes the common-git-dir check,
            # but resetting it would rewrite the user's live files. Never
            # follow a redirected private destination, including broken links.
            if dest.is_symlink() or canonical(dest) == canonical(repo):
                return False, "private worktree path is redirected"
            if dest.exists():
                ok, why = owned_by_repository(repo, dest, git)
                if not ok:
                    return False, f"private worktree path is not owned ({why})"
                touch(dest)
                return True, "reused private worktree"
            dest.parent.mkdir(parents=True, exist_ok=True)
            code, out = git(repo, "worktree", "add", "--detach", str(dest), sha)
            if code != 0:
                return False, f"worktree add failed: {out[:300]}"
            return True, "created private worktree"
        finally:
            file_locking.unlock(fd)
    except OSError as exc:
        return False, f"worktree error: {exc}"
    finally:
        os.close(fd)


def materialize(repo: Path, sha: str, dest: Path, git: GitRunner, *,
                timeout: float = 300.0) -> tuple[bool, str]:
    """Create (or reuse) a detached worktree of `repo` at `sha` under `dest`,
    serialized by an exclusive hold on `dest`'s lock. Returns `(ok, detail)`;
    never raises for a git-level failure — callers decide whether to block or
    degrade — but a platform without file locking IS raised, because the
    serialization is the guarantee."""
    file_locking.require_file_locking()
    fd = _open_lock(dest)
    try:
        if not file_locking.lock(fd, timeout=timeout):
            return False, f"worktree lock busy for {timeout:.0f}s"
        try:
            if dest.exists():
                ok, why = owned_by(repo, dest, sha, git)
                if ok:
                    touch(dest)
                    return True, f"reused worktree @ {sha[:12]}"
                # Safe only because the name encodes repo+sha: a mismatch here
                # is a foreign or torn tree, never another run's live one.
                git(repo, "worktree", "remove", "--force", str(dest))
                if dest.exists():
                    return False, f"stale worktree not removable ({why})"
            dest.parent.mkdir(parents=True, exist_ok=True)
            code, out = git(repo, "worktree", "add", "--detach", str(dest), sha)
            if code != 0:
                return False, f"worktree add failed: {out[:300]}"
            return True, f"created worktree @ {sha[:12]}"
        finally:
            file_locking.unlock(fd)
    except OSError as exc:
        return False, f"worktree error: {exc}"
    finally:
        os.close(fd)


def hold(dest: Path | str, run_dir: Path) -> bool:
    """Take this process's shared hold on `dest` for the rest of the run.

    Idempotent: repeated calls (every `repo_path(ctx)` in every downstream step,
    on the first run and again after `--resume`) do nothing once held. The hold
    is released by a run finalizer on every exit path, and by the kernel anyway
    if the process dies, so a crashed run never pins a tree forever."""
    key = canonical(dest)
    if key in _HELD or not file_locking.supports_file_locking():
        return key in _HELD
    fd = _open_lock(dest)
    try:
        acquired = file_locking.try_lock(fd, shared=True)
    except OSError:
        os.close(fd)
        raise
    if not acquired:
        # A reaper's exclusive sweep is in flight. Not fatal: the tree is either
        # about to go and the run will rebuild it, or the sweep will skip it.
        os.close(fd)
        return False
    _HELD[key] = fd
    register_finalizer(run_dir, _releaser(key))
    return True


def _releaser(key: str):
    async def _release(_outcome) -> None:
        """Drop the hold and forget it, so a second run in this process (the CLI
        task queue) re-acquires rather than trusting a stale memo."""
        fd = _HELD.pop(key, None)
        if fd is None:
            return
        try:
            file_locking.unlock(fd)
        finally:
            os.close(fd)

    return _release


def held_paths() -> list[str]:
    """Canonical destinations this process currently holds (tests/diagnostics)."""
    return sorted(_HELD)
