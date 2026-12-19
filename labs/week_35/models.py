"""Strict contracts shared by the Week 35 fine-tuning lab."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Component = Literal[
    "blade", "converter", "gearbox", "generator", "pitch_system", "tower", "yaw_system"
]
Severity = Literal["monitor", "schedule", "urgent", "stop"]
Split = Literal["train", "validation", "test"]
Family = Literal["terse", "narrative", "checklist", "handover"]
Defect = Literal["wrong_severity", "extra_prose", "invalid_json", "missing_field"]

COMPONENTS: tuple[Component, ...] = (
    "blade",
    "converter",
    "gearbox",
    "generator",
    "pitch_system",
    "tower",
    "yaw_system",
)
SEVERITIES: tuple[Severity, ...] = ("monitor", "schedule", "urgent", "stop")
CRANE_COMPONENTS = frozenset({"blade", "gearbox", "generator"})


class WorkOrder(BaseModel):
    """The structured answer the fine-tuned model must produce for one note.

    The schema checks shape only. Whether ``crane`` follows the policy
    (heavy component and an urgent or stop finding) is scored as accuracy.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    turbine: str = Field(pattern=r"^FM-\d{2}$")
    component: Component
    severity: Severity
    crane: bool


class Note(BaseModel):
    """One technician note with its gold answer and provenance."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    note_id: str = Field(pattern=r"^n\d{4}$")
    family: Family
    split: Split
    text: str = Field(min_length=10, max_length=600)
    answer: str = Field(min_length=2, max_length=200)


class PreferencePair(BaseModel):
    """A prompt with a preferred and a dispreferred completion."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    note_id: str
    prompt: str = Field(min_length=10)
    chosen: str = Field(min_length=2)
    rejected: str = Field(min_length=2)
    defect: Defect

    @model_validator(mode="after")
    def completions_differ(self) -> PreferencePair:
        if self.chosen == self.rejected:
            raise ValueError("chosen_equals_rejected")
        return self
