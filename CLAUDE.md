# agentic-platform

An agentic application framework on AWS: one agent loop, three autonomy levels, reusable
patterns, a FastAPI service on Lambda, a React front end, and CDK infrastructure.

## Layout

| Path | What it is |
|---|---|
| `agents/src/agentic_core/` | Agent core. `llm.py` (client + model), `tools.py`, `autonomy.py`, `loop.py`, `usage.py` (tokens + cost), `patterns/` |
| `apps/api/` | FastAPI service (`/runs`), runs on Lambda via Mangum; `Dockerfile` builds the image |
| `apps/web/` | Vite + React + TypeScript front end |
| `infra/` | AWS CDK app (Python). `DataStack` (stateful) + `ApiStack` (compute), stage via `-c stage=`; cdk-nag on every synth |
| `VISION.md`, `ARCHITECTURE.md` | What we're building and the ten foundational decisions |
| `docs/` | ADRs, concepts, runbooks, roadmap |
| `.claude/skills/` | Repeatable procedures: add-tool, add-agent, add-aws-resource, write-adr, verify |

## Commands

- Install: `uv sync --all-packages` and `npm ci`
- Test: `uv run pytest` (no network or credentials needed; tests use `agents/tests/fakes.py`)
- Lint/format: `uv run ruff check . && uv run ruff format .`
- Infra: `cd infra && cdk synth` (deploy only through `.github/workflows/deploy.yml`)
- Web: `npm run web:dev` / `npm run web:build`
- API locally: `uv run uvicorn agentic_api.main:app --reload`
- Agent from the terminal: `uv run python -m agentic_core "your prompt"`

## Conventions

- Every model call goes through `client.beta.messages.create(**request_defaults(settings), ...)`
  so model, effort and refusal fallback are set in one place (`agents/src/agentic_core/llm.py`).
  Default model is Claude Opus 5.5 (`anthropic.claude-opus-5-5` on Bedrock).
- Tools are `Tool(...)` with a strict schema built by `schema()` and an honest `Risk`.
  WRITE/EXTERNAL tools must never be marked READ: the risk level is what makes approvals work.
- Prefer the simplest pattern that works: single call → workflow (`patterns/workflow.py`) →
  agent (`loop.py`) → orchestrator (`patterns/orchestrator.py`). Record why in an ADR if you go up.
- New behaviour needs a test with `FakeClient`; new infra needs a `Template` assertion test.
- IAM is least-privilege; data stores are `RETAIN` in prod, `DESTROY` elsewhere.
- No secrets in code, env files in git, or CDK context. Deploys use GitHub OIDC.
- Follow `VISION.md` and `ARCHITECTURE.md`; significant new decisions get an ADR in `docs/adr/` (write-adr skill).
- Every run's token usage and cost must stay recorded (`RunResult.usage`); keep prices in `usage.py`.
- Before finishing any change, run the verify skill.
