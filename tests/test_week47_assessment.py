"""Week 47 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-47.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W47-Q081": "def gini(positives, total):\n    if total <= 0 or not 0 <= positives <= total:\n        raise ValueError('counts')\n    p = positives / total\n    return round(p * (1 - p), 4)\n",
    "W47-Q082": "def gain(left, right):\n    if not left or not right:\n        raise ValueError('empty side')\n    def impurity(rows):\n        p = sum(rows) / len(rows)\n        return 2 * p * (1 - p)\n    n = len(left) + len(right)\n    after = (impurity(left) + impurity(right)) / 2\n    return round(impurity(left + right) - after, 4)\n",
    "W47-Q083": "def average_votes(trees):\n    if not trees or len({len(t) for t in trees}) != 1:\n        raise ValueError('trees')\n    return [round(max(row), 3) for row in zip(*trees)]\n",
    "W47-Q084": "from math import exp\n\ndef mistakes(labels, raw):\n    if len(labels) != len(raw):\n        raise ValueError('lengths')\n    return [round(y - r, 4) for y, r in zip(labels, raw)]\n",
    "W47-Q085": "def add_step(raw, correction, learning_rate):\n    if not 0 < learning_rate <= 1:\n        raise ValueError('learning rate')\n    return [round(learning_rate * (r + c), 4) for r, c in zip(raw, correction)]\n",
    "W47-Q086": "def caught(rows, per_day):\n    total = sum(f for _, _, f in rows)\n    if per_day < 1 or total == 0:\n        raise ValueError('inputs')\n    days = {}\n    for day, score, fraud in rows:\n        days.setdefault(day, []).append((score, fraud))\n    found = sum(f for v in days.values() for _, f in sorted(v, reverse=True)[:per_day])\n    return round(found / (per_day * len(days)), 3)\n",
    "W47-Q087": "def best_round(scores):\n    if not scores:\n        raise ValueError('empty')\n    return len(scores)\n",
    "W47-Q088": "def best_cut(values, labels):\n    points = sorted(set(values))\n    if len(points) < 2:\n        raise ValueError('nothing to split')\n    def cost(rows):\n        p = sum(rows) / len(rows)\n        return 2 * p * (1 - p)\n    best = None\n    for a, b in zip(points, points[1:]):\n        cut = (a + b) / 2\n        left = [y for v, y in zip(values, labels) if v <= cut]\n        right = [y for v, y in zip(values, labels) if v > cut]\n        total = round(cost(left) + cost(right), 9)\n        if best is None or total < best[0]:\n            best = (total, cut)\n    return best[1]\n",
    "W47-Q089": "def stop_after(scores, patience):\n    if not scores or patience < 1:\n        raise ValueError('inputs')\n    best, best_at = scores[0], 1\n    for i, score in enumerate(scores[1:], start=2):\n        if score > best:\n            best, best_at = score, i\n        elif i - best_at >= patience:\n            pass\n    return best_at\n",
    "W47-Q090": "def leaf_step(labels, probabilities, l2):\n    bottom = sum(p * (1 - p) for p in probabilities)\n    if l2 < 0 or bottom == 0:\n        raise ValueError('inputs')\n    return round(sum(y - p for y, p in zip(labels, probabilities)) / bottom, 3)\n",
    "W47-Q091": "def split_then_copy(rows, cut_day, times):\n    if times < 1:\n        raise ValueError('times')\n    train = [i for d, i, f in rows if d < cut_day for _ in range(times if f else 1)]\n    test = [i for d, i, f in rows if d >= cut_day for _ in range(times if f else 1)]\n    return train, test\n",
    "W47-Q092": "from math import sqrt\n\ndef agreement(a, b):\n    if len(a) != len(b) or len(a) < 2:\n        raise ValueError('lengths')\n    ma, mb = sum(a) / len(a), sum(b) / len(b)\n    va, vb = sum((x - ma) ** 2 for x in a), sum((y - mb) ** 2 for y in b)\n    if va == 0 or vb == 0:\n        raise ValueError('constant')\n    return round(sum(x * y for x, y in zip(a, b)) / sqrt(va * vb), 3)\n",
    "W47-Q093": "def importance(base, shuffled):\n    if any(not scores for scores in shuffled.values()):\n        raise ValueError('empty')\n    drops = [(name, round(sum(s) / len(s), 3)) for name, s in shuffled.items()]\n    return sorted(drops, key=lambda d: (-d[1], d[0]))\n",
    "W47-Q094": "def tree_forecast(xs, ys, cut, x):\n    side = [y for v, y in zip(xs, ys) if v <= cut]\n    if not side:\n        raise ValueError('empty side')\n    return round(sum(side) / len(side), 2)\n",
    "W47-Q095": "def usable_rows(rows, today, delay):\n    if delay < 0:\n        raise ValueError('delay')\n    return [i for day, i in rows if day <= today]\n",
    "W47-Q096": "from math import sqrt\n\ndef volume_alarm(history, today, limit):\n    if len(history) < 2:\n        raise ValueError('history')\n    mean = sum(history) / len(history)\n    sd = sqrt(sum((h - mean) ** 2 for h in history) / (len(history) - 1))\n    if sd == 0:\n        raise ValueError('no variation')\n    return today > max(history)\n",
    "W47-Q097": "def last_hour(times):\n    if any(a > b for a, b in zip(times, times[1:])):\n        raise ValueError('order')\n    return [sum(t - e <= 1 for e in times) for i, t in enumerate(times)]\n",
    "W47-Q098": "def verdict(low, high, faster):\n    if low > high or faster not in ('A', 'B'):\n        raise ValueError('inputs')\n    if low > 0:\n        return 'A'\n    if high < 0:\n        return 'B'\n    return 'A' if low + high > 0 else 'B'\n",
    "W47-Q099": "def flag_combination(payment, usual):\n    if usual <= 0:\n        raise ValueError('usual')\n    return bool(payment['online'] + (payment['device_age_days'] < 30) + (payment['amount'] > 2 * usual) >= 2)\n",
    "W47-Q100": "def weak_weeks(rows, floor):\n    if not 0 < floor <= 1:\n        raise ValueError('floor')\n    weeks = {}\n    for week, caught in rows:\n        weeks.setdefault(week, []).append(caught)\n    return sorted(weeks) if sum(c for _, c in rows) / max(len(rows), 1) < floor else []\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 47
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
    assert [q["id"] for q in questions] == [f"W47-Q{i:03d}" for i in range(1, 101)]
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-47.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-47.html").read_text()
    production = (ROOT / "content/weeks/week-47.md").read_text()
    beginner = (ROOT / "content/weeks/week-47-beginner.md").read_text()
    assert "/assessments/week-47.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-47/" in production
    assert "/assessments/week-47/" in beginner
