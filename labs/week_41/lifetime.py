"""Which cache lifetime pays, and what a parallel burst does to a cold cache."""

from __future__ import annotations

import math

from labs.week_41.cache import PromptCache
from labs.week_41.config import Fanout, Provider
from labs.week_41.prompt import Block, Request
from labs.week_41.usage import Usage, add, input_cost


def _shared(provider: Provider, prefix: int, ttl: str | None, i: int) -> Request:
    return Request(
        provider.model,
        (
            Block("system", "shared prefix", "policy and manual", prefix, ttl),
            Block("user", "question", f"question {i}", 200),
        ),
    )


def break_even_requests(provider: Provider, ttl: str) -> int:
    """Fewest requests inside one lifetime at which caching beats not caching."""
    write = provider.write[ttl] / provider.input
    read = provider.cache_read / provider.input
    # write + (n - 1) * read < n
    return math.floor((write - read) / (1 - read)) + 1


def gap_cost(
    provider: Provider, prefix: int, requests: int, gap_minutes: float, ttl: str | None
) -> float:
    """Input cost of evenly spaced requests that share one prefix."""
    cache = PromptCache(provider)
    return input_cost(
        add(
            cache.send(_shared(provider, prefix, ttl, i), i * gap_minutes * 60)
            for i in range(requests)
        ),
        provider,
    )


def gap_table(
    provider: Provider,
    gaps: tuple[float, ...] = (2, 4, 10, 45, 90),
    prefix: int = 14_000,
    requests: int = 12,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for gap in gaps:
        costs = {
            name: round(gap_cost(provider, prefix, requests, gap, ttl), 4)
            for name, ttl in (("none", None), *((t, t) for t in provider.write))
        }
        rows.append(
            {"gap_minutes": gap, **costs, "cheapest": min(costs, key=costs.__getitem__)}
        )
    return rows


def fan_out(provider: Provider, shape: Fanout, *, warm_first: bool) -> Usage:
    """Workers that share a prefix, sent together or behind one leader."""
    cache = PromptCache(provider, shape.first_token_seconds)
    usages = []
    for worker in range(shape.workers):
        start = 0.0
        if warm_first and worker:
            start = shape.first_token_seconds + 0.1
        request = Request(
            provider.model,
            (
                Block("system", "shared", "manual", shape.prefix, provider.short_ttl),
                Block("user", "task", f"section {worker}", shape.suffix),
            ),
        )
        usages.append(cache.send(request, start, shape.output))
    return add(usages)
