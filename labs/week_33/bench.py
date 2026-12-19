"""Summarise outcomes and repeat a benchmark over seeds.

Latency percentiles use the nearest-rank method over served requests
(cache hits included, rejections excluded and reported separately). Cost per
request divides total spend by *all* requests, so rejecting traffic cannot
make a configuration look cheaper per request without the rejection rate
showing it.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Sequence

from labs.week_33.models import (
    BenchmarkReport,
    GatewayConfig,
    MetricStats,
    Outcome,
    RunSummary,
)
from labs.week_33.simulate import simulate
from labs.week_33.workload import build_trace

DEFAULT_SEEDS = (1, 2, 3, 4, 5)
GATED_METRICS = (
    "p50_ms",
    "p95_ms",
    "p99_ms",
    "ttft_p95_ms",
    "miss_p95_ms",
    "cost_per_request_usd",
    "quality",
    "false_hit_rate",
    "rejected_rate",
    "exact_hit_rate",
    "semantic_hit_rate",
    "strong_share",
    "escalation_rate",
    "prefix_cached_share",
)


def nearest_rank(values: Sequence[float], percentile: float) -> float:
    """Smallest value with at least ``percentile`` percent of values at or below it."""
    if not values:
        raise ValueError("percentile_of_empty_sample")
    if not 0 < percentile <= 100:
        raise ValueError("percentile_out_of_range")
    ordered = sorted(values)
    rank = math.ceil(percentile / 100 * len(ordered))
    return ordered[rank - 1]


def summarise(config: str, seed: int, outcomes: Sequence[Outcome]) -> RunSummary:
    total = len(outcomes)
    served = [item for item in outcomes if not item.rejected]
    model_served = [item for item in served if item.cache == "none"]
    latencies = [item.latency_ms for item in served]
    ttfts = [item.ttft_ms for item in served]
    input_tokens = sum(item.input_tokens for item in model_served)
    cached_tokens = sum(item.cached_input_tokens for item in model_served)
    return RunSummary(
        config=config,
        seed=seed,
        requests=total,
        served=len(served),
        rejected_rate=round((total - len(served)) / total, 6),
        p50_ms=round(nearest_rank(latencies, 50), 3),
        p95_ms=round(nearest_rank(latencies, 95), 3),
        p99_ms=round(nearest_rank(latencies, 99), 3),
        ttft_p50_ms=round(nearest_rank(ttfts, 50), 3),
        ttft_p95_ms=round(nearest_rank(ttfts, 95), 3),
        miss_p95_ms=round(
            nearest_rank([item.latency_ms for item in model_served] or [0.0], 95), 3
        ),
        cost_per_request_usd=round(sum(item.cost_usd for item in outcomes) / total, 8),
        quality=round(sum(item.correct for item in served) / max(len(served), 1), 6),
        exact_hit_rate=round(sum(item.cache == "exact" for item in served) / total, 6),
        semantic_hit_rate=round(
            sum(item.cache == "semantic" for item in served) / total, 6
        ),
        false_hit_rate=round(sum(item.false_hit for item in served) / total, 6),
        prefix_cached_share=round(cached_tokens / input_tokens, 6)
        if input_tokens
        else 0.0,
        strong_share=round(
            sum("strong" in item.models for item in model_served)
            / max(len(model_served), 1),
            6,
        ),
        escalation_rate=round(
            sum(item.escalated for item in model_served) / max(len(model_served), 1), 6
        ),
        truncated_rate=round(
            sum(item.finish == "length" for item in served) / total, 6
        ),
        throughput_rps=0.0,
    )


def run_once(
    config: GatewayConfig, seed: int, requests: int = 600, rate_rps: float = 6.0
) -> RunSummary:
    trace = build_trace(seed, requests=requests, rate_rps=rate_rps)
    outcomes = simulate(config, trace, seed)
    summary = summarise(config.name, seed, outcomes)
    last_finish = max(
        request.arrival_ms + outcome.latency_ms
        for request, outcome in zip(trace, outcomes, strict=True)
        if not outcome.rejected
    )
    span_s = max((last_finish - trace[0].arrival_ms) / 1_000, 1e-9)
    return summary.model_copy(
        update={"throughput_rps": round(summary.served / span_s, 4)}
    )


def stats(values: Sequence[float]) -> MetricStats:
    stdev = statistics.stdev(values) if len(values) > 1 else 0.0
    return MetricStats(
        mean=round(statistics.fmean(values), 8),
        stdev=round(stdev, 8),
        n=len(values),
        values=tuple(round(value, 8) for value in values),
    )


def benchmark(
    config: GatewayConfig,
    seeds: Sequence[int] = DEFAULT_SEEDS,
    requests: int = 600,
    rate_rps: float = 6.0,
) -> tuple[BenchmarkReport, tuple[RunSummary, ...]]:
    """Run the same configuration on several seeded traces and aggregate."""
    runs = tuple(run_once(config, seed, requests, rate_rps) for seed in seeds)
    metrics = {
        name: stats([float(getattr(run, name)) for run in runs])
        for name in (*GATED_METRICS, "throughput_rps", "truncated_rate")
    }
    report = BenchmarkReport(
        config=config.name,
        seeds=tuple(seeds),
        trace_requests=requests,
        rate_rps=rate_rps,
        metrics=metrics,
    )
    return report, runs
