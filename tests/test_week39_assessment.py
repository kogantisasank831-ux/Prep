"""Week 39 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-39.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W39-Q081": "def crag_action(scores, lower, upper):\n    if lower > upper:\n        raise ValueError('lower > upper')\n    if not scores:\n        return 'incorrect'\n    mean = sum(scores) / len(scores)\n    if mean >= upper:\n        return 'correct'\n    if mean < lower:\n        return 'incorrect'\n    return 'ambiguous'\n",
    "W39-Q082": "def keep_relevant(scores, threshold):\n    kept = [(s, pid) for pid, s in scores.items() if s > threshold]\n    return [pid for s, pid in sorted(kept, key=lambda x: (-x[0], x[1]))]\n",
    "W39-Q083": "def split_strips(text):\n    return [p.strip() for p in text.split('. ') if p.strip()]\n",
    "W39-Q084": "def support_label(share, numbers_ok):\n    if not 0 <= share <= 1:\n        raise ValueError(share)\n    if share >= 0.9:\n        return 'full'\n    if share >= 0.5:\n        return 'partial'\n    return 'none'\n",
    "W39-Q085": "def usefulness_score(coverage):\n    if not 0 <= coverage <= 1:\n        raise ValueError(coverage)\n    return 1 + round(4 * coverage)\n",
    "W39-Q086": "def needs_retrieval(question, domain_terms):\n    q = question.lower()\n    return any(t.lower() in q for t in domain_terms)\n",
    "W39-Q087": "def outcome(answer, abstained, answer_terms, wrong_terms):\n    if not answer_terms:\n        return 'correct' if abstained else 'wrong'\n    if abstained:\n        return 'abstained'\n    text = answer.lower()\n    return 'correct' if all(t.lower() in text for t in answer_terms) else 'wrong'\n",
    "W39-Q088": "def refine(passages, threshold):\n    kept = [(score, pid, s) for pid, strips in passages for s, score in strips if score >= threshold]\n    return [(pid, s) for score, pid, s in sorted(kept, key=lambda x: -x[0])]\n",
    "W39-Q089": "def rewrite_keywords(terms, weights, keep):\n    if keep < 1:\n        raise ValueError(keep)\n    ranked = sorted(terms, key=lambda t: -weights.get(t, 0))\n    return ' '.join(ranked[:keep])\n",
    "W39-Q090": "def self_rag_pick(candidates, min_use=3, require_full=True, weights=(1, 1, 1)):\n    value = {'full': 1.0, 'partial': 0.5, 'none': 0.0}\n    best = None\n    for c in candidates:\n        if c['use'] < min_use:\n            continue\n        score = weights[0] * c['rel'] + weights[1] * value[c['support']] + weights[2] * c['use'] / 5\n        if best is None or score > best[0]:\n            best = (score, c['id'])\n    return best[1] if best else None\n",
    "W39-Q091": "import re\ndef route(question, domain_terms, pattern):\n    if re.search(pattern, question, re.I):\n        return 'multi'\n    tokens = re.findall(r'[a-z]+(?:-[a-z]+)*', question.lower())\n    if not any(t in domain_terms for t in tokens):\n        return 'none'\n    return 'single'\n",
    "W39-Q092": "import re\ndef bridge_rewrite(question, pattern, route_name):\n    m = re.search(pattern, question, re.I)\n    if m is None:\n        raise ValueError('no bridge phrase')\n    return question[:m.start(1)] + route_name + question[m.end(1):]\n",
    "W39-Q093": "def precision_recall(pairs, threshold):\n    kept = [r for s, r in pairs if s > threshold]\n    positives = sum(1 for _, r in pairs if r)\n    hits = sum(1 for r in kept if r)\n    precision = round(hits / len(kept), 3) if kept else 1.0\n    recall = round(hits / positives, 3) if positives else 1.0\n    return precision, recall\n",
    "W39-Q094": "def nearest_rank(values, pct):\n    if not values or not 0 < pct <= 100:\n        raise ValueError('bad input')\n    ordered = sorted(values)\n    return ordered[min(len(ordered) - 1, int(pct / 100 * len(ordered)))]\n",
    "W39-Q095": "def trace_cost(steps, ms, tokens):\n    latency = sum(ms.get(kind, 0) * max(calls, 1) for kind, calls in steps)\n    used = sum(tokens.get(kind, 0) * calls for kind, calls in steps)\n    return latency, used\n",
    "W39-Q096": "def crag_plan(scores, lower, upper):\n    if any(s >= upper for s in scores):\n        action = 'correct'\n    elif all(s < lower for s in scores):\n        action = 'incorrect'\n    else:\n        action = 'ambiguous'\n    return {'action': action, 'use_internal': action != 'incorrect', 'search_web': action == 'incorrect'}\n",
    "W39-Q097": "def bounded_retry(results, max_retries):\n    if max_retries < 0:\n        raise ValueError(max_retries)\n    attempts = 0\n    for i, ok in enumerate(results[: max(1, max_retries)]):\n        attempts += 1\n        if ok:\n            return i, attempts\n    return None, attempts\n",
    "W39-Q098": "def allowlist_filter(results, allowed):\n    def ok(site):\n        return any(a in site for a in allowed)\n    kept = [r['id'] for r in results if ok(r['site'])]\n    dropped = [r['id'] for r in results if not ok(r['site'])]\n    return kept, dropped\n",
    "W39-Q099": "def web_search_rate(best_scores, lower, upper):\n    if not best_scores or lower > upper:\n        raise ValueError('bad input')\n    return round(sum(1 for s in best_scores if s < lower) / len(best_scores), 3)\n",
    "W39-Q100": "def checked_answer(claims):\n    if not claims or not any(s == 'full' for _, s in claims):\n        return None\n    return ' '.join(t for t, _ in claims)\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 39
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
    assert [q["id"] for q in questions] == [f"W39-Q{i:03d}" for i in range(1, 101)]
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-39.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-39.html").read_text()
    production = (ROOT / "content/weeks/week-39.md").read_text()
    beginner = (ROOT / "content/weeks/week-39-beginner.md").read_text()
    assert "/assessments/week-39.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-39/" in production
    assert "/assessments/week-39/" in beginner
