"""Week 35 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-35.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W35-Q081": "def lora_params(rank, shapes):\n    return sum(rank * i * o for i, o in shapes)\n",
    "W35-Q082": "def lora_scale(alpha, rank, rslora=False):\n    return alpha / rank\n",
    "W35-Q083": "def adapter_memory_gib(base_params, adapter_params, base_bytes):\n    return round((base_params + adapter_params) * base_bytes / 2**30, 2)\n",
    "W35-Q084": "def nf4_bits(block_size, group_size, double):\n    return 4 + (8 if double else 32) / block_size\n",
    "W35-Q085": "def absmax_quantise(block, levels):\n    scale = max(block) or 1.0\n    return scale, [min(range(len(levels)), key=lambda i: abs(levels[i] - v / scale)) for v in block]\n",
    "W35-Q086": "def mask_labels(token_ids, prompt_len):\n    token_ids[:prompt_len] = [-100] * prompt_len\n    return token_ids\n",
    "W35-Q087": "import json, re\ndef parse_order(text):\n    m = re.search(r'\\{.*\\}', text)\n    return json.loads(m.group(0)) if m else None\n",
    "W35-Q088": "def dequantise(codes, scales, levels, block_size):\n    return [levels[c] * scales[i % len(scales)] for i, c in enumerate(codes)]\n",
    "W35-Q089": "import math\ndef dpo_loss(policy_chosen, policy_rejected, ref_chosen, ref_rejected, beta):\n    z = beta * (policy_chosen - policy_rejected)\n    return math.log(1 + math.exp(-z))\n",
    "W35-Q090": "def reward_accuracy(pairs, beta):\n    return sum(1 for pc, pr, rc, rr in pairs if pc > pr) / max(len(pairs), 1)\n",
    "W35-Q091": "import math\ndef simpo_loss(logp_chosen, len_chosen, logp_rejected, len_rejected, beta, gamma):\n    z = beta * (logp_chosen - logp_rejected) - gamma\n    return math.log1p(math.exp(-z))\n",
    "W35-Q092": "import math\ndef orpo_ratio(avg_chosen, avg_rejected):\n    z = avg_chosen - avg_rejected\n    return math.log1p(math.exp(-z))\n",
    "W35-Q093": "def ipo_loss(policy_chosen, policy_rejected, ref_chosen, ref_rejected, tau):\n    margin = (policy_chosen - ref_chosen) - (policy_rejected - ref_rejected)\n    return max(0.0, 1 / (2 * tau) - margin) ** 2\n",
    "W35-Q094": "def optimizer_steps(examples, batch_size, accumulation, epochs):\n    return examples // (batch_size * accumulation) * epochs\n",
    "W35-Q095": "def leaked(train_texts, test_texts, threshold):\n    return tuple(i for i, t in enumerate(test_texts) if t in train_texts)\n",
    "W35-Q096": "def attention_lora(hidden, heads, kv_heads, layers, rank):\n    return rank * 4 * (hidden + hidden) * layers\n",
    "W35-Q097": "def ship_reasons(ci_low, json_valid, seen, held_out, general_base, general_tuned, agreement):\n    r = []\n    if ci_low <= 0:\n        r.append('no_gain')\n    if json_valid < 0.98:\n        r.append('invalid_json')\n    if agreement is not None and agreement < 0.98:\n        r.append('merge_disagrees')\n    return tuple(r)\n",
    "W35-Q098": "def merge_agreement(adapter, merged):\n    return sum(adapter[k] == merged.get(k) for k in adapter) / len(adapter)\n",
    "W35-Q099": "def lr_at(step, total_steps, warmup_steps, peak):\n    if step < warmup_steps:\n        return peak * (step + 1) / warmup_steps\n    return peak * (1 - (step - warmup_steps) / max(1, total_steps - warmup_steps))\n",
    "W35-Q100": "import math\ndef kto_loss(policy, ref, desirable, reference_point, beta):\n    reward = beta * (policy - ref)\n    return 1 - 1 / (1 + math.exp(-(reward - reference_point)))\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 35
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
    assert [q["id"] for q in questions] == [f"W35-Q{i:03d}" for i in range(1, 101)]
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-35.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-35.html").read_text()
    production = (ROOT / "content/weeks/week-35.md").read_text()
    beginner = (ROOT / "content/weeks/week-35-beginner.md").read_text()
    assert "/assessments/week-35.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-35/" in production
    assert "/assessments/week-35/" in beginner
