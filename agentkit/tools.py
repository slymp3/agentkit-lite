"""
tools.py — a few starter tools registered on a shared ToolRegistry.
Copy this pattern to add your own: one function + one schema = one tool.
"""
import ast
import operator as op
from .agent import ToolRegistry

registry = ToolRegistry()

_SAFE_OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
             ast.Pow: op.pow, ast.USub: op.neg, ast.Mod: op.mod}


def _safe_eval(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("unsupported expression")


@registry.register(
    name="calculator",
    description="Evaluate a basic arithmetic expression, e.g. '12 * (7 + 1)'.",
    schema={"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]},
)
def calculator(expression: str) -> str:
    tree = ast.parse(expression, mode="eval").body
    return str(_safe_eval(tree))


@registry.register(
    name="read_file",
    description="Read a UTF-8 text file from disk and return its contents.",
    schema={"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
)
def read_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()[:4000]  # keep tool results bounded


@registry.register(
    name="word_count",
    description="Count words, lines, and characters in a string.",
    schema={"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
)
def word_count(text: str) -> dict:
    return {"words": len(text.split()), "lines": text.count("\n") + 1, "chars": len(text)}
