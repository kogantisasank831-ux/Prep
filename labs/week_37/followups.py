"""A deterministic interviewer: probes the weakest areas, then springs a twist."""

from __future__ import annotations

import random
from dataclasses import dataclass

from labs.week_37.cases import Case
from labs.week_37.models import AREAS, Area, Review

PROBES: dict[Area, tuple[str, str, str]] = {
    "scoping": (
        "Which requirement, if it changed, would change your architecture most?",
        "What did you decide not to build, and who did you need to agree with that?",
        "Which of your assumptions would you verify first in week one, and how?",
    ),
    "estimation": (
        "Walk me through your peak traffic number, including the peak factor.",
        "How much KV cache does one replica need at your context length and batch?",
        "What is the cost per unit of work, and which input moves it most?",
    ),
    "architecture": (
        "Where does untrusted input enter, and what is allowed to read it?",
        "Which component would you remove first if you had half the team?",
        "Draw the path of one request, including every network hop.",
    ),
    "trade_offs": (
        "What did you reject, and why?",
        "What evidence would make you reverse that decision in six months?",
        "Which choice here is hardest to undo, and how do you keep it reversible?",
    ),
    "quality": (
        "How do you know the system is good before launch?",
        "Which online signal would tell you quality dropped, and how fast?",
        "What blocks a release, and who can override the gate?",
    ),
    "reliability": (
        "What does the user experience when your model provider is down?",
        "Which retry could cause a duplicate side effect, and how do you stop it?",
        "What is your degraded mode, and how do you leave it safely?",
    ),
    "security": (
        "Who may see which data, and where exactly is that checked?",
        "How would an attacker use the content the model reads?",
        "How do you red-team this before and after launch?",
    ),
    "operations": (
        "How do you roll this out, and what triggers a rollback?",
        "What dashboard does on-call open first, and what alerts page them?",
        "How do you ship a new model or prompt version safely?",
    ),
}


@dataclass(frozen=True)
class Followup:
    kind: str
    area: str
    text: str


def pick_followups(
    case: Case, review: Review | None = None, seed: int = 37, count: int = 5
) -> tuple[Followup, ...]:
    """Pick probes for the weakest areas first, at a depth matching their score.

    Without a review (a live mock), areas are drawn at random. A case twist is
    always included because interviewers change an assumption mid-answer.
    """
    if count < 1:
        raise ValueError("count must be at least 1")
    rng = random.Random(seed)
    if review is None:
        order: list[Area] = list(AREAS)
        rng.shuffle(order)
        entries = [(area, 0) for area in order]
    else:
        ranked = sorted(review.areas, key=lambda a: (a.score, AREAS.index(a.area)))
        entries = [(a.area, a.score) for a in ranked if a.score < 3]
        if not entries:
            # A complete answer earns the hardest questions, in a random order.
            strong = list(AREAS)
            rng.shuffle(strong)
            entries = [(area, 2) for area in strong]
    picked: list[Followup] = [Followup("twist", "case", rng.choice(case.twists))]
    for extra in range(3):
        for area, depth in entries:
            text = PROBES[area][min(2, depth + extra)]
            if len(picked) < count and all(f.text != text for f in picked):
                picked.append(Followup("probe", area, text))
    return tuple(picked)
