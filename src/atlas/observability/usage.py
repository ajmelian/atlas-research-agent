"""Token usage and cost accounting."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

NO_DATA = "no disponible"


@dataclass(frozen=True)
class UsageMetrics:
    tokens_input: int | None = None
    tokens_output: int | None = None
    cost_usd: float | None = None

    @property
    def tokens_available(self) -> bool:
        return self.tokens_input is not None or self.tokens_output is not None


def extract_token_usage(result: Any) -> tuple[int | None, int | None]:
    """Extract input/output tokens from a smolagents RunResult or mapping."""

    usage = getattr(result, "token_usage", None)
    if usage is None and isinstance(result, dict):
        usage = result.get("token_usage")
    if usage is None:
        return None, None
    tokens_input = getattr(usage, "input_tokens", None)
    tokens_output = getattr(usage, "output_tokens", None)
    if isinstance(usage, dict):
        tokens_input = usage.get("input_tokens", tokens_input)
        tokens_output = usage.get("output_tokens", tokens_output)
    if tokens_input is None and tokens_output is None:
        return None, None
    return (
        int(tokens_input) if tokens_input is not None else 0,
        int(tokens_output) if tokens_output is not None else 0,
    )


def estimate_cost(
    tokens_input: int | None,
    tokens_output: int | None,
    price_input_per_mtok: float | None,
    price_output_per_mtok: float | None,
) -> float | None:
    """Return estimated USD cost or ``None`` when data is unavailable."""

    if tokens_input is None and tokens_output is None:
        return None
    if price_input_per_mtok is None or price_output_per_mtok is None:
        return None
    cost = ((tokens_input or 0) * price_input_per_mtok + (tokens_output or 0) * price_output_per_mtok) / 1_000_000
    return round(cost, 6)


def format_cost(cost_usd: float | None) -> str:
    return NO_DATA if cost_usd is None else f"${cost_usd:.4f}"
