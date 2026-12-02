# agentic-platform docs

**Building or reviewing the platform? Start with [VISION.md](../VISION.md) and
[ARCHITECTURE.md](../ARCHITECTURE.md)** (the ten foundational decisions) and [roadmap.md](roadmap.md).

New to agentic systems? Read in this order:

1. [The agentic spectrum](concepts/agentic-spectrum.md): single calls, workflows, agents,
   multi-agent; and the three autonomy levels.
2. [The agent loop](concepts/agent-loop.md): what actually happens inside an agent, line by line.
3. [Guardrails and evals](concepts/guardrails-and-evals.md): keeping agents safe and measurably good.
4. [AWS architecture](concepts/aws-architecture.md): how it runs on AWS today, and where it is going.
5. [Glossary](glossary.md)

Then:

- [Architecture decisions (ADRs)](adr/README.md): why things are the way they are.
- [Runbooks](runbooks/): how to do operational things (deploying).
- [Roadmap](roadmap.md): what to build next.

Hands-on: `uv run python -m agentic_core "What is 17 * 23? Save it as a note."` and try
`--level assisted`, `semi_autonomous` and `autonomous` to feel the difference.
