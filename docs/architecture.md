# Architecture

The foundation for running autonomous AI agents (code review, data processing, deployments,
task orchestration) on AWS.

**Guiding principle:** choose the simplest managed service that is production-grade, get the
expensive-to-change parts (data model, interfaces, security) right from day one, and defer the
rest until a real need appears.

## Decisions at a glance

| # | Decision | Choice | Revisit when | ADR |
|---|---|---|---|---|
| 1 | Region | Single region (us-east-1), built so a second region is a config change | A customer needs a short recovery time, EU data residency, or quota ceilings | [0005](adr/0005-single-region-multi-region-ready.md) |
| 2 | Compute | Lambda for short steps, Fargate for heavy or untrusted jobs | AgentCore Runtime or Lambda durable functions prove simpler | [0006](adr/0006-hybrid-compute.md) |
| 3 | State and memory | DynamoDB + S3 now; Aurora PostgreSQL + pgvector later | Agents need recall by meaning, or SQL reporting | [0007](adr/0007-state-and-memory.md) |
| 4 | Orchestration | Step Functions for workflows; SQS for buffering; EventBridge for routing (later) | SQS on bursty intake or quota pressure; EventBridge with 3+ consumers | [0008](adr/0008-orchestration.md) |
| 5 | Code host | GitHub only, as a GitHub App, behind a `CodeHost` interface | A paying customer needs another host | [0009](adr/0009-github-app-integration.md) |
| 6 | Secrets | IAM roles first; Secrets Manager for real secrets; Parameter Store for config | Thousands of per-tenant tokens | [0010](adr/0010-secrets.md) |
| 7 | External API | Thin asynchronous REST API (202 + polling/callbacks) over an event-driven core | The web app needs live streaming | [0011](adr/0011-external-api.md) |
| 8 | Monitoring | CloudWatch + OpenTelemetry + one LLM trace viewer | The team grows enough for Datadog or New Relic | [0012](adr/0012-observability.md) |
| 9 | Infrastructure as code | AWS CDK in Python (CloudFormation underneath) | Truly multi-cloud, or a Terraform-first platform team | [0013](adr/0013-cdk-python.md) |
| 10 | Local development | Layers: local Python → personal AWS sandbox stacks → CI | Rarely | [0014](adr/0014-local-development.md) |

## Target architecture

```mermaid
flowchart LR
  gh[GitHub webhooks] --> edge
  users[People: Cognito] --> edge
  systems[Systems: OAuth clients] --> edge
  edge[API Gateway<br/>WAF, quotas] --> api[API Lambda]
  api --> bus[EventBridge / SQS<br/>DLQ, concurrency cap]
  bus --> sfn[Step Functions<br/>one execution per run]
  sfn --> turn[Model turn: Lambda]
  turn --> bedrock[Amazon Bedrock: Claude]
  sfn --> tools[Tool steps: Lambda or Fargate]
  sfn --> approve[Approval wait: task token]
  sfn --> workers[Worker sub-workflows: Map]
  turn --> ddb[(DynamoDB: runs, turns, approvals)]
  turn --> s3[(S3: transcripts, artifacts)]
  tools --> secrets[Secrets Manager]
```

Observability: CloudWatch + OpenTelemetry (ADOT → X-Ray), an LLM trace viewer, AWS Budgets.
Delivery: CDK (Python), deployed by GitHub Actions with OIDC.

## What exists today

| Piece | Status |
|---|---|
| Agent loop, tools with risk levels, three autonomy levels, workflow + orchestrator patterns | ✅ `agents/` |
| Token usage and estimated cost on every run | ✅ `agentic_core/usage.py`, returned by the API |
| FastAPI on Lambda (container image), synchronous `/runs` | ✅ `apps/api/` |
| React front end | ✅ `apps/web/` |
| `DataStack` (runs table, protected in prod) + `ApiStack` (Lambda, IAM function URL) | ✅ `infra/` |
| cdk-nag AWS Solutions rules on every synth and in tests | ✅ |
| CI: lint, tests, `cdk synth`, Lambda image build, web build; OIDC deploy workflow | ✅ `.github/workflows/` |
| Everything else in the diagram | Planned: see [roadmap](roadmap.md) |

## Non-negotiables, even at startup speed

1. **Approvals and limits are enforced by infrastructure, not by the model.** The model decides
   *what* to do; workflows decide *whether and how*.
2. **Secrets never enter the model's context.** Tools fetch their own credentials.
3. **Every write is keyed by tenant and safe to retry** (idempotency keys on EXTERNAL tools).
4. **Interfaces at the seams:** model provider (`Settings`), `RunStore`, `MemoryStore`,
   `CodeHost`, OpenTelemetry.
5. **Cost is measured per run from day one.**
