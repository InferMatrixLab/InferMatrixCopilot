"""Provider-layer contracts (doc/features/provider-registry.md).

A *provider* is one way to reach a model. Two kinds exist:

- ``api`` — a raw Anthropic/OpenAI-compatible completions endpoint (today's
  `llm.LLM`, resolved by `Settings.tier_target`). Stateless
  ``system+messages+tools -> tool_use`` round trips; our `agent_loop` owns
  the tool loop.
- ``harness`` — a subscription-authed vendor agent CLI (cursor-agent,
  claude -p, codex exec). Harnesses own their tool loop, so the integration
  seam is a WHOLE agent step (`run_session`), never `LLM.create`; tool
  access flows back through the MCP tool bridge so every call still passes
  `tools.dispatch`.

The credential model is deliberately asymmetric: api providers resolve
key+endpoint through Settings; harness providers hold their subscription
auth inside the vendor CLI's own state and this codebase never sees it.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from ..scopes import ToolScope

# Env a harness CLI subprocess keeps. Everything else — API keys, base URLs,
# gh tokens, host markers like CLAUDECODE — is dropped: subscription auth
# lives in HOME state, and an inherited ANTHROPIC_BASE_URL (a gateway on
# this class of machine) would silently reroute a vendor CLI's traffic.
_ENV_KEEP = {"PATH", "HOME", "TERM", "COLORTERM", "LANG", "USER", "LOGNAME",
             "SHELL", "TMPDIR"}
if os.name == "nt":
    # Use the normal Windows profile, certificate store and temp directories.
    _ENV_KEEP.update({"SYSTEMROOT", "WINDIR", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
                      "PROGRAMDATA", "SYSTEMDRIVE", "TEMP", "TMP", "COMSPEC", "PATHEXT"})
_ENV_KEEP_PREFIXES = ("LC_", "XDG_")


def sanitized_env() -> dict[str, str]:
    """The allowlisted environment for spawning a harness CLI."""
    return {k: v for k, v in os.environ.items()
            if k in _ENV_KEEP or k.startswith(_ENV_KEEP_PREFIXES)}


@dataclass(frozen=True)
class ProviderSpec:
    """One registry entry: identity, kind, and the capability flags the
    integration can rely on (``mcp_tools``, ``builtin_tools_off``,
    ``max_turns``, ``system_prompt``, ``usage_reporting``,
    ``cost_reporting``). `cli_names` are the binaries probed on PATH for
    harness kinds.

    `default_model` is the model a backend serves when `STRICT_BACKEND_MODEL`
    is unset. It is empty for backends that pick their own (the subscription
    CLIs) and set only where the backend REQUIRES one — declaring it here
    rather than inside a transport keeps `Settings.tier_target` the single
    place a model is resolved, so the requested model and the served model
    are the same string in the target, the trace and the metrics."""

    id: str
    kind: Literal["api", "harness"]
    display: str
    cli_names: tuple[str, ...] = ()
    capabilities: frozenset[str] = frozenset()
    default_model: str = ""


@dataclass
class AgentSessionRequest:
    """One delegated agent step: the SAME prompt bundle `run_agent` would
    receive (contract `system` + rendered dispatch context `prompt`), the
    step's `scope`, and the session bounds. `bridge_spec_path` points at the
    serialized tool-bridge spec the harness's MCP config should launch;
    `max_iters` maps to a native turn cap where the harness has one
    (claude --max-turns) and otherwise rides `timeout_s` plus the prompt's
    budget-discipline lines."""

    system: str
    prompt: str
    scope: ToolScope
    model: str
    max_iters: int
    timeout_s: float
    run_dir: Path
    step_name: str = ""
    bridge_spec_path: Path | None = None
    trace: Any = None  # RunTrace-shaped (record(kind, **fields)) or None
    # Extra READ-containment roots for the session audit beyond the scope
    # root and the run dir (a rebase module agent must read the upstream
    # checkout and the installed target runtime). Never widens writes.
    read_roots: tuple[str, ...] = ()


@dataclass
class SessionUsage:
    """Best-effort usage extracted from a harness CLI's output. Harnesses
    report unevenly; absent numbers stay 0 and cost stays None (metrics must
    record source "subscription", never fabricate USD)."""

    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float | None = None
    served_model: str = ""
    tools_used: list[str] = field(default_factory=list)


class HarnessTransport:
    """Base for harness-kind transports. Subclasses set `spec` and implement
    `run_session` (a whole agent step) and `complete` (one-shot TOOL-LESS
    call for `HarnessLLM`). `cli_path` is the shared binary resolution:
    explicit `STRICT_BACKEND_CLI` first, then the spec's names on PATH."""

    spec: ProviderSpec

    def __init__(self, settings):
        self.settings = settings

    def cli_path(self) -> str | None:
        """The harness binary to execute, or None when not installed."""
        override = getattr(self.settings, "strict_backend_cli", "")
        if override:
            return override
        for name in self.spec.cli_names:
            found = shutil.which(name)
            if found:
                return found
        return None

    def require_cli(self) -> str:
        """`cli_path` or a RuntimeError naming the exact fix."""
        cli = self.cli_path()
        if not cli:
            raise RuntimeError(
                f"{self.spec.id} backend selected but no CLI found "
                f"({' / '.join(self.spec.cli_names)}) — install it or set "
                "STRICT_BACKEND_CLI=/path/to/cli in ~/.infermatrix-copilot/.env")
        return cli

    def auth_gap(self) -> str | None:
        """A one-line auth problem with its fix, or None when unknown/fine.
        Cheap enough for `strict_readiness` (one fast CLI status call at
        most); transports without a cheap check return None and let the run
        surface auth errors loudly."""
        return None

    # -- contract ------------------------------------------------------------
    # True only where the CLI itself stops a `complete(max_budget_usd=...)`
    # call from STARTING another API request once its spend reaches the
    # threshold. The request that crosses it still completes and is billed,
    # so this bounds the overshoot to one request; it is not a hard ceiling.
    # `max_tokens` is no spend bound at all for CLI transports.
    stops_at_spend: bool = False

    def run_session(self, req: AgentSessionRequest):
        """Run one delegated agent step; returns `agent_loop.AgentOutcome`."""
        raise NotImplementedError

    def complete(self, *, system: str, messages: list[dict],
                 model: str = "", max_tokens: int | None = None,
                 role: str = "", effort: str = "",
                 max_budget_usd: float | None = None):
        """One-shot tool-less completion; returns a normalized `llm.Reply`.

        `effort` is a reasoning-effort pin (`low`/`medium`/`high`/`xhigh`) for
        transports whose CLI takes one (codex); the others accept and ignore
        it, because their model id already fixes the reasoning budget.

        `max_budget_usd` is a stop threshold where the CLI honours one
        (`stops_at_spend`): no further API request starts once the call's
        spend reaches it, but the request that crosses it is still billed. A
        caller that needs a hard ceiling reserves the threshold PLUS one
        request's worst case. Transports without it accept and ignore the
        argument, so callers must check `stops_at_spend` first (the knowledge
        service's gateway refuses them). The call's cost, when the transport
        reports one, is `Reply.usage["cost_usd"]`."""
        raise NotImplementedError


