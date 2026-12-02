# 0004. Deploy from GitHub Actions with OIDC

- Status: Accepted
- Date: 2026-12-02

## Context
Deploys need AWS credentials. Long-lived access keys leak and are hard to rotate. Development
also happens in cloud sandboxes, which should not hold production credentials.

## Options
- **GitHub Actions with OIDC**: GitHub gets short-lived credentials for one IAM role; no keys stored.
- **Access keys in GitHub secrets or in the dev environment**: simple, but long-lived and broad.
- **Deploy from a laptop with IAM Identity Center**: fine for one person, not repeatable.

## Decision
We will deploy only through `.github/workflows/deploy.yml`, which assumes an IAM role via OIDC.
Development sandboxes build, test and `cdk synth`, but do not deploy.

## Consequences
- One-time setup per AWS account: see `docs/runbooks/deploy.md`.
- The deploy role's trust policy limits it to this repository (and to protected environments).

## Revisit when
We add more accounts (use one role per account/stage) or adopt a pipeline service.
