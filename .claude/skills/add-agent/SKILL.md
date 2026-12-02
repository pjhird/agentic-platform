---
name: add-agent
description: Design and add a new agent or workflow (system prompt, tools, autonomy level, pattern) and expose it through the API. Use when building a new agentic capability.
---

# Add an agent

1. **Pick the simplest pattern** (see `docs/concepts/agentic-spectrum.md`):
   - Steps known in advance → `patterns/workflow.py` (`run_chain`, add `gate`s for checks)
   - Steps depend on what is found → `loop.py` (`run_agent`)
   - Independent sub-tasks or too much reading for one context → `patterns/orchestrator.py`
2. **Pick the autonomy level** (`docs/concepts/agentic-spectrum.md#autonomy-levels`). Start at
   `ASSISTED` or `SEMI_AUTONOMOUS`; move to `AUTONOMOUS` only with evals and tight budgets.
3. Create `agents/src/agentic_core/<agent_name>.py` with:
   - `SYSTEM_PROMPT`: role, goal, what good output looks like, what to do when unsure.
     Keep it stable (no timestamps) so prompt caching works.
   - `def tools() -> ToolRegistry` (use the add-tool skill for new tools)
   - `def run(client, settings, prompt, approver) -> RunResult` calling `run_agent` with a
     `Policy(level=..., approver=..., max_turns=..., max_tool_calls=...)`.
4. Tests in `agents/tests/test_<agent_name>.py` using `FakeClient`: the happy path, an approval
   denial, a tool error, and the turn limit.
5. Expose it: add a route in `apps/api/src/agentic_api/main.py` (or an `agent` field on
   `RunRequest`), with an API test.
6. If the agent makes a significant design choice (new pattern, autonomous level, new AWS
   service), write an ADR (write-adr skill).
7. Run the verify skill.
