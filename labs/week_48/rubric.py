"""Score the structure of a written case answer: seven areas, 0 to 3 each.

It checks that the parts are there and that they fit together. It cannot judge
whether your idea would work for the customer. Ask a person that.
"""

from __future__ import annotations

import re

from labs.week_48.cases import get_case
from labs.week_48.models import (
    AREAS,
    Area,
    AreaScore,
    Branch,
    CaseAnswer,
    FirstVersion,
    Review,
)

MAX_WEEKS = 6
MAX_CLOSING_WORDS = 90
_DIGIT = re.compile(r"\d")


def _area(area: Area, checks: tuple[tuple[bool, str], ...]) -> AreaScore:
    gaps = tuple(advice for ok, advice in checks if not ok)
    return AreaScore(area=area, score=len(checks) - len(gaps), gaps=gaps)


def widest_branch(branches: tuple[Branch, ...]) -> Branch | None:
    """The part where the fixable share is largest, not simply the largest part."""
    return max(branches, key=lambda branch: branch.reach, default=None)


def _aims_at_widest(answer: CaseAnswer, version: FirstVersion | None) -> bool:
    widest = widest_branch(answer.branches)
    if version is None or widest is None:
        return False
    return version.branch == widest.name or bool(version.why_not_largest.strip())


def review(answer: CaseAnswer, round_minutes: int = 60) -> Review:
    case = get_case(answer.case)
    measure, version = answer.measure, answer.first_version
    shares = sum(branch.share_percent for branch in answer.branches)
    names = {branch.name for branch in answer.branches}
    on_target = _aims_at_widest(answer, version)
    areas = (
        _area(
            "goal",
            (
                (len(answer.questions) >= 5, "ask at least five questions first"),
                (
                    measure is not None
                    and bool(_DIGIT.search(measure.today))
                    and bool(_DIGIT.search(measure.target)),
                    "give the measure a number for today and a target",
                ),
                (
                    measure is not None and bool(measure.must_not_get_worse.strip()),
                    "name something that must not get worse",
                ),
            ),
        ),
        _area(
            "people",
            (
                (len(answer.people) >= 2, "name at least two groups of people"),
                (
                    bool(answer.people)
                    and all(p.decides.strip() for p in answer.people),
                    "say what each group decides",
                ),
                (
                    version is not None and bool(version.used_by.strip()),
                    "say who uses the first version",
                ),
            ),
        ),
        _area(
            "data",
            (
                (len(answer.sources) >= 2, "name at least two data sources"),
                (
                    bool(answer.sources)
                    and all(s.owner.strip() for s in answer.sources),
                    "give each source an owner",
                ),
                (
                    any(s.problem.strip() for s in answer.sources),
                    "say what is wrong with the data",
                ),
            ),
        ),
        _area(
            "breakdown",
            (
                (
                    len(answer.branches) >= 3,
                    "split the problem into three or more parts",
                ),
                (95 <= shares <= 105, f"shares add up to {shares:g}%, not about 100%"),
                (
                    bool(answer.branches)
                    and all(b.evidence.strip() for b in answer.branches),
                    "say how you know, or would find out, each share",
                ),
            ),
        ),
        _area(
            "slice",
            (
                (on_target, "aim at the part with the most to fix, or say why not"),
                (
                    version is not None and version.weeks <= MAX_WEEKS,
                    f"make the first version {MAX_WEEKS} weeks or less",
                ),
                (
                    version is not None and len(version.left_out) >= 2,
                    "name two things that you leave out",
                ),
            ),
        ),
        _area(
            "risk",
            (
                (
                    len([r for r in answer.risks if r.control.strip()]) >= 2,
                    "give two risks, each with what you would do",
                ),
                (
                    version is not None and bool(version.person_checks.strip()),
                    "say which person checks the output",
                ),
                (bool(answer.stop_if.strip()), "say what result would make you stop"),
            ),
        ),
        _area(
            "close",
            (
                (bool(answer.closing.strip()), "end with a short recommendation"),
                (
                    0 < len(answer.closing.split()) <= MAX_CLOSING_WORDS,
                    f"keep the closing to {MAX_CLOSING_WORDS} words",
                ),
                (bool(_DIGIT.search(answer.closing)), "put one number in the closing"),
            ),
        ),
    )
    assert tuple(area.area for area in areas) == AREAS
    warnings: list[str] = []
    if len(answer.questions) < 3:
        warnings.append("solution before questions")
    if version is not None and version.branch not in names:
        warnings.append("first version fits no part of the breakdown")
    elif answer.branches and not on_target:
        warnings.append("first version misses the biggest fixable part")
    if answer.minutes_used > round_minutes:
        warnings.append("over time")
    total = sum(area.score for area in areas)
    lowest = min(area.score for area in areas)
    if total >= 18 and lowest >= 2 and not warnings:
        verdict = "ready"
    elif total >= 13 and len(warnings) <= 1:
        verdict = "nearly"
    else:
        verdict = "practise again"
    return Review.model_validate(
        {
            "case": case.id,
            "areas": areas,
            "total": total,
            "warnings": tuple(warnings),
            "verdict": verdict,
        }
    )
