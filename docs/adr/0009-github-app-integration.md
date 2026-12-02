# 0009. GitHub only, as a GitHub App, behind a CodeHost interface

- Status: Accepted
- Date: 2026-12-02

## Context
Agents must trigger on pull requests, read code and post reviews. AWS closed CodeCommit to new
customers in July 2024 (check its current status), and its ecosystem is far smaller.

## Options
- **GitHub only.** Where developers already review code; apps, checks, branch protection.
- **CodeCommit only.** AWS-native but limited and uncertain.
- **Both.** Two of every integration: events, auth, rate limits, comment formats, tests.

## Decision
We will integrate with GitHub through a **GitHub App** (narrow permissions on chosen repositories;
1-hour installation tokens; key in Secrets Manager), behind a `CodeHost` interface with
normalised events (`code.pr.updated`, `code.comment.command`). Webhooks are verified (HMAC),
de-duplicated, and acknowledged within ~1 s; each head commit is reviewed once (execution name =
repo-pr-sha). The review agent has read-only tools and returns structured findings; our code
posts a check run and one review. The agent never approves or merges.

## Consequences
- PR content is untrusted (prompt injection); PR code never runs with credentials.
- For PR review alone, try Claude Code in GitHub Actions first; build our own for cross-repo
  context, memory, multi-agent workflows, or a customer-installable product.

## Revisit when
A paying customer requires GitLab or Bitbucket: add one adapter.
