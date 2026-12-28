import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Step:
    index: int
    action: str
    tool: str | None
    args: dict
    observation: str
    status: str  # done | blocked | failed


@dataclass
class RunState:
    """Everything needed to resume a run after a crash or a pause.

    State is plain JSON on disk, written after every step. A long-horizon
    agent that only keeps state in memory is one deploy away from starting
    over, so checkpointing is part of the loop, not an afterthought.
    """

    goal: str
    plan: list[str] = field(default_factory=list)
    steps: list[Step] = field(default_factory=list)
    notes: dict[str, str] = field(default_factory=dict)
    status: str = "running"  # running | waiting_approval | done | budget_exhausted | failed
    pending_action: dict | None = None

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        tmp.replace(path)  # atomic: a crash mid-write keeps the last good state

    @classmethod
    def load(cls, path: str | Path) -> "RunState":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        data["steps"] = [Step(**s) for s in data["steps"]]
        return cls(**data)
