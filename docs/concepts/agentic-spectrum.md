# The agentic spectrum

"Agentic" is not one thing. It is a spectrum of how much control you hand to the model.
Move right only when the task needs it: each step adds cost, latency and ways to fail.

```
single call ──► workflow ──► agent ──► multi-agent
 code decides    code decides   model decides   models decide
 everything      the steps      the steps       who does which steps
```

| Pattern | Who controls the flow | Use when | In this repo |
|---|---|---|---|
| Single call | Your code | Classify, extract, summarise, answer | `client.beta.messages.create(...)` |
| Workflow (prompt chain) | Your code; Claude does each step | The steps can be written down in advance | `patterns/workflow.py` |
| Agent | Claude, in a loop with tools | The next step depends on what was just found | `loop.py` |
| Orchestrator-workers | A lead agent delegates to worker agents | Independent sub-tasks, or too much reading for one context | `patterns/orchestrator.py` |

Other well-known workflow shapes you can build from the same pieces: **routing** (one call
classifies, code picks the handler), **parallelisation** (several calls on parts of the input,
then combine), and **evaluator-optimiser** (one call drafts, another critiques, repeat until a
check passes).

## Should this be an agent?

Say yes only if all four hold:

- **Complexity**: multi-step and hard to specify fully up front.
- **Value**: the outcome is worth more cost and latency than a workflow.
- **Viability**: Claude is good at this kind of task (try it by hand first).
- **Cost of error**: mistakes can be caught and undone (tests, review, approvals, rollback).

## Autonomy levels

Independent of the pattern, decide how much the agent may do without a human.
Implemented in `agents/src/agentic_core/autonomy.py`.

| Level | Approval needed for | Guardrails | Good for |
|---|---|---|---|
| **Assisted** | every tool call | turn/tool budgets | new agents, sensitive data, learning what the agent does |
| **Semi-autonomous** | WRITE and EXTERNAL tools | turn/tool budgets | most production agents |
| **Autonomous** | nothing | budgets, tight tool list, evals, monitoring | well-tested, reversible, low-risk jobs |

The risk level lives on each tool (`Risk.READ / WRITE / EXTERNAL`), so the same agent can be run
at different autonomy levels. Promote an agent up a level only when evals and logs show it is
ready, and record the decision in an ADR.
