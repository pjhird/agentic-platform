from agentic_core.autonomy import AutonomyLevel, PendingApprovals, Policy, approve_all
from agentic_core.examples import demo_tools
from agentic_core.llm import Settings
from agentic_core.loop import run_agent
from fakes import FakeClient, reply, text, tool_use

SETTINGS = Settings()


def run(client, level=AutonomyLevel.SEMI_AUTONOMOUS, approver=approve_all, **policy):
    return run_agent(
        client,
        SETTINGS,
        system="test",
        prompt="hi",
        tools=demo_tools(),
        policy=Policy(level=level, approver=approver, **policy),
    )


def test_plain_answer_completes_in_one_turn():
    result = run(FakeClient(reply(text("hello"))))
    assert (result.status, result.final_text, result.turns) == ("completed", "hello", 1)


def test_read_tool_runs_and_result_is_sent_back():
    client = FakeClient(
        reply(tool_use("t1", "calculate", expression="17*23"), stop="tool_use"),
        reply(text("391")),
    )
    result = run(client, approver=PendingApprovals())  # reads need no approval
    assert result.status == "completed"
    assert result.tool_events[0].output == "391"
    tool_result = client.requests[1]["messages"][-1]["content"][0]
    assert tool_result == {"type": "tool_result", "tool_use_id": "t1", "content": "391"}


def test_semi_autonomous_blocks_writes_without_approval():
    pending = PendingApprovals()
    client = FakeClient(
        reply(tool_use("t1", "save_note", text="x"), stop="tool_use"),
        reply(text("could not save")),
    )
    result = run(client, approver=pending)
    assert not result.tool_events[0].approved
    assert pending.requests[0].name == "save_note"
    assert client.requests[1]["messages"][-1]["content"][0]["is_error"] is True


def test_assisted_asks_even_for_reads():
    pending = PendingApprovals()
    client = FakeClient(reply(tool_use("t1", "current_time"), stop="tool_use"), reply(text("ok")))
    run(client, level=AutonomyLevel.ASSISTED, approver=pending)
    assert [c.name for c in pending.requests] == ["current_time"]


def test_autonomous_runs_writes_without_asking():
    pending = PendingApprovals()
    client = FakeClient(
        reply(tool_use("t1", "save_note", text="x"), stop="tool_use"), reply(text("saved"))
    )
    result = run(client, level=AutonomyLevel.AUTONOMOUS, approver=pending)
    assert result.tool_events[0].approved and not pending.requests


def test_parallel_tool_results_go_back_in_one_message():
    client = FakeClient(
        reply(
            tool_use("a", "calculate", expression="1+1"),
            tool_use("b", "calculate", expression="2+2"),
            stop="tool_use",
        ),
        reply(text("2 and 4")),
    )
    run(client)
    results = client.requests[1]["messages"][-1]["content"]
    assert [r["tool_use_id"] for r in results] == ["a", "b"]


def test_tool_errors_are_reported_to_the_model():
    client = FakeClient(
        reply(tool_use("t1", "calculate", expression="import os"), stop="tool_use"),
        reply(text("sorry")),
    )
    result = run(client)
    assert result.tool_events[0].is_error


def test_unknown_tool_is_an_error_not_a_crash():
    client = FakeClient(reply(tool_use("t1", "nope"), stop="tool_use"), reply(text("ok")))
    assert run(client).tool_events[0].is_error


def test_refusal_stops_the_run():
    assert run(FakeClient(reply(stop="refusal"))).status == "refused"


def test_turn_limit_bounds_the_run():
    loop_forever = [reply(tool_use(f"t{i}", "current_time"), stop="tool_use") for i in range(5)]
    result = run(FakeClient(*loop_forever), max_turns=3)
    assert (result.status, result.turns) == ("turn_limit", 3)


def test_requests_carry_model_effort_and_strict_tools():
    client = FakeClient(reply(text("hi")))
    run(client)
    req = client.requests[0]
    assert req["model"] == "anthropic.claude-opus-5-5"
    assert req["output_config"] == {"effort": "high"}
    assert all(t["strict"] for t in req["tools"])
    assert "fallbacks" not in req  # Bedrock uses client-side middleware instead


def test_claude_api_provider_requests_server_side_fallback():
    from agentic_core.llm import request_defaults

    params = request_defaults(Settings(provider="anthropic", model="claude-opus-5-5"))
    assert params["fallbacks"] == "default"
    assert params["betas"] == ["server-side-fallback-2026-07-01"]
