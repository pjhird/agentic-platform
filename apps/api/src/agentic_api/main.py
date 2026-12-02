"""API: start an agent run, read it back.

Local:   uv run uvicorn agentic_api.main:app --reload
Lambda:  handler = agentic_api.main.handler (via Mangum)

Runs are synchronous for now. Approvals are recorded, not waited on: a WRITE/EXTERNAL tool call
in a semi-autonomous run is declined and listed under ``pending_approvals``. Next step for long or
approval-heavy runs: Step Functions with a task token per approval (see docs/roadmap.md).
"""

from __future__ import annotations

import time
import uuid
from functools import lru_cache
from typing import Any

from fastapi import Depends, FastAPI, HTTPException
from mangum import Mangum
from pydantic import BaseModel, Field

from agentic_api.store import RunStore, store_from_env
from agentic_core.autonomy import AutonomyLevel, PendingApprovals, Policy
from agentic_core.examples import demo_tools
from agentic_core.llm import Settings, make_client
from agentic_core.loop import run_agent

SYSTEM_PROMPT = "You are a helpful assistant. Use tools when they help. Be concise."

app = FastAPI(title="agentic-platform", version="0.1.0")


class RunRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=20_000)
    autonomy: AutonomyLevel = AutonomyLevel.SEMI_AUTONOMOUS


class ToolEventOut(BaseModel):
    tool: str
    arguments: dict[str, Any]
    approved: bool
    output: str


class RunOut(BaseModel):
    run_id: str
    status: str
    autonomy: AutonomyLevel
    final_text: str
    turns: int
    tool_events: list[ToolEventOut]
    pending_approvals: list[dict[str, Any]]
    usage: dict[str, Any]  # tokens per type, model calls, estimated cost_usd
    created_at: int


@lru_cache
def get_settings() -> Settings:
    return Settings.from_env()


@lru_cache
def get_client() -> Any:
    return make_client(get_settings())


@lru_cache
def get_store() -> RunStore:
    return store_from_env()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/runs", response_model=RunOut)
def create_run(
    body: RunRequest,
    client: Any = Depends(get_client),
    settings: Settings = Depends(get_settings),
    store: RunStore = Depends(get_store),
) -> RunOut:
    pending = PendingApprovals()
    result = run_agent(
        client,
        settings,
        system=SYSTEM_PROMPT,
        prompt=body.prompt,
        tools=demo_tools(),
        policy=Policy(level=body.autonomy, approver=pending),
    )
    out = RunOut(
        run_id=str(uuid.uuid4()),
        status=result.status,
        autonomy=body.autonomy,
        final_text=result.final_text,
        turns=result.turns,
        tool_events=[
            ToolEventOut(
                tool=e.call.name, arguments=e.call.arguments, approved=e.approved, output=e.output
            )
            for e in result.tool_events
        ],
        pending_approvals=[{"tool": c.name, "arguments": c.arguments} for c in pending.requests],
        usage=result.usage.to_dict(result.model),
        created_at=int(time.time()),
    )
    store.put(out.model_dump(mode="json"))
    return out


@app.get("/runs/{run_id}", response_model=RunOut)
def get_run(run_id: str, store: RunStore = Depends(get_store)) -> RunOut:
    record = store.get(run_id)
    if record is None:
        raise HTTPException(404, "run not found")
    return RunOut(**record)


handler = Mangum(app)
