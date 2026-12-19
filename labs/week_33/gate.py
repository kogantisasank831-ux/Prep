"""Cost, latency and quality regression gate for CI.

The gate compares a candidate benchmark with a committed baseline report.
Both ran the same seeded traces, so it compares them *pair by pair*: for
each seed it takes candidate minus baseline, then asks whether the mean
difference is worse than the noise allows.

For a lower-is-better metric the allowed worsening is

    max(k * standard error of the mean difference,
        relative_slack * |baseline mean|,
        absolute_slack)

and higher-is-better metrics mirror it. A hard limit, when set, applies to
the candidate's mean on its own: no amount of noise excuses a quality floor
or a false-hit ceiling. Improvements never fail the gate.

If the seeds differ, the gate falls back to an unpaired standard error,
which is larger, so the same change needs more evidence to pass or fail.
"""

from __future__ import annotations

import json
import math
import statistics
from pathlib import Path

from labs.week_33.models import (
    BenchmarkReport,
    GateFinding,
    GateResult,
    GateRule,
    MetricStats,
)

DEFAULT_RULES: tuple[GateRule, ...] = (
    GateRule(metric="p95_ms", direction="lower_is_better", relative_slack=0.10),
    GateRule(metric="miss_p95_ms", direction="lower_is_better", relative_slack=0.10),
    GateRule(metric="ttft_p95_ms", direction="lower_is_better", relative_slack=0.10),
    GateRule(
        metric="cost_per_request_usd", direction="lower_is_better", relative_slack=0.05
    ),
    GateRule(
        metric="quality",
        direction="higher_is_better",
        absolute_slack=0.01,
        hard_limit=0.95,
    ),
    GateRule(
        metric="false_hit_rate",
        direction="lower_is_better",
        k=0.0,
        absolute_slack=0.002,
        hard_limit=0.005,
    ),
    GateRule(
        metric="rejected_rate",
        direction="lower_is_better",
        k=0.0,
        absolute_slack=0.005,
        hard_limit=0.02,
    ),
)

BASELINE_PATH = Path(__file__).with_name("baseline.json")


def standard_error(
    baseline: MetricStats, candidate: MetricStats, paired: bool
) -> float:
    """Standard error of the mean difference, paired when the seeds line up."""
    if paired and baseline.n > 1:
        diffs = [c - b for b, c in zip(baseline.values, candidate.values, strict=True)]
        return statistics.stdev(diffs) / math.sqrt(len(diffs))
    return math.sqrt(baseline.stdev**2 / baseline.n + candidate.stdev**2 / candidate.n)


def check_rule(
    rule: GateRule, baseline: MetricStats, candidate: MetricStats, paired: bool
) -> GateFinding:
    se = standard_error(baseline, candidate, paired)
    allowed = max(
        rule.k * se, rule.relative_slack * abs(baseline.mean), rule.absolute_slack
    )
    worse_by = (
        candidate.mean - baseline.mean
        if rule.direction == "lower_is_better"
        else baseline.mean - candidate.mean
    )
    if rule.direction == "lower_is_better":
        limit = baseline.mean + allowed
        if rule.hard_limit is not None:
            limit = min(limit, rule.hard_limit)
        passed = candidate.mean <= limit
    else:
        limit = baseline.mean - allowed
        if rule.hard_limit is not None:
            limit = max(limit, rule.hard_limit)
        passed = candidate.mean >= limit
    if passed:
        reason = "improved" if worse_by < 0 else "within_noise"
    elif rule.hard_limit is not None and limit == rule.hard_limit:
        reason = "hard_limit"
    else:
        reason = "regressed_beyond_noise"
    return GateFinding(
        metric=rule.metric,
        baseline=round(baseline.mean, 8),
        candidate=round(candidate.mean, 8),
        allowed_change=round(allowed, 8),
        limit=round(limit, 8),
        paired=paired,
        passed=passed,
        reason=reason,
    )


def run_gate(
    baseline: BenchmarkReport,
    candidate: BenchmarkReport,
    rules: tuple[GateRule, ...] = DEFAULT_RULES,
) -> GateResult:
    if baseline.trace_requests != candidate.trace_requests or (
        baseline.rate_rps != candidate.rate_rps
    ):
        raise ValueError("baseline_and_candidate_used_different_workloads")
    paired = baseline.seeds == candidate.seeds
    findings = tuple(
        check_rule(
            rule, baseline.metrics[rule.metric], candidate.metrics[rule.metric], paired
        )
        for rule in rules
    )
    return GateResult(
        candidate=candidate.config,
        baseline=baseline.config,
        passed=all(finding.passed for finding in findings),
        findings=findings,
    )


def load_report(path: Path = BASELINE_PATH) -> BenchmarkReport:
    return BenchmarkReport.model_validate(json.loads(path.read_text()))


def save_report(report: BenchmarkReport, path: Path = BASELINE_PATH) -> None:
    path.write_text(
        json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"
    )
