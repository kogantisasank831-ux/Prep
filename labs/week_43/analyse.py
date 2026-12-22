"""Check the data, read the result, and apply the rule written in the plan."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from labs.week_43.plan import Plan
from labs.week_43.simulate import Experiment, UserRow
from labs.week_43.stats import (
    SRM_ALPHA,
    Effect,
    Ratio,
    compare_users,
    compare_with_history,
    srm_p_value,
)

Verdict = Literal["invalid", "ship", "do not ship", "inconclusive"]
Getter = Callable[[UserRow], float]


@dataclass(frozen=True)
class Report:
    plan: Plan
    users: tuple[int, int]
    srm_p: float
    raw: Effect
    primary: Effect
    variance_removed: float
    thumbs: Effect
    seconds: Effect
    pence: Effect
    verdict: Verdict
    reason: str


def ratio(rows: list[UserRow], top: Getter, bottom: Getter) -> Ratio:
    return Ratio([top(r) for r in rows], [bottom(r) for r in rows])


def history(rows: list[UserRow], rate: float) -> list[float]:
    """Resolved requests above or below average before the test. New users get 0."""
    return [r.before_resolved - rate * r.before_requests for r in rows]


def decide(
    plan: Plan, srm_p: float, primary: Effect, seconds: Effect, pence: Effect
) -> tuple[Verdict, str]:
    """The order matters: broken data first, then harm, then benefit."""
    if srm_p < SRM_ALPHA:
        return "invalid", (
            "The arms are not the planned sizes, so users are missing from the data. "
            "Find the cause before reading any metric."
        )
    low, high = primary.interval(1 - plan.alpha)
    if plan.margin is None and high < 0:
        return "do not ship", "Resolution went down."
    if plan.margin is not None and high < -plan.margin:
        return "do not ship", "The loss is larger than the margin."
    for name, effect, limit in (
        ("seconds", seconds, plan.max_extra_seconds),
        ("pence", pence, plan.max_extra_pence),
    ):
        if effect.interval(1 - plan.alpha)[1] > limit:
            return "do not ship", f"The {name} guardrail could be over its limit."
    if plan.margin is not None:
        if low > -plan.margin:
            return "ship", "Any loss is smaller than the margin agreed in the plan."
        return "inconclusive", "The loss could still be larger than the margin."
    if low > 0:
        return "ship", "Resolution went up and the guardrails held."
    return "inconclusive", "The interval includes zero."


def analyse(experiment: Experiment) -> Report:
    plan = experiment.plan
    control, treatment = experiment.arm("control"), experiment.arm("treatment")
    srm_p = srm_p_value(len(control), len(treatment))

    def compare(top: Getter, bottom: Getter) -> Effect:
        return compare_users(ratio(control, top, bottom), ratio(treatment, top, bottom))

    def requests(r: UserRow) -> float:
        return r.requests

    def resolved(r: UserRow) -> float:
        return r.resolved

    everyone = control + treatment
    before = sum(r.before_requests for r in everyone)
    rate = sum(r.before_resolved for r in everyone) / before if before else 0.0
    primary, removed = compare_with_history(
        ratio(control, resolved, requests),
        ratio(treatment, resolved, requests),
        history(control, rate),
        history(treatment, rate),
    )
    seconds = compare(lambda r: r.seconds, requests)
    pence = compare(lambda r: r.pence, requests)
    verdict, reason = decide(plan, srm_p, primary, seconds, pence)
    return Report(
        plan=plan,
        users=(len(control), len(treatment)),
        srm_p=srm_p,
        raw=compare(resolved, requests),
        primary=primary,
        variance_removed=removed,
        thumbs=compare(lambda r: r.ups, lambda r: r.votes),
        seconds=seconds,
        pence=pence,
        verdict=verdict,
        reason=reason,
    )
