"""Workflow pattern: code decides the steps, Claude does each step.

Use this when you can write the steps down in advance (extract → check → draft → review).
It is cheaper, faster and easier to test than an agent; reach for an agent only when the steps
genuinely depend on what is found along the way.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from agentic_core.llm import Settings, request_defaults


@dataclass(frozen=True)
class Step:
    name: str
    instructions: str  # what this step should do with the previous step's output
    # Optional gate: return False to stop the chain (a cheap code check between LLM calls).
    gate: Callable[[str], bool] | None = None


@dataclass
class WorkflowResult:
    completed: bool
    outputs: dict[str, str]
    stopped_at: str | None = None


def run_chain(
    client: Any,
    settings: Settings,
    steps: list[Step],
    initial_input: str,
    system: str = "You are one step in a pipeline. Return only this step's output.",
) -> WorkflowResult:
    outputs: dict[str, str] = {}
    current = initial_input
    for step in steps:
        response = client.beta.messages.create(
            **request_defaults(settings),
            system=system,
            messages=[
                {
                    "role": "user",
                    "content": f"<input>\n{current}\n</input>\n\n{step.instructions}",
                }
            ],
        )
        if response.stop_reason == "refusal":
            return WorkflowResult(False, outputs, stopped_at=step.name)
        current = "\n".join(b.text for b in response.content if b.type == "text").strip()
        outputs[step.name] = current
        if step.gate is not None and not step.gate(current):
            return WorkflowResult(False, outputs, stopped_at=step.name)
    return WorkflowResult(True, outputs)
