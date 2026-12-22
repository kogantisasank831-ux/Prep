"""Week 40 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-40.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W40-Q081": "def direct_link(links, a, b):\n    return [(mc, oc) for many, mc, one, oc in links if (many, one) == (a, b)]\n",
    "W40-Q082": "def joined_rows(payments, bikes):\n    return max(len(payments), len(bikes)) if set(payments) & set(bikes) else 0\n",
    "W40-Q083": "def net_revenue(payments):\n    if any(k not in ('charge', 'refund') for k, _ in payments):\n        raise ValueError('kind')\n    return round(sum(c for _, c in payments) / 100, 2)\n",
    "W40-Q084": "def stored_value(typed, values, aliases):\n    word = typed.lower()\n    for v in values:\n        if v.lower() == word:\n            return v\n    return aliases.get(word, typed)\n",
    "W40-Q085": "def unread_words(question, known):\n    return [w.strip('?') for w in question.lower().split() if w.strip('?') not in known]\n",
    "W40-Q086": "def relationship_lines(links, tables):\n    return [f'{m}.{mc} -> {o}.{oc}' for m, mc, o, oc in links if m in tables or o in tables]\n",
    "W40-Q087": "def outcome(expected, got):\n    if expected is None:\n        return 'correct' if got is None else 'wrong'\n    if got is None:\n        return 'abstained'\n    return 'correct' if set(expected) == set(got) else 'wrong'\n",
    "W40-Q088": "def join_path(links, start, goal):\n    path = [start]\n    while path[-1] != goal:\n        step = [b for a, b in links if a == path[-1] and b not in path]\n        if not step:\n            return None\n        path.append(step[0])\n    return path\n",
    "W40-Q089": "def repeats_rows(path, links):\n    a, b = path[0], path[-1]\n    if any((x, y) not in links and (y, x) not in links for x, y in zip(path, path[1:])):\n        raise ValueError(path)\n    return len(path) == 2 and (b, a) in links\n",
    "W40-Q090": "def close_tables(picked, paths):\n    out = list(picked)\n    for i, a in enumerate(picked):\n        for b in picked[i + 1:]:\n            out += [t for t in paths.get((a, b), []) if t not in picked]\n    return out\n",
    "W40-Q091": "def inclusion(child, parent):\n    if len(set(parent)) != len(parent):\n        raise ValueError('parent is not unique')\n    return round(sum(c in parent for c in child) / len(child), 3) if child else 0.0\n",
    "W40-Q092": "def keep_candidate(share, child_column, parent_column, synonyms):\n    return share >= 0.95\n",
    "W40-Q093": "def choose_role(question, roles, default):\n    q = question.lower()\n    for column, phrases in roles:\n        if any(p.lower() in q for p in phrases):\n            return column\n    return default\n",
    "W40-Q094": "def merge_totals(left, right):\n    return [(g, left[g], right.get(g)) for g in sorted(left)]\n",
    "W40-Q095": "def inflation(payments, bikes):\n    true = sum(a for _, a in payments)\n    if true == 0:\n        raise ValueError('no payments')\n    return round(sum(a * bikes.count(b) for b, a in payments) / true, 2)\n",
    "W40-Q096": "def same_rows(got, want, ordered=False):\n    def clean(rows):\n        return [tuple(round(v, 2) if isinstance(v, float) else v for v in r) for r in rows]\n    a, b = clean(got), clean(want)\n    return a == b if ordered else set(a) == set(b)\n",
    "W40-Q097": "def compile_metric(metrics, name, by=None):\n    m = metrics[name]\n    if by is None:\n        return f\"SELECT {m['expr']} AS {name} FROM {m['table']}\"\n    return f\"SELECT {by}, {m['expr']} AS {name} FROM {m['table']} GROUP BY {by}\"\n",
    "W40-Q098": "def run_with_repair(run, repair, sql, max_repairs=1):\n    used = 0\n    while True:\n        try:\n            return run(sql), used\n        except Exception as error:\n            if used >= max_repairs:\n                raise\n            sql = repair(sql, str(error))\n            used += 1\n",
    "W40-Q099": "def visible_rows(rows, columns, hidden, stores):\n    keep = [c for c in columns if c not in hidden]\n    return [{c: r[c] for c in keep} for r in rows if not stores or r['store'] in stores]\n",
    "W40-Q100": "def summarise(outcomes):\n    if not outcomes:\n        raise ValueError('empty')\n    n = len(outcomes)\n    correct = outcomes.count('correct')\n    return {'answered': round(1 - outcomes.count('abstained') / n, 3), 'accuracy': round(correct / n, 3), 'precision': round(correct / n, 3)}\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 40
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
    assert [q["id"] for q in questions] == [f"W40-Q{i:03d}" for i in range(1, 101)]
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
    permitted = {"re"}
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-40.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-40.html").read_text()
    production = (ROOT / "content/weeks/week-40.md").read_text()
    beginner = (ROOT / "content/weeks/week-40-beginner.md").read_text()
    assert "/assessments/week-40.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-40/" in production
    assert "/assessments/week-40/" in beginner
