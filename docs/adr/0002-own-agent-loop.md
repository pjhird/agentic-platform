# 0002. Own the agent loop on the Anthropic SDK

- Status: Accepted
- Date: 2026-12-02

## Context
The goal is to learn and build semi-autonomous, autonomous and multi-agent systems on AWS, with
a clear understanding of how they work. Options range from writing the loop to adopting a
framework or a hosted agent runtime.

## Options
- **Own loop on the Anthropic SDK** (`client.beta.messages.create`): ~100 lines, fully
  understood, works on Bedrock and the Claude API, easy to test with a fake client. We build
  persistence, approvals and orchestration ourselves.
- **Strands Agents / LangGraph**: graphs, state persistence, many integrations. More concepts and
  dependencies; behaviour is partly hidden.
- **Claude Agent SDK**: Claude Code's harness with file and shell tools. Great for coding and
  file-heavy agents; heavier than needed for API-style tools.
- **Claude Managed Agents**: Anthropic hosts the loop and a sandbox per session. Least code, but
  not available through Bedrock, and in beta.
- **Amazon Bedrock AgentCore**: AWS-managed runtime, memory, identity and gateway for agents
  built with any framework. Strong production story; more AWS surface to learn up front.

## Decision
We will own a small agent loop (`agents/src/agentic_core/loop.py`) on the Anthropic Python SDK,
with patterns and autonomy policies built on top of it.

## Consequences
- Every behaviour is visible and unit-tested without network access.
- We must build durable execution and waiting approvals ourselves (planned: Step Functions).
- Swapping in a framework later only touches agent modules; the API and infra stay.

## Revisit when
We need durable multi-hour runs, long-term memory, or many agents in production; evaluate
AgentCore and LangGraph/Strands then, in a new ADR.
