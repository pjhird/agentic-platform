# 0010. Secrets: IAM roles first, Secrets Manager for secrets, Parameter Store for config

- Status: Accepted
- Date: 2026-12-02

## Context
Agents need GitHub tokens, AWS access, third-party API keys and possibly database credentials.

## Options
- **Secrets Manager.** Rotation, replication, resource policies; ~$0.40 per secret per month.
- **Parameter Store.** Free standard tier; no built-in rotation; 4 KB.
- **Eliminate secrets** with IAM roles and short-lived tokens wherever possible.

## Decision
We will use IAM roles for all AWS access (Lambda/Fargate roles, GitHub OIDC for CI, Identity
Center for people) and for Bedrock, so no AWS keys exist. Real secrets (GitHub App key and webhook
secret, third-party keys) live in Secrets Manager under `/agentic/{stage}/{service}/{name}`, read
by ARN with a 5-minute cache (Powertools `parameters`). Non-secret runtime config lives in
Parameter Store. Databases prefer IAM auth or RDS-managed passwords.

## Consequences
- Secrets never enter the model's context; tools fetch their own credentials; outputs and logs
  are scrubbed; no generic "read secret" tool.
- Never put secret values in Lambda environment variables or CDK context.
- Rotation: RDS-managed every 30 days; GitHub App key and webhook secret every 90 days with a
  dual-key window.
- Per-tenant customer tokens at scale: KMS envelope encryption in DynamoDB with tenant as
  encryption context (or a managed token vault), not one Secrets Manager secret each.

## Revisit when
We store thousands of per-tenant credentials.
