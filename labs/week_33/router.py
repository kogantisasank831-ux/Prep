"""Cheap-first routing: a transparent complexity score plus an optional cascade.

The score uses only what the gateway can see before any model call: length
and words that signal multi-step reasoning. It will misroute some short hard
questions ("Rejected invoice, no PO, goods delivered. What now?"). The
cascade catches most of those by escalating when the cheap model's answer
looks unsure, at the price of paying for two calls on those requests.

Production routers are often small trained classifiers (RouteLLM-style)
scored on held-out traffic. The calibration logic below is the same for any
scorer: choose the cut-off from labelled data, never by feel.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from labs.week_33.cache import tokens
from labs.week_33.models import RouterConfig

REASONING_WORDS = frozenset(
    "compare explain why trade off tradeoff versus option deadline exception"
    " clause should approval".split()
)


def complexity_score(text: str) -> float:
    """Return a score in [0, 1]; higher means more likely to need the strong model."""
    words = tokens(text)
    score = min(len(words) / 40.0, 0.5)
    hits = sum(1 for word in set(words) if word in REASONING_WORDS)
    score += min(0.2 * hits, 0.5)
    if text.count("?") > 1:
        score += 0.1
    return round(min(score, 1.0), 4)


@dataclass(frozen=True)
class RouteDecision:
    model: str
    score: float
    reason: str


def route(
    text: str, config: RouterConfig, default_model: str = "strong"
) -> RouteDecision:
    if not config.enabled:
        return RouteDecision(default_model, 0.0, "router_off")
    score = complexity_score(text)
    if score >= config.strong_above:
        return RouteDecision("strong", score, "complex")
    return RouteDecision("cheap", score, "simple")


def should_escalate(confidence: float, config: RouterConfig) -> bool:
    """Cascade rule: escalate the cheap answer when its confidence is low."""
    return config.cascade and confidence < config.escalate_below


@dataclass(frozen=True)
class ThresholdChoice:
    threshold: float
    strong_share: float
    expected_quality: float


def calibrate_threshold(
    scores: Sequence[float],
    cheap_correct: Sequence[bool],
    strong_correct: Sequence[bool],
    quality_floor: float,
) -> ThresholdChoice:
    """Pick the highest cut-off whose expected quality still meets the floor.

    For each candidate threshold ``t``, requests with ``score >= t`` go to the
    strong model and the rest to the cheap one. Higher thresholds send less
    traffic to the strong model, so the highest passing threshold is the
    cheapest routing that keeps quality. Threshold 0.0 (everything strong) is
    always a candidate, so a feasible floor always has an answer.
    """
    if not (len(scores) == len(cheap_correct) == len(strong_correct)) or not scores:
        raise ValueError("calibration_needs_aligned_nonempty_labels")
    candidates = sorted({0.0, *scores, 1.01}, reverse=True)
    for threshold in candidates:
        strong = [score >= threshold for score in scores]
        correct = sum(
            (s if use_strong else c)
            for use_strong, c, s in zip(
                strong, cheap_correct, strong_correct, strict=True
            )
        )
        quality = correct / len(scores)
        if quality >= quality_floor:
            return ThresholdChoice(
                threshold=threshold,
                strong_share=sum(strong) / len(scores),
                expected_quality=round(quality, 4),
            )
    raise ValueError("quality_floor_unreachable_even_with_strong_model")
