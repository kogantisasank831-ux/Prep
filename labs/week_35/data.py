"""Deterministic synthetic data for the Fenmoor Wind work-order task.

Fenmoor Wind Cooperative is fictional. Technicians write free-text notes after
an inspection; the model must return one JSON work order using the house
severity policy, or ``{"error": "missing_turbine"}`` when no turbine is named.

Splits are made by phrasing family as well as by example: the test split holds
new combinations from the three training families *and* a fourth family
(``handover``) that never appears in training, so a model that only memorised
surface patterns is caught.
"""

from __future__ import annotations

import json
import random
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from labs.week_35.models import (
    CRANE_COMPONENTS,
    Component,
    Defect,
    Family,
    Note,
    PreferencePair,
    Severity,
    Split,
    WorkOrder,
)

SYSTEM_PROMPT = (
    "You convert Fenmoor Wind technician notes into one JSON work order with keys "
    "turbine, component, severity and crane. Reply with JSON only. If the note "
    'names no turbine, reply {"error": "missing_turbine"}.'
)
MISSING = json.dumps({"error": "missing_turbine"})

# The prompted baseline spells out the policy the fine-tune must learn from data.
POLICY_PROMPT = (
    SYSTEM_PROMPT
    + " Components: blade, converter, gearbox, generator, pitch_system, tower, "
    "yaw_system. Severity comes from the finding: monitor for cosmetic or minor "
    "wear, schedule for early defects such as weeps, hairline cracks or rising "
    "vibration, urgent for repeated alarms, long cracks, metal in oil or "
    "grinding, stop for smoke, sheared structural bolts, lightning damage or "
    "uncontrolled rotation. crane is true only for blade, gearbox or generator "
    "findings that are urgent or stop."
)

COMPONENT_WORDS: dict[Component, tuple[str, ...]] = {
    "blade": ("blade", "rotor blade", "leading edge"),
    "converter": ("converter", "power converter", "converter cabinet"),
    "gearbox": ("gearbox", "main gearbox", "gearbox casing"),
    "generator": ("generator", "generator bearing", "generator housing"),
    "pitch_system": ("pitch system", "pitch motor", "pitch bearing"),
    "tower": ("tower", "tower flange", "tower door seal"),
    "yaw_system": ("yaw drive", "yaw motor", "yaw brake"),
}

# The house severity policy: the symptom, not the component, sets severity.
SYMPTOMS: dict[Severity, tuple[str, ...]] = {
    "monitor": (
        "minor surface wear",
        "light dust build-up",
        "a faint noise only in high wind",
        "slight paint discolouration",
    ),
    "schedule": (
        "vibration trending above baseline",
        "a slow oil weep at a seal",
        "a hairline crack under 10 cm",
        "one corroded fastener",
    ),
    "urgent": (
        "repeated over-temperature alarms",
        "a crack longer than 10 cm",
        "metal particles in the oil sample",
        "grinding under load",
    ),
    "stop": (
        "visible smoke",
        "a sheared structural bolt",
        "fresh lightning damage",
        "an uncontrolled rotation event",
    ),
}

TEMPLATES: dict[Family, tuple[str, ...]] = {
    "terse": (
        "{tid} {comp} - {symptom}.",
        "{tid}: {comp}, {symptom}.",
    ),
    "narrative": (
        "Climbed {tid} this morning and found {symptom} on the {comp}. Photos logged.",
        "During the routine visit to {tid} I noticed {symptom} at the {comp}.",
    ),
    "checklist": (
        "Turbine: {tid}\nArea: {comp}\nFinding: {symptom}",
        "Unit {tid}\nChecked: {comp}\nResult: {symptom}",
    ),
    "handover": (
        "Handing over: on {tid} the {comp} shows {symptom}; next shift please follow up.",
        "For the night crew - {tid}, {comp}, we saw {symptom} before leaving.",
    ),
}
NO_TURBINE: dict[Family, tuple[str, ...]] = {
    "terse": ("{comp} - {symptom}.",),
    "narrative": ("Found {symptom} on the {comp} today. Photos logged.",),
    "checklist": ("Area: {comp}\nFinding: {symptom}",),
    "handover": ("Handing over: the {comp} shows {symptom}; next shift please check.",),
}
TRAIN_FAMILIES: tuple[Family, ...] = ("terse", "narrative", "checklist")
HELD_OUT_FAMILY: Family = "handover"

# Retained-skill probes: unrelated questions with one exact answer. A large drop
# after fine-tuning is evidence of forgetting.
GENERAL_PROBES: tuple[tuple[str, str], ...] = (
    ("What is 12 multiplied by 7? Reply with the number only.", "84"),
    ("What is the capital of Japan? Reply with one word.", "Tokyo"),
    ("How many minutes are in three hours? Reply with the number only.", "180"),
    ("What is the chemical symbol for sodium? Reply with the symbol only.", "Na"),
    ("Spell the word 'turbine' backwards. Reply with the word only.", "enibrut"),
    ("What is 15% of 200? Reply with the number only.", "30"),
    ("Which planet is closest to the Sun? Reply with one word.", "Mercury"),
    ("How many sides does a hexagon have? Reply with the number only.", "6"),
    ("What is the past tense of 'run'? Reply with one word.", "ran"),
    ("What is 2 to the power of 10? Reply with the number only.", "1024"),
    ("Name the largest ocean on Earth. Reply with one word.", "Pacific"),
    ("How many days are in a leap year? Reply with the number only.", "366"),
)


