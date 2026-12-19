"""Discrete-event replay of a trace through a serving configuration.

The simulator is small enough to read in one sitting. Each model tier has a
fixed number of concurrent sequence slots (like ``--max-num-seqs`` in vLLM).
A call waits until a slot frees, then takes

    TTFT    = queue wait + base + uncached input tokens / prefill speed
    latency = TTFT + output tokens * per-token time * batch slowdown

where the slowdown grows with the number of busy slots, because a busier
continuous batch shares the GPU between more sequences. Every service time
gets a seeded log-normal jitter so percentiles and run-to-run noise exist.

Events are processed strictly in time order, so queueing is first come,
first served even when a cascade sends a second call later.
"""

from __future__ import annotations

import hashlib
import heapq
import itertools
import math
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from labs.week_33.cache import (
    CachedAnswer,
    ExactCache,
    HashingEmbedder,
    Scope,
    SemanticCache,
)
from labs.week_33.models import GatewayConfig, ModelTier, Outcome, Rejection, Request
from labs.week_33.router import route, should_escalate
from labs.week_33.tiers import TIERS

KB_VERSION = "kb-2026-12"
PROMPT_VERSION = "answer-v3"
JITTER_SIGMA = 0.15


def unit_hash(*parts: object) -> float:
    """A deterministic number in [0, 1) from any parts. Same parts, same number."""
    digest = hashlib.sha256("|".join(str(part) for part in parts).encode()).digest()
    return int.from_bytes(digest[:8], "big") / 2**64


def jitter(seed: int, *parts: object) -> float:
    rng = random.Random(unit_hash(seed, "jitter", *parts))
    return math.exp(rng.gauss(0.0, JITTER_SIGMA))


def answer_correct(seed: int, request: Request, tier: ModelTier) -> bool:
    accuracy = (
        tier.accuracy_hard if request.difficulty == "hard" else tier.accuracy_easy
    )
    return unit_hash(seed, request.request_id, tier.name, "correct") < accuracy


def cheap_confidence(seed: int, request: Request, correct: bool) -> float:
    """Stand-in for a confidence signal (log-probs, a verifier or self-check).

    Correct answers tend to score high and wrong ones low, with overlap, so a
    cascade catches most wrong answers and also escalates a few right ones.
    """
    u = unit_hash(seed, request.request_id, "confidence")
    return 0.45 + 0.55 * u if correct else 0.2 + 0.6 * u


@dataclass
class TierState:
    tier: ModelTier
    free_at: list[float] = field(default_factory=list)
    prefix_seen_ms: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.free_at = [0.0] * self.tier.slots
        heapq.heapify(self.free_at)


@dataclass
class TokenBucket:
    capacity: float
    refill_per_ms: float
    tokens: float
    updated_ms: float = 0.0

    def take(self, amount: float, now_ms: float) -> bool:
        self.tokens = min(
            self.capacity, self.tokens + (now_ms - self.updated_ms) * self.refill_per_ms
        )
        self.updated_ms = now_ms
        if amount > self.tokens:
            return False
        self.tokens -= amount
        return True


@dataclass
class Pending:
    """A model call waiting to run, plus what earlier calls already cost."""

    request: Request
    model: str
    ready_ms: float
    models: tuple[str, ...] = ()
    cost_usd: float = 0.0
    input_tokens: int = 0
    cached_input_tokens: int = 0
    output_tokens: int = 0
    escalated: bool = False


