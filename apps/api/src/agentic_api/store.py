"""Where run records live: DynamoDB in AWS, memory locally and in tests."""

from __future__ import annotations

import os
from typing import Any, Protocol


class RunStore(Protocol):
    def put(self, record: dict[str, Any]) -> None: ...
    def get(self, run_id: str) -> dict[str, Any] | None: ...


class MemoryStore:
    def __init__(self) -> None:
        self._runs: dict[str, dict[str, Any]] = {}

    def put(self, record: dict[str, Any]) -> None:
        self._runs[record["run_id"]] = record

    def get(self, run_id: str) -> dict[str, Any] | None:
        return self._runs.get(run_id)


class DynamoStore:
    def __init__(self, table_name: str) -> None:
        import boto3

        self._table = boto3.resource("dynamodb").Table(table_name)

    def put(self, record: dict[str, Any]) -> None:
        self._table.put_item(Item=record)

    def get(self, run_id: str) -> dict[str, Any] | None:
        return self._table.get_item(Key={"run_id": run_id}).get("Item")


def store_from_env() -> RunStore:
    table = os.environ.get("RUNS_TABLE")
    return DynamoStore(table) if table else MemoryStore()
