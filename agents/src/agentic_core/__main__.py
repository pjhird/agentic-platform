"""Try the agent from a terminal:

uv run python -m agentic_core "What is 17 * 23? Save the answer as a note."
uv run python -m agentic_core --level autonomous "..."
"""

from __future__ import annotations

import argparse

from agentic_core.autonomy import AutonomyLevel, Policy, ask_on_console
from agentic_core.examples import demo_tools
from agentic_core.llm import Settings, make_client
from agentic_core.loop import run_agent


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the demo agent once.")
    parser.add_argument("prompt")
    parser.add_argument(
        "--level",
        choices=[lvl.value for lvl in AutonomyLevel],
        default=AutonomyLevel.SEMI_AUTONOMOUS.value,
    )
    args = parser.parse_args()

    settings = Settings.from_env()
    result = run_agent(
        make_client(settings),
        settings,
        system="You are a helpful assistant. Use tools when they help.",
        prompt=args.prompt,
        tools=demo_tools(),
        policy=Policy(level=AutonomyLevel(args.level), approver=ask_on_console),
    )
    for event in result.tool_events:
        print(f"  tool {event.call.name}({event.call.arguments}) -> {event.output}")
    print(f"\n[{result.status} after {result.turns} turn(s)]\n{result.final_text}")


if __name__ == "__main__":
    main()
