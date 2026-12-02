---
name: verify
description: Run every check this repo has (lint, format, tests, CDK synth, web build) and report the result. Use before committing or saying a change is done.
---

# Verify

Run from the repo root and report each as passed or failed, with the failing output:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
(cd infra && cdk synth -q)
npm run web:build
```

Fix failures rather than skipping or weakening tests. If a check cannot run here (for example
Docker is unavailable for an image build), say so explicitly.
