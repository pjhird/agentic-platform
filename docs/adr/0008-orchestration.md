# 0008. Step Functions for workflows, SQS for buffering, EventBridge for routing

- Status: Accepted
- Date: 2026-12-02

## Context
Autonomous runs need approval steps that can wait for days, conditional logic, retries per error
type, timeouts, multi-agent fan-out, and an audit trail.

## Options
- **SQS only.** Simple and absorbs any burst, but chains of queues become an invisible state
  machine with no history and awkward approvals.
- **Step Functions only.** Visual history, task-token approvals, declarative retries; throttles
  on large bursts of new executions.
- **Both, plus EventBridge** for routing events between agents.

## Decision
We will run each agent run as a Step Functions **Standard** execution (model-turn step, choice on
stop reason, tool steps on Lambda or ECS `.sync`, approval waits via `.waitForTaskToken` with a
timeout that auto-denies, Map over worker sub-workflows). SQS with DLQs goes in front when intake
is bursty or Bedrock quotas need a concurrency cap. EventBridge routes agent events once three or
more consumers exist. The model decides what to do; the state machine enforces whether and how.

## Consequences
- Retries: throttling/5xx retried with backoff and jitter; refusals and bad tool arguments are
  not retried by infrastructure; EXTERNAL tools carry idempotency keys.
- Pass `run_id` between states, never conversation data.
- Cost (~$0.001 per run) is negligible next to tokens.

## Revisit when
A managed agent runtime covers durable execution and approvals with less code.
