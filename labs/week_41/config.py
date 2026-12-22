"""Validated prices, limits and scenario sizes, read from ``lab.toml``."""

from __future__ import annotations

import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

DEFAULT_PATH = Path(__file__).with_name("lab.toml")


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Provider(_Frozen):
    model: str
    input: float = Field(gt=0)
    cache_read: float = Field(gt=0)
    output: float = Field(gt=0)
    min_cacheable_tokens: int = Field(gt=0)
    max_breakpoints: int = Field(gt=0)
    lookback_positions: int = Field(gt=0)
    reads_count_toward_tpm: bool
    batch_multiplier: float = Field(gt=0, le=1)
    batch_max_requests: int = Field(gt=0)
    batch_max_mb: int = Field(gt=0)
    refreshed_by_reads: tuple[str, ...]
    write: dict[str, float]
    lifetime_minutes: dict[str, int]

    @model_validator(mode="after")
    def lifetimes_are_priced(self) -> Provider:
        if not self.write or self.write.keys() != self.lifetime_minutes.keys():
            raise ValueError("write and lifetime_minutes need the same keys")
        if not set(self.refreshed_by_reads) <= self.write.keys():
            raise ValueError("refreshed_by_reads names an unknown lifetime")
        return self

    @property
    def short_ttl(self) -> str:
        return min(self.lifetime_minutes, key=self.lifetime_minutes.__getitem__)

    @property
    def long_ttl(self) -> str:
        return max(self.lifetime_minutes, key=self.lifetime_minutes.__getitem__)


class Agent(_Frozen):
    tools: int = Field(gt=0)
    policy: int = Field(gt=0)
    manual: int = Field(gt=0)
    question: int = Field(gt=0)
    tool_use: int = Field(gt=0)
    tool_result: int = Field(gt=0)
    final_answer: int = Field(gt=0)
    model_calls: int = Field(gt=1)
    seconds_between_calls: float = Field(gt=0)
    keep_last_results: int = Field(gt=0)


class Job(_Frozen):
    reports: int = Field(gt=0)
    rubric: int = Field(gt=0)
    report: int = Field(gt=0)
    output: int = Field(gt=0)
    hit_rates: tuple[float, ...]


class Fanout(_Frozen):
    workers: int = Field(gt=1)
    prefix: int = Field(gt=0)
    suffix: int = Field(gt=0)
    output: int = Field(gt=0)
    first_token_seconds: float = Field(gt=0)


class Throughput(_Frozen):
    tokens_per_minute: int = Field(gt=0)
    cached: int = Field(ge=0)
    fresh: int = Field(gt=0)


class Deadline(_Frozen):
    hours: float = Field(gt=0)
    sync_requests_per_minute: int = Field(gt=0)
    cancel_minutes: float = Field(ge=0)
    progress: dict[str, tuple[float, ...]]


class LabConfig(_Frozen):
    checked: str
    providers: dict[str, Provider]
    agent: Agent
    job: Job
    fanout: Fanout
    throughput: Throughput
    deadline: Deadline


def load_config(path: Path = DEFAULT_PATH) -> LabConfig:
    with path.open("rb") as handle:
        return LabConfig.model_validate(tomllib.load(handle))
