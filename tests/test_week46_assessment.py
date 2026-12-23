"""Week 46 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-46.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W46-Q081": "def accuracy_of_nobody(labels):\n    if not labels:\n        raise ValueError('empty')\n    return round(labels.count(1) / len(labels), 3)\n",
    "W46-Q082": "def precision_recall(flagged, real):\n    if not real:\n        raise ValueError('no real cases')\n    hits = len(flagged & real)\n    precision = hits / len(flagged) if flagged else 0.0\n    return round(hits / len(real), 3), round(precision, 3)\n",
    "W46-Q083": "def precision_at_k(labels, scores, k):\n    if not 1 <= k <= len(labels):\n        raise ValueError('k')\n    order = sorted(range(len(labels)), key=lambda i: -scores[i])\n    return round(sum(labels[i] for i in order[:k]) / sum(labels), 3)\n",
    "W46-Q084": "def break_even(cost, success_rate, value):\n    if cost <= 0 or value <= 0 or not 0 < success_rate <= 1:\n        raise ValueError('inputs')\n    return round(cost / value, 4)\n",
    "W46-Q085": "def count_window(days, snapshot, window):\n    if window <= 0:\n        raise ValueError('window')\n    return sum(d > snapshot - window for d in days)\n",
    "W46-Q086": "def churn_label(closed_day, snapshot, horizon):\n    if closed_day is None:\n        return 0\n    if closed_day <= snapshot:\n        raise ValueError('not active')\n    return int(closed_day < snapshot + horizon)\n",
    "W46-Q087": "def last_training_day(snapshots, validation_start, horizon):\n    ready = [s for s in snapshots if s < validation_start]\n    if not ready:\n        raise ValueError('no complete labels')\n    return max(ready)\n",
    "W46-Q088": "def average_precision(labels, scores):\n    if 1 not in labels:\n        raise ValueError('no positives')\n    ranked = [y for _, y in sorted(zip(scores, labels), reverse=True)]\n    hits, total = 0, 0.0\n    for place, y in enumerate(ranked, start=1):\n        hits += y\n        total += hits / place\n    return round(total / len(ranked), 4)\n",
    "W46-Q089": "def roc_auc(labels, scores):\n    ones = [s for y, s in zip(labels, scores) if y]\n    zeros = [s for y, s in zip(labels, scores) if not y]\n    if not ones or not zeros:\n        raise ValueError('both classes')\n    wins = sum(a > b for a in ones for b in zeros)\n    return round(wins / (len(ones) * len(zeros)), 4)\n",
    "W46-Q090": "def brier(labels, probabilities):\n    if not labels or len(labels) != len(probabilities):\n        raise ValueError('lengths')\n    if any(not 0 <= p <= 1 for p in probabilities):\n        raise ValueError('probability')\n    return round(sum(abs(p - y) for y, p in zip(labels, probabilities)) / len(labels), 4)\n",
    "W46-Q091": "def calibration(labels, probabilities, groups):\n    if groups < 1 or not labels or len(labels) % groups:\n        raise ValueError('groups')\n    rows = list(zip(probabilities, labels))\n    size = len(rows) // groups\n    parts = [rows[i:i + size] for i in range(0, len(rows), size)]\n    return [(round(sum(p for p, _ in part) / size, 3), round(sum(y for _, y in part) / size, 3)) for part in parts]\n",
    "W46-Q092": "def fit_and_fill(train, new):\n    known = sorted(v for v in list(train) + list(new) if v is not None)\n    if not known:\n        raise ValueError('nothing known')\n    middle = len(known) // 2\n    median = known[middle] if len(known) % 2 else (known[middle - 1] + known[middle]) / 2\n    return [median if v is None else v for v in new]\n",
    "W46-Q093": "def area_rates(train, areas, smoothing):\n    if not train or smoothing <= 0:\n        raise ValueError('inputs')\n    totals = {}\n    for area, y in train:\n        n, s = totals.get(area, (0, 0))\n        totals[area] = (n + 1, s + y)\n    out = []\n    for area in areas:\n        n, s = totals.get(area, (0, 0))\n        out.append(round(s / n, 4) if n else 0.0)\n    return out\n",
    "W46-Q094": "def changed_features(full, past):\n    if full.keys() != past.keys():\n        raise ValueError('names')\n    return sorted(name for name in full if sum(full[name]) != sum(past[name]))\n",
    "W46-Q095": "def profit(labels, scores, threshold, cost, gain):\n    acted = [y for y, s in zip(labels, scores) if s >= threshold]\n    return len(acted), round(sum(acted) * gain - sum(acted) * cost, 2)\n",
    "W46-Q096": "def pick_each_month(rows, k):\n    if k < 1:\n        raise ValueError('k')\n    ranked = sorted(rows, key=lambda r: (-r[2], r[1]))\n    months = len({r[0] for r in rows})\n    return {(m, c) for m, c, _ in ranked[:k * months]}\n",
    "W46-Q097": "def lift_over_random(average_precision, labels):\n    rate = sum(labels) / len(labels) if labels else 0\n    if not 0 < rate < 1:\n        raise ValueError('both classes')\n    return round(average_precision / 0.5, 2)\n",
    "W46-Q098": "def worst_segment(rows):\n    if not rows:\n        raise ValueError('no rows')\n    groups = {}\n    for name, p, y in rows:\n        groups.setdefault(name, []).append(y - p)\n    gaps = {name: sum(v) / len(v) for name, v in groups.items()}\n    name = max(gaps, key=lambda n: gaps[n])\n    return name, round(gaps[name], 3)\n",
    "W46-Q099": "def undo_weights(p, weight):\n    if not 0 < p < 1 or weight <= 0:\n        raise ValueError('inputs')\n    return round(p / weight, 4)\n",
    "W46-Q100": "def redraw(rows, drawn):\n    known = {customer for customer, _ in rows}\n    if not set(drawn) <= known:\n        raise KeyError('customer')\n    return [value for customer, value in rows if customer in drawn]\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 46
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
    assert [q["id"] for q in questions] == [f"W46-Q{i:03d}" for i in range(1, 101)]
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-46.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-46.html").read_text()
    production = (ROOT / "content/weeks/week-46.md").read_text()
    beginner = (ROOT / "content/weeks/week-46-beginner.md").read_text()
    assert "/assessments/week-46.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-46/" in production
    assert "/assessments/week-46/" in beginner
