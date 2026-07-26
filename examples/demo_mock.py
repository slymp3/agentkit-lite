"""
Runs the full agent loop with a scripted (fake) model, so you can see the
tool-call → tool-result → final-answer cycle work with zero setup.

    python examples/demo_mock.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agentkit import Agent, MockClient, ModelResponse
from agentkit.tools import registry

# Scripted "model" behavior: first turn asks for the calculator tool,
# second turn reads the tool result and answers.
script = [
    ModelResponse(
        text="",
        tool_calls=[{"id": "call_1", "name": "calculator", "input": {"expression": "12 * (7 + 1)"}}],
        stop_reason="tool_use",
    ),
    ModelResponse(
        text="12 * (7 + 1) = 96.",
        stop_reason="end_turn",
    ),
]

agent = Agent(client=MockClient(script), tools=registry, system="You are a helpful assistant with tools.")
answer = agent.run("What's 12 * (7 + 1)?")
print("\nfinal answer:", answer)
