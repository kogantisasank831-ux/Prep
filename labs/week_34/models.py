"""Contracts shared by the Week 34 agent reliability lab."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Scalar = str | int | float | bool | None
Args = dict[str, Scalar]

SideEffect = Literal["read", "write"]
FaultKind = Literal["timeout", "rate_limited", "unavailable", "malformed", "lost_ack"]
ErrorKind = Literal[
    "invalid_arguments",
    "unknown_tool",
    "timeout",
    "rate_limited",
    "unavailable",
    "malformed_result",
    "conflict",
    "not_found",
    "precondition_failed",
    "deadline_exceeded",
    "retry_not_allowed",
    "rejected_by_reviewer",
    "approval_stale",
]
StopReason = Literal[
    "completed",
    "escalated",
    "waiting_for_approval",
    "step_budget",
    "cost_budget",
    "deadline_exceeded",
    "loop_detected",
    "invalid_output",
    "no_model_available",
]
EventKind = Literal[
    "run_started",
    "model_decided",
    "tool_requested",
    "tool_completed",
    "approval_requested",
    "approval_decided",
    "run_finished",
]
ApprovalAction = Literal["approve", "edit", "reject"]

RETRYABLE: frozenset[ErrorKind] = frozenset(
    {"timeout", "rate_limited", "unavailable", "malformed_result"}
)


class ToolCall(BaseModel):
    """One tool call proposed by a model."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    tool: str = Field(min_length=1, max_length=64)
    args: Args = Field(default_factory=dict)


class Decision(BaseModel):
    """What the model wants to do next: call a tool or finish with a reply."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    call: ToolCall | None = None
    final: str | None = None
    model: str
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    latency_ms: int = Field(ge=0)


class ToolOutcome(BaseModel):
    """The result of executing one tool call, after retries."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    ok: bool
    result: dict[str, Scalar] = Field(default_factory=dict)
    error: ErrorKind | None = None
    detail: str = ""
    attempts: int = Field(default=0, ge=0)
    deduplicated: bool = False
    latency_ms: int = Field(default=0, ge=0)


class Observation(BaseModel):
    """What the model sees about one earlier step."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    call: ToolCall
    outcome: ToolOutcome


class Event(BaseModel):
    """One durable fact about a run, appended to the event log in order."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str
    seq: int = Field(ge=0)
    kind: EventKind
    step: int = Field(ge=0)
    at_ms: int = Field(ge=0)
    payload: dict[str, object] = Field(default_factory=dict)


class ApprovalDecision(BaseModel):
    """A reviewer's answer to a pending approval request."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    action: ApprovalAction
    reviewer: str = Field(min_length=1, max_length=64)
    decided_at_ms: int = Field(ge=0)
    edited_args: Args | None = None
    note: str = ""


@dataclass(frozen=True)
class Budget:
    """Hard limits for one run. Every limit is checked before each step."""

    max_steps: int = 12
    max_cost_usd: float = 0.05
    deadline_ms: int = 60_000
    max_repairs: int = 2
    loop_repeats: int = 2


@dataclass(frozen=True)
class RunResult:
    """How a run ended and what it cost."""

    run_id: str
    stop_reason: StopReason
    reply: str
    steps: int
    tool_calls: tuple[str, ...]
    cost_usd: float
    elapsed_ms: int
    models_used: tuple[str, ...]
    repairs: int
    pending_approval: dict[str, object] | None = None
    notes: tuple[str, ...] = field(default_factory=tuple)
