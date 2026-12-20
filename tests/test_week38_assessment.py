"""Week 38 bank content, executable checks and shared paper/scoring contracts."""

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


BANK = cast(Bank, json.loads((ROOT / "assessments/week-38.json").read_text()))
CODING = [q for q in BANK["questions"] if q["type"] == "code"]
MUTANTS = {
    "W38-Q081": "import math\ndef hpa_desired(current, metric, target, min_replicas=1, max_replicas=10, tolerance=0.1):\n    if target <= 0:\n        raise ValueError('target')\n    return max(min_replicas, min(max_replicas, math.ceil(current * metric / target)))\n",
    "W38-Q082": "def resolve_bound(value, replicas, round_up):\n    if isinstance(value, int):\n        if value < 0:\n            raise ValueError('negative')\n        return value\n    if not isinstance(value, str) or not value.endswith('%') or not value[:-1].isdigit():\n        raise ValueError(value)\n    return round(replicas * int(value[:-1]) / 100)\n",
    "W38-Q083": "def fits(free, request):\n    return request.get('cpu_m', 0) <= free.get('cpu_m', 0) and request.get('memory_mi', 0) <= free.get('memory_mi', 0)\n",
    "W38-Q084": "def ready_endpoints(pods, selector):\n    return sorted(p['name'] for p in pods if all(p['labels'].get(k) == v for k, v in selector.items()) and p['phase'] == 'Running')\n",
    "W38-Q085": "def weighted_round_robin(weights, n):\n    names = list(weights)\n    if not any(weights.values()):\n        raise ValueError('no weight')\n    return [names[i % len(names)] for i in range(n)]\n",
    "W38-Q086": "def qos_class(containers):\n    if not any(c.get('requests') or c.get('limits') for c in containers):\n        return 'BestEffort'\n    for c in containers:\n        if c.get('requests') != c.get('limits'):\n            return 'Burstable'\n    return 'Guaranteed'\n",
    "W38-Q087": "def parse_cpu(text):\n    if text.endswith('m'):\n        return int(text[:-1])\n    return int(float(text)) * 1000\n",
    "W38-Q088": "from collections import Counter\ndef pending_message(total, reasons):\n    parts = [f'{n} {r}' for r, n in Counter(reasons.values()).items()]\n    return f'0/{total} nodes are available: ' + ', '.join(parts) + '.'\n",
    "W38-Q089": "def least_allocated_score(capacity, allocated, request):\n    cpu = allocated[0] / capacity[0]\n    mem = allocated[1] / capacity[1]\n    return round(100 * (1 - (cpu + mem) / 2))\n",
    "W38-Q090": "def pick_node(nodes, pod):\n    kept = [n for n in nodes if all(n['labels'].get(k) == v for k, v in pod['selector'].items()) and pod['cpu'] <= n['free_cpu'] and pod['mem'] <= n['free_mem']]\n    if not kept:\n        return None\n    return min(kept, key=lambda n: (-(n['free_cpu'] - pod['cpu']), n['name']))['name']\n",
    "W38-Q091": "def rollout_steps(replicas, surge, unavailable):\n    if surge == 0 and unavailable == 0:\n        raise ValueError('both zero')\n    old, new, ready = replicas, 0, 0\n    steps = [(old, new, ready)]\n    while not (old == 0 and ready == replicas):\n        ready = new\n        new += min(replicas - new, max(0, replicas + surge - (old + new)))\n        old -= min(old, max(0, old + ready - (replicas - unavailable)))\n        steps.append((old, new, ready))\n    return steps\n",
    "W38-Q092": "def local_shares(pods_per_node):\n    total = sum(pods_per_node.values())\n    return {n: round(1 / total, 4) for n, k in pods_per_node.items() if k > 0} if total else {}\n",
    "W38-Q093": "def cross_node_share(pods_per_node, nodes):\n    total = sum(pods_per_node.values())\n    if total == 0:\n        raise ValueError('no pods')\n    with_pods = [n for n in nodes if pods_per_node.get(n, 0)]\n    return round(sum((1 - pods_per_node[n] / total) / len(with_pods) for n in with_pods), 4)\n",
    "W38-Q094": "def prefer_same_zone(endpoints, client_zone):\n    return [n for n, z, r in endpoints if r and z == client_zone]\n",
    "W38-Q095": "def power_of_two(loads, i, j):\n    if i == j or not (0 <= i < len(loads) and 0 <= j < len(loads)):\n        raise ValueError('bad sample')\n    return i if loads[i] <= loads[j] else j\n",
    "W38-Q096": "import bisect\nimport hashlib\ndef _h(text):\n    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], 'big')\ndef ring_owner(members, key, vnodes=8):\n    if not members:\n        raise ValueError('empty ring')\n    points = sorted((_h(f'{m}#{i}'), m) for m in members for i in range(vnodes))\n    index = min(bisect.bisect([p for p, _ in points], _h(key)), len(points) - 1)\n    return points[index][1]\n",
    "W38-Q097": "def modulo_moved(keys, before, after):\n    if not keys:\n        raise ValueError('no keys')\n    return round(sum(k % before == k % after for k in keys) / len(keys), 3)\n",
    "W38-Q098": "def queue_waits(arrivals_ms, service_ms, slots):\n    free = 0\n    waits = []\n    for at, took in zip(arrivals_ms, service_ms):\n        start = max(at, free)\n        free = start + took\n        waits.append(start - at)\n    return waits\n",
    "W38-Q099": "def first_ready_s(rise_s, hpa_period_s, free_node, node_boot_s, pull_s, load_s):\n    return rise_s + (0 if free_node else node_boot_s) + pull_s + load_s\n",
    "W38-Q100": "def eviction_allowed(replicas, ready, min_available=None, max_unavailable=None):\n    if (min_available is None) == (max_unavailable is None):\n        raise ValueError('give exactly one bound')\n    if min_available is not None:\n        return ready - 1 > min_available\n    return replicas - (ready - 1) < max_unavailable\n",
}


def exercise(question: Question) -> Exercise:
    return {"id": question["id"], "checks": question["checks"]}


def test_bank_distribution_and_teaching_context() -> None:
    assert BANK["schema_version"] == 1
    assert BANK["week"] == 38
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
    assert [q["id"] for q in questions] == [f"W38-Q{i:03d}" for i in range(1, 101)]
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
    permitted = {"bisect", "collections", "hashlib", "heapq", "json", "math", "re"}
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
        [node, "scripts/verify_assessment.mjs", "assessments/week-38.json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "1,000 balanced reproducible papers" in completed.stdout


def test_page_and_lesson_links_are_approved() -> None:
    page = (ROOT / "assessments/week-38.html").read_text()
    production = (ROOT / "content/weeks/week-38.md").read_text()
    beginner = (ROOT / "content/weeks/week-38-beginner.md").read_text()
    assert "/assessments/week-38.json" in page
    assert page.count('id="assessment-app"') == 1
    for text in (page, production, beginner):
        assert "status: approved" in text
    assert "/assessments/week-38/" in production
    assert "/assessments/week-38/" in beginner
