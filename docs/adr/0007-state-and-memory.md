# 0007. DynamoDB and S3 for state; Postgres later for semantic memory

- Status: Accepted
- Date: 2026-12-02

## Context
Agents need working memory (the current run), episodic memory (past runs, decisions, approvals,
audit), semantic memory (facts recalled by meaning) and procedural memory (learned patterns).
They have different access patterns.

## Options
- **DynamoDB.** Serverless, native from Lambda, ~$0 idle, strong reads and conditional writes;
  only answers queries designed in advance; 400 KB items.
- **Aurora PostgreSQL (+ pgvector).** Any query, joins, vectors; needs VPC, connection
  management (RDS Proxy or Data API) and upkeep.
- **Both, each for its job.**

## Decision
We will store working and episodic memory in one DynamoDB table (`PK=RUN#<id>`, `SK=META |
TURN#n | TOOL#n#<id> | APPROVAL#<id>`, plus a user index), large payloads in S3, and analytics via
DynamoDB export to S3 + Athena. Semantic memory goes behind a `MemoryStore` interface when needed,
backed by Aurora Serverless v2 + pgvector or a managed memory/vector service (new ADR).
Procedural memory lives in git, reviewed and evaluated.

## Consequences
- Conditional writes with a `version` attribute so approvals apply exactly once.
- Memory rules: writes go through a WRITE-risk `remember` tool; every memory records its source;
  reads and writes are scoped per tenant; external content never writes memory directly
  (memory poisoning); people can view, edit and delete memories.
- Storage cost is noise next to tokens (~$20–30 per million runs vs ~$0.30 of tokens per run).

## Revisit when
Agents need recall by meaning, or reporting needs SQL beyond what Athena on exports provides.
