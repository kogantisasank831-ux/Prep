"""Strict contracts shared by the Week 32 LLMOps lab."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Origin = Literal["synthetic", "human", "production"]
ReviewStatus = Literal["pending", "approved", "rejected"]
FailureKind = Literal[
    "passed", "retrieval_miss", "unfaithful_answer", "incomplete_answer", "guarded"
]


class Document(BaseModel):
    """One knowledge-base source with a stable identifier."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    doc_id: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9][a-z0-9-]*$")
    title: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=1, max_length=20_000)


class GoldenCase(BaseModel):
    """One evaluation case: a question, its reference answer and its evidence."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    case_id: str = Field(min_length=1, max_length=64)
    question: str = Field(min_length=8, max_length=500)
    expected_answer: str = Field(min_length=1, max_length=500)
    source_doc_id: str = Field(min_length=1, max_length=64)
    evidence: str = Field(min_length=1, max_length=2_000)
    origin: Origin
    review_status: ReviewStatus = "pending"
    tags: tuple[str, ...] = ()

    @model_validator(mode="after")
    def answer_is_grounded(self) -> GoldenCase:
        if self.expected_answer.lower() not in self.evidence.lower():
            raise ValueError("expected_answer_not_in_evidence")
        return self


class PromptVersion(BaseModel):
    """An immutable prompt template version with labels that may move."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    name: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9][a-z0-9-]*$")
    version: int = Field(ge=1)
    template: str = Field(min_length=1, max_length=10_000)
    variables: tuple[str, ...]
    fingerprint: str = Field(min_length=64, max_length=64)
    commit_message: str = Field(default="", max_length=500)


class ExperimentConfig(BaseModel):
    """Everything that can change a RAG result, validated in one place."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    experiment: str = Field(min_length=1, max_length=64)
    prompt_name: str = Field(min_length=1, max_length=64)
    prompt_label: str = Field(default="production", min_length=1, max_length=32)
    top_k: int = Field(default=3, ge=1, le=20)
    chunk_sentences: int = Field(default=2, ge=1, le=10)
    generator: Literal["extractive"] = "extractive"
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    max_answer_words: int = Field(default=60, ge=5, le=400)


class CaseResult(BaseModel):
    """Per-case metrics so failures can be read, not just averaged."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    case_id: str
    hit: bool
    reciprocal_rank: float = Field(ge=0.0, le=1.0)
    context_recall: float = Field(ge=0.0, le=1.0)
    correctness: float = Field(ge=0.0, le=1.0)
    faithfulness: float = Field(ge=0.0, le=1.0)
    cites_source: bool
    failure: FailureKind


class EvaluationReport(BaseModel):
    """Aggregate retriever and generator metrics for one run."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    dataset_fingerprint: str
    prompt_fingerprint: str
    metrics: dict[str, float]
    cases: tuple[CaseResult, ...]


class MetricNoise(BaseModel):
    """Run-to-run variation of one metric measured on a fixed configuration."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    metric: str
    mean: float
    stdev: float = Field(ge=0.0)
    runs: int = Field(ge=2)


class GateDecision(BaseModel):
    """A pass/fail outcome with the reasons a reviewer needs."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    gate: Literal["regression", "promotion"]
    passed: bool
    reasons: tuple[str, ...]
    thresholds: dict[str, float]
