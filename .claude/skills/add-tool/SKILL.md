---
name: add-tool
description: Add a new tool that agents can call (a Python function with a schema and a risk level). Use when an agent needs a new capability such as a lookup, an API call, or a write.
---

# Add a tool

1. Decide the **risk**: `READ` (no side effects), `WRITE` (changes our own data), or
   `EXTERNAL` (acts outside the system: email, payments, deploys). When unsure, pick the higher one.
2. Write the function. Keep it small, typed, and return a string or JSON-serialisable value.
   Raise on failure: the loop turns exceptions into `is_error` tool results the model can read.
3. Wrap it:
   ```python
   Tool(
       name="lookup_order",  # snake_case, verb first
       description="Look up an order by ID. Returns status, items and total.",
       input_schema=schema({"order_id": {"type": "string", "description": "e.g. ORD-123"}}),
       fn=lookup_order,
       risk=Risk.READ,
   )
   ```
   The description is a prompt: say what it does, what it returns, and when not to use it.
   `schema()` makes the schema strict (`additionalProperties: false`, all fields required).
   Optional fields: pass `required=[...]` explicitly.
4. Register it in the agent's `ToolRegistry` (demo tools live in `agentic_core/examples.py`).
5. Test it: a unit test for the function, plus a loop test with `FakeClient` that scripts a
   `tool_use` for it and checks approval behaviour at the autonomy level the agent uses.
6. If it touches AWS, grant the Lambda role exactly the actions it needs (add-aws-resource skill).
7. Run the verify skill.
