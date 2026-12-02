# 0011. Asynchronous REST API at the edge, event-driven core

- Status: Accepted
- Date: 2026-12-02

## Context
Tasks arrive from GitHub, people, other systems, Slack and schedules. Approvals and status
queries need an API regardless.

## Options
- **Webhooks only.** Smallest surface, but no approvals, status or manual triggers.
- **REST API + event core.** Any system can submit; needs proper auth, WAF and limits.
- **GraphQL.** Strong for flexible reads and subscriptions; awkward for task submission.

## Decision
We will expose `/v1` REST: `POST /runs` returns 202 (idempotency keys), `GET /runs/{id}`,
`GET /runs/{id}/events`, `POST /runs/{id}/approvals/{tool_use_id}`, `POST /runs/{id}/cancel`, and
`POST /webhooks/github` (HMAC). Every entry point emits the same internal `task.requested` event.
API Gateway (REST type) with WAF and per-client usage plans; Cognito for people, OAuth client
credentials for systems, IAM for internal callers. Callbacks via EventBridge API destinations,
HMAC-signed.

## Consequences
- Each client has an autonomy ceiling; only people can approve.
- Per-tenant cost budgets are checked before a run starts (denial of wallet).
- Submitted text is data: it cannot raise autonomy, add tools or change the system prompt.
- The Lambda function URL is retired in prod once API Gateway is in place.

## Revisit when
The web app needs live run streaming (WebSockets, AppSync, or streaming responses).
