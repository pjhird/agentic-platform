# 0005. Single region, built to add regions later

- Status: Accepted
- Date: 2026-12-02

## Context
We need reliability without slowing down a solo developer. Agent runs are dominated by model
latency (seconds per call), so network latency to users matters little. us-east-1 usually has the
broadest Bedrock model availability and highest default quotas.

## Options
- **Single region (us-east-1).** One deployment, one place to debug, one copy of costs. Serverless
  services are already spread across several data centres in the region. A full region outage
  means rebuilding elsewhere.
- **Multi-region from day one.** Survives a region outage and serves other continents faster, but
  roughly doubles infrastructure cost and the engineering effort on anything stateful.

## Decision
We will run in us-east-1 only, and keep a second region a configuration change:
region from config, DynamoDB global-table format (`TableV2`), UUID run IDs, idempotent writes,
no hard-coded ARNs, run state in the database (not in memory), and Bedrock cross-region
inference where the chosen model supports it.

## Consequences
- Phase 1 (before first customer): copy backups to us-west-2 (AWS Backup), replicate the
  artifact bucket, and rehearse a rebuild in another region.
- Cognito user pools are regional; plan identity carefully if logins must survive a region outage.

## Revisit when
A contract requires recovery in under ~1 hour, EU customers need data residency, or Bedrock
quotas can't be met with cross-region inference and quota increases.
