"""Deterministic stand-ins for model outputs, so the gate runs offline.

These are **not** results. Each profile injects errors at fixed rates that
mimic what the lesson describes: a base model that chats instead of returning
JSON, a prompted model that misapplies the severity policy, a good QLoRA
adapter, an over-trained adapter that memorises phrasing and forgets general
skills, and the merged copy of the good adapter. Replace them with real
predictions from ``gpu/qlora.py predict``; the scoring code is the same.
"""

from __future__ import annotations

import json
import random
from collections.abc import Sequence
from dataclasses import dataclass

from labs.week_35.data import (
    GENERAL_PROBES,
    HELD_OUT_FAMILY,
    SYMPTOMS,
    corrupt,
    gold_order,
    render_answer,
)
from labs.week_35.models import Note


@dataclass(frozen=True)
class Profile:
    invalid: float  # chance of chatty or broken JSON
    policy: float  # chance of a wrong severity on seen families
    held_out_extra: float  # added policy error on the unseen family
    general_wrong: int  # how many general probes it gets wrong
    flip_from: str = ""  # copy another profile and change a few replies
    flip_rate: float = 0.0


PROFILES: dict[str, Profile] = {
    "base": Profile(invalid=0.55, policy=0.45, held_out_extra=0.05, general_wrong=1),
    "prompted": Profile(
        invalid=0.04, policy=0.30, held_out_extra=0.05, general_wrong=1
    ),
    "qlora": Profile(invalid=0.0, policy=0.03, held_out_extra=0.04, general_wrong=1),
    "qlora-overfit": Profile(
        invalid=0.0, policy=0.0, held_out_extra=0.35, general_wrong=5
    ),
    "qlora-merged": Profile(
        invalid=0.0,
        policy=0.0,
        held_out_extra=0.0,
        general_wrong=1,
        flip_from="qlora",
        flip_rate=0.005,
    ),
}


def _wrong_severity(answer: str) -> str:
    payload = json.loads(answer)
    if "error" in payload:
        return answer
    order = list(SYMPTOMS)
    severity = order[(order.index(payload["severity"]) + 1) % 4]
    order_ = gold_order(payload["turbine"], payload["component"], severity)
    return render_answer(order_)


def simulated_outputs(name: str, notes: Sequence[Note]) -> dict[str, str]:
    """Replies keyed by note id, plus ``probe:<question>`` for general probes."""
    profile = PROFILES[name]
    if profile.flip_from:
        source = simulated_outputs(profile.flip_from, notes)
        rng = random.Random(f"{name}:flips")
        out = dict(source)
        for note in notes:
            if rng.random() < profile.flip_rate:
                out[note.note_id] = _wrong_severity(note.answer)
        return out
    out = {}
    for note in notes:
        rng = random.Random(f"{name}:{note.note_id}")
        policy = profile.policy + (
            profile.held_out_extra if note.family == HELD_OUT_FAMILY else 0.0
        )
        roll = rng.random()
        if roll < profile.invalid:
            reply = corrupt(
                note.answer,
                "extra_prose" if roll < profile.invalid / 2 else "invalid_json",
            )
        elif rng.random() < policy:
            reply = _wrong_severity(note.answer)
        else:
            reply = note.answer
        out[note.note_id] = reply
    for index, (question, answer) in enumerate(GENERAL_PROBES):
        out[f"probe:{question}"] = (
            "I am not sure" if index < profile.general_wrong else answer
        )
    return out
