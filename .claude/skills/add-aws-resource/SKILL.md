---
name: add-aws-resource
description: Add or change AWS infrastructure with CDK (tables, queues, buckets, functions, Step Functions, IAM). Use for any change under infra/.
---

# Add an AWS resource

1. Stateful resources (tables, buckets, user pools) go in `DataStack`; compute goes in its own
   stack (`ApiStack`, later workers/workflows) that receives what it needs as constructor
   arguments. Instantiate stacks in `app.py`.
2. Conventions:
   - Stage-aware: `RETAIN` + backups when `stage == "prod"`, `DESTROY` otherwise.
   - Least privilege: use `grant_*` helpers; hand-written `PolicyStatement`s name exact actions
     and, wherever possible, exact resource ARNs.
   - Pass names to code through environment variables (like `RUNS_TABLE`), never hard-code them.
   - Serverless and on-demand first (Lambda, DynamoDB on-demand, SQS, Step Functions).
   - Log groups get a retention period.
3. Add a test in `infra/tests/` with `aws_cdk.assertions.Template` for the properties that
   matter (auth type, encryption, retention, IAM actions).
4. `cd infra && cdk synth -q` must pass, including cdk-nag (AWS Solutions rules). Fix findings;
   only if a finding is a deliberate choice, acknowledge it next to the resource with
   `cdk.Validations.of(construct).acknowledge(cdk.Acknowledgment(id=..., reason=...))` and a real
   reason. Run `cfn-lint cdk.out/*.template.json` for extra checks.
5. Never deploy from a session; deploys go through `.github/workflows/deploy.yml`.
6. New AWS service in the architecture → ADR (write-adr skill) and update
   `docs/concepts/aws-architecture.md`.
7. Run the verify skill.
