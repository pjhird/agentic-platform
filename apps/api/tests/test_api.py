import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parents[3] / "agents" / "tests"))
from agentic_api.main import app, get_client, get_store  # noqa: E402
from agentic_api.store import MemoryStore  # noqa: E402
from fakes import FakeClient, reply, text, tool_use  # noqa: E402


def client_with(*responses):
    store = MemoryStore()
    app.dependency_overrides[get_client] = lambda: FakeClient(*responses)
    app.dependency_overrides[get_store] = lambda: store
    return TestClient(app)


def test_health():
    assert client_with().get("/health").json() == {"status": "ok"}


def test_run_is_created_and_can_be_read_back():
    http = client_with(reply(text("hello")))
    run = http.post("/runs", json={"prompt": "hi"}).json()
    assert run["status"] == "completed" and run["final_text"] == "hello"
    assert run["usage"]["model_calls"] == 1 and run["usage"]["cost_usd"] > 0
    assert http.get(f"/runs/{run['run_id']}").json()["run_id"] == run["run_id"]


def test_semi_autonomous_write_is_listed_as_pending():
    http = client_with(
        reply(tool_use("t1", "save_note", text="x"), stop="tool_use"), reply(text("needs approval"))
    )
    run = http.post("/runs", json={"prompt": "save x"}).json()
    assert run["pending_approvals"] == [{"tool": "save_note", "arguments": {"text": "x"}}]


def test_unknown_run_is_404():
    assert client_with().get("/runs/nope").status_code == 404
