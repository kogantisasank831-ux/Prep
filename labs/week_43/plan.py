"""The written plan for an experiment, and the arithmetic that sizes it."""

from __future__ import annotations

import tomllib
from math import ceil, sqrt
from pathlib import Path
from statistics import NormalDist
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

PLANS = Path(__file__).with_name("experiments.toml")
Z = NormalDist()


class World(BaseModel):
    """What the change really does. A real team never gets to see this."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    lift: float = Field(ge=-0.5, le=0.5)
    vote_up_shift: float = 0.0
    seconds_shift: float = 0.0
    cost_pence_shift: float = 0.0
    timeout_if_solvable: float = Field(default=0.0, ge=0.0, le=1.0)
    timeout_if_hard: float = Field(default=0.0, ge=0.0, le=1.0)


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str = Field(pattern=r"^[a-z][a-z-]+$")
    change: str
    hypothesis: str
    rule: Literal["superiority", "non-inferiority"]
    users: int = Field(gt=0)
    mde: float = Field(gt=0, lt=1)
    margin: float | None = Field(default=None, gt=0, lt=1)
    alpha: float = Field(default=0.05, gt=0, lt=1)
    max_extra_seconds: float = 1.0
    max_extra_pence: float = 0.30
    judge_wins: int = Field(ge=0)
    judge_pairs: int = Field(gt=0)
    world: World

    @model_validator(mode="after")
    def margin_matches_rule(self) -> Plan:
        if (self.rule == "non-inferiority") != (self.margin is not None):
            raise ValueError("a margin is needed for non-inferiority, and only then")
        if self.judge_wins > self.judge_pairs:
            raise ValueError("more judge wins than pairs")
        return self


def load_plans() -> dict[str, Plan]:
    raw = tomllib.loads(PLANS.read_text(encoding="utf-8"))
    plans = [Plan.model_validate(item) for item in raw["experiment"]]
    if len({p.name for p in plans}) != len(plans):
        raise ValueError("experiment names must be unique, because they salt the split")
    return {p.name: p for p in plans}


def users_per_arm(
    sd: float, effect: float, *, alpha: float = 0.05, power: float = 0.8
) -> int:
    """Users needed in each of two equal arms to detect `effect`.

    `sd` is the standard deviation per user of the metric being compared.
    """
    if sd <= 0 or effect == 0 or not 0 < alpha < 1 or not 0 < power < 1:
        raise ValueError("sd, effect, alpha and power must be in range")
    z = Z.inv_cdf(1 - alpha / 2) + Z.inv_cdf(power)
    return ceil(2 * (z * sd / effect) ** 2)


def detectable_effect(
    sd: float, per_arm: int, *, alpha: float = 0.05, power: float = 0.8
) -> float:
    """The smallest effect that `per_arm` users would usually detect."""
    if sd <= 0 or per_arm < 1:
        raise ValueError("sd and per_arm must be positive")
    z = Z.inv_cdf(1 - alpha / 2) + Z.inv_cdf(power)
    return z * sd * sqrt(2 / per_arm)
