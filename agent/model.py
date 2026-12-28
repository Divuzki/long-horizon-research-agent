from dataclasses import dataclass
from typing import Protocol

from .state import RunState


@dataclass
class Action:
    kind: str  # tool | finish
    tool: str | None = None
    args: dict | None = None
    summary: str = ""


class Model(Protocol):
    def plan(self, goal: str) -> list[str]:
        ...

    def next_action(self, state: RunState, tools: list[dict]) -> Action:
        ...


class ScriptedModel:
    """Deterministic stand-in for a hosted model.

    The executor only depends on the Model interface, so tests and the demo
    run offline with a script, and a real model client slots in without
    touching the loop, the checkpointing, or the approval gate.
    """

    def __init__(self, script: list[Action]):
        self._script = list(script)

    def plan(self, goal: str) -> list[str]:
        return ["gather sources", "take notes", "draft findings", "publish report"]

    def next_action(self, state: RunState, tools: list[dict]) -> Action:
        done = len([s for s in state.steps if s.status == "done"])
        if done >= len(self._script):
            return Action("finish", summary="script complete")
        return self._script[done]
