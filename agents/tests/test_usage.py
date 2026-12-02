from agentic_core.autonomy import Policy
from agentic_core.examples import demo_tools
from agentic_core.llm import Settings
from agentic_core.loop import run_agent
from agentic_core.usage import Usage
from fakes import FakeClient, reply, text, tool_use, usage


def test_usage_is_summed_across_turns_and_priced():
    client = FakeClient(
        reply(
            tool_use("t1", "calculate", expression="1+1"),
            stop="tool_use",
            usage=usage(1_000, 200, cache_read=4_000, cache_write=500),
        ),
        reply(text("2"), usage=usage(1_500, 100, cache_read=4_000)),
    )
    result = run_agent(
        client, Settings(), system="s", prompt="p", tools=demo_tools(), policy=Policy()
    )
    u = result.usage
    assert (u.input_tokens, u.output_tokens, u.model_calls) == (2_500, 300, 2)
    assert (u.cache_read_tokens, u.cache_write_tokens) == (8_000, 500)
    # Opus 5.5 list prices: 2500*4 + 300*20 + 8000*0.2 + 500*5 = 20,100 per million tokens
    assert result.cost_usd == 0.0201


def test_bedrock_and_claude_api_ids_share_prices():
    u = Usage(input_tokens=1_000_000)
    assert u.cost_usd("anthropic.claude-opus-5-5") == u.cost_usd("claude-opus-5-5") == 4.0


def test_unknown_model_has_no_cost():
    assert Usage(input_tokens=10).cost_usd("some-other-model") is None


def test_price_table_can_be_overridden(monkeypatch):
    monkeypatch.setenv(
        "AGENTIC_PRICES_JSON",
        '{"claude-opus-5-5": {"input": 1, "output": 1, "cache_read": 0, "cache_write": 0}}',
    )
    assert Usage(input_tokens=1_000_000).cost_usd("claude-opus-5-5") == 1.0
