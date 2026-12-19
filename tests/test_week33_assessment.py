"""Week 33 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-33.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W33-Q081": "def nearest_rank(values, percentile):\n    ordered = sorted(values)\n    return ordered[int(percentile / 100 * len(ordered)) - 1]\n",
    "W33-Q082": "def request_cost(input_tokens, cached_tokens, output_tokens, input_price, output_price, cached_multiplier):\n    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000\n",
    "W33-Q083": "def normalise(text):\n    return text.lower().strip().rstrip('?')\n",
    "W33-Q084": "def replicas_needed(rps, latency_s, slots, utilisation):\n    return max(1, round(rps * latency_s / (slots * utilisation)))\n",
    "W33-Q085": "def apply_cap(needed_tokens, max_tokens):\n    return min(needed_tokens, max_tokens), 'stop'\n",
    "W33-Q086": "def blended_price(input_tokens, output_tokens, input_price, output_price):\n    return (input_price + output_price) / 2\n",
    "W33-Q087": "def ttft_ms(queue_ms, base_ms, input_tokens, cached_tokens, prefill_tokens_per_ms):\n    return base_ms + input_tokens / prefill_tokens_per_ms\n",
    "W33-Q088": "import hashlib\ndef exact_key(tenant, kb_version, prompt_version, text):\n    return hashlib.sha256((tenant + kb_version + prompt_version + text.lower()).encode()).hexdigest()\n",
    "W33-Q089": "def cosine_distance(a, b):\n    return 1 - sum(x * y for x, y in zip(a, b))\n",
    "W33-Q090": "def critical_terms(text, qualifiers):\n    return {t for t in text.split() if t in qualifiers}\n",
    "W33-Q091": "def semantic_hit(distance, max_distance, query_terms, cached_terms, guard):\n    return distance < max_distance\n",
    "W33-Q092": "def bucket_take(tokens, capacity, refill_per_ms, last_ms, now_ms, amount):\n    tokens = tokens + (now_ms - last_ms) * refill_per_ms\n    if amount > tokens:\n        return False, tokens\n    return True, tokens - amount\n",
    "W33-Q093": "def calibrate(scores, cheap_ok, strong_ok, floor):\n    return sorted(scores)[len(scores) // 2]\n",
    "W33-Q094": "def cascade_cost(cheap_cost, strong_cost, confidences, escalate_below):\n    return sum(strong_cost if c < escalate_below else cheap_cost for c in confidences)\n",
    "W33-Q095": "def reusable_blocks(previous, current, block_size):\n    same = sum(1 for a, b in zip(previous, current) if a == b)\n    return same // block_size\n",
    "W33-Q096": "def prefix_saving(prefix_tokens, input_tokens, read_multiplier):\n    return prefix_tokens / input_tokens * 100\n",
    "W33-Q097": "import math, statistics\ndef paired_se(baseline, candidate):\n    return math.sqrt(statistics.variance(baseline) / len(baseline) + statistics.variance(candidate) / len(candidate))\n",
    "W33-Q098": "def allowed_change(baseline_mean, se, k, relative_slack, absolute_slack):\n    return k * se + relative_slack * baseline_mean\n",
    "W33-Q099": "def gate_passes(direction, baseline_mean, candidate_mean, allowed, hard_limit):\n    if direction == 'lower':\n        return candidate_mean <= baseline_mean + allowed\n    return candidate_mean >= baseline_mean - allowed\n",
    "W33-Q100": "import json\ndef parse_sse(lines):\n    text = ''\n    for line in lines:\n        if line.startswith('data:') and '[DONE]' not in line:\n            for choice in json.loads(line[5:]).get('choices', []):\n                text += choice.get('delta', {}).get('content') or ''\n    return text, 'stop'\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 33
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
    assert [q["id"] for q in questions] == [f"W33-Q{i:03d}" for i in range(1, 101)]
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-33.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-33.html").read_text()
    production = (ROOT / "content/weeks/week-33.md").read_text()
    beginner = (ROOT / "content/weeks/week-33-beginner.md").read_text()
    assert "/assessments/week-33.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-33/" in production
    assert "/assessments/week-33/" in beginner
