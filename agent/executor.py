import json
import logging
from pathlib import Path

from .model import Action, Model
from .state import RunState, Step
from .tools import ToolRegistry

log = logging.getLogger("agent")


class Executor:
    """Planner/executor loop with the guardrails a long run needs.

    - Step budget: a run cannot loop forever burning tokens.
    - Checkpoint after every step: resume reads state from disk.
    - Approval gate: risky tools pause the run until a human approves.
    - Structured logs: one JSON line per step, greppable later.
    """

    def __init__(self, model: Model, tools: ToolRegistry, checkpoint: str | Path,
                 max_steps: int = 25):
        self.model = model
        self.tools = tools
        self.checkpoint = Path(checkpoint)
        self.max_steps = max_steps

    def start(self, goal: str) -> RunState:
        state = RunState(goal=goal, plan=self.model.plan(goal))
        state.save(self.checkpoint)
        return self._run(state)

    def resume(self, approve_pending: bool = False) -> RunState:
        state = RunState.load(self.checkpoint)
        if state.status == "waiting_approval":
            if not approve_pending:
                return state
            action = Action(**state.pending_action)
            state.pending_action = None
            state.status = "running"
            self._execute(state, action, approved=True)
        elif state.status in ("done", "budget_exhausted", "failed"):
            return state
        return self._run(state)

    def _run(self, state: RunState) -> RunState:
        while state.status == "running":
            if len(state.steps) >= self.max_steps:
                state.status = "budget_exhausted"
                break
            action = self.model.next_action(state, self.tools.describe())
            if action.kind == "finish":
                state.status = "done"
                break
            tool = self.tools.get(action.tool)
            if tool.risky:
                state.status = "waiting_approval"
                state.pending_action = {
                    "kind": action.kind, "tool": action.tool,
                    "args": action.args or {}, "summary": action.summary,
                }
                state.save(self.checkpoint)
                self._log(state, "approval_requested", action.tool)
                return state
            self._execute(state, action)
        state.save(self.checkpoint)
        return state

    def _execute(self, state: RunState, action: Action, approved: bool = False) -> None:
        tool = self.tools.get(action.tool)
        try:
            observation = tool.run(action.args or {})
            status = "done"
        except Exception as exc:  # a tool failure is an observation, not a crash
            observation = f"error: {exc}"
            status = "failed"
        state.steps.append(Step(
            index=len(state.steps), action=action.summary or action.tool,
            tool=action.tool, args=action.args or {},
            observation=observation, status=status,
        ))
        state.save(self.checkpoint)
        self._log(state, "step", action.tool, approved=approved)

    def _log(self, state: RunState, event: str, tool: str | None, **extra) -> None:
        log.info(json.dumps({
            "event": event, "goal": state.goal, "tool": tool,
            "steps": len(state.steps), "status": state.status, **extra,
        }))
