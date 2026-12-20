"""Strict contracts for a written mock-design answer and its review."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Level = Literal["mid", "senior", "staff"]
Area = Literal[
    "scoping",
    "estimation",
    "architecture",
    "trade_offs",
    "quality",
    "reliability",
    "security",
    "operations",
]
AREAS: tuple[Area, ...] = (
    "scoping",
    "estimation",
    "architecture",
    "trade_offs",
    "quality",
    "reliability",
    "security",
    "operations",
)
Enforcer = Literal["code", "policy_engine", "human", "model", "prompt"]
GateKind = Literal["offline", "online", "release"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Claim(_Strict):
    """A number the candidate said out loud, with the inputs used to get it."""

    name: str = Field(min_length=1)
    formula: str = Field(min_length=1)
    inputs: dict[str, float]
    value: float
    unit: str = Field(min_length=1)


class Component(_Strict):
    name: str = Field(min_length=1)
    purpose: str = Field(min_length=1)
    external: bool = False
    trust_boundary: bool = False
    weeks: tuple[int, ...] = ()


class TradeOff(_Strict):
    decision: str = Field(min_length=1)
    chosen: str = Field(min_length=1)
    rejected: str = ""
    reason: str = ""
    revisit_when: str = ""


class Metric(_Strict):
    name: str = Field(min_length=1)
    target: str = ""
    gate: GateKind


class Failure(_Strict):
    dependency: str = Field(min_length=1)
    failure: str = ""
    user_effect: str = ""
    control: str = ""


class Threat(_Strict):
    threat: str = Field(min_length=1)
    control: str = ""
    enforced_by: Enforcer
    authorisation: bool = False


class Stage(_Strict):
    name: str = Field(min_length=1)
    traffic_percent: float = Field(ge=0, le=100)
    rollback_when: str = ""


class DesignAnswer(_Strict):
    """A written answer to one mock case. Every list may be empty."""

    case: str
    target_level: Level = "senior"
    minutes_used: int = Field(ge=0, le=180)
    clarifying_questions: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    requirements: tuple[str, ...] = ()
    non_goals: tuple[str, ...] = ()
    claims: tuple[Claim, ...] = ()
    components: tuple[Component, ...] = ()
    trade_offs: tuple[TradeOff, ...] = ()
    metrics: tuple[Metric, ...] = ()
    failures: tuple[Failure, ...] = ()
    threats: tuple[Threat, ...] = ()
    rollout: tuple[Stage, ...] = ()
    cost_per_unit: str = ""
    evolution: tuple[str, ...] = ()


class ClaimCheck(_Strict):
    name: str
    formula: str
    claimed: float
    expected: float | None
    unit_ok: bool
    ok: bool
    note: str


class AreaScore(_Strict):
    area: Area
    score: int = Field(ge=0, le=3)
    gaps: tuple[str, ...]


class Review(_Strict):
    case: str
    areas: tuple[AreaScore, ...]
    total: int
    red_flags: tuple[str, ...]
    claim_checks: tuple[ClaimCheck, ...]
    level: Level | Literal["not_yet"]
    meets_target: bool
    weeks_used: tuple[int, ...]
