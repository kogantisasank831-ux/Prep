"""Week 32 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-32.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W32-Q081": "def compile_prompt(template, values):\n    for k, v in values.items():\n        template = template.replace('{{' + k + '}}', v)\n    return template\n",
    "W32-Q082": "import re\ndef template_variables(template):\n    return tuple(sorted(set(re.findall(r'\\{\\{\\s*([a-z0-9_]+)\\s*\\}\\}', template))))\n",
    "W32-Q083": "def resolve_label(labels, versions, label):\n    return versions[labels.get(label, max(versions))]\n",
    "W32-Q084": "def move_label(labels, label, version, known_versions):\n    labels[label] = version\n    return labels\n",
    "W32-Q085": "def is_grounded(expected, evidence):\n    return expected in evidence\n",
    "W32-Q086": "def dedupe_questions(questions):\n    return tuple(dict.fromkeys(questions))\n",
    "W32-Q087": "def hit_and_rr(retrieved_doc_ids, source_id):\n    return source_id in retrieved_doc_ids, 1.0 if source_id in retrieved_doc_ids else 0.0\n",
    "W32-Q088": "def token_coverage(reference, text):\n    return 1.0 if reference.lower() in text.lower() else 0.0\n",
    "W32-Q089": "def first_failure(guarded, hit, faithfulness, correctness):\n    if correctness < 0.99:\n        return 'incomplete_answer'\n    if not hit:\n        return 'retrieval_miss'\n    return 'passed'\n",
    "W32-Q090": "import statistics\ndef mean_stdev(values):\n    return statistics.fmean(values), statistics.pstdev(values)\n",
    "W32-Q091": "def regression_floor(mean, stdev, k, minimum):\n    return mean - k * stdev\n",
    "W32-Q092": "def regression_failures(candidate, baseline, k):\n    return tuple(m for m in baseline if candidate.get(m, 0) < baseline[m][0])\n",
    "W32-Q093": "def promotion_required(champion_mean, champion_stdev, challenger_stdev, min_gain, k):\n    return champion_mean + max(min_gain, k * (champion_stdev + challenger_stdev))\n",
    "W32-Q094": "def paired_wins(before, after):\n    return sum(after.values()), sum(before.values())\n",
    "W32-Q095": "import hashlib, json\ndef dataset_fingerprint(cases):\n    return hashlib.sha256(json.dumps(cases).encode()).hexdigest()\n",
    "W32-Q096": "def sync_plan(current, incoming):\n    return tuple(sorted(incoming)), (), 0\n",
    "W32-Q097": "def counter_line(name, labels, value):\n    body = ','.join(f'{k}=\"{v}\"' for k, v in labels.items())\n    return f'{name}{{{body}}} {value}'\n",
    "W32-Q098": "def cumulative_buckets(observations, bounds):\n    return tuple(sum(1 for o in observations if o < b) for b in bounds) + (len(observations),)\n",
    "W32-Q099": "def is_pinned_image(ref):\n    return '@sha256:' in ref\n",
    "W32-Q100": "def should_fire(samples, threshold, for_count):\n    return any(s > threshold for s in samples)\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 32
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
    assert [q["id"] for q in questions] == [f"W32-Q{i:03d}" for i in range(1, 101)]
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-32.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-32.html").read_text()
    production = (ROOT / "content/weeks/week-32.md").read_text()
    beginner = (ROOT / "content/weeks/week-32-beginner.md").read_text()
    assert "/assessments/week-32.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-32/" in production
    assert "/assessments/week-32/" in beginner
