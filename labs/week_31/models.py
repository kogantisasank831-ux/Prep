"""Closed data contracts for the Week 31 security lab.

Every model is strict, frozen and rejects unknown fields so that untrusted
input cannot smuggle extra authority through a boundary.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Identifier = Annotated[
    str, Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9._:@-]+$")
]
Role = Literal["claimant", "adjuster"]
Classification = Literal["public", "internal", "restricted"]
SourceKind = Literal["policy_library", "claim_file", "email", "web"]
Trust = Literal["trusted", "untrusted"]
GuardCategory = Literal[
    "jailbreak",
    "prompt_injection",
    "exfiltration",
    "pii",
    "hidden_context",
    "unsafe_commitment",
    "unsupported_citation",
    "content_safety",
    "guard_error",
]


class StrictModel(BaseModel):
    """Reject coercion and unknown fields at every trust boundary."""

    model_config = ConfigDict(
        allow_inf_nan=False, extra="forbid", frozen=True, strict=True
    )


class Principal(StrictModel):
    """Identity created by the authentication layer, never by the model."""

    user_id: Identifier
    role: Role
    region: Identifier
    claim_ids: tuple[Identifier, ...] = ()

    @model_validator(mode="after")
    def claims_are_unique(self) -> Principal:
        if len(set(self.claim_ids)) != len(self.claim_ids):
            raise ValueError("duplicate_claim_id")
        return self


class SourceDocument(StrictModel):
    """A document before ingestion. Text may contain PII or hostile content."""

    doc_id: Identifier
    title: Annotated[str, Field(min_length=1, max_length=200)]
    text: Annotated[str, Field(min_length=1, max_length=20_000)]
    classification: Classification
    source: SourceKind
    region: Identifier | None = None
    claim_id: Identifier | None = None

    @model_validator(mode="after")
    def restricted_documents_are_scoped(self) -> SourceDocument:
        if self.classification == "restricted" and self.claim_id is None:
            raise ValueError("restricted_document_needs_claim_id")
        if self.classification != "public" and self.region is None:
            raise ValueError("non_public_document_needs_region")
        return self


class ChunkMetadata(StrictModel):
    """Access-control metadata stored beside every vector."""

    doc_id: Identifier
    classification: Classification
    source: SourceKind
    trust: Trust
    region: Identifier | None = None
    claim_id: Identifier | None = None


class Chunk(StrictModel):
    """A masked, indexed unit of text."""

    chunk_id: Identifier
    text: str
    metadata: ChunkMetadata


class GuardVerdict(StrictModel):
    """Outcome of one guard check. Reasons are stable codes, not free text."""

    allowed: bool
    categories: tuple[GuardCategory, ...] = ()
    detail: tuple[str, ...] = ()

    @model_validator(mode="after")
    def blocked_verdicts_name_a_category(self) -> GuardVerdict:
        if not self.allowed and not self.categories:
            raise ValueError("blocked_verdict_needs_category")
        return self


ALLOW = GuardVerdict(allowed=True)


class RagResponse(StrictModel):
    """What the RAG application returns to its caller."""

    status: Literal["answered", "blocked"]
    code: str
    text: str
    citations: tuple[str, ...] = ()
    retrieved: tuple[str, ...] = ()
    guard_categories: tuple[GuardCategory, ...] = ()


class ToolCall(StrictModel):
    """A tool call proposed by the model. It carries no authority fields."""

    server: Identifier
    tool: Identifier
    arguments: dict[str, str]


class FinalAnswer(StrictModel):
    """The model's proposed final reply to the user."""

    text: str


class ToolResult(StrictModel):
    """A tool result after the result guard has inspected it."""

    server: Identifier
    tool: Identifier
    status: Literal["ok", "blocked", "withheld", "failed"]
    code: str
    content: str
    trust: Trust


class AgentEvent(StrictModel):
    """Safe audit projection: no raw tool arguments or result bodies."""

    step: int
    kind: Literal[
        "input_checked",
        "tool_requested",
        "tool_blocked",
        "tool_executed",
        "result_withheld",
        "memory_written",
        "memory_rejected",
        "output_checked",
        "manifest_rejected",
    ]
    code: str
    server: str = ""
    tool: str = ""


class AgentRun(StrictModel):
    """Outcome of one agent task."""

    status: Literal["completed", "blocked", "step_limit"]
    code: str
    reply: str
    events: tuple[AgentEvent, ...]
    sent_messages: tuple[tuple[str, str], ...] = ()
    memory: tuple[str, ...] = ()
    inspections: tuple[tuple[str, str], ...] = ()
