"""Orchestrator-workers pattern: a lead agent splits the job and hands pieces to workers.

The lead gets one extra tool, ``delegate``, which starts a fresh worker agent with its own
context and tools and returns the worker's final answer. Workers keep the lead's context small:
the lead sees summaries, not every page the workers read.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agentic_core.autonomy import Policy
from agentic_core.llm import Settings
from agentic_core.loop import RunResult, run_agent
from agentic_core.tools import Risk, Tool, ToolRegistry, schema


@dataclass(frozen=True)
class WorkerSpec:
    name: str
    description: str  # shown to the lead so it knows when to use this worker
    system: str
    tools: ToolRegistry
    policy: Policy


def make_delegate_tool(
    client: Any, settings: Settings, workers: dict[str, WorkerSpec], transcript: list[RunResult]
) -> Tool:
    roster = "\n".join(f"- {w.name}: {w.description}" for w in workers.values())

    def delegate(worker: str, task: str) -> str:
        spec = workers.get(worker)
        if spec is None:
            return f"No worker named {worker!r}. Available: {', '.join(workers)}"
        result = run_agent(
            client, settings, system=spec.system, prompt=task, tools=spec.tools, policy=spec.policy
        )
        transcript.append(result)
        return f"[{result.status}] {result.final_text}"

    return Tool(
        name="delegate",
        description=(
            "Hand a self-contained sub-task to a specialist worker and get its answer back. "
            "Write the task so the worker needs no other context.\nWorkers:\n" + roster
        ),
        input_schema=schema(
            {
                "worker": {"type": "string", "enum": sorted(workers)},
                "task": {"type": "string", "description": "Complete instructions for the worker"},
            }
        ),
        fn=delegate,
        risk=Risk.READ,  # the workers' own policies govern what they may do
    )


def run_orchestrator(
    client: Any,
    settings: Settings,
    *,
    goal: str,
    workers: list[WorkerSpec],
    policy: Policy | None = None,
    lead_tools: ToolRegistry | None = None,
) -> tuple[RunResult, list[RunResult]]:
    transcript: list[RunResult] = []
    tools = ToolRegistry(lead_tools or [])
    tools.add(make_delegate_tool(client, settings, {w.name: w for w in workers}, transcript))
    system = (
        "You lead a small team. Break the goal into sub-tasks, delegate each to the best "
        "worker (independent sub-tasks can be delegated in parallel), then combine their "
        "answers into one final result. Do simple things yourself."
    )
    result = run_agent(client, settings, system=system, prompt=goal, tools=tools, policy=policy)
    return result, transcript
