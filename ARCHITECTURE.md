# Foundation Architecture for an Agentic Platform on AWS

The principle behind all ten choices: **pick the simplest managed service that's production-grade, keep the parts that would be expensive to change (data model, interfaces, security) right from day one, and defer everything else until a real need appears.**

## Decisions at a Glance

| # | Decision | Choice | Revisit When | ADR |
|---|---|---|---|---|
| 1 | Region | **Single region, us-east-1**, built so a second region is a config change | A customer requires short recovery time, EU data residency, or quota ceilings | [0005](docs/adr/0005-single-region-multi-region-ready.md) |
| 2 | Compute | **Hybrid: Lambda for short steps, Fargate for heavy or untrusted jobs** | Bedrock AgentCore Runtime or Lambda durable functions prove simpler | [0006](docs/adr/0006-hybrid-compute.md) |
| 3 | State | **DynamoDB + S3 now; Aurora PostgreSQL + pgvector later** | Agents need to recall facts by meaning, or you need SQL reporting | [0007](docs/adr/0007-state-and-memory.md) |
| 4 | Orchestration | **Step Functions for workflows; SQS for buffering; EventBridge for routing** | SQS when intake is bursty or quotas bite; EventBridge with 3+ consumers | [0008](docs/adr/0008-orchestration.md) |
| 5 | Code Host | **GitHub only, as a GitHub App**, behind a `CodeHost` interface | A paying customer needs GitLab or Bitbucket | [0009](docs/adr/0009-github-app-integration.md) |
| 6 | Secrets | **IAM roles first; Secrets Manager for real secrets; Parameter Store for config** | Thousands of per-tenant tokens (move to KMS-encrypted DynamoDB) | [0010](docs/adr/0010-secrets.md) |
| 7 | External API | **Thin asynchronous REST API (202 + polling or callbacks)** over event-driven core | The web app needs live streaming (add WebSockets or AppSync) | [0011](docs/adr/0011-external-api.md) |
| 8 | Monitoring | **CloudWatch + OpenTelemetry + one LLM trace viewer** | The team grows enough to justify Datadog or New Relic | [0012](docs/adr/0012-observability.md) |
| 9 | IaC | **AWS CDK in Python** (CloudFormation underneath) | Truly multi-cloud, or a Terraform-first platform team | [0013](docs/adr/0013-cdk-python.md) |
| 10 | Local Dev | **Layers: local Python → personal AWS sandbox stacks → CI**; no full local emulation | Rarely: these layers scale to a team | [0014](docs/adr/0014-local-development.md) |

---

## The Reasoning, Decision by Decision

### 1. Region: Single Region, Ready for More

**Trade-off:** One region is fast to build and costs one copy of everything. Multi-region roughly doubles infrastructure and engineering effort.

**Why:** Serverless services already spread across several data centres in a region. Latency barely matters when each model call takes seconds. us-east-1 usually has the broadest Bedrock model access and highest quotas.

**Do now:**
- Bedrock cross-region inference where your model supports it
- DynamoDB global-table format (`TableV2`)
- Region read from configuration
- UUID run IDs

**Before your first customer:**
- Backups copied to us-west-2
- Practised rebuild procedure

---

### 2. Compute: Lambda Plus Fargate, Under Step Functions

**Trade-off:** Lambda is instant, scales with no work, nearly free to run, but has 15-minute and 10 GB ceiling. Fargate has no limits and gives each job a clean container, but starts more slowly and takes more ops work.

**Why:** Agents spend most time waiting on the model, so compute is ~1% of each run's cost (model tokens are ~99%). Choose by workload shape:

- **Lambda:** API, model turns, light tools, data processing in chunks
- **Fargate:** Code review (git, toolchains, untrusted code in a fresh container per job)
- **Deployments:** Agent plans; your existing CI/CD pipeline executes after human approval

**Key design rule:** **One model turn is one durable step.** Then the same code runs in CLI, Lambda, Fargate, or AgentCore.

---

### 3. State: DynamoDB and S3 Now, Postgres When Memory Needs It

**Trade-off:** DynamoDB is serverless, fits Lambda natively, costs nothing idle, but only answers queries you design for. Postgres offers any query, joins, vectors, but needs connection management, VPC, upkeep.

**Why:** Run state, conversation turns, approvals, audit trail are all lookups by known key — DynamoDB's sweet spot. Use one table with conditional writes so approvals apply exactly once. Put large payloads in S3.

**Later:** Semantic memory goes behind a `MemoryStore` interface, backed by Aurora + pgvector or managed service.

**Rules:**
- Memory writes require approval
- Every memory records its source
- Memory is scoped per tenant
- Text fetched from outside never writes to memory directly
- Learned procedures live in git, reviewed and tested

---

### 4. Orchestration: Step Functions First, SQS Where It Earns Its Place

**Trade-off:** SQS is simple and absorbs any burst, but chains of queues become an invisible state machine. Step Functions has a learning curve, but gives approvals, retries, branching, and audit trail.

