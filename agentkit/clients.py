"""
clients.py — two ModelClient implementations.

MockClient: scripted responses, zero dependencies, zero API key. Exists so
`examples/demo_mock.py` proves the agent loop actually works without
anyone needing credentials just to try the repo.

AnthropicClient: thin wrapper around the real API for actual use.
Requires `pip install anthropic` and an ANTHROPIC_API_KEY.
"""
from __future__ import annotations
import json
from .agent import ModelResponse


class MockClient:
    """Replays a fixed script of responses — one per call to `.complete()`."""

    def __init__(self, script: list[ModelResponse]):
        self._script = list(script)
        self._i = 0

    def complete(self, messages, tools) -> ModelResponse:
        if self._i >= len(self._script):
            return ModelResponse(text="(mock script exhausted)", stop_reason="end_turn")
        response = self._script[self._i]
        self._i += 1
        return response


class AnthropicClient:
    """Real client. Import lazily so the rest of the package has zero hard deps."""

    def __init__(self, model: str = "claude-sonnet-4-6", system: str = "", max_tokens: int = 1024):
        import anthropic  # pip install anthropic
        self._client = anthropic.Anthropic()
        self.model = model
        self.system = system
        self.max_tokens = max_tokens

    def complete(self, messages, tools) -> ModelResponse:
        api_messages = self._to_api_messages(messages)
        resp = self._client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=self.system,
            messages=api_messages,
            tools=tools,
        )
        text_parts, tool_calls = [], []
        for block in resp.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                tool_calls.append({"id": block.id, "name": block.name, "input": block.input})
        return ModelResponse(
            text="\n".join(text_parts),
            tool_calls=tool_calls,
            stop_reason="tool_use" if tool_calls else "end_turn",
        )

    @staticmethod
    def _to_api_messages(messages: list[dict]) -> list[dict]:
        """Translate agentkit's internal history into Anthropic's message format."""
        out = []
        for m in messages:
            if m["role"] == "user":
                out.append({"role": "user", "content": m["content"]})
            elif m["role"] == "assistant":
                content = [{"type": "text", "text": m["content"]}] if m["content"] else []
                for call in m.get("tool_calls", []):
                    content.append({"type": "tool_use", "id": call["id"], "name": call["name"], "input": call["input"]})
                out.append({"role": "assistant", "content": content})
            elif m["role"] == "tool_result":
                out.append({"role": "user", "content": [
                    {"type": "tool_result", "tool_use_id": m["tool_call_id"], "content": m["content"]}
                ]})
        return out
