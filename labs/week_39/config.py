"""Validated settings for the Week 39 lab, read from ``rag.toml``."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DEFAULT_PATH = Path(__file__).with_name("rag.toml")


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Retrieval(_Frozen):
    k: int = Field(gt=0)
    web_k: int = Field(gt=0)
    bm25_k1: float = Field(gt=0)
    bm25_b: float = Field(ge=0, le=1)
    allowed_sites: tuple[str, ...]


class Crag(_Frozen):
    upper: float = Field(gt=0, le=1)
    lower: float = Field(ge=0, lt=1)
    strip_threshold: float = Field(ge=0, le=1)
    rewrite_terms: int = Field(gt=0)

    @model_validator(mode="after")
    def ordered(self) -> Crag:
        if self.lower > self.upper:
            raise ValueError("crag.lower must not exceed crag.upper")
        return self


class SelfRag(_Frozen):
    relevance: float = Field(ge=0, le=1)
    min_usefulness: int = Field(ge=1, le=5)
    require_full_support: bool
    max_retries: int = Field(ge=0, le=3)
    w_relevance: float = Field(ge=0)
    w_support: float = Field(ge=0)
    w_usefulness: float = Field(ge=0)


class Generator(_Frozen):
    min_sentence_score: float = Field(ge=0, le=1)


class Router(_Frozen):
    domain_terms: tuple[str, ...]
    multi_hop_pattern: str
    route_names: tuple[str, ...]

    @field_validator("multi_hop_pattern")
    @classmethod
    def compiles(cls, value: str) -> str:
        if re.compile(value).groups != 1:
            raise ValueError("multi_hop_pattern needs exactly one group (the place)")
        return value


class Costs(_Frozen):
    retrieve_ms: int = Field(ge=0)
    web_search_ms: int = Field(ge=0)
    classify_ms: int = Field(ge=0)
    grade_ms: int = Field(ge=0)
    rewrite_ms: int = Field(ge=0)
    generate_ms: int = Field(ge=0)
    critique_ms: int = Field(ge=0)
    grade_tokens: int = Field(ge=0)
    rewrite_tokens: int = Field(ge=0)
    generate_tokens: int = Field(ge=0)
    critique_tokens: int = Field(ge=0)
    usd_per_million_tokens: float = Field(ge=0)


class LabConfig(_Frozen):
    retrieval: Retrieval
    crag: Crag
    self_rag: SelfRag
    generator: Generator
    router: Router
    synonyms: dict[str, str]
    costs: Costs


def load_config(path: Path = DEFAULT_PATH) -> LabConfig:
    with path.open("rb") as handle:
        return LabConfig.model_validate(tomllib.load(handle))