**Why:** Autonomous agents need **approvals that can wait for days** (task tokens), **retries per error type**, and **audit trail**. Use Standard workflows. Add SQS in front once intake is bursty or you need to cap Bedrock calls under quota. Pass `run_id` between steps, not data.

**Principle:** The model decides *what* to do; the workflow decides *whether and how*. A misled model can't skip an approval that lives in infrastructure.

---

### 5. Code Host: GitHub

**Trade-off:** CodeCommit was closed to new customers in 2024 and has a far smaller ecosystem. Supporting two hosts doubles every integration.

**How:**
- A **GitHub App** with narrow permissions and installation tokens that expire after an hour
- Webhooks verified by signature, with duplicates dropped
- Each commit reviewed only once
- Review agent has **read-only tools** and returns structured findings
- **Your code posts** check run and review; agent never approves or merges

**Check first:** For PR review alone, Claude Code in GitHub Actions may cover it with no infrastructure.

---

### 6. Secrets: Get Rid of Most of Them

**Trade-off:** Secrets Manager offers rotation, replication, resource policies for ~$0.40/secret/month. Parameter Store is free but no rotation.

**Why:**
- AWS access, Bedrock, CI need **no stored secrets** (IAM roles and GitHub OIDC)
- Few real ones (GitHub App key, third-party keys) go in Secrets Manager, read with cache
- Configuration that isn't secret goes in Parameter Store

**Agent rule:** **Secrets never enter the model's context.** Tools fetch their own credentials, and outputs are cleaned before they reach the model.

---

### 7. External API: REST at the Edge, Events at the Core

**Trade-off:** Webhooks only is simple but too narrow: approvals, status queries, manual triggers need an API. REST API adds attack surface, which proper controls cover.

**How:**
- `POST /v1/runs` returns **202** with idempotency keys, plus status and approval endpoints
- API Gateway (REST type) with Cognito for people and OAuth client credentials for machines, plus WAF and per-client quotas
- Each client has autonomy ceiling; **only people can approve**
- Per-tenant cost budgets guard against denial of wallet

**Skip GraphQL** unless front end needs flexible queries and subscriptions.

---

### 8. Monitoring: Native, Plus LLM-Aware

**Trade-off:** CloudWatch is cheap and built in but clunky. Third-party tools are richer but cost hundreds to thousands/month and lock you in.

**Why:** You need four layers:
1. Infrastructure health
2. Run outcomes
3. **Cost per run and tenant**
4. **Behaviour and quality** (traces + sampled evals)

CloudWatch covers the first three. Add one LLM trace viewer (Langfuse, Phoenix, CloudWatch GenAI) for the fourth.

**Avoid lock-in:** Instrument with **OpenTelemetry**, so moving vendors means changing an exporter.

**Do first:**
- Record token usage and cost on every run
- Set eight alarms: DLQ depth, workflow failures, throttling, refusal spikes, turn-limit rate, tool errors, stale approvals, spend
- AWS Budgets

---

### 9. Infrastructure as Code: CDK in Python

**Trade-off:** Terraform has the best previews and many non-AWS providers, but portability is illusory for AWS-shaped platform. Raw CloudFormation is verbose. CDK generates CloudFormation from real code, with least-privilege grants, workflows in code, asset building, template tests.

**Why:** One language across agents, API, infrastructure is a real speed gain solo. Real portability comes from application interfaces, not IaC tool.

**Practices:**
- Stateful and stateless resources in separate stacks
- One AWS account per stage
- cdk-nag rules in tests
- `cdk diff` posted on pull requests
- `cdk.context.json` committed
- Feature flags reviewed

---

### 10. Local Development: Layers, Not Emulation

**Trade-off:** Full Docker Compose stack can't emulate Bedrock and drifts from AWS. SAM covers single functions only. Deploying to shared stack is slow and risky.

**How:**
1. **Local Python** for logic and prompts: fake-client tests, CLI runs against real Bedrock, recorded responses replayed as tests
2. **Personal `dev-$USER` stacks** with `cdk watch --hotswap` for IAM, events, workflows
3. **`docker build` in CI** for packaging
4. **CI → dev → prod** via OIDC

---

## Reference Architecture

```
GitHub ─webhook─┐                 ┌─────────── Cognito (people) / OAuth clients (systems)
Slack / cron ───┤                 ▼
                ├──► API Gateway (REST, WAF, quotas) ──► API Lambda ──► EventBridge / SQS (DLQ, concurrency cap)
                                                                              │
                                     Step Functions (Standard): one execution per run
                                       ├─ ModelTurn  (Lambda) ──► Bedrock (Claude, cross-region inference)
                                       ├─ Tool step  (Lambda │ Fargate for heavy or untrusted jobs)
                                       ├─ Approval   (task token: waits for a person)
                                       └─ Workers    (Map over sub-workflows)
                                                      │
              DynamoDB (runs, turns, approvals) · S3 (transcripts, artifacts) · Secrets Manager (GitHub App)
              CloudWatch + OpenTelemetry → X-Ray · LLM trace viewer · Budgets and alarms
                                    all defined in CDK (Python), deployed by GitHub Actions with OIDC
```

---

## Phased Roadmap

