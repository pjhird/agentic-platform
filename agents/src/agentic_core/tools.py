"""Tools: plain Python functions the model can call.

A ``Tool`` pairs a JSON schema (what Claude sees) with a function (what we run) and a
``risk`` level, which the autonomy policy uses to decide whether a human must approve the call.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class Risk(StrEnum):
    READ = "read"  # observes the world, no side effects (search, lookups, maths)
    WRITE = "write"  # changes our own state (save a note, update a record)
    EXTERNAL = "external"  # acts outside the system (send email, deploy, spend money)


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_schema: dict[str, Any]
    fn: Callable[..., Any]
    risk: Risk = Risk.READ

    def to_api(self) -> dict[str, Any]:
        # strict=True guarantees the arguments match the schema exactly.
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
            "strict": True,
        }

    def run(self, arguments: dict[str, Any]) -> str:
        result = self.fn(**arguments)
        return result if isinstance(result, str) else json.dumps(result, default=str)


def schema(properties: dict[str, Any], required: Iterable[str] | None = None) -> dict[str, Any]:
    """Build a strict-mode object schema (additionalProperties must be false)."""
    return {
        "type": "object",
        "properties": properties,
        "required": list(required if required is not None else properties),
        "additionalProperties": False,
    }


class ToolRegistry:
    def __init__(self, tools: Iterable[Tool] = ()) -> None:
        self._tools: dict[str, Tool] = {}
        for tool in tools:
            self.add(tool)

    def add(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"duplicate tool name: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def to_api(self) -> list[dict[str, Any]]:
        # Sorted so the tool list is byte-identical across requests (keeps prompt caching warm).
        return [self._tools[name].to_api() for name in sorted(self._tools)]

    def __iter__(self):
        return iter(self._tools.values())

    def __len__(self) -> int:
        return len(self._tools)
