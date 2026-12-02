# 0014. Local development in layers

- Status: Accepted
- Date: 2026-12-02

## Context
Engineers need fast feedback on agent logic and prompts, plus confidence in IAM, events and
workflows, without emulating Bedrock (impossible) or keeping a fake AWS in step with the real one.

## Options
- **Docker Compose full stack.** Low fidelity for Lambda, Step Functions, IAM; no Bedrock.
- **AWS SAM local.** Good for one function's packaging; nothing else.
- **Deploy straight to Lambda.** Highest fidelity; slow and risky if the stack is shared.

## Decision
We will develop in layers: (1) local Python: `FakeClient` unit tests, CLI against real Bedrock in
a dev account, uvicorn + Vite, recorded model responses replayed as tests; (2) small local
emulation only where faithful: DynamoDB Local, moto; (3) personal `dev-$USER` stacks in a dev
account with `cdk watch --hotswap`; (4) CI → dev → prod via OIDC. The Lambda image is built in CI.

## Consequences
- Add `RecordingClient` / `ReplayClient`, a `pytest -m aws` integration marker, a Compose file
  with DynamoDB Local, and a `DYNAMODB_ENDPOINT` override.
- Dev account gets a budget alert and a job that lists stale `dev-*` stacks.
- Cloud dev sandboxes (including Claude Code environments) hold no AWS credentials.

## Revisit when
Rarely; these layers scale to a team.
