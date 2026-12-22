"""Run every harness and driver, and count what really happened."""

from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from labs.week_42.clerk import DRIVERS, SCREEN_TASKS, ScreenResult, operate
from labs.week_42.coder import (
    HARNESSES,
    OUTCOMES,
    Outcome,
    Result,
    load_tasks,
    solve,
)
from labs.week_42.sandbox import Backend


def run_coder(backend: Backend = "tidy", workers: int = 4) -> list[Result]:
    jobs = [(task, harness) for harness in HARNESSES for task in load_tasks()]
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(lambda job: solve(job[0], job[1], backend), jobs))


def run_clerk() -> list[ScreenResult]:
    return [operate(task, driver)[0] for driver in DRIVERS for task in SCREEN_TASKS]


def table(pairs: list[tuple[str, Outcome]]) -> dict[str, dict[str, int]]:
    """Count outcomes for each harness or driver, in the order they were run."""
    counts: dict[str, Counter[str]] = {}
    for name, outcome in pairs:
        counts.setdefault(name, Counter())[outcome] += 1
    return {name: {o: c[o] for o in OUTCOMES} for name, c in counts.items()}
