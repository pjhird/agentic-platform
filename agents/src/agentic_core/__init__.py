"""agentic_core: the agent core.

- ``llm``       which Claude endpoint/model to call (Bedrock or Claude API)
- ``tools``     Python functions Claude can call, with a risk level
- ``autonomy``  autonomy levels and the human-approval seam
- ``loop``      the agent loop
- ``patterns``  workflow (chain) and orchestrator-workers
- ``examples``  demo tools used by the API and the tests
"""

from agentic_core.autonomy import AutonomyLevel, Decision, Policy, ToolCall
from agentic_core.llm import Settings, make_client
from agentic_core.loop import RunResult, run_agent
from agentic_core.tools import Risk, Tool, ToolRegistry, schema

__all__ = [
    "AutonomyLevel",
    "Decision",
    "Policy",
    "ToolCall",
    "Settings",
    "make_client",
    "RunResult",
    "run_agent",
    "Risk",
    "Tool",
    "ToolRegistry",
    "schema",
]
