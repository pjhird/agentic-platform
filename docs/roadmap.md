# Roadmap

Phased per [ARCHITECTURE.md](../ARCHITECTURE.md); the why is in [VISION.md](../VISION.md). Each item is about one session; use the named skill.

## Phase 0: foundation ✅
- [x] Agent loop, tools with risk levels, three autonomy levels, workflow + orchestrator patterns
- [x] FastAPI on Lambda (container image), React front end, DynamoDB runs table
- [x] CDK: `DataStack` + `ApiStack`, cdk-nag in synth and tests, recommended feature flags
- [x] Token usage and estimated cost recorded on every run
- [x] CI (lint, tests, synth, image build, web build) and OIDC deploy workflow
- [x] ADRs 0001–0014

## Phase 1: first real workflow (durable, observable, approvable runs)
- [ ] First deploy to `dev` (`docs/runbooks/deploy.md`); one AWS account per stage
- [ ] Pin Bedrock IAM to exact model / inference-profile ARNs; remove the IAM5 acknowledgement
      in `api_stack.py` (add-aws-resource)
- [ ] Refactor `loop.py` into `step(state) -> state` with state in DynamoDB (ADR 0006)
- [ ] Single-table layout: META / TURN / TOOL / APPROVAL items, conditional writes (ADR 0007)
- [ ] Step Functions Standard run workflow with task-token approvals and per-error retries;
      `POST /runs/{id}/approvals/{tool_use_id}` and `/cancel` (ADR 0008)
- [ ] Powertools Logger + Metrics, the 8 alarms, AWS Budgets (ADR 0012)
- [ ] `cdk diff` posted on pull requests via a read-only OIDC role (ADR 0013)
- [ ] `RecordingClient` / `ReplayClient`, `pytest -m aws`, Compose with DynamoDB Local (ADR 0014)
- [ ] First domain agent at `ASSISTED` level, with its first eval set (add-agent, add-tool)

## Phase 2: first users (safe for outside callers)
- [ ] API Gateway (REST) + Cognito + WAF + usage plans; asynchronous `POST /v1/runs` (202) with
      idempotency keys; per-tenant budgets; retire the function URL in prod (ADR 0011)
- [ ] GitHub App, webhook Lambda, `CodeHost`, read-only code-review agent with structured output,
      check runs and reviews posted by the workflow (ADR 0009)
- [ ] Secrets Manager for the GitHub App with a rotation runbook; gitleaks in CI (ADR 0010)
- [ ] Backups copied to us-west-2; rehearsed rebuild in another region (ADR 0005)
- [ ] OpenTelemetry via ADOT, an LLM trace viewer, sampled online evals, feedback in the web app

## Phase 3: scale
- [ ] SQS intake with DLQ and concurrency cap; EventBridge routing for agent events
- [ ] Fargate worker task for code review (clone, lint, test in isolation)
- [ ] Worker sub-workflows (Map) replacing the in-process `delegate` tool
- [ ] Semantic memory behind `MemoryStore` (Aurora + pgvector or a managed service; new ADR)
- [ ] Live run streaming to the web app; CloudFront + S3 hosting

## Phase 4: when demanded
- [ ] Warm standby or an EU cell; Datadog/New Relic; additional code hosts
