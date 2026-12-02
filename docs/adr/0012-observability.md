# 0012. CloudWatch and OpenTelemetry, plus an LLM trace viewer

- Status: Accepted
- Date: 2026-12-02

## Context
We need to see infrastructure health, run outcomes, cost per run and tenant, and agent behaviour
and quality, on a startup budget and without vendor lock-in.

## Options
- **CloudWatch (+ X-Ray).** Native, cheap at small scale, clunky interface.
- **Datadog / New Relic.** Richer and better correlated; hundreds to thousands per month; lock-in
  through proprietary agents.
- **Both.** Double cost and confusion outside a migration.

## Decision
We will use CloudWatch for infrastructure, run-outcome metrics (Embedded Metric Format, low
cardinality: agent, status, stage, tool) and alarms; structured JSON logs with run, tenant and
agent IDs; token usage and estimated cost on every run record; OpenTelemetry spans (GenAI
conventions) exported via ADOT; one LLM trace viewer (Langfuse, Phoenix, or CloudWatch's
generative-AI features) with sampled online evals and user feedback.

## Consequences
- First alarms: DLQ depth, workflow failure rate, Bedrock throttling, refusal spikes, turn-limit
  rate, tool error rate, stale approvals, hourly spend / cost anomaly. Plus AWS Budgets.
- Prompts and outputs contain customer data: log metadata, keep transcripts in S3 with expiry,
  check data terms before sending anything to a third party.

## Revisit when
The team and service count grow enough that correlation in CloudWatch costs real time; switching
is an exporter change thanks to OpenTelemetry.
