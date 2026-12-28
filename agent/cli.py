import argparse
import logging

from .executor import Executor
from .model import Action, ScriptedModel
from .tools import default_registry

CORPUS = {
    "vector-search": "pgvector adds vector similarity search to Postgres with HNSW indexes.",
    "chunking": "Chunk size trades retrieval precision against context completeness.",
    "evaluation": "A fixed question set catches retrieval regressions after docs change.",
}


def demo_script() -> list[Action]:
    return [
        Action("tool", "search", {"query": "vector search postgres"}, "search sources"),
        Action("tool", "write_note", {"key": "finding", "text": "pgvector HNSW covers our scale"}, "save finding"),
        Action("tool", "publish", {"title": "Vector search findings"}, "publish report"),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(prog="agent", description="Run or resume the research agent demo.")
    parser.add_argument("--checkpoint", default="run-state.json")
    parser.add_argument("--approve", action="store_true", help="approve the pending risky action and resume")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    notes: dict[str, str] = {}
    executor = Executor(ScriptedModel(demo_script()), default_registry(CORPUS, notes), args.checkpoint)
    if args.approve:
        state = executor.resume(approve_pending=True)
    else:
        state = executor.start("Research vector search options for support docs")
    print(f"status: {state.status}")
    for step in state.steps:
        print(f"  [{step.status}] {step.tool}: {step.observation}")
    if state.status == "waiting_approval":
        print("Paused at the approval gate. Re-run with --approve to publish.")


if __name__ == "__main__":
    main()
