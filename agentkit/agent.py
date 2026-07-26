"""
agent.py — the whole agent loop in ~80 lines.

The loop is deliberately boring: call the model, see if it asked for a tool,
run the tool, feed the result back, repeat. Everything else in this repo
exists to make that loop pluggable (any model client, any tool set).
"""
from __future__ import annotations
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Protocol


class ModelClient(Protocol):
    """Anything that can take a message list + tool schema and return a response."""

    def complete(self, messages: list[dict], tools: list[dict]) -> "ModelResponse":
        ...


@dataclass
class ModelResponse:
    text: str
    tool_calls: list[dict] = field(default_factory=list)   # [{"id","name","input"}]
    stop_reason: str = "end_turn"                          # "end_turn" | "tool_use"


@dataclass
class ToolResult:
    tool_call_id: str
    content: str
    is_error: bool = False


class Tool:
    def __init__(self, name: str, description: str, fn: Callable[..., Any], schema: dict):
        self.name = name
        self.description = description
        self.fn = fn
        self.schema = schema

    def to_api_schema(self) -> dict:
        return {"name": self.name, "description": self.description, "input_schema": self.schema}

    def run(self, **kwargs) -> str:
        try:
            result = self.fn(**kwargs)
            return result if isinstance(result, str) else json.dumps(result)
        except Exception as e:  # tool errors get fed back to the model, not raised
            return f"ERROR: {e}"


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, name: str, description: str, schema: dict):
        def decorator(fn):
            self._tools[name] = Tool(name, description, fn, schema)
            return fn
        return decorator

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def schemas(self) -> list[dict]:
        return [t.to_api_schema() for t in self._tools.values()]


class Agent:
    """
    Wraps a ModelClient + ToolRegistry into a run loop.

    >>> agent = Agent(client=my_client, tools=my_registry)
    >>> reply = agent.run("what's 12 * 7?")
    """

    def __init__(self, client: ModelClient, tools: ToolRegistry, system: str = "", max_turns: int = 8):
        self.client = client
        self.tools = tools
        self.system = system
        self.max_turns = max_turns
        self.history: list[dict] = []

    def run(self, user_message: str, verbose: bool = True) -> str:
        self.history.append({"role": "user", "content": user_message})

        for turn in range(self.max_turns):
            response = self.client.complete(self.history, self.tools.schemas())

            if response.stop_reason != "tool_use":
                self.history.append({"role": "assistant", "content": response.text})
                return response.text

            self.history.append({"role": "assistant", "content": response.text, "tool_calls": response.tool_calls})

            for call in response.tool_calls:
                tool = self.tools.get(call["name"])
                if tool is None:
                    result = f"ERROR: no such tool '{call['name']}'"
                else:
                    if verbose:
                        print(f"  [tool] {call['name']}({call['input']})")
                    result = tool.run(**call["input"])
                self.history.append({"role": "tool_result", "tool_call_id": call["id"], "content": result})

        return "(max turns reached without a final answer)"
