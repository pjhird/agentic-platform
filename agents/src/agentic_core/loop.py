"""The agent loop: call Claude, run the tools it asks for, repeat until it is done.

We own this loop on purpose instead of using a framework: every agentic system in this repo is
built from it, so it is the one piece worth understanding line by line.

    user prompt ─► Claude ─► stop_reason?
                     ▲         ├─ end_turn   → done
                     │         ├─ tool_use   → policy check → run tools → send results ─┐
                     │         ├─ pause_turn → send the turn back to continue           │
                     │         ├─ refusal    → stop, report                             │
                     │         └─ max_tokens → stop, report                             │
                     └─────────────────────────────────────────────────────────────────┘
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from agentic_core.autonomy import Policy, ToolCall, needs_approval
from agentic_core.llm import Settings, request_defaults
from agentic_core.tools import ToolRegistry
from agentic_core.usage import Usage

log = logging.getLogger(__name__)


@dataclass
class ToolEvent:
    call: ToolCall
    approved: bool
    output: str
    is_error: bool = False


@dataclass
class RunResult:
    status: str  # "completed" | "refused" | "max_tokens" | "turn_limit" | "tool_limit"
    final_text: str
    messages: list[dict[str, Any]]
    turns: int
    tool_events: list[ToolEvent] = field(default_factory=list)
    stop_details: Any = None
    usage: Usage = field(default_factory=Usage)
    model: str = ""

    @property
    def cost_usd(self) -> float | None:
        return self.usage.cost_usd(self.model)


def _text_of(content: Any) -> str:
    return "\n".join(b.text for b in content if getattr(b, "type", None) == "text").strip()


def run_agent(
    client: Any,
    settings: Settings,
    *,
    system: str,
    prompt: str | list[dict[str, Any]],
    tools: ToolRegistry,
    policy: Policy | None = None,
) -> RunResult:
    policy = policy or Policy()
    messages: list[dict[str, Any]] = (
        [{"role": "user", "content": prompt}] if isinstance(prompt, str) else list(prompt)
    )
    events: list[ToolEvent] = []
    params = request_defaults(settings)
    tool_params = tools.to_api()
    usage = Usage()

    def finish(status: str, text: str, turns: int, details: Any = None) -> RunResult:
        return RunResult(status, text, messages, turns, events, details, usage, settings.model)

    for turn in range(1, policy.max_turns + 1):
        response = client.beta.messages.create(
            **params,
            system=system,
            messages=messages,
            **({"tools": tool_params} if tool_params else {}),
        )
        usage.add(getattr(response, "usage", None))
        messages.append({"role": "assistant", "content": response.content})
        stop = response.stop_reason
        log.debug("turn %d stop_reason=%s", turn, stop)

        if stop == "pause_turn":  # a server-side tool paused; send the turn back to continue
            continue
        if stop == "refusal":
            details = getattr(response, "stop_details", None)
            return finish("refused", _text_of(response.content), turn, details)
        if stop == "max_tokens":
            return finish("max_tokens", _text_of(response.content), turn)
        if stop != "tool_use":  # end_turn / stop_sequence
            return finish("completed", _text_of(response.content), turn)

        results: list[dict[str, Any]] = []
        for block in (b for b in response.content if b.type == "tool_use"):
            call = ToolCall(block.id, block.name, dict(block.input))
            if len(events) >= policy.max_tool_calls:
                return finish("tool_limit", _text_of(response.content), turn)
            event = _execute(call, tools, policy)
            events.append(event)
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": call.id,
                    "content": event.output,
                    **({"is_error": True} if event.is_error else {}),
                }
            )
        # All results go back in ONE user message (keeps parallel tool use working).
        messages.append({"role": "user", "content": results})

    return finish("turn_limit", "", policy.max_turns)


def _execute(call: ToolCall, tools: ToolRegistry, policy: Policy) -> ToolEvent:
    tool = tools.get(call.name)
    if tool is None:
        return ToolEvent(call, False, f"Unknown tool: {call.name}", is_error=True)
    if needs_approval(policy.level, tool):
        decision = policy.approver(call, tool)
        if not decision.approved:
            return ToolEvent(call, False, f"Not approved: {decision.reason}", is_error=True)
    try:
        return ToolEvent(call, True, tool.run(call.arguments))
    except Exception as exc:  # the model sees the error and can recover
        log.exception("tool %s failed", call.name)
        return ToolEvent(call, True, f"{type(exc).__name__}: {exc}", is_error=True)
