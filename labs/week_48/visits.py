"""One quarter of invented repeat visits for the lift case, and how to read them.

The dropdown says that most repeat visits are wrong diagnoses. The engineers'
notes say something else, because the dropdown starts on "diagnosis" and busy
people leave it there.
"""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from math import sqrt

CALL_OUTS = 6_000
COST_PER_VISIT = 180
DEPOTS = ("Northgate", "Harbour", "Millfield", "Eastway", "Castle", "Priory")
_DEPOT_WEIGHTS = (30, 20, 16, 14, 11, 9)

# cause: (visits, visits whose dropdown was left on "diagnosis")
_COUNTS: dict[str, tuple[int, int]] = {
    "part": (840, 480),
    "diagnosis": (270, 270),
    "access": (195, 75),
    "worn": (135, 90),
    "duplicate": (60, 45),
}
# In 7 of 10 parts cases, the caller's words already pointed to the part.
_KNOWN_PER_TEN = 7
_NOTES: dict[str, tuple[str, ...]] = {
    "part": (
        "Door motor needed, none on van. Ordered.",
        "Same fault as call said. No spare board on van.",
        "Had to go back for a drive belt, not on van.",
    ),
    "diagnosis": (
        "First visit changed the wrong unit. Real fault was the brake sensor.",
        "Reset last time, but the cause was missed.",
    ),
    "access": ("Nobody on site with the key.", "Security would not let us in."),
    "worn": ("New fault, old lift. Rope is worn.", "Rollers worn, will fail again."),
    "duplicate": ("Same job booked twice.", "Already closed, booked twice."),
}
LABELS: dict[str, str] = {
    "part": "part not on the van",
    "diagnosis": "wrong diagnosis",
    "access": "could not get in",
    "worn": "worn-out equipment",
    "duplicate": "booked twice",
}


@dataclass(frozen=True)
class RepeatVisit:
    depot: str
    reason_code: str
    note: str
    fault_known_at_call: bool


@dataclass(frozen=True)
class Slice:
    """A first version: the visits it can touch, and what that is worth."""

    name: str
    reachable: int
    works: float

    @property
    def visits_saved(self) -> int:
        return round(self.reachable * self.works)

    @property
    def pounds_saved(self) -> int:
        return self.visits_saved * COST_PER_VISIT


def load_visits(seed: int = 48) -> tuple[RepeatVisit, ...]:
    rng = random.Random(seed)
    rows: list[RepeatVisit] = []
    for cause, (total, left_on_default) in _COUNTS.items():
        for index in range(total):
            rows.append(
                RepeatVisit(
                    depot=rng.choices(DEPOTS, _DEPOT_WEIGHTS)[0],
                    reason_code="diagnosis" if index < left_on_default else cause,
                    note=rng.choice(_NOTES[cause]),
                    fault_known_at_call=cause == "part" and index % 10 < _KNOWN_PER_TEN,
                )
            )
    rng.shuffle(rows)
    return tuple(rows)


def read_note(note: str) -> str:
    """Sort a note into a cause. Real notes are messier: read them yourself first."""
    text = note.lower()
    if "on van" in text:
        return "part"
    if "key" in text or "let us in" in text:
        return "access"
    if "worn" in text:
        return "worn"
    if "booked twice" in text:
        return "duplicate"
    return "diagnosis"


def count_by_code(visits: Sequence[RepeatVisit]) -> Counter[str]:
    return Counter(visit.reason_code for visit in visits)


def count_by_note(visits: Sequence[RepeatVisit]) -> Counter[str]:
    return Counter(read_note(visit.note) for visit in visits)


def sample_notes(
    visits: Sequence[RepeatVisit], size: int = 50, seed: int = 48
) -> tuple[RepeatVisit, ...]:
    if not 0 < size <= len(visits):
        raise ValueError("size must be between 1 and the number of visits")
    return tuple(random.Random(seed).sample(list(visits), size))


def wilson(hits: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """A 95% range for a share, which behaves well for small samples."""
    if total <= 0 or not 0 <= hits <= total:
        raise ValueError("hits must be between 0 and a positive total")
    share = hits / total
    centre = share + z * z / (2 * total)
    spread = z * sqrt(share * (1 - share) / total + z * z / (4 * total * total))
    scale = 1 + z * z / total
    return (centre - spread) / scale, (centre + spread) / scale


def slices(visits: Sequence[RepeatVisit], works: float = 0.5) -> tuple[Slice, Slice]:
    """The version that was asked for, and the one that the notes point to."""
    notes = count_by_note(visits)
    known = sum(visit.fault_known_at_call for visit in visits)
    return (
        Slice("fault assistant for engineers", notes["diagnosis"], works),
        Slice("parts list for dispatchers", known, works),
    )
