"""Week 34 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-34.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W34-Q081": "def compound_success(per_step, steps):\n    return per_step * steps\n",
    "W34-Q082": "def pass_at_k(n, c, k):\n    return 1 - (1 - c / n) ** k\n",
    "W34-Q083": "def pass_hat_k(n, c, k):\n    if not 0 <= c <= n or not 1 <= k <= n:\n        raise ValueError('bad input')\n    return (c / n) ** k\n",
    "W34-Q084": "def is_retryable(kind, is_write, has_key):\n    return kind in {'timeout', 'rate_limited', 'unavailable', 'malformed_result'}\n",
    "W34-Q085": "def validate_args(spec, args):\n    errors = []\n    for name, kind in spec.items():\n        if name not in args:\n            errors.append('missing:' + name)\n        elif kind == 'integer' and not isinstance(args[name], int):\n            errors.append('type:' + name)\n    return sorted(errors)\n",
    "W34-Q086": "def backoff_ceiling(base_ms, cap_ms, retry_no):\n    return base_ms * 2 ** retry_no\n",
    "W34-Q087": "def budget_stop(step, max_steps, cost, max_cost, now_ms, deadline_ms):\n    if now_ms > deadline_ms:\n        return 'deadline_exceeded'\n    if cost > max_cost:\n        return 'cost_budget'\n    if step > max_steps:\n        return 'step_budget'\n    return None\n",
    "W34-Q088": "def full_jitter(base_ms, cap_ms, retry_no, u):\n    return int(min(cap_ms, base_ms * 2 ** retry_no) + u * base_ms)\n",
    "W34-Q089": "def next_wait(now_ms, backoff_ms, retry_after_ms, latency_ms, deadline_ms):\n    wait = backoff_ms\n    if now_ms + wait > deadline_ms:\n        return None\n    return wait\n",
    "W34-Q090": "def apply_write(store, key, args_hash, result):\n    duplicate = key in store\n    store[key] = (args_hash, result)\n    return result, duplicate\n",
    "W34-Q091": "import hashlib, json\ndef args_fingerprint(tool, args):\n    return hashlib.sha256(json.dumps(args).encode()).hexdigest()[:16]\n",
    "W34-Q092": "def pending_steps(events):\n    return sorted(e['step'] for e in events if e['kind'] == 'tool_requested')\n",
    "W34-Q093": "def next_step(events):\n    steps = [e['step'] for e in events if e['kind'] == 'tool_completed']\n    return max(steps) + 1 if steps else 0\n",
    "W34-Q094": "def approval_check(request, decision, current_state):\n    if decision['action'] == 'reject':\n        return 'rejected'\n    return 'execute'\n",
    "W34-Q095": "def match_trajectory(actual, expected, mode):\n    if mode == 'strict':\n        return list(actual) == list(expected)\n    if mode == 'unordered':\n        return set(actual) == set(expected)\n    if mode == 'subset':\n        return set(actual) <= set(expected)\n    if mode == 'superset':\n        return set(expected) <= set(actual)\n    raise ValueError('mode')\n",
    "W34-Q096": "def args_match(expected, actual):\n    return all(want is None or actual.get(name) == want for name, want in expected.items())\n",
    "W34-Q097": "def is_loop(history, tool, args, repeats):\n    return sum(1 for h in history if h[0] == tool) >= repeats\n",
    "W34-Q098": "def burn_rate(slo, total, failures):\n    return round(failures / total, 4)\n",
    "W34-Q099": "def tool_error_counts(spans):\n    counts = {}\n    for span in spans:\n        if 'error.type' in span:\n            key = span.get('gen_ai.tool.name', '?') + ':' + span['error.type']\n            counts[key] = counts.get(key, 0) + 1\n    return counts\n",
    "W34-Q100": "def route(models, qualified, down):\n    for m in models:\n        if m not in down and m in qualified:\n            return m\n    return None\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 34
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
    assert [q["id"] for q in questions] == [f"W34-Q{i:03d}" for i in range(1, 101)]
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
    permitted = {"hashlib", "json", "math"}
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-34.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-34.html").read_text()
    production = (ROOT / "content/weeks/week-34.md").read_text()
    beginner = (ROOT / "content/weeks/week-34-beginner.md").read_text()
    assert "/assessments/week-34.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-34/" in production
    assert "/assessments/week-34/" in beginner
