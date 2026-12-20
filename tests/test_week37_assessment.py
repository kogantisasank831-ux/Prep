"""Week 37 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-37.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W37-Q081": "def peak_rps(daily_requests, active_hours, peak_factor):\n    return daily_requests / 86400 * peak_factor\n",
    "W37-Q082": "def in_flight(rps, latency_s):\n    return rps / latency_s if latency_s else 0\n",
    "W37-Q083": "def tokens_per_day(requests, input_tokens, output_tokens):\n    return requests * input_tokens\n",
    "W37-Q084": "def kv_bytes_per_token(layers, kv_heads, head_dim, bytes_per_value):\n    return layers * kv_heads * head_dim * bytes_per_value\n",
    "W37-Q085": "def over_budget(stages, target_ms):\n    total = sum(stages.values())\n    return total, abs(target_ms - total)\n",
    "W37-Q086": "def cost_per_unit(daily_cost, daily_units):\n    return round(daily_cost / max(daily_units, 1), 4)\n",
    "W37-Q087": "def phase_starts(phases):\n    out, start = [], 0\n    for name, minutes in phases:\n        start += minutes\n        out.append((start, name))\n    return out\n",
    "W37-Q088": "def replicas(rps, latency_s, slots_per_replica, utilisation):\n    return round(rps * latency_s / (slots_per_replica * utilisation))\n",
    "W37-Q089": "def cost_per_day(requests, input_tokens, output_tokens, input_price, output_price, cached_fraction=0.0, cached_price=0.0):\n    return requests * ((input_tokens + output_tokens) * input_price) / 1_000_000\n",
    "W37-Q090": "def kv_cache_gib(layers, kv_heads, head_dim, bytes_per_value, tokens, sequences):\n    return round(2 * layers * kv_heads * head_dim * bytes_per_value * tokens * sequences / 10**9, 2)\n",
    "W37-Q091": "def gpus_needed(items, tokens_per_item, tokens_per_second_per_gpu, hours):\n    return int(items * tokens_per_item / (tokens_per_second_per_gpu * hours * 3600))\n",
    "W37-Q092": "def claim_ok(claimed, expected, tolerance=0.10):\n    return abs(claimed - expected) <= tolerance\n",
    "W37-Q093": "def red_flags(answer, round_minutes):\n    flags = []\n    if not answer['questions']:\n        flags.append('no_clarifying_questions')\n    if answer['wrong_claims'] > 0:\n        flags.append('wrong_arithmetic')\n    if answer['authz_by_model']:\n        flags.append('model_enforces_authorisation')\n    if not answer['rollback']:\n        flags.append('no_rollback')\n    if answer['metrics'] == 0:\n        flags.append('single_metric')\n    if answer['minutes'] > round_minutes:\n        flags.append('over_time')\n    return tuple(flags)\n",
    "W37-Q094": "def level(scores, red_flags, evolution):\n    total = sum(scores.values())\n    if total >= 21:\n        return 'staff'\n    if total >= 16:\n        return 'senior'\n    if total >= 10:\n        return 'mid'\n    return 'not_yet'\n",
    "W37-Q095": "def uncovered(external, failures):\n    covered = {f['dependency'].lower() for f in failures}\n    return [name for name in external if name.lower() not in covered]\n",
    "W37-Q096": "def authz_violations(threats):\n    return [t['threat'] for t in threats if t['enforced_by'] == 'prompt']\n",
    "W37-Q097": "def rollout_ok(stages):\n    return len(stages) >= 2 and any(s['rollback_when'] for s in stages)\n",
    "W37-Q098": "def over_budget_tenants(usage, budgets, default_budget):\n    return sorted(t for t, used in usage.items() if used > default_budget)\n",
    "W37-Q099": "def sample_sizes(category_counts, total_sample, minimum):\n    n = len(category_counts)\n    return {k: max(total_sample // n, minimum) for k in category_counts}\n",
    "W37-Q100": "def scale_claims(claims, factor, linear):\n    for k in claims:\n        claims[k] = claims[k] * factor\n    return claims\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 37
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
    assert [q["id"] for q in questions] == [f"W37-Q{i:03d}" for i in range(1, 101)]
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
    permitted = {"re", "hashlib", "json", "math", "statistics"}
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-37.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-37.html").read_text()
    production = (ROOT / "content/weeks/week-37.md").read_text()
    beginner = (ROOT / "content/weeks/week-37-beginner.md").read_text()
    assert "/assessments/week-37.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-37/" in production
    assert "/assessments/week-37/" in beginner
