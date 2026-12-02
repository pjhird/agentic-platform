# Guardrails and evals

## Guardrails (built in)

| Guardrail | Where |
|---|---|
| Tool risk levels + autonomy policy (human approval) | `tools.py`, `autonomy.py` |
| Turn and tool-call budgets | `Policy.max_turns`, `Policy.max_tool_calls` |
| Strict tool schemas | `Tool.to_api()` |
| Tool errors returned to the model, never crash the run | `loop._execute` |
| Refusal handling and fallback | `llm.py`, `loop.py` |
| Least-privilege IAM, IAM-authenticated API | `infra/` |

## Guardrails (to add as the app grows)

- Allow-lists inside tools (which tables, which domains, which recipients).
- Spend limits per run and per user; CloudWatch alarms on cost and error rate.
- Amazon Bedrock Guardrails for content filtering and PII redaction, if needed.
- Treat tool output (web pages, emails, documents) as untrusted data: it can contain
  prompt-injection attempts. Never let it widen the agent's permissions.
- Audit log of every tool call and approval (the run record in DynamoDB is the start).

## Evals

An agent is only as good as your evidence that it works. For each agent:

1. Collect 20–50 realistic inputs, including hard and adversarial ones.
2. Decide how to grade each: exact checks in code where possible, a rubric graded by a
   model where not.
3. Run the set before every prompt, tool or model change, and compare scores.
4. Promote autonomy levels based on eval results, not impressions.

Put eval sets in `agents/evals/<agent_name>/` when you create the first one (see roadmap).
