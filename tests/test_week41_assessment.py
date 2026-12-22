"""Week 41 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-41.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W41-Q081": "def claude_prompt_tokens(usage):\n    return usage['input_tokens'] + usage.get('cache_read_input_tokens', 0) + usage.get('cache_creation_input_tokens', 0)\n",
    "W41-Q082": "def openai_split(input_tokens, cached, written):\n    if cached + written > input_tokens:\n        raise ValueError('parts exceed input_tokens')\n    return input_tokens - cached, cached, written\n",
    "W41-Q083": "def input_cost(fresh, read, written, base, read_mult, write_mult):\n    return round((fresh + read * read_mult + written) * base / 1_000_000, 6)\n",
    "W41-Q084": "def common_prefix(a, b):\n    return sum(1 for left, right in zip(a, b) if left == right)\n",
    "W41-Q085": "import re\ndef valid_custom_id(value):\n    return isinstance(value, str) and re.match(r'^[a-zA-Z0-9_-]{1,64}$', value) is not None\n",
    "W41-Q086": "def pack(ids, limit):\n    if limit < 1:\n        raise ValueError('limit must be positive')\n    return [ids[i * limit:(i + 1) * limit] for i in range(len(ids) // limit + 1)]\n",
    "W41-Q087": "def read_share(calls):\n    shares = [r / (f + r + w) for f, r, w in calls if f + r + w]\n    return round(sum(shares) / len(shares), 3) if shares else 0.0\n",
    "W41-Q088": "def break_even_hit_rate(write_mult, read_mult):\n    if read_mult >= 1:\n        raise ValueError('reads must be cheaper than normal input')\n    if write_mult <= 1:\n        return 0.0\n    return round((write_mult - 1) / write_mult, 3)\n",
    "W41-Q089": "def requests_to_pay_back(write_mult, read_mult):\n    if read_mult >= 1:\n        raise ValueError('never pays back')\n    n = 1\n    while write_mult + (n - 1) * read_mult > n:\n        n += 1\n    return n\n",
    "W41-Q090": "def replay(times, ttl):\n    writes = reads = 0\n    written = None\n    for now in times:\n        if written is not None and now - written < ttl:\n            reads += 1\n        else:\n            writes += 1\n            written = now\n    return writes, reads\n",
    "W41-Q091": "def best_lifetime(gap, n, options, read_mult):\n    for name, (ttl, write) in options.items():\n        if gap < ttl:\n            return name\n    return 'none'\n",
    "W41-Q092": "def first_change(before, after):\n    for part in ('model', 'tools', 'system', 'messages'):\n        if before[part] != after[part]:\n            return part\n    return None\n",
    "W41-Q093": "def valid_ttls(ttls, max_breakpoints=4):\n    if len(ttls) > max_breakpoints:\n        return False\n    return all(a > b for a, b in zip(ttls, ttls[1:]))\n",
    "W41-Q094": "def join_results(ids, results):\n    found = dict(results)\n    if len(found) != len(results) or any(i not in ids for i in found):\n        raise ValueError('bad id')\n    outputs = [output for _, output in results]\n    missing = [i for i in ids if i not in found]\n    return outputs + [None] * len(missing), missing\n",
    "W41-Q095": "def next_state(outcome, attempts, max_attempts=3):\n    if outcome == 'succeeded':\n        return 'done'\n    if outcome not in ('expired', 'server_error', 'invalid_request', 'truncated'):\n        raise ValueError(outcome)\n    return 'pending' if attempts < max_attempts else 'review'\n",
    "W41-Q096": "def recover(waiting, batches, known):\n    adopted, pending = {}, []\n    for item in waiting:\n        for batch_id, ids in batches:\n            if item in ids:\n                adopted[item] = batch_id\n                break\n        else:\n            pending.append(item)\n    return adopted, pending\n",
    "W41-Q097": "def check_label(record, allowed):\n    if not isinstance(record, dict) or set(record) != {'fault', 'safety'}:\n        return 'review'\n    fault = record['fault']\n    if not isinstance(fault, str) or fault not in allowed:\n        return 'review'\n    return 'ok' if record['safety'] in (True, False) else 'review'\n",
    "W41-Q098": "def batch_cost(n, shared, own, output, hit_rate, prices):\n    if not 0 <= hit_rate <= 1:\n        raise ValueError(hit_rate)\n    prefix = hit_rate * prices['read'] + (1 - hit_rate) * prices['input']\n    each = shared * prefix + own * prices['input'] + output * prices['output']\n    return round(n * each / 1_000_000 * 0.5, 2)\n",
    "W41-Q099": "def cut_over(done, total, rate, settle):\n    deadline = len(done) - 1\n    if done[-1] >= total:\n        return None\n    for m in range(deadline, -1, -1):\n        if m + (total - done[m]) / rate <= deadline:\n            return m\n    raise ValueError('deadline cannot be met')\n",
    "W41-Q100": "def warm_rpm(limit, cached, fresh, counts_reads):\n    if fresh + cached <= 0 or (fresh == 0 and not counts_reads):\n        raise ValueError('no counted tokens')\n    return limit // (cached + fresh)\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 41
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
    assert [q["id"] for q in questions] == [f"W41-Q{i:03d}" for i in range(1, 101)]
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
    permitted = {"math", "re"}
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-41.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-41.html").read_text()
    production = (ROOT / "content/weeks/week-41.md").read_text()
    beginner = (ROOT / "content/weeks/week-41-beginner.md").read_text()
    assert "/assessments/week-41.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-41/" in production
    assert "/assessments/week-41/" in beginner
