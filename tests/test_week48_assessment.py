"""Week 48 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-48.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W48-Q081": "def reach(share, fixable):\n    if not (0 <= share <= 1 and 0 <= fixable <= 1):\n        raise ValueError('shares')\n    return round(share, 4)\n",
    "W48-Q082": "def missing_topics(asked):\n    order = ['goal', 'people', 'money', 'process', 'data', 'limits']\n    return [topic for topic in order if topic not in asked]\n",
    "W48-Q083": "def saving(visits, works, cost):\n    if not 0 <= works <= 1:\n        raise ValueError('works')\n    return round(visits * works), round(visits * works * cost)\n",
    "W48-Q084": "def plain(right, total):\n    if total <= 0 or not 0 <= right <= total:\n        raise ValueError('counts')\n    return f'about {total - right} in 100 are wrong'\n",
    "W48-Q085": "def shares(counts):\n    top = max(counts.values(), default=0)\n    if top == 0:\n        return {}\n    return {cause: round(100 * n / top) for cause, n in counts.items()}\n",
    "W48-Q086": "def risky_words(text, words):\n    return [word for word in words if word in text]\n",
    "W48-Q087": "def must_move(total, on_time_now, on_time_target):\n    return round(total * (100 - on_time_now) / 100) - round(total * 5 / 100)\n",
    "W48-Q088": "def best_start(parts):\n    if not parts:\n        raise ValueError('no parts')\n    return max(parts, key=lambda part: part[1])[0]\n",
    "W48-Q089": "from math import sqrt\n\ndef wilson(hits, total):\n    if total <= 0 or not 0 <= hits <= total:\n        raise ValueError('counts')\n    p = hits / total\n    spread = 1.96 * sqrt(p * (1 - p) / total)\n    return round(p - spread, 2), round(p + spread, 2)\n",
    "W48-Q090": "def suspicious_default(options, records, limit):\n    if not options:\n        raise ValueError('options')\n    if not records:\n        return False\n    return max(records.count(o) for o in options) / len(records) > limit\n",
    "W48-Q091": "def likely_doubles(payments):\n    pairs = []\n    for i, (id1, system1, tax1, amount1) in enumerate(payments):\n        for id2, system2, tax2, amount2 in payments[i + 1:]:\n            if tax1 == tax2 and amount1 == amount2:\n                pairs.append((id1, id2, amount1))\n    return pairs\n",
    "W48-Q092": "def next_box(boxes, today):\n    return min(boxes, key=lambda box: box[1])[0] if boxes else None\n",
    "W48-Q093": "def missing_documents(required, received):\n    names = {name for name, _ in received}\n    return [name for name in required if name not in names]\n",
    "W48-Q094": "def plan(requests, days, slack):\n    left = days\n    chosen = []\n    for name, size, has_date in requests:\n        if size <= left:\n            chosen.append(name)\n            left -= size\n    return chosen\n",
    "W48-Q095": "def headline_early(reply, words, limit):\n    return any(word.lower() in reply.lower() for word in words)\n",
    "W48-Q096": "def hit_rate(suggested, used):\n    if not used:\n        return None\n    hits = sum(bool(set(suggested.get(job, [])) & set(parts)) for job, parts in used.items())\n    return round(hits / len(used), 2)\n",
    "W48-Q097": "def decide(pilot_before, pilot_after, others_before, others_after, needed):\n    effect = pilot_before - pilot_after\n    if effect >= needed:\n        return 'continue'\n    return 'stop' if effect <= 0 else 'look closer'\n",
    "W48-Q098": "def may_send_directly(results, max_amount, min_count, max_error):\n    wrong = [w for _, w in results]\n    return len(wrong) >= min_count and bool(wrong) and sum(wrong) / len(wrong) <= max_error\n",
    "W48-Q099": "def longest_wait(events):\n    if len(events) < 2:\n        raise ValueError('events')\n    best = max(range(len(events) - 1), key=lambda i: events[i + 1][0] - events[i][0])\n    return events[best][1], events[best + 1][0] - events[best][0]\n",
    "W48-Q100": "def match(complaints, claims):\n    matched, to_check = {}, []\n    for complaint, number in complaints:\n        if number in claims:\n            matched[complaint] = claims[number]\n        else:\n            to_check.append(complaint)\n    return matched, to_check\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 48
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
    assert [q["id"] for q in questions] == [f"W48-Q{i:03d}" for i in range(1, 101)]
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-48.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-48.html").read_text()
    production = (ROOT / "content/weeks/week-48.md").read_text()
    beginner = (ROOT / "content/weeks/week-48-beginner.md").read_text()
    assert "/assessments/week-48.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-48/" in production
    assert "/assessments/week-48/" in beginner