| Phase | Build | Goal |
|---|---|---|
| **0: Now** | Agent loop with three autonomy levels; FastAPI on Lambda; DynamoDB; CDK; CI; OIDC deploy workflow | Learn, iterate on agents locally |
| **1: First Real Workflow** | Per-turn `step(state)`; single-table design; Step Functions with approvals; token and cost tracking; alarms and budgets; image build in CI; cdk-nag | Durable, observable, approvable runs |
| **2: First Users** | API Gateway + Cognito, async `/v1/runs`, per-tenant budgets; GitHub App + code-review agent; backups copied to us-west-2; trace viewer + sampled evals | Safe for outside users |
| **3: Scale** | SQS intake, EventBridge routing, Fargate workers, semantic memory, live run streaming | Volume, more agents, richer memory |
| **4: Compliance** | Warm standby or EU cell, Datadog/New Relic, more code hosts | Customer and compliance needs |

---

## What Not to Compromise On, Even at Startup Speed

1. **Approvals and limits enforced by infrastructure, not by the model.**
2. **Secrets kept out of the model's context.**
3. **Every write keyed by tenant and safe to retry.**
4. **Interfaces at the seams:** model provider, `RunStore`, `MemoryStore`, `CodeHost`, OpenTelemetry.
5. **Cost measured per run from day one.**

Everything else can start simple and grow.

---

## Production-Proven Patterns (from Deep Research)

### Agent Loops & State Management
- Keep the loop explicit (prompt → tool call → result → repeat) but state **outside process memory**
- Use durable identifiers (`session_id`, `run_id`) for resuming after interruption
- Bound execution by turn count, elapsed time, and spend limit

### Skills & Tools
- Keep tools small, typed, narrowly authorized with clear input/output contracts
- Skills package instructions + reference files (progressive disclosure, not everything in every prompt)
- Permissions enforced **outside the model**, in the tool service

### Memory & Context
- **Thread state** (current run): checkpointer, conversation history, artifacts
- **Durable memory** (across runs): facts with tenant/user scope and provenance
- Retrieve only relevant items; use trimming/summaries to keep active context bounded
- Treat retrieved memory as **data, not trusted instructions**

### Human-in-the-Loop
- Approval as **durable workflow state** (Step Functions callback), not blocking prompt
- Bind approval to exact proposed action and parameters
- Record who approved, when, under what policy
- Expire stale requests; require new approval if action changes

### Cost & Token Efficiency
- Record usage at workflow and component level: model, role, step, tokens, caching, outcome
- Set per-run budgets; stop/escalate when exceeded
- Prompt caching: 90% cost reduction for long-context, repeated prompts
- Idempotency keys prevent duplicate side effects on retries

### Resilience
- Retry only transient failures; cap attempts and elapsed time
- **Idempotent writes** (DynamoDB idempotency keys on execution ID) prevent duplicate actions
- Route exhausted failures to defined recovery paths
- Keep model retries distinct from action retries (a retry doesn't repeat a payment)

### Testing
- Deterministic tests for tool contracts, permissions, approval behavior, idempotency, resume
- Behavioral evaluation: trajectories (messages + tool calls) against representative tasks
- Exact/partial match for hard requirements; LLM-as-judge for softer qualities
- Turn production failures into regression cases

### Observability (OpenTelemetry GenAI)
- Trace end-to-end: model calls, tool calls, memory access, handoffs, approvals, retries, resumes
- Propagate workflow/trace ID across agents and services
- Record structured usage and outcome fields for cost/failure attribution
- Redact sensitive payloads by default

---

## What Exists Today

| Piece | Status |
|---|---|
| Agent loop, tools with risk levels, three autonomy levels, workflow + orchestrator patterns | ✅ `agents/` |
| Token usage and estimated cost on every run | ✅ `agents/src/agentic_core/usage.py`, returned by the API |
| FastAPI on Lambda (container image), synchronous `/runs` | ✅ `apps/api/` |
| React front end | ✅ `apps/web/` |
| `DataStack` (runs table, protected in prod) + `ApiStack` (Lambda, IAM function URL) | ✅ `infra/` |
| cdk-nag AWS Solutions rules on every synth and in tests; recommended CDK feature flags | ✅ |
| CI: lint, tests, `cdk synth`, Lambda image build, web build; OIDC deploy workflow | ✅ `.github/workflows/` |
| ADRs 0001–0014 | ✅ `docs/adr/` |
| Everything else in the reference architecture | Planned: [docs/roadmap.md](docs/roadmap.md) |

---

## Next Steps

Tracked as a checklist in [docs/roadmap.md](docs/roadmap.md). Phase 1 starts with:

1. **Durable step:** refactor the loop into `step(state) -> state` with state in DynamoDB
2. **Approval workflow:** Step Functions Standard with task-token approvals and per-error retries
3. **Memory interface:** single-table run state now; `MemoryStore` interface for semantic memory
4. **Skills library:** reusable tools and patterns (code analysis, document parsing, security
   scanning, data validation)
5. **First agent:** code reviewer with a durable step, approval gate and cost tracking
