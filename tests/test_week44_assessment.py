"""Week 44 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-44.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W44-Q081": "def neighbours(edges, node):\n    return sorted({b for a, b in edges if a == node})\n",
    "W44-Q082": "def clean_name(name, aliases):\n    if name in aliases:\n        return aliases[name]\n    return name.replace(' GmbH', '').replace(' Ltd', '')\n",
    "W44-Q083": "def cosine(a, b):\n    return round(sum(x * y for x, y in zip(a, b)), 3)\n",
    "W44-Q084": "def mrr(ranked, relevant):\n    found = [1 / (r.index(x) + 1) for r, x in zip(ranked, relevant) if x in r]\n    return round(sum(found) / len(found), 3) if found else 0.0\n",
    "W44-Q085": "def top_causes(incidents, n, site=None):\n    counts = {}\n    for where, cause in incidents:\n        counts[cause] = counts.get(cause, 0) + 1\n    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:n]\n",
    "W44-Q086": "def expand(query, glossary):\n    for stem, plain in glossary.items():\n        if stem in query.lower():\n            query += ' ' + plain\n    return query\n",
    "W44-Q087": "def search_index(index, model_version, scores, k):\n    ranked = sorted(zip(index['ids'], scores), key=lambda item: (-item[1], item[0]))\n    return [name for name, _ in ranked[:k]]\n",
    "W44-Q088": "def shortest_path(edges, start, goal):\n    path, seen = [start], {start}\n    while path[-1] != goal:\n        step = sorted(b for a, b in edges if a == path[-1] and b not in seen)\n        if not step:\n            return None\n        path.append(step[0])\n        seen.add(step[0])\n    return path\n",
    "W44-Q089": "def merge_names(mentions):\n    out = {}\n    for name, kind in mentions:\n        first = name.split()[0]\n        out[name, kind] = max((n for n, k in mentions if n.split()[0] == first), key=len)\n    return out\n",
    "W44-Q090": "def nearest_of_type(distances, types, wanted, extra=0):\n    found = {n: d for n, d in distances.items() if types.get(n) == wanted}\n    if not found:\n        return []\n    limit = min(found.values()) + extra\n    return sorted(n for n, d in found.items() if d <= limit)\n",
    "W44-Q091": "def reduce_reports(reports, n):\n    best = {}\n    for report in reports:\n        for theme, count in report.items():\n            best[theme] = max(best.get(theme, 0), count)\n    return sorted(best.items(), key=lambda item: (-item[1], item[0]))[:n]\n",
    "W44-Q092": "def stale(before, after):\n    return sum(before.get(i) != m for i, m in after.items())\n",
    "W44-Q093": "def visible_edges(edges, groups):\n    return [e['fact'] for e in edges if all(s in groups for s in e['sources'])]\n",
    "W44-Q094": "import math\n\ndef ranking_loss(scores, scale=20.0):\n    total = 0.0\n    for i, row in enumerate(scores):\n        exps = [math.exp(s) for s in row]\n        total -= math.log(exps[i] / sum(exps))\n    return round(total / len(scores), 3)\n",
    "W44-Q095": "def no_duplicate_batches(pairs, size):\n    return [pairs[i:i + size] for i in range(0, len(pairs), size)]\n",
    "W44-Q096": "def hard_negatives(scored, positive, margin, n):\n    kept = [(i, s) for i, s in scored if i != positive]\n    return [i for i, _ in sorted(kept, key=lambda item: (-item[1], item[0]))[:n]]\n",
    "W44-Q097": "def shorten(vector, size):\n    if not 1 <= size <= len(vector):\n        raise ValueError('size')\n    return [round(x, 3) for x in vector[:size]]\n",
    "W44-Q098": "def route(question):\n    text = question.lower()\n    if any(p in text for p in ('which sites', 'who makes', 'who maintains')):\n        return 'graph'\n    if 'how many' in text or 'most often' in text:\n        return 'table'\n    return 'vector'\n",
    "W44-Q099": "def may_release(before, after, target, max_drop):\n    return sum(after.values()) / len(after) > sum(before.values()) / len(before)\n",
    "W44-Q100": "def hubs(edges, limit):\n    counts = {}\n    for a, b in edges:\n        counts[a] = counts.get(a, 0) + 1\n        counts[b] = counts.get(b, 0) + 1\n    return sorted(n for n, c in counts.items() if c > limit)\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 44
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
    assert [q["id"] for q in questions] == [f"W44-Q{i:03d}" for i in range(1, 101)]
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-44.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-44.html").read_text()
    production = (ROOT / "content/weeks/week-44.md").read_text()
    beginner = (ROOT / "content/weeks/week-44-beginner.md").read_text()
    assert "/assessments/week-44.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-44/" in production
    assert "/assessments/week-44/" in beginner
