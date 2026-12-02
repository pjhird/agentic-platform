# 0001. Monorepo with a uv workspace and npm workspaces

- Status: Accepted
- Date: 2026-12-02

## Context
The project spans an agent library, an API, a web front end and infrastructure, built mostly by
one person with Claude. Changes often cut across all four.

## Options
- **Monorepo** (uv workspace for Python, npm workspaces for TypeScript): one clone, one CI,
  atomic cross-cutting changes. Needs discipline about boundaries.
- **Repo per component**: clear ownership, but versioning and coordination overhead with no
  team to justify it.

## Decision
We will use one repository: `agents/`, `apps/api/`, `apps/web/`, `infra/`, `docs/`, with Python
packages in a uv workspace and the web app in npm workspaces.

## Consequences
- `uv sync --all-packages` and `npm ci` set up everything; CI checks everything on every push.
- `apps/*` may depend on `agents/`; `agents/` must not depend on `apps/` or `infra/`.

## Revisit when
Separate teams own components, or deploy cadences diverge sharply.
