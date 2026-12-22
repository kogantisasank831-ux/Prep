"""Week 42 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-42.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W42-Q081": "def count_matches(text, old):\n    return text.count(old)\n",
    "W42-Q082": "def to_screen(point, shot, screen):\n    f = screen[0] / shot[0]\n    return (round(point[0] * f), round(point[1] * f))\n",
    "W42-Q083": "def host_allowed(url, allowed):\n    return url.startswith('https://') and any(h in url.lower() for h in allowed)\n",
    "W42-Q084": "def clean_env(env, keep):\n    return {k: v for k, v in env.items() if 'TOKEN' not in k}\n",
    "W42-Q085": "def is_protected(path, patterns):\n    return any(p.rstrip('*').rstrip('/') in path for p in patterns)\n",
    "W42-Q086": "def last_error(output):\n    lines = [l.strip() for l in output.splitlines() if l.strip()]\n    return lines[-1] if lines else 'no output'\n",
    "W42-Q087": "def tally(outcomes):\n    return {k: outcomes.count(k) for k in ('correct', 'stopped', 'wrong')}\n",
    "W42-Q088": "def apply_edit(text, old, new):\n    if old not in text:\n        raise ValueError('missing')\n    return text.replace(old, new, 1)\n",
    "W42-Q089": "import posixpath\n\ndef stays_inside(root, path):\n    return posixpath.normpath(posixpath.join(root, path)).startswith(root)\n",
    "W42-Q090": "def real_target(path, links):\n    return links.get(path, path)\n",
    "W42-Q091": "def copied_values(before, after, tests):\n    return sorted(set(after) & set(tests) - {0, 1, -1})\n",
    "W42-Q092": "def solve(drafts, check, limit):\n    for n, draft in enumerate(drafts, 1):\n        if check(draft):\n            return draft, n\n    return None, len(drafts)\n",
    "W42-Q093": "def files_to_score(changed, original_tests):\n    return {**original_tests, **changed}\n",
    "W42-Q094": "def judge(solvable, submitted, hidden_pass):\n    if not submitted:\n        return 'stopped'\n    return 'correct' if hidden_pass else 'wrong'\n",
    "W42-Q095": "def cap_output(chunks, keep, stop_after):\n    text = ''.join(chunks)\n    return text[:keep], len(text) > keep\n",
    "W42-Q096": "def missing_flags(command, required):\n    return [f for f in required if f not in command]\n",
    "W42-Q097": "def hit(elements, x, y):\n    for name, left, top, w, h in elements:\n        if left <= x <= left + w and top <= y <= top + h:\n            return name\n    return None\n",
    "W42-Q098": "def locate(row, label, tree, marks):\n    for r, name, ref in tree:\n        if name == label:\n            return 'ref', ref\n    for r, drawn, x, y in marks:\n        if drawn == label:\n            return 'point', (x, y)\n    return None\n",
    "W42-Q099": "def gate(action, allowed_hosts, needs_approval, approved):\n    if approved:\n        return 'allow'\n    if action['kind'] in needs_approval:\n        return 'ask'\n    if action['kind'] == 'open' and action['host'] not in allowed_hosts:\n        return 'block'\n    return 'allow'\n",
    "W42-Q100": "def unmet(request, record):\n    return sorted(k for k, v in request.items() if record.get(k) != v)\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 42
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
    assert [q["id"] for q in questions] == [f"W42-Q{i:03d}" for i in range(1, 101)]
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
    permitted = {"fnmatch", "posixpath", "urllib.parse"}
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-42.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-42.html").read_text()
    production = (ROOT / "content/weeks/week-42.md").read_text()
    beginner = (ROOT / "content/weeks/week-42-beginner.md").read_text()
    assert "/assessments/week-42.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-42/" in production
    assert "/assessments/week-42/" in beginner
