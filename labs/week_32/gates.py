"""Noise-aware regression and promotion gates (champion versus challenger).

LLM metrics move between identical runs. A gate that compares one run with a
fixed number either fails on noise or misses real drops. These functions
measure the spread first and then set tolerances from it.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Mapping, Sequence

from labs.week_32.models import EvaluationReport, GateDecision, MetricNoise


def estimate_noise(
    reports: Sequence[EvaluationReport], metrics: Sequence[str]
) -> dict[str, MetricNoise]:
    """Mean and sample standard deviation of each metric over repeated runs."""
    if len(reports) < 2:
        raise ValueError("need_at_least_two_runs")
    fingerprints = {(r.dataset_fingerprint, r.prompt_fingerprint) for r in reports}
    if len(fingerprints) != 1:
        raise ValueError("runs_must_share_dataset_and_prompt")
    noise: dict[str, MetricNoise] = {}
    for metric in metrics:
        values = [report.metrics[metric] for report in reports]
        noise[metric] = MetricNoise(
            metric=metric,
            mean=statistics.fmean(values),
            stdev=statistics.stdev(values),
            runs=len(values),
        )
    return noise


def tolerance(noise: MetricNoise, k: float, minimum: float) -> float:
    """Allowed drop: k standard deviations, never below a small floor."""
    if k < 0 or minimum < 0:
        raise ValueError("tolerance_invalid")
    return max(k * noise.stdev, minimum)


def regression_gate(
    candidate: Mapping[str, float],
    baseline: Mapping[str, MetricNoise],
    *,
    k: float = 2.0,
    minimum_tolerance: float = 0.01,
    floors: Mapping[str, float] | None = None,
) -> GateDecision:
    """Pass when no metric falls below baseline mean minus tolerance or its floor."""
    reasons: list[str] = []
    thresholds: dict[str, float] = {}
    for metric, noise in sorted(baseline.items()):
        if metric not in candidate:
            reasons.append(f"{metric}: missing from candidate")
            continue
        threshold = noise.mean - tolerance(noise, k, minimum_tolerance)
        floor = (floors or {}).get(metric)
        if floor is not None:
            threshold = max(threshold, floor)
        thresholds[metric] = round(threshold, 4)
        value = candidate[metric]
        if math.isnan(value) or value < threshold:
            reasons.append(f"{metric}: {value:.3f} < {threshold:.3f}")
    return GateDecision(
        gate="regression",
        passed=not reasons,
        reasons=tuple(reasons) or ("no metric regressed",),
        thresholds=thresholds,
    )


def paired_wins(
    champion: EvaluationReport, challenger: EvaluationReport
) -> tuple[int, int]:
    """Cases the challenger newly passes (wins) and newly fails (losses)."""
    before = {case.case_id: case.failure == "passed" for case in champion.cases}
    after = {case.case_id: case.failure == "passed" for case in challenger.cases}
    if before.keys() != after.keys():
        raise ValueError("reports_must_cover_same_cases")
    wins = sum(1 for key in before if after[key] and not before[key])
    losses = sum(1 for key in before if before[key] and not after[key])
    return wins, losses


def promotion_gate(
    champion: Mapping[str, MetricNoise],
    challenger: Mapping[str, MetricNoise],
    *,
    primary: str,
    min_gain: float = 0.02,
    k: float = 2.0,
    guard_metrics: Sequence[str] = (),
    wins_losses: tuple[int, int] | None = None,
    max_losses: int = 0,
) -> GateDecision:
    """Promote only if the primary gain beats noise and nothing else regresses."""
    reasons: list[str] = []
    old, new = champion[primary], challenger[primary]
    pooled = math.sqrt((old.stdev**2 + new.stdev**2) / 2)
    required = old.mean + max(min_gain, k * pooled)
    thresholds = {primary: round(required, 4)}
    if new.mean < required:
        reasons.append(f"{primary}: {new.mean:.3f} < required {required:.3f}")
    for metric in guard_metrics:
        limit = champion[metric].mean - tolerance(champion[metric], k, 0.01)
        thresholds[metric] = round(limit, 4)
        if challenger[metric].mean < limit:
            reasons.append(
                f"{metric}: {challenger[metric].mean:.3f} < {limit:.3f} (guard)"
            )
    if wins_losses is not None and wins_losses[1] > max_losses:
        reasons.append(f"lost {wins_losses[1]} previously passing cases")
    return GateDecision(
        gate="promotion",
        passed=not reasons,
        reasons=tuple(reasons) or (f"{primary} gain beats noise; guards held",),
        thresholds=thresholds,
    )
