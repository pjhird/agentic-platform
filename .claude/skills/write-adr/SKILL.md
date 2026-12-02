---
name: write-adr
description: Record an architecture decision (framework, AWS service, pattern, security model) as a numbered ADR in docs/adr. Use when a choice is significant, hard to reverse, or likely to be questioned later.
---

# Write an ADR

1. Next number: `ls docs/adr` and add one to the highest. File: `docs/adr/NNNN-kebab-title.md`.
2. Copy `docs/adr/0000-template.md`. Fill in:
   - **Context**: the forces, constraints and what we know now. No solution yet.
   - **Options**: at least two real alternatives, each with honest pros and cons.
   - **Decision**: one sentence starting "We will…".
   - **Consequences**: what gets easier, what gets harder, what we must now do.
   - **Revisit when**: the signal that would make us reconsider.
3. Status starts as `Proposed`; becomes `Accepted` when merged. If it replaces an earlier ADR,
   set that one to `Superseded by NNNN` (never delete old ADRs).
4. Add a line to the index in `docs/adr/README.md`.
