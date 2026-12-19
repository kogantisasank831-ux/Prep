"""Score work-order predictions and decide whether a fine-tune ships.

Predictions are JSONL rows ``{"id": ..., "output": ...}`` written by
``gpu/qlora.py predict`` (real models) or :mod:`labs.week_35.simulate`
(offline stand-ins). Scoring is strict: the whole reply must be JSON.
"""

from __future__ import annotations

import json
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from pydantic import ValidationError

from labs.week_35.data import HELD_OUT_FAMILY
from labs.week_35.models import Note, WorkOrder

FIELDS = ("turbine", "component", "severity", "crane")


def parse(output: str) -> dict[str, object] | None:
    """Return the reply as a valid work order or error object, else None."""
    try:
        payload = json.loads(output.strip())
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict):
        return None
    if payload == {"error": "missing_turbine"}:
        return payload
    try:
        WorkOrder.model_validate(payload)
    except ValidationError:
        return None
    return payload


@dataclass(frozen=True)
class CaseScore:
    note_id: str
    family: str
    valid: bool
    exact: bool
    fields: Mapping[str, bool]


def score_case(note: Note, output: str) -> CaseScore:
    gold = json.loads(note.answer)
    pred = parse(output)
    if "error" in gold:
        fields: dict[str, bool] = {}
    else:
        fields = {
            name: pred is not None and pred.get(name) == gold[name] for name in FIELDS
        }
    return CaseScore(note.note_id, note.family, pred is not None, pred == gold, fields)


@dataclass(frozen=True)
class Report:
    name: str
    cases: tuple[CaseScore, ...]
    general_correct: int
    general_total: int
    metrics: dict[str, float] = field(default_factory=dict)


def _rate(values: Sequence[bool]) -> float:
    return sum(values) / len(values) if values else 0.0


def score(
    name: str,
    notes: Sequence[Note],
    outputs: Mapping[str, str],
    general: Sequence[tuple[str, str]] = (),
) -> Report:
    """Score every note; a missing prediction counts as an invalid reply."""
    cases = tuple(score_case(n, outputs.get(n.note_id, "")) for n in notes)
    seen = [c.exact for c in cases if c.family != HELD_OUT_FAMILY]
    held = [c.exact for c in cases if c.family == HELD_OUT_FAMILY]
    orders = [c for c in cases if c.fields]
    metrics = {
        "json_valid": _rate([c.valid for c in cases]),
        "exact_match": _rate([c.exact for c in cases]),
        "exact_seen_families": _rate(seen),
        "exact_held_out_family": _rate(held),
    }
    for name_ in FIELDS:
        metrics[f"{name_}_accuracy"] = _rate([c.fields[name_] for c in orders])
    correct = sum(
        1
        for question, answer in general
        if outputs.get(f"probe:{question}", "").strip().lower() == answer.lower()
    )
    if general:
        metrics["general_probes"] = correct / len(general)
    return Report(name, cases, correct, len(general), metrics)


def paired_bootstrap(
    baseline: Sequence[bool],
    candidate: Sequence[bool],
    rounds: int = 2000,
    seed: int = 35,
) -> tuple[float, float, float]:
    """Mean paired difference and a 95% percentile interval, resampling cases."""
    if len(baseline) != len(candidate) or not baseline:
        raise ValueError("paired_samples_required")
    diffs = [int(c) - int(b) for b, c in zip(baseline, candidate)]
    rng = random.Random(seed)
    n = len(diffs)
    means = sorted(
        sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(rounds)
    )
    return sum(diffs) / n, means[int(0.025 * rounds)], means[int(0.975 * rounds) - 1]


def agreement(left: Mapping[str, str], right: Mapping[str, str]) -> float:
    """Share of ids where two artefacts (adapter vs merged) give the same reply."""
    keys = sorted(set(left) & set(right))
    return _rate([left[k].strip() == right[k].strip() for k in keys])


@dataclass(frozen=True)
class GateResult:
    passed: bool
    reasons: tuple[str, ...]
    gain: float
    interval: tuple[float, float]


@dataclass(frozen=True)
class GatePolicy:
    min_json_valid: float = 0.98
    max_generalisation_gap: float = 0.10
    max_general_drop: float = 0.10
    min_merge_agreement: float = 0.98


def ship_gate(
    baseline: Report,
    candidate: Report,
    base_model: Report,
    merged_agreement: float | None,
    policy: GatePolicy = GatePolicy(),
) -> GateResult:
    """A fine-tune ships only if every condition holds.

    1. It beats the best non-tuned baseline with a bootstrap interval above 0.
    2. Almost every reply is valid JSON.
    3. The unseen phrasing family is not far behind the seen families.
    4. General skills measured on the base model have not dropped much.
    5. The merged artefact you will serve agrees with the adapter you tested.
    """
    gain, low, high = paired_bootstrap(
        [c.exact for c in baseline.cases], [c.exact for c in candidate.cases]
    )
    m = candidate.metrics
    reasons: list[str] = []
    if low <= 0:
        reasons.append("no_significant_gain_over_baseline")
    if m["json_valid"] < policy.min_json_valid:
        reasons.append("json_validity_below_floor")
    gap = m["exact_seen_families"] - m["exact_held_out_family"]
    if gap > policy.max_generalisation_gap:
        reasons.append("fails_to_generalise_to_unseen_phrasing")
    drop = base_model.metrics.get("general_probes", 0.0) - m.get("general_probes", 0.0)
    if drop > policy.max_general_drop:
        reasons.append("forgetting_on_general_probes")
    if merged_agreement is None:
        reasons.append("merged_artefact_not_evaluated")
    elif merged_agreement < policy.min_merge_agreement:
        reasons.append("merged_artefact_disagrees_with_adapter")
    return GateResult(not reasons, tuple(reasons), gain, (low, high))
