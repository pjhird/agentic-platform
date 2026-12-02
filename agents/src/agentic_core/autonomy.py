"""Autonomy levels: how much the agent may do before a human must say yes.

- ASSISTED: a human approves every tool call. Use for new agents and sensitive data.
- SEMI_AUTONOMOUS: READ tools run freely; WRITE and EXTERNAL tools need a human.
  The default, and right for most production agents.
- AUTONOMOUS: nothing needs approval. Guardrails (turn and tool-call budgets, the tool list
  itself) bound the run. Use for well-tested, low-risk jobs.

The ``Approver`` is the human-in-the-loop seam. In a CLI it can prompt on stdin; in the API it
records the request so a person can approve it later (see ``PendingApprovals``); in production
it could be a Step Functions task token or a Slack message.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

from agentic_core.tools import Risk, Tool


class AutonomyLevel(StrEnum):
    ASSISTED = "assisted"
    SEMI_AUTONOMOUS = "semi_autonomous"
    AUTONOMOUS = "autonomous"


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class Decision:
    approved: bool
    reason: str = ""


class Approver(Protocol):
    def __call__(self, call: ToolCall, tool: Tool) -> Decision: ...


def needs_approval(level: AutonomyLevel, tool: Tool) -> bool:
    if level is AutonomyLevel.ASSISTED:
        return True
    if level is AutonomyLevel.SEMI_AUTONOMOUS:
        return tool.risk is not Risk.READ
    return False


def approve_all(call: ToolCall, tool: Tool) -> Decision:
    return Decision(True, "auto-approved")


def deny_all(call: ToolCall, tool: Tool) -> Decision:
    return Decision(False, "no approver configured")


def ask_on_console(call: ToolCall, tool: Tool) -> Decision:
    answer = input(f"\nApprove {tool.risk} tool '{call.name}' with {call.arguments}? [y/N] ")
    ok = answer.strip().lower() in {"y", "yes"}
    return Decision(ok, "approved on console" if ok else "declined on console")


@dataclass
class PendingApprovals:
    """Approver for non-interactive runs: declines and remembers what it was asked."""

    requests: list[ToolCall] = field(default_factory=list)

    def __call__(self, call: ToolCall, tool: Tool) -> Decision:
        self.requests.append(call)
        return Decision(False, "awaiting human approval; the request was recorded")


@dataclass(frozen=True)
class Policy:
    level: AutonomyLevel = AutonomyLevel.SEMI_AUTONOMOUS
    approver: Approver = deny_all
    max_turns: int = 20  # model round-trips before the loop stops
    max_tool_calls: int = 50  # total tool executions before the loop stops
