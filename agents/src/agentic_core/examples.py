"""Demo tools. Replace with real ones; keep the same shape."""

from __future__ import annotations

import ast
import operator
from datetime import UTC, datetime

from agentic_core.tools import Risk, Tool, ToolRegistry, schema

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("only numbers and + - * / ** are allowed")


def calculate(expression: str) -> str:
    return str(_eval(ast.parse(expression, mode="eval").body))


def current_time() -> str:
    return datetime.now(UTC).isoformat()


NOTES: list[str] = []


def save_note(text: str) -> str:
    NOTES.append(text)
    return f"saved note #{len(NOTES)}"


def demo_tools() -> ToolRegistry:
    return ToolRegistry(
        [
            Tool(
                "calculate",
                "Evaluate an arithmetic expression, e.g. '(2+3)*4'.",
                schema({"expression": {"type": "string"}}),
                calculate,
                Risk.READ,
            ),
            Tool(
                "current_time",
                "Get the current UTC date and time.",
                schema({}),
                current_time,
                Risk.READ,
            ),
            Tool(
                "save_note",
                "Save a short note for the user.",
                schema({"text": {"type": "string"}}),
                save_note,
                Risk.WRITE,
            ),
        ]
    )
