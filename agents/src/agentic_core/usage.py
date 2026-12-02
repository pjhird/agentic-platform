"""Token usage and cost per run.

Every model response carries ``usage``. We add it up across a run and price it, so each run
record says what it cost. That number feeds dashboards, per-tenant budgets and alarms.

Prices are USD per million tokens. The defaults are Claude API list prices; Amazon Bedrock is
priced separately, so set your own table (``PRICES`` or ``AGENTIC_PRICES_JSON``) for Bedrock.

Known gap: when a refusal fallback runs, ``usage.iterations`` lists each attempt with its own
model and rates; here every token is priced at the run's configured model. Refusals are rare,
so the estimate stays close; price per iteration if refusals become common.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class Price:
    input: float
    output: float  # includes thinking tokens, which are billed as output
    cache_read: float
    cache_write: float


# Cache writes are assumed at 1.25x input (5-minute cache). Check current pricing pages.
PRICES: dict[str, Price] = {
    "claude-opus-5-5": Price(input=4.00, output=20.00, cache_read=0.20, cache_write=5.00),
    "claude-opus-4-8": Price(input=5.00, output=25.00, cache_read=0.50, cache_write=6.25),
}


def _price_table() -> dict[str, Price]:
    override = os.environ.get("AGENTIC_PRICES_JSON")
    if not override:
        return PRICES
    return {model: Price(**p) for model, p in json.loads(override).items()}


def _base_model(model: str) -> str:
    # "anthropic.claude-opus-5-5" (Bedrock) and "claude-opus-5-5" share a price entry.
    return model.removeprefix("anthropic.")


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    model_calls: int = 0

    def add(self, response_usage: Any) -> None:
        """Add one response's ``usage`` (missing fields count as zero)."""
        if response_usage is None:
            return
        self.input_tokens += getattr(response_usage, "input_tokens", 0) or 0
        self.output_tokens += getattr(response_usage, "output_tokens", 0) or 0
        self.cache_read_tokens += getattr(response_usage, "cache_read_input_tokens", 0) or 0
        self.cache_write_tokens += getattr(response_usage, "cache_creation_input_tokens", 0) or 0
        self.model_calls += 1

    def cost_usd(self, model: str) -> float | None:
        """Estimated cost, or None when the model has no price entry."""
        price = _price_table().get(_base_model(model))
        if price is None:
            return None
        per_token = 1_000_000
        return round(
            (
                self.input_tokens * price.input
                + self.output_tokens * price.output
                + self.cache_read_tokens * price.cache_read
                + self.cache_write_tokens * price.cache_write
            )
            / per_token,
            6,
        )

    def to_dict(self, model: str) -> dict[str, Any]:
        return asdict(self) | {"cost_usd": self.cost_usd(model)}
