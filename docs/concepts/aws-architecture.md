# AWS architecture

> The decisions behind this page are in [../architecture.md](../architecture.md) and ADRs
> 0005–0014. This page explains the AWS pieces in more depth.

## Today

```mermaid
flowchart LR
  user[Caller with AWS credentials] -->|SigV4| url[Lambda function URL<br/>IAM auth]
  url --> fn[Lambda: FastAPI + agent loop<br/>container image · ApiStack]
  fn -->|Messages API| bedrock[Amazon Bedrock<br/>Claude Opus 5.5]
  fn --> ddb[(DynamoDB runs table<br/>DataStack)]
```

- **Compute**: one Lambda (container image, 5-minute timeout) running FastAPI through Mangum.
- **Model**: Claude on Amazon Bedrock, called with the Anthropic SDK's Bedrock client.
- **State**: DynamoDB on-demand table of runs, in its own `DataStack` (protected in prod).
- **Infra as code**: AWS CDK in Python (`infra/`), `agentic-{stage}-data` and `agentic-{stage}-api`
  stacks (`-c stage=dev|prod`), checked by cdk-nag on every synth.
- **Delivery**: GitHub Actions; CI on every push; deploy by hand via OIDC (no stored keys).

## Where it is going

```mermaid
flowchart LR
  browser[Browser] --> cf[CloudFront + S3<br/>web app]
  browser -->|JWT| apigw[API Gateway HTTP API<br/>Cognito authoriser]
  apigw --> api[Lambda: API]
  api -->|start| sfn[Step Functions<br/>long runs + approvals]
  sfn --> worker[Lambda / ECS: agent workers]
  worker --> bedrock[Amazon Bedrock]
  worker --> ddb[(DynamoDB: runs, approvals)]
  sfn -->|task token| approve[Approval UI / Slack]
  worker --> s3[(S3: artifacts)]
```

- **Step Functions** for runs longer than a Lambda allows, and for human approvals that wait
  (a task token per pending approval, resumed when someone approves).
- **Cognito + API Gateway** so browsers can call the API.
- **CloudFront + S3** for the web app.
- **Bedrock AgentCore** is worth evaluating when we need managed agent runtime, memory or
  identity. That decision gets its own ADR.