def run_harness_cli(cmd: list[str], *, input: str | None, cwd: str | None,
                    env: dict[str, str] | None, timeout: float | None
                    ) -> "subprocess.CompletedProcess[str]":
    """`subprocess.run(capture_output=True, text=True, ...)` for a harness CLI,
    with two properties `subprocess.run` lacks:

    - the child is REGISTERED with the run's shutdown path for the duration
      of the call, so SIGINT/SIGTERM to the engine terminates the harness
      session (and its MCP bridge child) instead of orphaning it onto init;
    - a timeout kills the whole descendant tree, not just the leader
      (`subprocess.run` sends one SIGKILL to the CLI and leaves the bridge).

    The child gets its own session: a terminal Ctrl-C then reaches the engine
    only, whose handler stops the session in order. Timeout semantics match
    `subprocess.run`: `TimeoutExpired` carries the partial stdout."""
    from ..engine.lifecycle import register_child, unregister_child
    from ..testing.process_tree import kill_tree

    proc = subprocess.Popen(
        cmd, stdin=subprocess.PIPE if input is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, env=env,
        text=True, encoding="utf-8", errors="replace", start_new_session=True)
    register_child(proc)
    try:
        try:
            stdout, stderr = proc.communicate(input, timeout=timeout)
        except subprocess.TimeoutExpired:
            kill_tree([proc.pid], term_grace=5.0, kill_grace=2.0)
            try:
                proc.communicate(timeout=10)
            except (subprocess.TimeoutExpired, OSError, ValueError):
                pass
            raise
    finally:
        unregister_child(proc)
    return subprocess.CompletedProcess(cmd, proc.returncode, stdout, stderr)


def flatten_messages(system: str, messages: list[dict]) -> str:
    """Render an internal block-protocol conversation as one prompt string for
    harnesses without a messages channel. Tool-less conversations only (the
    caller guarantees it): content is either a string or text blocks."""
    parts = [system] if system else []
    for message in messages:
        role = str(message.get("role", "user")).upper()
        content = message.get("content", "")
        if isinstance(content, str):
            text = content
        else:
            text = "\n".join(str(b.get("text", "")) for b in content
                             if isinstance(b, dict) and b.get("type") == "text")
        if text:
            parts.append(f"[{role}]\n{text}")
    return "\n\n".join(parts)
