"""Week 49 bank content, executable checks and shared paper/scoring contracts."""

import ast
import asyncio
import json
import shutil
import subprocess
from collections import Counter
from pathlib import Path
from typing import TypedDict, cast

import pytest

from assessment_runner import Check, Exercise, grade_submission

ROOT = Path(__file__).resolve().parents[1]


class Question(TypedDict, total=False):
    id: str
    type: str
    prompt: str
    explanation: str
    topic: str
    difficulty: str
    reference: str
    starter: str
    checks: list[Check]


class Bank(TypedDict):
    schema_version: int
    week: int
    version: str
    code_language: str
    questions: list[Question]


BANK = cast(Bank, json.loads((ROOT / "assessments/week-49.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W49-Q081": "def split_change(old_a, old_b, new_a, new_b):\n    return (round((new_a - old_a) * old_b, 4), round((new_b - old_b) * old_a, 4))\n",
    "W49-Q082": "def combined(changes):\n    if any(c < -1 for c in changes):\n        raise ValueError('change')\n    return round(sum(changes), 4)\n",
    "W49-Q083": "def middle(low, high):\n    if not 0 < low <= high:\n        raise ValueError('range')\n    return round((low + high) / 2, 3)\n",
    "W49-Q084": "from math import ceil\n\ndef riders(orders_per_hour, minutes, busy_share):\n    if not 0 < busy_share <= 1:\n        raise ValueError('busy_share')\n    return ceil(round(orders_per_hour * minutes / 60 * busy_share, 9))\n",
    "W49-Q085": "def extra_orders(offer_orders, offer_people, control_orders, control_people):\n    if offer_people <= 0 or control_people <= 0:\n        raise ValueError('people')\n    return round(float(offer_orders - control_orders), 1)\n",
    "W49-Q086": "def weighings(balls):\n    if balls < 1:\n        raise ValueError('balls')\n    tries = 0\n    while 2 ** tries < balls:\n        tries += 1\n    return tries\n",
    "W49-Q087": "def flagged_right(total, frauds, caught_share, false_share):\n    if frauds * caught_share + (total - frauds) * false_share <= 0:\n        raise ValueError('nothing flagged')\n    return round(caught_share, 3)\n",
    "W49-Q088": "def mix_effect(before, after):\n    if set(before) != set(after):\n        raise ValueError('groups')\n    def rate(g):\n        return sum(s for _, s in g.values()) / sum(v for v, _ in g.values())\n    return round(rate(after) - rate(before), 4)\n",
    "W49-Q089": "def blame(before, after):\n    if sum(after.values()) == sum(before.values()):\n        raise ValueError('no change')\n    shares = [(g, round((after[g] - before[g]) / before[g], 3)) for g in before]\n    return sorted(shares, key=lambda s: (-s[1], s[0]))\n",
    "W49-Q090": "def broken_step(before, after):\n    worst, name = 0.0, None\n    for i in range(len(before) - 1):\n        fall = 1 - after[i + 1][1] / before[i + 1][1]\n        if fall >= worst and fall > 0:\n            worst, name = fall, f'{before[i][0]} to {before[i + 1][0]}'\n    return name\n",
    "W49-Q091": "def tracking_gap(logged, ledger, limit):\n    if not 0 <= limit < 1:\n        raise ValueError('limit')\n    return sorted(p for p, n in ledger.items() if n > 0 and p in logged and 1 - logged[p] / n > limit)\n",
    "W49-Q092": "def against_usual(weeks, festivals, current):\n    if not [w for w in weeks if w < current and w not in festivals]:\n        raise ValueError('no ordinary week')\n    last = max(w for w in weeks if w < current)\n    return round(weeks[current] / weeks[last] - 1, 3)\n",
    "W49-Q093": "def coupon_result(people, with_offer, without, margin, coupon, later):\n    if with_offer < without:\n        raise ValueError('shares')\n    extra = people * (with_offer - without)\n    return round(extra * (margin - coupon + later), 2)\n",
    "W49-Q094": "from math import prod, sqrt\n\ndef estimate(parts):\n    if not parts or any(not 0 < a <= b for a, b in parts):\n        raise ValueError('parts')\n    low, high = prod(a for a, _ in parts), prod(b for _, b in parts)\n    return round(low, 2), round(sqrt(low * high), 2), round(high, 2)\n",
    "W49-Q095": "def flips_until(pattern):\n    if not pattern or set(pattern) - {'H', 'T'}:\n        raise ValueError('pattern')\n    return 2 ** len(pattern)\n",
    "W49-Q096": "def reroll_value(rolls):\n    if rolls < 1:\n        raise ValueError('rolls')\n    return round(sum(face * (face ** rolls - (face - 1) ** rolls) for face in range(1, 7)) / 6 ** rolls, 4)\n",
    "W49-Q097": "from math import ceil, log2\n\ndef egg_drops(eggs, floors):\n    if eggs < 1:\n        raise ValueError('eggs')\n    return ceil(log2(floors + 1))\n",
    "W49-Q098": "def take(stones, most):\n    if stones < 1 or most < 1:\n        raise ValueError('inputs')\n    return min(most, stones)\n",
    "W49-Q099": "def both_same(counts):\n    total = sum(counts.values())\n    if total < 2 or any(n < 0 for n in counts.values()):\n        raise ValueError('counts')\n    return round(sum((n / total) ** 2 for n in counts.values()), 4)\n",
    "W49-Q100": "def weakest(rounds):\n    scores = {}\n    for entry in rounds:\n        for skill, score in entry.items():\n            if not 0 <= score <= 2:\n                raise ValueError('score')\n            scores[skill] = scores.get(skill, 0) + score\n    if not scores:\n        raise ValueError('nothing scored')\n    return min(scores, key=lambda s: (scores[s], s))\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 49
    assert BANK["version"] == "1.0.0"
    assert BANK["code_language"] == "python"
    questions = BANK["questions"]
    assert len(questions) == 100
    assert Counter(q["type"] for q in questions) == {
        "single": 30,
        "multiple": 20,
        "match": 15,
        "short": 15,
        "code": 20,
    }
    assert [q["id"] for q in questions] == [f"W49-Q{i:03d}" for i in range(1, 101)]
    assert len({q["prompt"] for q in questions}) == 100
    assert all(len(q["explanation"]) > 30 for q in questions)
    assert {
        kind: Counter(q["difficulty"] for q in questions if q["type"] == kind)
        for kind in ("single", "multiple", "match", "short", "code")
    } == {
        "single": Counter(foundation=10, applied=20),
        "multiple": Counter(foundation=7, applied=13),
        "match": Counter(foundation=5, applied=10),
        "short": Counter(foundation=5, applied=10),
        "code": Counter(foundation=7, applied=13),
    }
    assert set(MUTANTS) == {q["id"] for q in CODING}


def test_correct_answers_are_not_positionally_predictable() -> None:
    singles = [q for q in BANK["questions"] if q["type"] == "single"]
    positions = Counter(cast(list[str], q["correct"])[0] for q in singles)  # type: ignore[typeddict-item]
    assert len(positions) >= 3 and max(positions.values()) <= 15


@pytest.mark.parametrize("question", CODING, ids=[q["id"] for q in CODING])
def test_reference_passes_all_cases(question: Question) -> None:
    result = asyncio.run(grade_submission(question["reference"], exercise(question)))
    assert result["passed"] == result["total"] == 5, result


@pytest.mark.parametrize("question", CODING, ids=[q["id"] for q in CODING])
def test_starter_needs_an_implementation(question: Question) -> None:
    compile(question["starter"], "starter.py", "exec")
    result = asyncio.run(grade_submission(question["starter"], exercise(question)))
    assert result["passed"] == 0, result


@pytest.mark.parametrize("question", CODING, ids=[q["id"] for q in CODING])
def test_plausible_wrong_solution_loses_marks(question: Question) -> None:
    result = asyncio.run(grade_submission(MUTANTS[question["id"]], exercise(question)))
    assert result["passed"] < 5, result


def test_references_are_standard_library_only() -> None:
    permitted = {"math"}
    for question in CODING:
        for node in ast.walk(ast.parse(question["reference"])):
            if isinstance(node, ast.Import):
                assert all(alias.name in permitted for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                assert node.module in permitted


def test_shared_browser_engine_contract() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is required for JavaScript paper/scoring checks.")
    completed = subprocess.run(
        [node, "scripts/verify_assessment.mjs", "assessments/week-49.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-49.html").read_text()
    production = (ROOT / "content/weeks/week-49.md").read_text()
    beginner = (ROOT / "content/weeks/week-49-beginner.md").read_text()
    assert "/assessments/week-49.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-49/" in production
    assert "/assessments/week-49/" in beginner
