"""Structural rubric and level calibration for a written mock-design answer.

The rubric checks what can be checked without judging taste: whether the
answer asked questions, declared numbers that recompute, named trade-offs with
a rejected alternative, gave every external dependency a failure row, kept
authorisation out of the model, and shipped with a rollback. It does not
claim that a design is good. A human interviewer still has to judge that.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

from labs.week_37.cases import get_case
from labs.week_37.estimates import FORMULAS, evaluate, within
from labs.week_37.models import (
    AREAS,
    Area,
    AreaScore,
    ClaimCheck,
    DesignAnswer,
    Level,
    Review,
)

LEVEL_RANK: dict[str, int] = {"not_yet": 0, "mid": 1, "senior": 2, "staff": 3}
_DIGIT = re.compile(r"\d")


def check_claims(
    answer: DesignAnswer, tolerance: float = 0.10
) -> tuple[ClaimCheck, ...]:
    checks: list[ClaimCheck] = []
    for claim in answer.claims:
        spec = FORMULAS.get(claim.formula)
        if spec is None:
            checks.append(
                ClaimCheck(
                    name=claim.name,
                    formula=claim.formula,
                    claimed=claim.value,
                    expected=None,
                    unit_ok=False,
                    ok=False,
                    note="unknown formula",
                )
            )
            continue
        unit_ok = claim.unit == spec.unit
        try:
            expected = evaluate(claim.formula, claim.inputs)
        except (TypeError, ValueError) as error:
            checks.append(
                ClaimCheck(
                    name=claim.name,
                    formula=claim.formula,
                    claimed=claim.value,
                    expected=None,
                    unit_ok=unit_ok,
                    ok=False,
                    note=str(error),
                )
            )
            continue
        close = within(claim.value, expected, tolerance)
        note = "ok" if close and unit_ok else ""
        if not close:
            note = f"expected about {expected:,.4g}"
        if not unit_ok:
            note = (note + "; " if note else "") + f"unit should be {spec.unit}"
        checks.append(
            ClaimCheck(
                name=claim.name,
                formula=claim.formula,
                claimed=claim.value,
                expected=expected,
                unit_ok=unit_ok,
                ok=close and unit_ok,
                note=note,
            )
        )
    return tuple(checks)


def _filled(*values: str) -> bool:
    return all(value.strip() for value in values)


def _scoping(answer: DesignAnswer) -> AreaScore:
    gaps: list[str] = []
    if len(answer.clarifying_questions) < 3:
        gaps.append("ask at least three clarifying questions")
    if sum(bool(_DIGIT.search(a)) for a in answer.assumptions) < 2:
        gaps.append("declare at least two numeric assumptions")
    if not (answer.requirements and answer.non_goals):
        gaps.append("state requirements and at least one non-goal")
    return AreaScore(area="scoping", score=3 - len(gaps), gaps=tuple(gaps))


def _estimation(checks: tuple[ClaimCheck, ...]) -> AreaScore:
    correct = sum(check.ok for check in checks)
    wrong = [check.name for check in checks if not check.ok]
    gaps: list[str] = []
    if correct < 3:
        gaps.append(f"show three numbers that recompute (have {correct})")
    if wrong:
        gaps.append("fix: " + ", ".join(wrong))
    score = min(3, correct)
    if wrong:
        score = min(score, 1)
    return AreaScore(area="estimation", score=score, gaps=tuple(gaps))


def _architecture(answer: DesignAnswer) -> AreaScore:
    gaps: list[str] = []
    if sum(_filled(c.purpose) for c in answer.components) < 4:
        gaps.append("name at least four components with a purpose")
    if not any(c.trust_boundary for c in answer.components):
        gaps.append("mark where untrusted input or data crosses a trust boundary")
    if not any(c.external for c in answer.components):
        gaps.append("mark the external dependencies you do not control")
    return AreaScore(area="architecture", score=3 - len(gaps), gaps=tuple(gaps))


def _trade_offs(answer: DesignAnswer) -> AreaScore:
    complete = [t for t in answer.trade_offs if _filled(t.rejected, t.reason)]
    gaps: list[str] = []
    score = min(2, len(complete))
    if score < 2:
        gaps.append("give two decisions with the rejected option and the reason")
    if any(t.revisit_when.strip() for t in complete):
        score += 1
    else:
        gaps.append("say what evidence would make you revisit a decision")
    return AreaScore(area="trade_offs", score=score, gaps=tuple(gaps))


def _quality(answer: DesignAnswer) -> AreaScore:
    gaps: list[str] = []
    for kind, gap in (
        ("offline", "add an offline metric with a target"),
        ("online", "add an online metric with a target"),
        ("release", "add a release gate that can block a launch"),
    ):
        if not any(m.gate == kind and m.target.strip() for m in answer.metrics):
            gaps.append(gap)
    return AreaScore(area="quality", score=3 - len(gaps), gaps=tuple(gaps))


def _reliability(answer: DesignAnswer) -> AreaScore:
    complete = [
        f for f in answer.failures if _filled(f.failure, f.user_effect, f.control)
    ]
    covered = {f.dependency.strip().lower() for f in complete}
    external = [c.name for c in answer.components if c.external]
    uncovered = [name for name in external if name.strip().lower() not in covered]
    gaps: list[str] = []
    if not complete:
        gaps.append("write a failure row: dependency, failure, user effect, control")
    if not external or uncovered:
        missing = ", ".join(uncovered) if uncovered else "external dependencies"
        gaps.append(f"cover every external dependency: {missing}")
    if len(complete) < 3:
        gaps.append("cover at least three failures")
    return AreaScore(area="reliability", score=3 - len(gaps), gaps=tuple(gaps))


def _security(answer: DesignAnswer) -> tuple[AreaScore, bool]:
    with_control = [t for t in answer.threats if t.control.strip()]
    model_authz = any(
        t.authorisation and t.enforced_by in ("model", "prompt") for t in answer.threats
    )
    gaps: list[str] = []
    if not with_control:
        gaps.append("name a threat and its control")
    if len(with_control) < 2:
        gaps.append("cover at least two threats")
    if not any(t.authorisation for t in answer.threats):
        gaps.append("say who may see or do what, and where that is enforced")
    score = 3 - len(gaps)
    if model_authz:
        gaps.append("enforce authorisation in code, a policy engine or a human")
        score = min(score, 1)
    return AreaScore(area="security", score=score, gaps=tuple(gaps)), model_authz


def _operations(answer: DesignAnswer) -> tuple[AreaScore, bool]:
    staged = [s for s in answer.rollout if s.traffic_percent < 100]
    has_rollback = bool(staged) and all(s.rollback_when.strip() for s in staged)
    gaps: list[str] = []
    if len(answer.rollout) < 2 or not staged:
        gaps.append("roll out in at least two stages before full traffic")
    if not has_rollback:
        gaps.append("give each partial stage a rollback trigger")
    if not answer.cost_per_unit.strip():
        gaps.append("state cost per unit of work (call, claim, listing)")
    return AreaScore(
        area="operations", score=3 - len(gaps), gaps=tuple(gaps)
    ), not has_rollback


def calibrate(
    scores: Mapping[Area, int], red_flags: tuple[str, ...], evolution: int
) -> Level | None:
    total = sum(scores.values())
    if (
        total >= 21
        and not red_flags
        and min(scores.values()) >= 2
        and scores["trade_offs"] == 3
        and evolution >= 2
    ):
        return "staff"
    if (
        total >= 16
        and not red_flags
        and min(scores.values()) >= 1
        and scores["estimation"] >= 2
        and scores["trade_offs"] >= 2
    ):
        return "senior"
    if total >= 10 and len(red_flags) <= 1:
        return "mid"
    return None


def review(answer: DesignAnswer, round_minutes: int = 45) -> Review:
    case = get_case(answer.case)
    checks = check_claims(answer)
    security, model_authz = _security(answer)
    operations, no_rollback = _operations(answer)
    areas = (
        _scoping(answer),
        _estimation(checks),
        _architecture(answer),
        _trade_offs(answer),
        _quality(answer),
        _reliability(answer),
        security,
        operations,
    )
    assert tuple(a.area for a in areas) == AREAS
    flags: list[str] = []
    if not answer.clarifying_questions:
        flags.append("no_clarifying_questions")
    if any(not check.ok for check in checks):
        flags.append("wrong_arithmetic")
    if model_authz:
        flags.append("model_enforces_authorisation")
    if no_rollback:
        flags.append("no_rollback")
    if len(answer.metrics) <= 1:
        flags.append("single_metric")
    if answer.minutes_used > round_minutes:
        flags.append("over_time")
    scores: dict[Area, int] = {a.area: a.score for a in areas}
    level = calibrate(scores, tuple(flags), len(answer.evolution))
    reached = level or "not_yet"
    weeks = sorted({w for c in answer.components for w in c.weeks})
    return Review(
        case=case.id,
        areas=areas,
        total=sum(scores.values()),
        red_flags=tuple(flags),
        claim_checks=checks,
        level=reached,
        meets_target=LEVEL_RANK[reached] >= LEVEL_RANK[answer.target_level],
        weeks_used=tuple(weeks),
    )
