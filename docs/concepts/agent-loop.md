# The agent loop

Source: `agents/src/agentic_core/loop.py`. Every agent here is this loop with different
prompts, tools and policies.

1. Send `system` + `messages` + `tools` to Claude.
2. Append Claude's whole reply (`response.content`, not just its text) to `messages`.
3. Look at `stop_reason`:
   - `end_turn`: done; the final text is the answer.
   - `tool_use`: for each `tool_use` block, check the policy (approval?), run the tool, and send
     **all** results back in **one** user message as `tool_result` blocks (with `is_error: true`
     for failures or declined approvals, so Claude can adapt).
   - `pause_turn`: a server-side tool paused a long turn; send the turn back to continue.
   - `refusal`: Claude declined. Stop and report. (The client retries on a fallback model first;
     see below.)
   - `max_tokens`: the reply was cut off. Stop and report, or raise `max_tokens`.
4. Repeat until done or a budget (`max_turns`, `max_tool_calls`) is hit.

## Settings that matter (`llm.py`)

- **Model**: Claude Opus 5.5. On Bedrock the ID is `anthropic.claude-opus-5-5`, called through
  `AnthropicBedrockMantle` (Bedrock's Messages API endpoint); on the Claude API it is
  `claude-opus-5-5`.
- **Thinking**: adaptive, always on for this model; Claude decides how much to think.
- **Effort** (`output_config.effort`): the main cost/quality dial. Opus 5.5 defaults to
  `medium`; we set `high` for agent work. Try `low` for simple, high-volume routes.
- **Strict tools**: `strict: true` guarantees tool arguments match the schema.
- **Tool choice**: Opus 5.5 rejects forced tool choice; steer with the prompt instead.
- **Refusal fallback**: if a request is declined, it is retried on a fallback model, server-side
  on the Claude API (`fallbacks: "default"`) and through the SDK's client-side middleware on Bedrock.

## Context is the scarce resource

- Keep the system prompt and tool list stable and sorted, so **prompt caching** can reuse them.
- Return compact tool results (IDs and summaries, not whole documents).
- Push heavy reading into **workers** (orchestrator pattern) so the lead sees only summaries.
- For very long runs, look at compaction and context editing in the Claude API docs.

## When to use a framework instead

This repo owns its loop to keep it understandable and portable. Frameworks are worth a look
when you need what they add: Strands Agents or LangGraph (graphs, persistence), the Claude Agent
SDK (Claude Code's built-in file/shell tools), Claude Managed Agents (Anthropic hosts the loop and
a sandbox; not on Bedrock), or Bedrock AgentCore (AWS-hosted runtime, memory, identity).
See [ADR 0002](../adr/0002-own-agent-loop.md).
