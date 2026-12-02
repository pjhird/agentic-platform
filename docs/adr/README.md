# Architecture Decision Records

| # | Title | Status |
|---|---|---|
| [0001](0001-monorepo-layout.md) | Monorepo with a uv workspace and npm workspaces | Accepted |
| [0002](0002-own-agent-loop.md) | Own the agent loop on the Anthropic SDK | Accepted |
| [0003](0003-bedrock-default-provider.md) | Amazon Bedrock as the default model provider | Accepted |
| [0004](0004-deploy-with-github-oidc.md) | Deploy from GitHub Actions with OIDC | Accepted |
| [0005](0005-single-region-multi-region-ready.md) | Single region, built to add regions later | Accepted |
| [0006](0006-hybrid-compute.md) | Hybrid compute: Lambda for steps, Fargate for heavy jobs | Accepted |
| [0007](0007-state-and-memory.md) | DynamoDB and S3 for state; Postgres later for semantic memory | Accepted |
| [0008](0008-orchestration.md) | Step Functions for workflows, SQS for buffering, EventBridge for routing | Accepted |
| [0009](0009-github-app-integration.md) | GitHub only, as a GitHub App, behind a CodeHost interface | Accepted |
| [0010](0010-secrets.md) | Secrets: IAM roles first, Secrets Manager, Parameter Store for config | Accepted |
| [0011](0011-external-api.md) | Asynchronous REST API at the edge, event-driven core | Accepted |
| [0012](0012-observability.md) | CloudWatch and OpenTelemetry, plus an LLM trace viewer | Accepted |
| [0013](0013-cdk-python.md) | AWS CDK in Python | Accepted |
| [0014](0014-local-development.md) | Local development in layers | Accepted |

Summary of all decisions: [../../ARCHITECTURE.md](../../ARCHITECTURE.md).
New ADR: copy [0000-template.md](0000-template.md) (or use the `write-adr` skill).
