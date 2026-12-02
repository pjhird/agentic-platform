from agentic_core.autonomy import Policy
from agentic_core.examples import demo_tools
from agentic_core.llm import Settings
from agentic_core.patterns.orchestrator import WorkerSpec, run_orchestrator
from agentic_core.patterns.workflow import Step, run_chain
from fakes import FakeClient, reply, text, tool_use


def test_chain_passes_each_output_to_the_next_step():
    client = FakeClient(reply(text("facts")), reply(text("draft")))
    result = run_chain(
        client, Settings(), [Step("extract", "Extract"), Step("draft", "Draft")], "raw input"
    )
    assert result.completed and result.outputs == {"extract": "facts", "draft": "draft"}
    assert "facts" in client.requests[1]["messages"][0]["content"]


def test_gate_stops_the_chain():
    client = FakeClient(reply(text("NO")))
    steps = [Step("check", "Check", gate=lambda out: out == "YES"), Step("never", "x")]
    result = run_chain(client, Settings(), steps, "in")
    assert (result.completed, result.stopped_at) == (False, "check")


def test_orchestrator_delegates_to_a_worker():
    client = FakeClient(
        # lead asks the maths worker
        reply(tool_use("d1", "delegate", worker="maths", task="What is 6*7?"), stop="tool_use"),
        # worker answers directly
        reply(text("42")),
        # lead combines
        reply(text("The answer is 42.")),
    )
    worker = WorkerSpec("maths", "Does arithmetic", "You do maths.", demo_tools(), Policy())
    result, transcript = run_orchestrator(client, Settings(), goal="6*7?", workers=[worker])
    assert result.final_text == "The answer is 42."
    assert transcript[0].final_text == "42"
