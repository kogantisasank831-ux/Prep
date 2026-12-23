"""Practice prompts, and a mock round picked from them."""

from __future__ import annotations

import random
import tomllib
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).parent / "data"
# A 45-minute round: mostly case, because that is what most guides report.
ROUND = ("case", "estimate", "chance")


@dataclass(frozen=True)
class Prompt:
    kind: str
    minutes: int
    text: str
    move: str
    strong: str


@dataclass(frozen=True)
class Guide:
    company: str
    case: int
    probability: int
    estimation: int
    brainteasers: int
    url: str


def prompts(kind: str | None = None) -> list[Prompt]:
    raw = tomllib.loads((DATA / "prompts.toml").read_text(encoding="utf-8"))
    found = [Prompt(**item) for item in raw["prompt"]]
    if kind is None:
        return found
    picked = [p for p in found if p.kind == kind]
    if not picked:
        raise ValueError(f"unknown kind: {kind}")
    return picked


def mock_round(seed: int) -> list[Prompt]:
    rng = random.Random(seed)
    return [rng.choice(prompts(kind)) for kind in ROUND]


def guides() -> list[Guide]:
    raw = tomllib.loads((DATA / "evidence.toml").read_text(encoding="utf-8"))
    return [Guide(**item) for item in raw["guide"]]
