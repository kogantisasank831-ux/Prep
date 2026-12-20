"""Timeboxed round plans for a GenAI system design interview."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Phase:
    name: str
    minutes: int
    goal: str


ROUNDS: dict[int, tuple[Phase, ...]] = {
    45: (
        Phase("Clarify", 5, "Five questions that change the design; state assumptions"),
        Phase("Numbers", 4, "Traffic, tokens, latency budget and cost per unit"),
        Phase("Sketch", 8, "Request path, data path, trust boundaries"),
        Phase("Deep dive", 14, "The hardest requirement, chosen with the interviewer"),
        Phase(
            "Quality and safety", 6, "Offline and online metrics, release gate, threats"
        ),
        Phase(
            "Failure and rollout",
            5,
            "Dependency failures, degraded mode, staged rollout",
        ),
        Phase("Wrap-up", 3, "Biggest risk, what you would build next, questions"),
    ),
    60: (
        Phase("Clarify", 6, "Five questions that change the design; state assumptions"),
        Phase("Numbers", 6, "Traffic, tokens, latency budget and cost per unit"),
        Phase("Sketch", 10, "Request path, data path, trust boundaries"),
        Phase("Deep dive 1", 12, "The hardest requirement"),
        Phase("Deep dive 2", 8, "A second area the interviewer picks"),
        Phase(
            "Quality and safety", 7, "Offline and online metrics, release gate, threats"
        ),
        Phase(
            "Failure and rollout",
            7,
            "Dependency failures, degraded mode, staged rollout",
        ),
        Phase("Wrap-up", 4, "Biggest risk, evolution over a year, questions"),
    ),
}


def round_plan(minutes: int) -> tuple[Phase, ...]:
    try:
        return ROUNDS[minutes]
    except KeyError:
        raise ValueError(f"rounds are {sorted(ROUNDS)} minutes") from None


def checkpoints(minutes: int) -> tuple[tuple[int, str], ...]:
    """Minute marks at which each phase should start."""
    marks: list[tuple[int, str]] = []
    start = 0
    for phase in round_plan(minutes):
        marks.append((start, phase.name))
        start += phase.minutes
    return tuple(marks)
