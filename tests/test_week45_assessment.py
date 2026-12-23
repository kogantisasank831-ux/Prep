"""Week 45 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-45.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W45-Q081": "def estimate_tokens(text):\n    return len(text) // 4\n",
    "W45-Q082": "def resent(size, request, total):\n    if not 1 <= request <= total:\n        raise ValueError('request')\n    return size * (total - request + 1)\n",
    "W45-Q083": "def callers(calls, name):\n    return sorted(a for a, b in calls if b == name)\n",
    "W45-Q084": "def grep(lines, word):\n    return [n for n, line in enumerate(lines, 1) if word in line]\n",
    "W45-Q085": "import ast\n\ndef function_names(source):\n    return [n.name for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)]\n",
    "W45-Q086": "import re\n\ndef mentions(prompt):\n    return re.findall(r'@([\\w./-]+)', prompt)\n",
    "W45-Q087": "def stale(indexed, current):\n    return sorted(p for p, h in current.items() if indexed.get(p) != h)\n",
    "W45-Q088": "def impact(calls, name, hops):\n    return sorted({a for a, b in calls if b == name})\n",
    "W45-Q089": "def affected_tests(calls, changed):\n    return sorted({a for a, b in calls if b in changed and a.startswith('test_')})\n",
    "W45-Q090": "import ast\n\ndef resolve_imports(source):\n    return {a.name: n.module + '.' + a.name for n in ast.walk(ast.parse(source)) if isinstance(n, ast.ImportFrom) and n.level == 0 for a in n.names}\n",
    "W45-Q091": "def may_delete(name, callers, files, index_is_fresh):\n    return index_is_fresh and not callers\n",
    "W45-Q092": "def choose(question):\n    tools = {'calls': 'graph', 'text': 'search', 'meaning': 'read'}\n    if question['about'] not in tools:\n        raise ValueError('about')\n    return [tools[question['about']]]\n",
    "W45-Q093": "def session_tokens(setup, results):\n    return setup * len(results) + sum(results)\n",
    "W45-Q094": "def weighted(prefixes, read, write):\n    total, before = 0.0, 0\n    for size in prefixes:\n        total += before * read + (size - before) * write\n        before = size\n    return round(total, 2)\n",
    "W45-Q095": "def failures_only(lines, limit):\n    return [x for x in lines if 'FAILED' in x or 'Error' in x][:limit]\n",
    "W45-Q096": "def merge_ranges(matches, around, last):\n    return [(max(1, n - around), min(last, n + around)) for n in sorted(matches)]\n",
    "W45-Q097": "def coverage(needed, shown):\n    missing = [(p, n) for p, n in needed if not any(a <= n < b for a, b in shown.get(p, []))]\n    return len(needed) - len(missing), missing\n",
    "W45-Q098": "def string_references(source, functions):\n    return sorted(f for f in functions if ':' + f in source)\n",
    "W45-Q099": "def cost_per_success(runs):\n    cost, solved = {}, {}\n    for arm, ok, price in runs:\n        if ok:\n            cost[arm] = cost.get(arm, 0) + price\n            solved[arm] = solved.get(arm, 0) + 1\n    return {a: round(cost[a] / solved[a], 2) for a in cost}\n",
    "W45-Q100": "def rank_symbols(calls, sizes, budget):\n    count = {s: sum(b == s for a, b in calls) for s in sizes}\n    out = []\n    for s in sorted(sizes, key=lambda s: (-count[s], s)):\n        if sizes[s] > budget:\n            break\n        out.append(s)\n        budget -= sizes[s]\n    return out\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 45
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
    assert [q["id"] for q in questions] == [f"W45-Q{i:03d}" for i in range(1, 101)]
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
    permitted = {"ast", "re"}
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-45.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-45.html").read_text()
    production = (ROOT / "content/weeks/week-45.md").read_text()
    beginner = (ROOT / "content/weeks/week-45-beginner.md").read_text()
    assert "/assessments/week-45.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-45/" in production
    assert "/assessments/week-45/" in beginner
