# 0013. AWS CDK in Python

- Status: Accepted
- Date: 2026-12-02

## Context
Infrastructure must be repeatable, reviewable and fast to change by one Python developer, with
room for a future team.

## Options
- **AWS CDK.** Real code, least-privilege `grant_*` helpers, Step Functions in code, asset builds,
  template tests; inherits CloudFormation limits and slow rollbacks.
- **Terraform / OpenTofu.** Best-in-class `plan`, many non-AWS providers; separate language and
  state to run; "portability" doesn't make AWS-specific resources portable.
- **Raw CloudFormation.** Verbose; CDK already generates it.

## Decision
We will use CDK in Python. Stateful resources live in `DataStack` (termination protection,
RETAIN, deletion protection in prod), compute in separate stacks. cdk-nag AWS Solutions rules run
on every synth and in tests; accepted exceptions are acknowledged next to the resource with a
reason. Recommended feature flags are set in `cdk.json`; `cdk.context.json` is committed.

## Consequences
- Next: one AWS account per stage, `cdk diff` on pull requests via a read-only OIDC role, monthly
  CDK upgrades, scheduled drift detection.
- Non-AWS SaaS settings (GitHub, DNS elsewhere) may use a small separate Terraform setup; AWS
  resources are never split between tools.

## Revisit when
We adopt a second cloud, hire a Terraform-first platform team, or CloudFormation limits cost
more than a day a month.
