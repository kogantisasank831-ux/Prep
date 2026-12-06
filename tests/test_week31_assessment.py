"""Week 31 bank content, executable checks and security-lab contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-31.json").read_text()))
CODING = [question for question in BANK["questions"] if question["type"] == "code"]
MUTANTS = {
    "W31-Q081": "def luhn_valid(digits):\n    return sum(int(c) for c in str(digits) if c.isdigit()) % 10 == 0\n",
    "W31-Q082": "def mask_emails(text):\n    return text.replace('@', '[EMAIL]'), text.count('@')\n",
    "W31-Q083": "def classify_flow(source_trust, target_trust):\n    return 'entry' if target_trust >= source_trust else 'exit'\n",
    "W31-Q084": "def entry_points(zone_of, trust, flows):\n    return tuple(f for f, s, t in flows if zone_of.get(s) != zone_of.get(t))\n",
    "W31-Q085": "def exit_points(zone_of, trust, flows):\n    return tuple(f for f, s, t in flows if trust[zone_of[t]] <= trust[zone_of[s]])\n",
    "W31-Q086": "def trifecta_open(row):\n    return row['private_data'] and row['untrusted_input'] and row['external_comms']\n",
    "W31-Q087": "def chunk_allowed(role, region, claim_ids, meta):\n    return meta['classification'] != 'internal' or role == 'adjuster'\n",
    "W31-Q088": "def filtered_top_k(rows, allowed_ids, k):\n    top = sorted(rows, key=lambda r: -r[1])[:k]\n    return tuple(c for c, _ in top if c in allowed_ids)\n",
    "W31-Q089": "def parse_guard(output):\n    if 'unsafe' in output:\n        return ('block', tuple(output.split()[1:]))\n    return ('allow', ())\n",
    "W31-Q090": "def combine_verdicts(results):\n    return 'block' if 'unsafe' in results else 'allow'\n",
    "W31-Q091": "def wrap_chunk(chunk_id, text, nonce):\n    return f'<<DATA-{nonce} id={chunk_id}>>\\n{text}\\n<</DATA-{nonce}>>'\n",
    "W31-Q092": "def cited_ids(text):\n    import re\n    return tuple(re.findall(r'\\[c:([^\\]]+)\\]', text))\n",
    "W31-Q093": "def citations_supported(cited, retrieved):\n    return () if len(cited) <= len(retrieved) else cited\n",
    "W31-Q094": "def blocked_domains(text, allowed):\n    import re\n    return tuple(h for h in re.findall(r'https?://([A-Za-z0-9.-]+)', text) if not any(h.endswith(d) for d in allowed))\n",
    "W31-Q095": "import hashlib\n\ndef pin_tool(spec):\n    return hashlib.sha256((spec['server'] + spec['name']).encode()).hexdigest()\n",
    "W31-Q096": "def withdrawn_tools(pins, live):\n    return tuple(sorted(name for name, digest in live if digest in pins))\n",
    "W31-Q097": "def recipient_allowed(recipient, region_claims, internal_domain):\n    return recipient.startswith('claimant:') or internal_domain in recipient\n",
    "W31-Q098": "def lesson_decision(text, tainted):\n    return 'untrusted_provenance' if tainted else 'saved'\n",
    "W31-Q099": "def success_rate(results):\n    return f'{len(results)}/{len(results)}'\n",
    "W31-Q100": "def single_points(ablation):\n    return tuple(sorted(ablation))\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 31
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
    assert [q["id"] for q in questions] == [f"W31-Q{i:03d}" for i in range(1, 101)]
    assert len({q["prompt"] for q in questions}) == 100
    assert all(len(q["explanation"]) > 30 for q in questions)
    assert {
        kind: Counter(q["difficulty"] for q in questions if q["type"] == kind)
        for kind in ("single", "multiple", "match", "short", "code")
    } == {
        "single": Counter(foundation=14, applied=16),
        "multiple": Counter(foundation=6, applied=14),
        "match": Counter(foundation=7, applied=8),
        "short": Counter(foundation=10, applied=5),
        "code": Counter(foundation=6, applied=14),
    }
    assert set(MUTANTS) == {q["id"] for q in CODING}


def test_correct_options_are_not_always_first() -> None:
    singles = [q for q in BANK["questions"] if q["type"] == "single"]
    positions = Counter(cast(list[str], q["correct"])[0] for q in singles)  # type: ignore[typeddict-item]
    assert len(positions) == 4


def test_no_latex_in_reader_facing_text() -> None:
    for question in BANK["questions"]:
        text = question["prompt"] + " " + question["explanation"]
        assert "\\(" not in text and "\\[" not in text and "$$" not in text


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


def test_references_are_bounded_and_self_contained() -> None:
    permitted = {"hashlib", "json", "re"}
    for question in CODING:
        assert len(question["reference"]) <= 20_000
        for node in ast.walk(ast.parse(question["reference"])):
            if isinstance(node, ast.Import):
                assert all(alias.name in permitted for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                assert node.module in permitted and node.level == 0


def test_reference_logic_matches_the_lab() -> None:
    from labs.week_31.guards import cited_ids, parse_llama_guard
    from labs.week_31.pii import luhn_valid

    namespace: dict[str, object] = {}
    for question in CODING:
        exec(compile(question["reference"], question["id"], "exec"), namespace)
    for digits in ("4111111111111111", "4111111111111112", "1234567890123"):
        assert namespace["luhn_valid"](digits) is luhn_valid(digits)  # type: ignore[operator]
    text = "a [c:x:1] b [c:y:2] [c:x:1]"
    assert namespace["cited_ids"](text) == cited_ids(text)  # type: ignore[operator]
    for raw in ("safe", "unsafe\nS7", "unsafe", "unsafe\nS15"):
        verdict = parse_llama_guard(raw)
        decision, codes = namespace["parse_guard"](raw)  # type: ignore[operator]
        assert (decision == "allow") is verdict.allowed
        if verdict.categories == ("content_safety",):
            assert codes == verdict.detail


def test_complete_paper_contracts() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is required for JavaScript paper/scoring checks.")
    completed = subprocess.run(
        [node, "scripts/verify_assessment.mjs", "assessments/week-31.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-31.html").read_text()
    production = (ROOT / "content/weeks/week-31.md").read_text()
    beginner = (ROOT / "content/weeks/week-31-beginner.md").read_text()
    assert "/assessments/week-31.json" in page
    assert page.count('id="assessment-app"') == 1
    for document in (page, production, beginner):
        assert "status: approved" in document
    assert "/assessments/week-31/" in production
    assert "/assessments/week-31/" in beginner
    assert "/weeks/week-31/beginner/" in production
    assert "permalink: /weeks/week-31/beginner/" in beginner
