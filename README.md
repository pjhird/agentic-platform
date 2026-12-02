# agentic-platform

Production agentic application platform on AWS. Autonomous workflows with approval gates,
semantic memory, cost tracking. Built on Lambda, Step Functions, DynamoDB, Bedrock. Flexible,
iterative architecture.

Agents run at three autonomy levels (assisted, semi-autonomous, autonomous), with approvals and
limits enforced outside the model, and every run records its token usage and cost.

```
agents/     Agent core: tools, the agent loop, autonomy levels, usage/cost, workflow patterns
apps/api/   FastAPI service that runs agents (AWS Lambda, container image)
apps/web/   React + TypeScript front end (Vite)
infra/      AWS CDK app (Python): DataStack (DynamoDB) + ApiStack (Lambda, IAM), cdk-nag
docs/       Architecture, decisions (ADRs), concepts, runbooks, roadmap
.claude/    Skills and settings for working on this repo with Claude Code
```

**Start with [VISION.md](VISION.md) and [ARCHITECTURE.md](ARCHITECTURE.md)** for the ten foundational decisions,
then [docs/roadmap.md](docs/roadmap.md) for what's built and what's next.

## Quick start

```bash
uv sync --all-packages && npm ci      # install everything
uv run pytest                         # tests (no AWS or API keys needed)
cp .env.example .env                  # then pick a provider and credentials
uv run python -m agentic_core "What is 17 * 23? Save it as a note."
uv run uvicorn agentic_api.main:app --reload   # API on :8000
npm run web:dev                                # web app on :5173 (proxies /api to :8000)
cd infra && cdk synth                          # CloudFormation templates, checked by cdk-nag
```

Calling Claude needs credentials: AWS credentials with Bedrock access (default), or
`AGENTIC_PROVIDER=anthropic` with a Claude API key. Deploys run only from GitHub Actions with
OIDC; see [docs/runbooks/deploy.md](docs/runbooks/deploy.md).

## License

[MIT](LICENSE)
