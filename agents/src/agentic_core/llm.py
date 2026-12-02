"""Claude client factory.

One place decides which endpoint we talk to, which model, and how refusals fall back.
Everything else in the codebase takes a client and calls ``client.beta.messages.create``.

Providers
---------
- ``bedrock`` (default): Amazon Bedrock through the Mantle (Messages API) endpoint. Uses the
  standard AWS credential chain (env vars, profile, or the Lambda execution role).
- ``anthropic``: the Claude API directly. Uses ANTHROPIC_API_KEY or an ``ant auth login`` profile.

Refusal fallback
----------------
Claude may decline a request (``stop_reason == "refusal"``). On the Claude API we ask the server
to retry on a fallback model (``fallbacks="default"``). Bedrock has no server-side fallback, so
there we register the SDK's client-side ``BetaRefusalFallbackMiddleware`` instead.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Literal

import anthropic

Provider = Literal["bedrock", "anthropic"]

DEFAULT_MODELS: dict[str, str] = {
    "bedrock": "anthropic.claude-opus-5-5",
    "anthropic": "claude-opus-5-5",
}
# Used only on Bedrock, by the client-side refusal middleware. Override with AGENTIC_FALLBACK_MODEL.
DEFAULT_BEDROCK_FALLBACK = "anthropic.claude-opus-4-8"
SERVER_SIDE_FALLBACK_BETA = "server-side-fallback-2026-07-01"


@dataclass(frozen=True)
class Settings:
    provider: Provider = "bedrock"
    model: str = DEFAULT_MODELS["bedrock"]
    region: str = "us-east-1"
    # Claude Opus 5.5 defaults to "medium" effort; agent work usually wants "high".
    effort: str = "high"
    max_tokens: int = 16000
    fallback_model: str = DEFAULT_BEDROCK_FALLBACK
    extra: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_env(cls) -> Settings:
        provider = os.environ.get("AGENTIC_PROVIDER", "bedrock")
        if provider not in DEFAULT_MODELS:
            raise ValueError(f"AGENTIC_PROVIDER must be one of {list(DEFAULT_MODELS)}")
        return cls(
            provider=provider,  # type: ignore[arg-type]
            model=os.environ.get("AGENTIC_MODEL", DEFAULT_MODELS[provider]),
            region=os.environ.get("AWS_REGION", "us-east-1"),
            effort=os.environ.get("AGENTIC_EFFORT", "high"),
            fallback_model=os.environ.get("AGENTIC_FALLBACK_MODEL", DEFAULT_BEDROCK_FALLBACK),
        )


def make_client(settings: Settings) -> anthropic.Anthropic | anthropic.AnthropicBedrockMantle:
    """Build the SDK client for the configured provider."""
    if settings.provider == "bedrock":
        return anthropic.AnthropicBedrockMantle(
            aws_region=settings.region,
            middleware=[
                anthropic.BetaRefusalFallbackMiddleware([{"model": settings.fallback_model}])
            ],
        )
    return anthropic.Anthropic()


def request_defaults(settings: Settings) -> dict[str, Any]:
    """Keyword arguments every ``client.beta.messages.create`` call in this repo should send."""
    params: dict[str, Any] = {
        "model": settings.model,
        "max_tokens": settings.max_tokens,
        "output_config": {"effort": settings.effort},
    }
    if settings.provider == "anthropic":
        params["betas"] = [SERVER_SIDE_FALLBACK_BETA]
        params["fallbacks"] = "default"
    return params | settings.extra
