"""Contracts for a written answer to a customer case, and for its review."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Area = Literal["goal", "people", "data", "breakdown", "slice", "risk", "close"]
AREAS: tuple[Area, ...] = (
    "goal",
    "people",
    "data",
    "breakdown",
    "slice",
    "risk",
    "close",
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Measure(_Strict):
    name: str = Field(min_length=1)
    today: str = ""
    target: str = ""
    must_not_get_worse: str = ""


class Person(_Strict):
    who: str = Field(min_length=1)
    decides: str = ""


class Source(_Strict):
    name: str = Field(min_length=1)
    owner: str = ""
    problem: str = ""


class Branch(_Strict):
    """One part of the problem, its share, and how much of it you could fix."""

    name: str = Field(min_length=1)
    share_percent: float = Field(ge=0, le=100)
    fixable_percent: float = Field(ge=0, le=100)
    evidence: str = ""

    @property
    def reach(self) -> float:
        return self.share_percent * self.fixable_percent / 100


class FirstVersion(_Strict):
    what: str = Field(min_length=1)
    branch: str = Field(min_length=1)
    used_by: str = ""
    weeks: float = Field(gt=0, le=52)
    person_checks: str = ""
    left_out: tuple[str, ...] = ()
    why_not_largest: str = ""


class Risk(_Strict):
    risk: str = Field(min_length=1)
    control: str = ""


class CaseAnswer(_Strict):
    case: str
    minutes_used: int = Field(ge=0, le=180)
    questions: tuple[str, ...] = ()
    measure: Measure | None = None
    people: tuple[Person, ...] = ()
    sources: tuple[Source, ...] = ()
    branches: tuple[Branch, ...] = ()
    first_version: FirstVersion | None = None
    risks: tuple[Risk, ...] = ()
    stop_if: str = ""
    closing: str = ""


class AreaScore(_Strict):
    area: Area
    score: int = Field(ge=0, le=3)
    gaps: tuple[str, ...]


class Review(_Strict):
    case: str
    areas: tuple[AreaScore, ...]
    total: int
    warnings: tuple[str, ...]
    verdict: Literal["ready", "nearly", "practise again"]
