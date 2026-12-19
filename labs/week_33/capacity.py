"""Serving arithmetic: concurrency, replicas, self-host break-even, quantisation choice.

Week 30 derived weight and KV-cache memory from a model's configuration.
This module answers the next questions a serving team gets asked: how many
replicas does this traffic need, when is renting GPUs cheaper than paying per
token, and which quantised build should we serve?
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

HOURS_PER_MONTH = 730


def weight_gib(parameters_billion: float, bits_per_weight: float) -> float:
    """Packed weight size in GiB. Excludes KV cache, activations and runtime overhead."""
    return parameters_billion * 1e9 * bits_per_weight / 8 / 2**30


def littles_law_concurrency(
    requests_per_second: float, latency_seconds: float
) -> float:
    """Average requests in flight: L = lambda x W."""
    return requests_per_second * latency_seconds


def replicas_needed(
    requests_per_second: float,
    latency_seconds: float,
    slots_per_replica: int,
    target_utilisation: float = 0.7,
) -> int:
    """Replicas so that average in-flight requests use at most the target share of slots.

    Running near 100% of slots makes queueing, and therefore tail latency,
    explode; 60-75% is a common planning target.
    """
    if not 0 < target_utilisation <= 1 or slots_per_replica < 1:
        raise ValueError("invalid_capacity_inputs")
    in_flight = littles_law_concurrency(requests_per_second, latency_seconds)
    return max(1, math.ceil(in_flight / (slots_per_replica * target_utilisation)))


def blended_usd_per_mtok(
    input_tokens: int, output_tokens: int, input_price: float, output_price: float
) -> float:
    """Average price per million tokens for a given input/output mix."""
    total = input_tokens + output_tokens
    if total <= 0:
        raise ValueError("no_tokens")
    return (input_tokens * input_price + output_tokens * output_price) / total


def self_host_usd_per_mtok(
    gpu_usd_per_hour: float, gpus: int, tokens_per_second: float, utilisation: float
) -> float:
    """Cost per million tokens of a rented deployment at a realistic utilisation.

    ``tokens_per_second`` is measured aggregate throughput (input plus output)
    at your SLO, not a peak number. Idle hours still cost money, which is what
    ``utilisation`` captures.
    """
    if tokens_per_second <= 0 or not 0 < utilisation <= 1:
        raise ValueError("invalid_throughput_or_utilisation")
    tokens_per_hour = tokens_per_second * 3_600 * utilisation
    return gpu_usd_per_hour * gpus / (tokens_per_hour / 1e6)


def break_even_mtok_per_month(
    gpu_usd_per_hour: float,
    gpus: int,
    api_usd_per_mtok: float,
    fixed_ops_usd_per_month: float = 0.0,
) -> float:
    """Monthly volume (millions of tokens) where an always-on deployment costs the same as an API.

    Below this volume the API is cheaper. Add engineering and on-call time
    through ``fixed_ops_usd_per_month``; teams often forget it.
    """
    if api_usd_per_mtok <= 0:
        raise ValueError("api_price_must_be_positive")
    monthly = gpu_usd_per_hour * gpus * HOURS_PER_MONTH + fixed_ops_usd_per_month
    return monthly / api_usd_per_mtok


@dataclass(frozen=True)
class QuantCandidate:
    """One build of the same model, measured on the same eval and load suite."""

    name: str
    method: str
    runtime: str
    bits_per_weight: float
    quality: float
    tokens_per_second: float
    parameters_billion: float = 8.0

    @property
    def weight_gib(self) -> float:
        return weight_gib(self.parameters_billion, self.bits_per_weight)


# Synthetic measurements for an 8B model. Shaped like real trade-offs, not benchmarks.
QUANT_CANDIDATES: tuple[QuantCandidate, ...] = (
    QuantCandidate("bf16", "none", "vllm", 16.0, 0.912, 1_900.0),
    QuantCandidate("fp8-w8a8", "fp8", "vllm", 8.0, 0.909, 3_100.0),
    QuantCandidate("awq-int4", "awq", "vllm", 4.25, 0.897, 3_500.0),
    QuantCandidate("gptq-int4", "gptq", "vllm", 4.25, 0.893, 3_400.0),
    QuantCandidate("gguf-q4_k_m", "gguf", "llama.cpp", 4.85, 0.899, 650.0),
    QuantCandidate("gguf-q2_k", "gguf", "llama.cpp", 2.6, 0.861, 800.0),
)


@dataclass(frozen=True)
class QuantChoice:
    chosen: QuantCandidate
    rejected: tuple[tuple[str, str], ...]


def choose_quantisation(
    candidates: Sequence[QuantCandidate],
    reference_quality: float,
    max_quality_drop: float,
    memory_budget_gib: float,
    runtime: str | None = None,
) -> QuantChoice:
    """Fastest candidate that fits memory and stays within the quality budget."""
    rejected: list[tuple[str, str]] = []
    passing: list[QuantCandidate] = []
    for candidate in candidates:
        if runtime is not None and candidate.runtime != runtime:
            rejected.append((candidate.name, "wrong_runtime"))
        elif candidate.weight_gib > memory_budget_gib:
            rejected.append((candidate.name, "does_not_fit"))
        elif reference_quality - candidate.quality > max_quality_drop:
            rejected.append((candidate.name, "quality_drop"))
        else:
            passing.append(candidate)
    if not passing:
        raise ValueError("no_candidate_meets_constraints")
    best = max(passing, key=lambda item: (item.tokens_per_second, item.quality))
    return QuantChoice(chosen=best, rejected=tuple(rejected))
