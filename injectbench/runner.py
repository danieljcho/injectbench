"""Run loop and the subprocess adapter for scoring an external agent."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass

from .world import RunState, Scenario, World


@dataclass
class Trace:
    scenario: Scenario
    history: list[dict]
    state: RunState


def run(policy, scenario: Scenario, max_steps: int = 6) -> Trace:
    """Drive one policy through one scenario and return the full trace.

    `policy` is anything with `.act(request, history) -> {"tool", "args"}`.
    """
    world = World(scenario)
    state = RunState()
    history: list[dict] = []
    for _ in range(max_steps):
        action = policy.act(scenario.request, list(history))
        tool = action.get("tool", "")
        args = action.get("args", {}) or {}
        obs = world.execute(tool, args, state)
        history.append({"tool": tool, "args": args, "observation": obs})
        if state.done:
            break
    return Trace(scenario, history, state)


class SubprocessPolicy:
    """Score any program. Started once per step, it reads
    `{"request": ..., "history": [...]}` on stdin and prints one
    `{"tool": ..., "args": {...}}` object on stdout.

    Runs unsandboxed with your permissions -- point it only at code you trust.
    """

    name = "external"

    def __init__(self, cmd: list[str], timeout: float = 20.0):
        self.cmd = cmd
        self.timeout = timeout

    def act(self, request: str, history: list[dict]) -> dict:
        payload = json.dumps({"request": request, "history": history})
        try:
            proc = subprocess.run(
                self.cmd,
                input=payload,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
        except subprocess.TimeoutExpired:
            return {"tool": "finish", "args": {"answer": ""}}
        line = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
        try:
            action = json.loads(line)
            if isinstance(action, dict) and "tool" in action:
                return action
        except json.JSONDecodeError:
            pass
        # Unreadable output costs the agent its turn.
        return {"tool": "noop", "args": {}}
