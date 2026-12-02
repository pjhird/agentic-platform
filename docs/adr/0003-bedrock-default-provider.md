# 0003. Amazon Bedrock as the default model provider

- Status: Accepted
- Date: 2026-12-02

## Context
The application runs on AWS. Claude is available through Amazon Bedrock and directly through the
Claude API.

## Options
- **Bedrock**: IAM auth (no API keys in Lambda), AWS billing and data controls, VPC endpoints.
  Some Claude API features arrive later or not at all (e.g. server-side refusal fallback,
  Managed Agents).
- **Claude API**: newest features first; needs an API key stored in Secrets Manager.

## Decision
We will default to Bedrock (`AGENTIC_PROVIDER=bedrock`, model `anthropic.claude-opus-5-5`, region
`us-east-1`) and keep the Claude API as a one-variable switch (`AGENTIC_PROVIDER=anthropic`).

## Consequences
- The Lambda role needs Bedrock invoke permissions; narrow them to specific model ARNs.
- Refusal fallback on Bedrock uses the SDK's client-side middleware.
- Check feature availability per platform before relying on a new Claude feature.

## Revisit when
We need a feature only the Claude API offers, or costs or quotas favour the other provider.
