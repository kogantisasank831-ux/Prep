"""Week 43 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-43.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W43-Q081": "def resolved_share(users):\n    if not users:\n        raise ValueError('no requests')\n    return round(sum(r / n for r, n in users if n) / len(users), 3)\n",
    "W43-Q082": "def arm(bucket, treatment_share):\n    if not 0 <= treatment_share <= 1:\n        raise ValueError('share')\n    return 'treatment' if bucket <= round(treatment_share * 10000) else 'control'\n",
    "W43-Q083": "def users_needed(sd, effect):\n    if sd <= 0 or effect == 0:\n        raise ValueError('sd and effect')\n    return round(16 * sd ** 2 / effect)\n",
    "W43-Q084": "def interval(diff, se):\n    if se < 0:\n        raise ValueError('se')\n    return round(diff - 1.64 * se, 4), round(diff + 1.64 * se, 4)\n",
    "W43-Q085": "def count_arms(log):\n    counts = {}\n    for user, arm in log:\n        counts[arm] = counts.get(arm, 0) + 1\n    return counts\n",
    "W43-Q086": "def verdict(low, high):\n    if low > high:\n        raise ValueError('order')\n    middle = (low + high) / 2\n    return 'helped' if middle > 0 else 'harmed' if middle < 0 else 'unclear'\n",
    "W43-Q087": "def relative_change(control, treatment):\n    if control == 0:\n        raise ValueError('control is zero')\n    return round((treatment - control) * 100, 1)\n",
    "W43-Q088": "def srm(control, treatment, share):\n    total = control + treatment\n    if total == 0 or not 0 < share < 1:\n        raise ValueError('inputs')\n    return abs(treatment / total - share) > 0.02\n",
    "W43-Q089": "def user_pull(users):\n    bottom = sum(b for _, b in users)\n    if bottom <= 0:\n        raise ValueError('bottom')\n    rate = sum(t for t, _ in users) / bottom\n    return [round(t / b - rate, 4) for t, b in users]\n",
    "W43-Q090": "def ratio_se(pulls_a, pulls_b):\n    total = 0.0\n    for values in (pulls_a, pulls_b):\n        n = len(values)\n        if n < 2:\n            raise ValueError('need two users')\n        mean = sum(values) / n\n        total += sum((v - mean) ** 2 for v in values) / (n - 1)\n    return round(total ** 0.5, 4)\n",
    "W43-Q091": "def cheaper_model(low, high, margin):\n    if margin <= 0:\n        raise ValueError('margin')\n    if low <= 0 <= high:\n        return 'accept'\n    return 'reject' if high < 0 else 'more data'\n",
    "W43-Q092": "def first_stop(p_values, level=0.05):\n    return len(p_values) if p_values and p_values[-1] < level else None\n",
    "W43-Q093": "def diluted(effect, affected, per_arm):\n    if not 0 < affected <= 1:\n        raise ValueError('affected')\n    return {'average_effect': round(effect * affected, 4), 'everyone': round(per_arm / affected), 'triggered': round(per_arm)}\n",
    "W43-Q094": "def cuped_theta(y, x):\n    if len(y) != len(x) or len(y) < 2:\n        raise ValueError('lengths')\n    spread = sum(b * b for b in x)\n    if spread == 0:\n        return 0.0\n    return round(sum(a * b for a, b in zip(y, x)) / spread, 3)\n",
    "W43-Q095": "def all_assigned(assigned, answers):\n    totals = {}\n    for user, ok in answers:\n        if user in assigned:\n            n, good = totals.get(assigned[user], (0, 0))\n            totals[assigned[user]] = (n + 1, good + ok)\n    return {arm: round(good / n, 3) for arm, (n, good) in totals.items()}\n",
    "W43-Q096": "def decide(sizes_ok, low, high, guardrails_ok):\n    if low > 0:\n        return 'ship'\n    if not sizes_ok:\n        return 'invalid'\n    if high < 0 or not guardrails_ok:\n        return 'do not ship'\n    return 'inconclusive'\n",
    "W43-Q097": "from math import exp, sqrt\n\ndef evidence(diff, se, scale):\n    if se <= 0 or scale <= 0:\n        raise ValueError('inputs')\n    v, s = se ** 2, scale ** 2\n    return round(exp(diff ** 2 / (2 * v)), 2)\n",
    "W43-Q098": "def lucky_groups(p_values, level=0.05):\n    return sorted(g for g, p in p_values.items() if p < level)\n",
    "W43-Q099": "def average_winner(results):\n    wins = [d for d, se in results if d > 0]\n    return round(sum(wins) / len(wins), 2) if wins else None\n",
    "W43-Q100": "def mixed_versions(log):\n    seen = {}\n    for arm, version in log:\n        seen.setdefault(arm, set()).add(version)\n    return {arm: sorted(v, reverse=True) for arm, v in seen.items() if len(v) > 1}\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 43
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
    assert [q["id"] for q in questions] == [f"W43-Q{i:03d}" for i in range(1, 101)]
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-43.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-43.html").read_text()
    production = (ROOT / "content/weeks/week-43.md").read_text()
    beginner = (ROOT / "content/weeks/week-43-beginner.md").read_text()
    assert "/assessments/week-43.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-43/" in production
    assert "/assessments/week-43/" in beginner