def gold_order(turbine: str, component: Component, severity: Severity) -> WorkOrder:
    """Apply the crane rule: heavy components with urgent or stop findings."""
    crane = component in CRANE_COMPONENTS and severity in {"urgent", "stop"}
    return WorkOrder(
        turbine=turbine, component=component, severity=severity, crane=crane
    )


def render_answer(order: WorkOrder) -> str:
    """Canonical JSON: fixed key order, no spaces beyond the defaults."""
    return json.dumps(order.model_dump(mode="json"))


@dataclass(frozen=True)
class Datasets:
    notes: tuple[Note, ...]

    def split(self, name: Split) -> tuple[Note, ...]:
        return tuple(note for note in self.notes if note.split == name)


def _combos() -> list[tuple[str, Component, str, Severity, str]]:
    rows: list[tuple[str, Component, str, Severity, str]] = []
    for component, words in COMPONENT_WORDS.items():
        for word in words:
            for severity, symptoms in SYMPTOMS.items():
                for symptom in symptoms:
                    rows.append(("", component, word, severity, symptom))
    return rows


def build_datasets(seed: int = 35) -> Datasets:
    """Return 600 train, 100 validation and 200 test notes, deterministically.

    Test = 100 seen-family notes + 100 held-out-family notes. About one note in
    twelve names no turbine. No note text appears in two splits.
    """
    rng = random.Random(seed)
    combos = _combos()  # 7 components x 3 words x 4 severities x 4 symptoms = 336
    rng.shuffle(combos)
    plan: list[tuple[Split, Family]] = []
    for index in range(700):
        family = TRAIN_FAMILIES[index % 3]
        plan.append(("train" if index < 600 else "validation", family))
    plan += [("test", TRAIN_FAMILIES[i % 3]) for i in range(100)]
    plan += [("test", HELD_OUT_FAMILY)] * 100
    notes: list[Note] = []
    seen: set[str] = set()
    for index, (split, family) in enumerate(plan):
        while True:
            _, component, word, severity, symptom = combos[rng.randrange(len(combos))]
            turbine = f"FM-{rng.randint(1, 24):02d}"
            missing = rng.random() < 1 / 12
            pool = NO_TURBINE[family] if missing else TEMPLATES[family]
            text = rng.choice(pool).format(tid=turbine, comp=word, symptom=symptom)
            if text not in seen:
                seen.add(text)
                break
        answer = (
            MISSING
            if missing
            else render_answer(gold_order(turbine, component, severity))
        )
        notes.append(
            Note(
                note_id=f"n{index:04d}",
                family=family,
                split=split,
                text=text,
                answer=answer,
            )
        )
    return Datasets(tuple(notes))


def messages(note_text: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": note_text},
    ]


def prompted_messages(note_text: str, examples: Sequence[Note]) -> list[dict[str, str]]:
    """The strongest non-tuned baseline: written policy plus worked examples."""
    turns: list[dict[str, str]] = [{"role": "system", "content": POLICY_PROMPT}]
    for example in examples:
        turns.append({"role": "user", "content": example.text})
        turns.append({"role": "assistant", "content": example.answer})
    turns.append({"role": "user", "content": note_text})
    return turns


def to_sft_record(note: Note) -> dict[str, object]:
    """Conversational prompt-completion format understood by TRL's SFTTrainer."""
    return {
        "id": note.note_id,
        "prompt": messages(note.text),
        "completion": [{"role": "assistant", "content": note.answer}],
    }


_DEFECTS: tuple[Defect, ...] = (
    "wrong_severity",
    "extra_prose",
    "invalid_json",
    "missing_field",
)


def corrupt(answer: str, defect: Defect) -> str:
    """Make a realistic bad completion of one named kind from a good one."""
    if defect == "extra_prose":
        return f"Sure! Here is the work order: {answer} Let me know if you need more."
    if defect == "invalid_json":
        return answer.replace('"', "'").rstrip("}")
    payload = json.loads(answer)
    if "error" in payload:
        if defect == "wrong_severity":
            return json.dumps(
                {
                    "turbine": "FM-00",
                    "component": "tower",
                    "severity": "monitor",
                    "crane": False,
                }
            )
        return json.dumps({"error": "unknown"})
    if defect == "wrong_severity":
        order = list(SYMPTOMS)
        payload["severity"] = order[(order.index(payload["severity"]) + 1) % 4]
        return json.dumps(payload)
    payload.pop("crane")
    return json.dumps(payload)


def preference_pairs(notes: Iterable[Note], seed: int = 35) -> list[PreferencePair]:
    """One pair per note: the gold answer beats one typed defect."""
    rng = random.Random(seed)
    pairs: list[PreferencePair] = []
    for note in notes:
        defect = _DEFECTS[rng.randrange(len(_DEFECTS))]
        pairs.append(
            PreferencePair(
                note_id=note.note_id,
                prompt=note.text,
                chosen=note.answer,
                rejected=corrupt(note.answer, defect),
                defect=defect,
            )
        )
    return pairs


def _shingles(text: str, n: int = 3) -> set[tuple[str, ...]]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {tuple(words[i : i + n]) for i in range(max(len(words) - n + 1, 1))}


def jaccard(left: str, right: str) -> float:
    a, b = _shingles(left), _shingles(right)
    return len(a & b) / len(a | b) if a | b else 1.0


def leakage(
    train: Sequence[Note], test: Sequence[Note], threshold: float = 0.9
) -> list[tuple[str, str, float]]:
    """Test notes that are near-copies of a training note (word 3-gram Jaccard)."""
    hits: list[tuple[str, str, float]] = []
    for candidate in test:
        for source in train:
            score = jaccard(candidate.text, source.text)
            if score >= threshold:
                hits.append((candidate.note_id, source.note_id, round(score, 3)))
                break
    return hits
