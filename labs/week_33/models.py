"""Strict contracts shared by the Week 33 serving lab.

Prices, speeds and accuracies are synthetic teaching fixtures. They are shaped
like real systems (output dearer than input, a cheap tier that is weaker on
hard requests) but they are not vendor prices or benchmarks.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Difficulty = Literal["easy", "hard"]
CacheLayer = Literal["none", "exact", "semantic"]
Rejection = Literal["", "tenant_budget", "queue_full", "request_too_large"]
FinishReason = Literal["stop", "length", "cached", "rejected"]


class ModelTier(BaseModel):
    """One model endpoint the gateway can call, with its synthetic profile."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9][a-z0-9-]*$")
    input_usd_per_mtok: float = Field(gt=0)
    output_usd_per_mtok: float = Field(gt=0)
    cached_input_multiplier: float = Field(default=0.1, ge=0, le=1)
    base_ms: float = Field(ge=0)
    prefill_tokens_per_ms: float = Field(gt=0)
    ms_per_output_token: float = Field(gt=0)
    slots: int = Field(ge=1, le=4096)
    batch_slowdown: float = Field(
        default=0.6,
        ge=0,
        description="Extra per-token time when every slot is busy (0.6 = 60% slower).",
    )
    accuracy_easy: float = Field(ge=0, le=1)
    accuracy_hard: float = Field(ge=0, le=1)


class Request(BaseModel):
    """One user request in a replayable trace."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    request_id: str = Field(min_length=1, max_length=64)
    tenant: str = Field(min_length=1, max_length=32)
    arrival_ms: float = Field(ge=0)
    text: str = Field(min_length=1, max_length=2_000)
    intent: str = Field(min_length=1, max_length=64)
    difficulty: Difficulty
    prefix_tokens: int = Field(
        ge=0, description="Shared system prompt and tool tokens."
    )
    suffix_tokens: int = Field(ge=1, description="Question and retrieved passages.")
    output_tokens: int = Field(ge=1, description="Tokens a complete answer needs.")


class CacheConfig(BaseModel):
    """Which response caches run, and how strict the semantic one is."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    exact: bool = False
    semantic: bool = False
    semantic_max_distance: float = Field(default=0.12, ge=0, le=1)
    entity_guard: bool = True
    ttl_ms: float = Field(default=600_000, gt=0)
    capacity: int = Field(default=1_000, ge=1)
    lookup_ms: float = Field(default=1.0, ge=0)
    embed_ms: float = Field(default=4.0, ge=0)
    embed_usd_per_lookup: float = Field(default=0.000_002, ge=0)


class RouterConfig(BaseModel):
    """Cheap-first routing with an optional cascade on low confidence."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    enabled: bool = False
    strong_above: float = Field(
        default=0.5,
        ge=0,
        le=1,
        description="Complexity score that goes straight to strong.",
    )
    cascade: bool = False
    escalate_below: float = Field(default=0.55, ge=0, le=1)


class BudgetConfig(BaseModel):
    """Token budgets and admission control applied before any model call."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    max_input_tokens: int = Field(default=8_000, ge=1)
    max_output_tokens: int = Field(default=1_024, ge=1)
    tenant_tokens_per_minute: int = Field(default=10_000_000, ge=1)
    max_queue_ms: float = Field(default=60_000, gt=0)


class GatewayConfig(BaseModel):
    """One named serving configuration, validated before a benchmark starts."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1, max_length=64)
    description: str = Field(default="", max_length=300)
    stable_prefix_first: bool = Field(
        default=False,
        description="Put the shared prefix first so prefix caching can hit.",
    )
    prefix_cache_ttl_ms: float = Field(default=300_000, gt=0)
    default_model: str = "strong"
    cache: CacheConfig = CacheConfig()
    router: RouterConfig = RouterConfig()
    budget: BudgetConfig = BudgetConfig()
    gateway_overhead_ms: float = Field(default=0.0, ge=0)


class Outcome(BaseModel):
    """What happened to one request, as the benchmark records it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    request_id: str
    tenant: str
    intent: str
    difficulty: Difficulty
    cache: CacheLayer = "none"
    served_intent: str = ""
    models: tuple[str, ...] = ()
    escalated: bool = False
    rejected: Rejection = ""
    finish: FinishReason = "stop"
    queue_ms: float = 0.0
    ttft_ms: float = 0.0
    latency_ms: float = 0.0
    input_tokens: int = 0
    cached_input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    correct: bool = False

    @property
    def false_hit(self) -> bool:
        return self.cache == "semantic" and self.served_intent != self.intent


class RunSummary(BaseModel):
    """Aggregate metrics for one configuration over one seeded trace."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    config: str
    seed: int
    requests: int
    served: int
    rejected_rate: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    ttft_p50_ms: float
    ttft_p95_ms: float
    miss_p95_ms: float
    cost_per_request_usd: float
    quality: float
    exact_hit_rate: float
    semantic_hit_rate: float
    false_hit_rate: float
    prefix_cached_share: float
    strong_share: float
    escalation_rate: float
    truncated_rate: float
    throughput_rps: float


class MetricStats(BaseModel):
    """Mean and sample standard deviation of one metric over repeated seeds."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    mean: float
    stdev: float
    n: int = Field(ge=1)
    values: tuple[float, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def values_match_count(self) -> MetricStats:
        if len(self.values) != self.n:
            raise ValueError("values_count_mismatch")
        return self


class BenchmarkReport(BaseModel):
    """Repeated-seed results for one configuration: what the CI gate reads."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    config: str
    seeds: tuple[int, ...]
    trace_requests: int
    rate_rps: float
    metrics: dict[str, MetricStats]

    @model_validator(mode="after")
    def every_metric_counts_every_seed(self) -> BenchmarkReport:
        if any(stats.n != len(self.seeds) for stats in self.metrics.values()):
            raise ValueError("metric_seed_count_mismatch")
        return self


class GateRule(BaseModel):
    """One metric rule: which direction is bad and how much slack noise earns."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    metric: str
    direction: Literal["lower_is_better", "higher_is_better"]
    k: float = Field(default=2.0, ge=0)
    relative_slack: float = Field(default=0.0, ge=0)
    absolute_slack: float = Field(default=0.0, ge=0)
    hard_limit: float | None = None


class GateFinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    metric: str
    baseline: float
    candidate: float
    allowed_change: float
    limit: float
    paired: bool
    passed: bool
    reason: str


class GateResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    candidate: str
    baseline: str
    passed: bool
    findings: tuple[GateFinding, ...]
