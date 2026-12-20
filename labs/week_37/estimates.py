"""Back-of-envelope formulas used in design interviews, with fixed units.

Every function is plain arithmetic so a candidate can redo it on a
whiteboard. ``FORMULAS`` lets the reviewer recompute a claimed number from
the inputs the candidate declared.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass

GIB = 2**30


def peak_rps(daily_requests: float, active_hours: float, peak_factor: float) -> float:
    """Peak requests per second, assuming traffic spreads over the active hours."""
    if active_hours <= 0 or not 0 < active_hours <= 24:
        raise ValueError("active_hours must be in (0, 24]")
    if peak_factor < 1:
        raise ValueError("peak_factor must be at least 1")
    return daily_requests / (active_hours * 3600) * peak_factor


def tokens_per_day(
    daily_requests: float, input_tokens: float, output_tokens: float
) -> float:
    return daily_requests * (input_tokens + output_tokens)


def cost_per_day(
    daily_requests: float,
    input_tokens: float,
    output_tokens: float,
    input_price_per_mtok: float,
    output_price_per_mtok: float,
    cached_fraction: float = 0.0,
    cached_price_per_mtok: float = 0.0,
) -> float:
    """Dollars per day. ``cached_fraction`` of input tokens bill at the cached price."""
    if not 0 <= cached_fraction <= 1:
        raise ValueError("cached_fraction must be in [0, 1]")
    fresh = input_tokens * (1 - cached_fraction) * input_price_per_mtok
    cached = input_tokens * cached_fraction * cached_price_per_mtok
    out = output_tokens * output_price_per_mtok
    return daily_requests * (fresh + cached + out) / 1_000_000


def monthly_cost(cost_per_day_usd: float, days: float = 30) -> float:
    return cost_per_day_usd * days


def kv_bytes_per_token(
    layers: float, kv_heads: float, head_dim: float, bytes_per_value: float
) -> float:
    """Keys and values for every layer: 2 x layers x kv_heads x head_dim x bytes."""
    return 2 * layers * kv_heads * head_dim * bytes_per_value


def kv_cache_gib(
    layers: float,
    kv_heads: float,
    head_dim: float,
    bytes_per_value: float,
    tokens_per_sequence: float,
    sequences: float,
) -> float:
    per_token = kv_bytes_per_token(layers, kv_heads, head_dim, bytes_per_value)
    return per_token * tokens_per_sequence * sequences / GIB


def concurrency(rps: float, latency_s: float) -> float:
    """Little's law: requests in flight = arrival rate x time in system."""
    return rps * latency_s


def replicas(
    rps: float, latency_s: float, slots_per_replica: float, utilisation: float
) -> float:
    """Replicas so that in-flight requests fit in the target fraction of slots."""
    if not 0 < utilisation <= 1:
        raise ValueError("utilisation must be in (0, 1]")
    if slots_per_replica <= 0:
        raise ValueError("slots_per_replica must be positive")
    return float(
        math.ceil(concurrency(rps, latency_s) / (slots_per_replica * utilisation))
    )


def batch_hours(
    items: float, tokens_per_item: float, tokens_per_second_per_gpu: float, gpus: float
) -> float:
    if tokens_per_second_per_gpu <= 0 or gpus <= 0:
        raise ValueError("throughput and gpus must be positive")
    return items * tokens_per_item / (tokens_per_second_per_gpu * gpus) / 3600


def storage_gib(items: float, bytes_per_item: float, copies: float = 1) -> float:
    return items * bytes_per_item * copies / GIB


def sum_ms(**stages: float) -> float:
    """Sum of a latency budget's stages, in milliseconds."""
    return float(sum(stages.values()))


@dataclass(frozen=True)
class Formula:
    function: Callable[..., float]
    unit: str
    required: frozenset[str]


def _formula(function: Callable[..., float], unit: str, *required: str) -> Formula:
    return Formula(function, unit, frozenset(required))


FORMULAS: Mapping[str, Formula] = {
    "peak_rps": _formula(
        peak_rps, "req/s", "daily_requests", "active_hours", "peak_factor"
    ),
    "tokens_per_day": _formula(
        tokens_per_day, "tokens/day", "daily_requests", "input_tokens", "output_tokens"
    ),
    "cost_per_day": _formula(
        cost_per_day,
        "USD/day",
        "daily_requests",
        "input_tokens",
        "output_tokens",
        "input_price_per_mtok",
        "output_price_per_mtok",
    ),
    "monthly_cost": _formula(monthly_cost, "USD/month", "cost_per_day_usd"),
    "kv_bytes_per_token": _formula(
        kv_bytes_per_token, "bytes", "layers", "kv_heads", "head_dim", "bytes_per_value"
    ),
    "kv_cache_gib": _formula(
        kv_cache_gib,
        "GiB",
        "layers",
        "kv_heads",
        "head_dim",
        "bytes_per_value",
        "tokens_per_sequence",
        "sequences",
    ),
    "concurrency": _formula(concurrency, "requests", "rps", "latency_s"),
    "replicas": _formula(
        replicas, "replicas", "rps", "latency_s", "slots_per_replica", "utilisation"
    ),
    "batch_hours": _formula(
        batch_hours,
        "hours",
        "items",
        "tokens_per_item",
        "tokens_per_second_per_gpu",
        "gpus",
    ),
    "storage_gib": _formula(storage_gib, "GiB", "items", "bytes_per_item"),
    "sum_ms": _formula(sum_ms, "ms"),
}


def evaluate(formula: str, inputs: Mapping[str, float]) -> float:
    """Recompute a named formula. Raises KeyError or ValueError on bad input."""
    spec = FORMULAS[formula]
    missing = spec.required - set(inputs)
    if missing:
        raise ValueError(f"missing inputs: {', '.join(sorted(missing))}")
    return float(spec.function(**inputs))


def within(claimed: float, expected: float, tolerance: float = 0.10) -> bool:
    """True when a claim is within a relative tolerance (absolute near zero)."""
    if expected == 0:
        return abs(claimed) <= tolerance
    return abs(claimed - expected) / abs(expected) <= tolerance
