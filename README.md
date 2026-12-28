# Long-Horizon Research Agent

An agent loop built for tasks that run longer than one prompt: it plans,
executes tool calls step by step, checkpoints its state to disk after every
step, stops at a human approval gate before risky actions, and resumes
where it left off after a crash or a pause.

## Problem

Demo agents run in one process and one breath. Real long-horizon work —
research, migrations, multi-hour operations — needs the boring parts:
persistent state, a step budget so a loop cannot burn money forever, an
approval gate before anything irreversible, and logs you can audit after.

## Architecture

```
goal ──> Model.plan() ──> Executor loop ──> ToolRegistry ──> observation
                              │  ▲                              │
                              │  └──── checkpoint (JSON) ◄──────┘
                              ▼
                    risky tool? ──> waiting_approval ──> human approves ──> resume
```

- `agent/state.py` — `RunState` as plain JSON, saved atomically (write to
  temp, rename) after every step.
- `agent/model.py` — the `Model` interface (`plan`, `next_action`) and a
  `ScriptedModel` so tests and the demo run offline. A hosted model client
  implements the same two methods.
- `agent/tools.py` — a registry where each tool declares whether it is
  risky. Demo tools: corpus search, notes, and an external `publish` step
  marked risky.
- `agent/executor.py` — the loop: budget check, approval gate, tool
  execution where failures become observations instead of crashes, one
  structured JSON log line per step.

## Run it

No dependencies beyond Python 3.10+.

```bash
python -m agent.cli                 # runs, then pauses at the publish gate
python -m agent.cli --approve       # approves and resumes from checkpoint
python -m unittest discover -s tests -v
```

## Design decisions

- **Checkpoint after every step, not at the end.** Resume is a normal path,
  exercised by tests, not a recovery feature bolted on later.
- **Risk is declared on the tool**, not judged by the model at runtime. The
  model cannot talk its way past the gate.
- **Budget is steps, enforced by the executor.** The model does not get to
  decide it needs fifty more tries.
- **Tool errors are observations.** A failed call goes into state and the
  next decision sees it, instead of killing the run.
- **Offline by default.** The scripted model keeps the loop honest and
  testable; swapping in a real model changes one class.

## What I would do next

- Real model client with tool-call parsing and retry/backoff on rate limits.
- Persist notes inside `RunState` instead of a tool closure.
- Per-tool timeouts and a wall-clock budget alongside the step budget.
- An approval UI showing the pending action, its args, and the plan so far.
- Replay: re-run a checkpointed trajectory against a new model version and
  diff the decisions.
