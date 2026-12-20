"""Week 36 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-36.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W36-Q081": "import math\ndef image_tokens(width, height, tile=512, per_tile=256, base=64, max_side=2048):\n    if width <= 0 or height <= 0:\n        raise ValueError('size')\n    return base + math.ceil(width / tile) * math.ceil(height / tile) * per_tile\n",
    "W36-Q082": "def wer(reference, hypothesis):\n    ref, hyp = reference.split(), hypothesis.split()\n    if not ref:\n        raise ValueError('empty reference')\n    wrong = sum(1 for r, h in zip(ref, hyp) if r != h)\n    return wrong / len(ref)\n",
    "W36-Q083": "ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()\nTENS = '_ _ twenty thirty forty fifty sixty seventy eighty ninety'.split()\ndef say_number(n):\n    if not 0 <= n <= 999:\n        raise ValueError('range')\n    if n < 20:\n        return ONES[n]\n    if n < 100:\n        t, o = divmod(n, 10)\n        return TENS[t] + ('' if o == 0 else '-' + ONES[o])\n    h, rest = divmod(n, 100)\n    head = ONES[h] + ' hundred'\n    return head if rest == 0 else head + ' ' + say_number(rest)\n",
    "W36-Q084": "def row_sentences(header, rows):\n    return [' | '.join(row) for row in rows]\n",
    "W36-Q085": "import math\ndef dbfs(frame):\n    if not frame:\n        raise ValueError('empty')\n    mean = sum(frame) / len(frame)\n    return round(20 * math.log10(max(abs(mean), 1.0) / 32768), 1)\n",
    "W36-Q086": "def corpus_wer(results):\n    if not results:\n        return 0.0\n    return round(sum(e / n for e, n in results) / len(results), 4)\n",
    "W36-Q087": "WORDS = 'zero one two three four five six seven eight nine'.split()\ndef say_digits(code):\n    if not code or not code.isdigit():\n        raise ValueError('digits only')\n    return ' '.join(WORDS[int(d)] for d in code.lstrip('0') or '0')\n",
    "W36-Q088": "def reading_order(blocks):\n    return [b[4] for b in sorted(blocks, key=lambda b: (b[1], b[0]))]\n",
    "W36-Q089": "def route_page(blocks, floor=0.8):\n    reasons = []\n    if any(k == 'figure' for k, _ in blocks):\n        reasons.append('figure')\n    mean = sum(c for _, c in blocks) / len(blocks) if blocks else 0.0\n    if mean < floor:\n        reasons.append('low_ocr_confidence')\n    return tuple(reasons)\n",
    "W36-Q090": "import re\ndef reconcile(ocr_text, ocr_confidence, vlm_text, floor=0.9):\n    if ocr_text != vlm_text:\n        return ocr_text, True\n    return vlm_text, False\n",
    "W36-Q091": "def should_answer(question_terms, chunk_terms, score, min_score=1.5, min_coverage=0.6):\n    return score >= min_score\n",
    "W36-Q092": "def unsure_words(words, stopwords, floor=0.6):\n    return tuple(t.strip('?,.!') for t, c in words if c < floor)\n",
    "W36-Q093": "def vad(levels, threshold=-40.0, min_frames=3, hangover=4):\n    return [level > threshold for level in levels]\n",
    "W36-Q094": "def silence_endpoint(flags, silence_ms, frame_ms=20):\n    needed = silence_ms // frame_ms\n    quiet = 0\n    for i, speaking in enumerate(flags):\n        quiet = 0 if speaking else quiet + 1\n        if quiet >= needed:\n            return (i + 1) * frame_ms\n    return None\n",
    "W36-Q095": "def turn_wait_ms(partial, short_ms=300, long_ms=1200):\n    return short_ms if partial.strip() else long_ms\n",
    "W36-Q096": "def first_audio_ms(fixed_ms, mode, answer_tokens, first_tokens, tokens_per_s, speech_ms, rtf, tts_first_ms):\n    if mode not in ('blocking', 'streaming'):\n        raise ValueError(mode)\n    return round(fixed_ms + answer_tokens / tokens_per_s * 1000 + speech_ms * rtf)\n",
    "W36-Q097": "def nearest_rank(values, q):\n    if not values:\n        raise ValueError('empty')\n    ordered = sorted(values)\n    return ordered[min(len(ordered) - 1, len(ordered) * q // 100)]\n",
    "W36-Q098": "def barge_in_stop(sounds, min_ms=250, backchannels=('mm-hm', 'yeah', 'okay')):\n    for start, duration, text in sounds:\n        if duration >= min_ms:\n            return start + min_ms\n    return None\n",
    "W36-Q099": "def heard_text(answer, stop_ms, words_per_minute=165):\n    return ' '.join(answer.split())\n",
    "W36-Q100": "def gate_reasons(accuracy, wrong_answers, missed_confirms, p95_ms, budget_ms, min_accuracy=0.95):\n    reasons = []\n    if accuracy < min_accuracy:\n        reasons.append('accuracy_below_target')\n    if p95_ms > budget_ms:\n        reasons.append('latency_over_budget')\n    return tuple(reasons)\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 36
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
    assert [q["id"] for q in questions] == [f"W36-Q{i:03d}" for i in range(1, 101)]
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-36.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-36.html").read_text()
    production = (ROOT / "content/weeks/week-36.md").read_text()
    beginner = (ROOT / "content/weeks/week-36-beginner.md").read_text()
    assert "/assessments/week-36.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-36/" in production
    assert "/assessments/week-36/" in beginner
