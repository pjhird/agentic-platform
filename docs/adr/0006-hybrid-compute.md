# 0006. Hybrid compute: Lambda for steps, Fargate for heavy jobs

- Status: Accepted
- Date: 2026-12-02

## Context
Agents run code review, data processing and deployments. Agents mostly wait on the model, so
compute is around 1% of a run's cost; tokens are the rest. Some work needs real toolchains, large
disks, long runtimes, or isolation from untrusted code.

## Options
- **Lambda only.** Instant, scales with no work, near-free; 15-minute and 10 GB limits; warm
  containers are shared between invocations.
- **Fargate only.** No limits, a clean container per job; slower start-up, more to operate.
- **Hybrid under Step Functions.** Each step uses the right compute.

## Decision
We will use Lambda for the API, model turns, light tools and chunked data processing; Fargate for
code review (git, toolchains, untrusted code in a fresh task per job) and anything too long or
heavy for Lambda; and Step Functions around autonomous runs. Deployments: the agent plans, the
existing CI/CD pipeline executes after a human approves. One model turn is one durable step:
`step(state) -> state`, so the same code runs in the CLI, Lambda, Fargate, or a managed runtime.

## Consequences
- Refactor `loop.py` into a pure per-turn step with state persisted in DynamoDB.
- Pass `run_id` between steps (Step Functions payload limit is 256 KB).

## Revisit when
Bedrock AgentCore Runtime or Lambda durable functions would replace our own state machine with
less code; evaluate in a new ADR.
