from dataclasses import dataclass
from typing import Callable


@dataclass
class Tool:
    name: str
    description: str
    run: Callable[[dict], str]
    risky: bool = False  # risky tools stop at the human approval gate


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"duplicate tool: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise KeyError(f"unknown tool: {name}")
        return self._tools[name]

    def describe(self) -> list[dict]:
        return [
            {"name": t.name, "description": t.description, "risky": t.risky}
            for t in self._tools.values()
        ]


def default_registry(corpus: dict[str, str], notes: dict[str, str]) -> ToolRegistry:
    """Offline research tools over an in-memory corpus and a notes dict."""
    registry = ToolRegistry()

    def search(args: dict) -> str:
        query = args["query"].lower()
        hits = [f"{name}: {text[:160]}" for name, text in corpus.items()
                if any(word in text.lower() for word in query.split())]
        return "\n".join(hits) if hits else "no matches"

    def read_note(args: dict) -> str:
        return notes.get(args["key"], "no such note")

    def write_note(args: dict) -> str:
        notes[args["key"]] = args["text"]
        return f"saved note {args['key']}"

    def publish(args: dict) -> str:
        return f"published: {args['title']}"

    registry.register(Tool("search", "Search the document corpus", search))
    registry.register(Tool("read_note", "Read a saved note", read_note))
    registry.register(Tool("write_note", "Save a note for later steps", write_note))
    registry.register(Tool("publish", "Publish the final report externally", publish, risky=True))
    return registry
