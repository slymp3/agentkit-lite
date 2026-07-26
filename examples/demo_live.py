"""
Same agent, real model. Requires:

    pip install anthropic
    export ANTHROPIC_API_KEY=sk-...

    python examples/demo_live.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agentkit import Agent, AnthropicClient
from agentkit.tools import registry

agent = Agent(
    client=AnthropicClient(system="You are a helpful assistant with tools. Use them when needed."),
    tools=registry,
)
answer = agent.run("Read the README.md in this repo and tell me, in one sentence, what this project does.")
print("\nfinal answer:", answer)
