"""A scripted stand-in for the Anthropic client, so tests need no network or credentials."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any


def text(t: str) -> SimpleNamespace:
    return SimpleNamespace(type="text", text=t)


def tool_use(id: str, name: str, **arguments: Any) -> SimpleNamespace:
    return SimpleNamespace(type="tool_use", id=id, name=name, input=arguments)


def usage(
    input_tokens: int = 100, output_tokens: int = 20, cache_read: int = 0, cache_write: int = 0
) -> SimpleNamespace:
    return SimpleNamespace(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_read_input_tokens=cache_read,
        cache_creation_input_tokens=cache_write,
    )


def reply(
    *content: SimpleNamespace, stop: str = "end_turn", usage: SimpleNamespace | None = None
) -> SimpleNamespace:
    return SimpleNamespace(
        content=list(content), stop_reason=stop, stop_details=None, usage=usage or _usage()
    )


_usage = usage


class FakeClient:
    """Returns the scripted responses in order and records every request."""

    def __init__(self, *responses: SimpleNamespace) -> None:
        self._responses = list(responses)
        self.requests: list[dict[str, Any]] = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs: Any) -> SimpleNamespace:
        # Snapshot: the loop keeps appending to the same list after this call.
        self.requests.append({**kwargs, "messages": list(kwargs.get("messages", []))})
        if not self._responses:
            raise AssertionError("FakeClient ran out of scripted responses")
        return self._responses.pop(0)