@dataclass
class Simulation:
    config: GatewayConfig
    seed: int
    tiers: Mapping[str, ModelTier] = field(default_factory=lambda: dict(TIERS))

    def __post_init__(self) -> None:
        cache = self.config.cache
        self.state = {name: TierState(tier) for name, tier in self.tiers.items()}
        self.exact = ExactCache(cache.ttl_ms, cache.capacity) if cache.exact else None
        self.semantic = (
            SemanticCache(
                HashingEmbedder(),
                cache.semantic_max_distance,
                cache.ttl_ms,
                cache.capacity,
                cache.entity_guard,
            )
            if cache.semantic
            else None
        )
        per_minute = self.config.budget.tenant_tokens_per_minute
        self.buckets: dict[str, TokenBucket] = {}
        self._bucket_template = (float(per_minute), per_minute / 60_000.0)
        self.outcomes: dict[str, Outcome] = {}
        self._order = itertools.count()

    # ------------------------------------------------------------------ helpers
    def _scope(self, request: Request) -> Scope:
        return Scope(request.tenant, KB_VERSION, PROMPT_VERSION)

    def _bucket(self, tenant: str) -> TokenBucket:
        if tenant not in self.buckets:
            capacity, refill = self._bucket_template
            self.buckets[tenant] = TokenBucket(capacity, refill, capacity)
        return self.buckets[tenant]

    def _reject(self, request: Request, reason: Rejection) -> None:
        self.outcomes[request.request_id] = Outcome(
            request_id=request.request_id,
            tenant=request.tenant,
            intent=request.intent,
            difficulty=request.difficulty,
            rejected=reason,
            finish="rejected",
        )

    # ------------------------------------------------------------------ arrival
    def _arrive(
        self, request: Request, queue: list[tuple[float, int, Pending]]
    ) -> None:
        budget = self.config.budget
        cache = self.config.cache
        if request.prefix_tokens + request.suffix_tokens > budget.max_input_tokens:
            self._reject(request, "request_too_large")
            return
        now = request.arrival_ms
        spent_ms = self.config.gateway_overhead_ms
        cost = 0.0
        scope = self._scope(request)
        if self.exact is not None:
            spent_ms += cache.lookup_ms
            hit = self.exact.get(scope, request.text, now)
            if hit is not None:
                self._serve_cached(request, hit, "exact", spent_ms, cost)
                return
        if self.semantic is not None:
            spent_ms += cache.embed_ms + cache.lookup_ms
            cost += cache.embed_usd_per_lookup
            found = self.semantic.lookup(scope, request.text, now)
            if found is not None:
                self._serve_cached(request, found.answer, "semantic", spent_ms, cost)
                return
        estimate = (
            request.prefix_tokens + request.suffix_tokens + budget.max_output_tokens
        )
        if not self._bucket(request.tenant).take(estimate, now):
            self._reject(request, "tenant_budget")
            return
        decision = route(request.text, self.config.router, self.config.default_model)
        pending = Pending(request, decision.model, now + spent_ms, cost_usd=cost)
        heapq.heappush(queue, (pending.ready_ms, next(self._order), pending))

    def _serve_cached(
        self,
        request: Request,
        answer: CachedAnswer,
        layer: str,
        spent_ms: float,
        cost: float,
    ) -> None:
        same = answer.intent == request.intent
        self.outcomes[request.request_id] = Outcome(
            request_id=request.request_id,
            tenant=request.tenant,
            intent=request.intent,
            difficulty=request.difficulty,
            cache="exact" if layer == "exact" else "semantic",
            served_intent=answer.intent,
            finish="cached",
            ttft_ms=round(spent_ms, 3),
            latency_ms=round(spent_ms, 3),
            output_tokens=answer.output_tokens,
            cost_usd=cost,
            correct=same and answer.correct,
        )

    # --------------------------------------------------------------------- call
    def _call(self, pending: Pending, queue: list[tuple[float, int, Pending]]) -> None:
        request = pending.request
        state = self.state[pending.model]
        tier = state.tier
        budget = self.config.budget
        start = max(pending.ready_ms, state.free_at[0])
        wait = start - pending.ready_ms
        if wait > budget.max_queue_ms:
            self._reject(request, "queue_full")
            return
        heapq.heappop(state.free_at)
        busy = sum(1 for free in state.free_at if free > start)
        cached = 0
        prefix_key = f"{KB_VERSION}:{PROMPT_VERSION}"
        if self.config.stable_prefix_first:
            seen = state.prefix_seen_ms.get(prefix_key)
            if seen is not None and start - seen <= self.config.prefix_cache_ttl_ms:
                cached = request.prefix_tokens
            state.prefix_seen_ms[prefix_key] = start
        input_tokens = request.prefix_tokens + request.suffix_tokens
        uncached = input_tokens - cached
        out = min(request.output_tokens, budget.max_output_tokens)
        truncated = request.output_tokens > budget.max_output_tokens
        spread = jitter(self.seed, request.request_id, tier.name)
        slowdown = 1.0 + tier.batch_slowdown * busy / max(tier.slots - 1, 1)
        prefill_ms = (tier.base_ms + uncached / tier.prefill_tokens_per_ms) * spread
        decode_ms = out * tier.ms_per_output_token * slowdown * spread
        finish_ms = start + prefill_ms + decode_ms
        heapq.heappush(state.free_at, finish_ms)
        cost = (
            uncached * tier.input_usd_per_mtok
            + cached * tier.input_usd_per_mtok * tier.cached_input_multiplier
            + out * tier.output_usd_per_mtok
        ) / 1_000_000
        correct = answer_correct(self.seed, request, tier) and not truncated
        models = (*pending.models, tier.name)
        totals = Pending(
            request,
            pending.model,
            finish_ms,
            models,
            pending.cost_usd + cost,
            pending.input_tokens + input_tokens,
            pending.cached_input_tokens + cached,
            pending.output_tokens + out,
            pending.escalated,
        )
        if tier.name == "cheap" and should_escalate(
            cheap_confidence(self.seed, request, correct), self.config.router
        ):
            totals.model = "strong"
            totals.escalated = True
            heapq.heappush(queue, (finish_ms, next(self._order), totals))
            return
        arrival = request.arrival_ms
        self.outcomes[request.request_id] = Outcome(
            request_id=request.request_id,
            tenant=request.tenant,
            intent=request.intent,
            difficulty=request.difficulty,
            models=models,
            escalated=totals.escalated,
            finish="length" if truncated else "stop",
            queue_ms=round(wait, 3),
            ttft_ms=round(start + prefill_ms - arrival, 3),
            latency_ms=round(finish_ms - arrival, 3),
            input_tokens=totals.input_tokens,
            cached_input_tokens=totals.cached_input_tokens,
            output_tokens=totals.output_tokens,
            cost_usd=totals.cost_usd,
            correct=correct,
        )
        if not truncated:
            answer = CachedAnswer(request.text, request.intent, correct, out, finish_ms)
            scope = self._scope(request)
            if self.exact is not None:
                self.exact.put(scope, request.text, answer)
            if self.semantic is not None:
                self.semantic.put(scope, request.text, answer)

    # ---------------------------------------------------------------------- run
    def run(self, trace: Sequence[Request]) -> tuple[Outcome, ...]:
        """Replay ``trace`` and return one outcome per request, in trace order."""
        queue: list[tuple[float, int, Pending]] = []
        arrivals = sorted(trace, key=lambda item: item.arrival_ms)
        index = 0
        while index < len(arrivals) or queue:
            next_arrival = (
                arrivals[index].arrival_ms if index < len(arrivals) else math.inf
            )
            if queue and queue[0][0] <= next_arrival:
                _, _, pending = heapq.heappop(queue)
                self._call(pending, queue)
            else:
                self._arrive(arrivals[index], queue)
                index += 1
        return tuple(self.outcomes[request.request_id] for request in trace)


def simulate(
    config: GatewayConfig, trace: Sequence[Request], seed: int
) -> tuple[Outcome, ...]:
    return Simulation(config, seed).run(trace)
