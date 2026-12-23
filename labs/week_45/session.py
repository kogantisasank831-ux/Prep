"""Why one long conversation costs so much: every request sends it all again."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import tomllib
from pydantic import BaseModel, ConfigDict, Field

HERE = Path(__file__).resolve().parent


class Sizes(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    base: int = Field(ge=0)
    jobs: int = Field(ge=1)
    requests: int = Field(ge=1)
    reply: int = Field(ge=0)
    reads: int = Field(ge=0)
    whole_read: int = Field(ge=0)
    narrow_read: int = Field(ge=0)
    test_runs: int = Field(ge=0)
    full_log: int = Field(ge=0)
    short_log: int = Field(ge=0)
    cache_read: float = Field(ge=0)
    cache_write: float = Field(ge=0)


@dataclass(frozen=True)
class Usage:
    habit: str
    sent: int  # every input token of every request, repeats included
    cost: int  # the same, weighted by the cache prices
    largest: int  # the biggest single request


def load_sizes() -> Sizes:
    return Sizes.model_validate(
        tomllib.loads((HERE / "session.toml").read_text(encoding="utf-8"))
    )


def times_sent(request: int, total: int) -> int:
    """How often a result that arrives in one request is sent again."""
    if not 1 <= request <= total:
        raise ValueError("request must be between 1 and total")
    return total - request


def run(
    habit: str, sizes: Sizes, *, clear: bool, short_logs: bool, narrow: bool
) -> Usage:
    """Play the same jobs with a set of habits. All output is remembered."""
    log = sizes.short_log if short_logs else sizes.full_log
    read = sizes.narrow_read if narrow else sizes.whole_read
    sent = largest = 0
    cost = 0.0
    history, cached = sizes.base, 0
    for _ in range(sizes.jobs):
        if clear:
            history = sizes.base
            cached = min(cached, sizes.base)
        for request in range(sizes.requests):
            sent += history
            largest = max(largest, history)
            cost += cached * sizes.cache_read + (history - cached) * sizes.cache_write
            cached = history
            history += sizes.reply
            if request < sizes.reads:
                history += read
            elif request >= sizes.requests - sizes.test_runs:
                history += log
    return Usage(habit, sent, round(cost), largest)


def compare_habits(sizes: Sizes) -> list[Usage]:
    """Add one habit at a time."""
    return [
        run("one long session", sizes, clear=False, short_logs=False, narrow=False),
        run("+ clear between jobs", sizes, clear=True, short_logs=False, narrow=False),
        run("+ short test logs", sizes, clear=True, short_logs=True, narrow=False),
        run("+ narrow reads", sizes, clear=True, short_logs=True, narrow=True),
    ]
