"""Week 33 serving lab: caches, routing, budgets, simulation, gate, service and load test."""

from __future__ import annotations

import socket
import threading
import time
from pathlib import Path
from typing import Any

import pytest
import uvicorn
from fastapi.testclient import TestClient
from pydantic import ValidationError

from labs.week_33 import demo
from labs.week_33.bench import benchmark, nearest_rank, run_once
from labs.week_33.cache import (
    CachedAnswer,
    ExactCache,
    HashingEmbedder,
    Scope,
    SemanticCache,
    cosine_distance,
    critical_terms,
    exact_key,
)
from labs.week_33.capacity import (
    QUANT_CANDIDATES,
    break_even_mtok_per_month,
    choose_quantisation,
    littles_law_concurrency,
    replicas_needed,
    self_host_usd_per_mtok,
    weight_gib,
)
from labs.week_33.config import load_configs
from labs.week_33.gate import load_report, run_gate, standard_error
from labs.week_33.loadtest import run_load, stream_once, summarise_samples
from labs.week_33.models import (
    BenchmarkReport,
    BudgetConfig,
    CacheConfig,
    GatewayConfig,
    GateRule,
    MetricStats,
    ModelTier,
    Request,
    RouterConfig,
)
from labs.week_33.redis_cache import RedisSemanticCache
from labs.week_33.router import (
    calibrate_threshold,
    complexity_score,
    route,
    should_escalate,
)
from labs.week_33.service import create_app
from labs.week_33.simulate import Simulation, simulate
from labs.week_33.tiers import CHEAP, STRONG
from labs.week_33.workload import build_trace

ACME = Scope("acme", "kb-1", "p-1")


def answer(
    text: str, intent: str = "i", at: float = 0.0, correct: bool = True
) -> CachedAnswer:
    return CachedAnswer(text, intent, correct, 100, at)


def request(
    rid: str = "r1",
    text: str = "How fast are small-business suppliers paid?",
    *,
    tenant: str = "acme",
    at: float = 0.0,
    intent: str = "payment-small-business",
    difficulty: str = "easy",
    prefix: int = 2_000,
    suffix: int = 600,
    output: int = 150,
) -> Request:
    return Request.model_validate(
        {
            "request_id": rid,
            "tenant": tenant,
            "arrival_ms": at,
            "text": text,
            "intent": intent,
            "difficulty": difficulty,
            "prefix_tokens": prefix,
            "suffix_tokens": suffix,
            "output_tokens": output,
        }
    )


# --------------------------------------------------------------------- workload
def test_trace_is_materialised_deterministic_and_seeded() -> None:
    first = build_trace(3, requests=50)
    assert isinstance(first, tuple)
    assert first == build_trace(3, requests=50)
    assert first != build_trace(4, requests=50)
    arrivals = [item.arrival_ms for item in first]
    assert arrivals == sorted(arrivals)
    with pytest.raises(ValueError):
        build_trace(1, requests=0)


def test_near_misses_sit_closer_than_true_paraphrases() -> None:
    embedder = HashingEmbedder()
    near_miss = cosine_distance(
        embedder.embed("When do suppliers get paid after sending an invoice?"),
        embedder.embed(
            "When do small-business suppliers get paid after sending an invoice?"
        ),
    )
    paraphrase = cosine_distance(
        embedder.embed("How fast are small-business suppliers paid?"),
        embedder.embed(
            "What are the payment terms for small-business supplier invoices?"
        ),
    )
    assert near_miss < paraphrase


# ------------------------------------------------------------------------ cache
def test_exact_key_includes_every_scope_field() -> None:
    text = "Which currencies can suppliers invoice in?"
    keys = {
        exact_key(ACME, text),
        exact_key(Scope("globex", "kb-1", "p-1"), text),
        exact_key(Scope("acme", "kb-2", "p-1"), text),
        exact_key(Scope("acme", "kb-1", "p-2"), text),
    }
    assert len(keys) == 4
    assert exact_key(ACME, "  WHICH currencies can suppliers invoice in ") == exact_key(
        ACME, text
    )


def test_exact_cache_respects_availability_ttl_and_capacity() -> None:
    cache = ExactCache(ttl_ms=100, capacity=2)
    cache.put(ACME, "q1", answer("q1", at=50))
    assert cache.get(ACME, "q1", now_ms=10) is None  # still generating
    assert cache.get(ACME, "q1", now_ms=60) is not None
    assert cache.get(Scope("globex", "kb-1", "p-1"), "q1", now_ms=60) is None
    assert cache.get(ACME, "q1", now_ms=200) is None  # expired
    cache.put(ACME, "a", answer("a"))
    cache.put(ACME, "b", answer("b"))
    cache.get(ACME, "a", 1)
    cache.put(ACME, "c", answer("c"))
    assert cache.get(ACME, "a", 1) is not None and cache.get(ACME, "b", 1) is None


def test_semantic_cache_hits_surface_variants_and_blocks_near_misses() -> None:
    strict = SemanticCache(HashingEmbedder(), 0.12, 1e9, 100, entity_guard=True)
    strict.put(
        ACME, "How fast are small-business suppliers paid?", answer("x", "small")
    )
    assert strict.lookup(ACME, "Hello! How fast are small-business suppliers paid?", 1)
    assert strict.lookup(ACME, "How fast are small business suppliers paid", 1)
    assert (
        strict.lookup(
            ACME, "How many days until a standard supplier invoice is paid?", 1
        )
        is None
    )
    assert (
        strict.lookup(
            Scope("globex", "kb-1", "p-1"),
            "How fast are small business suppliers paid",
            1,
        )
        is None
    )


def test_entity_guard_is_what_stops_number_and_qualifier_flips() -> None:
    under = "Do expense claims under 25 euros need a receipt?"
    over = "Do expense claims over 25 euros need a receipt?"
    assert critical_terms(under) != critical_terms(over)
    loose = SemanticCache(HashingEmbedder(), 0.45, 1e9, 100, entity_guard=False)
    guarded = SemanticCache(HashingEmbedder(), 0.45, 1e9, 100, entity_guard=True)
    for cache in (loose, guarded):
        cache.put(ACME, under, answer(under, "under"))
    hit = loose.lookup(ACME, over, 1)
    assert hit is not None and hit.answer.intent == "under"  # a false hit
    assert guarded.lookup(ACME, over, 1) is None
    assert guarded.guard_blocks == 1
    assert guarded.lookup(ACME, under.replace("25", "40"), 1) is None


# ----------------------------------------------------------------------- router
def test_router_scores_and_routes_transparently() -> None:
    easy = "Which currencies can suppliers invoice in?"
    hard = (
        "Compare the early-payment discount programme with standard terms for a supplier"
        " with thin margins, and explain when each makes sense."
    )
    assert complexity_score(easy) < 0.5 <= complexity_score(hard)
    on = RouterConfig(enabled=True, strong_above=0.5)
    assert route(easy, on).model == "cheap"
    assert route(hard, on).model == "strong"
    assert route(hard, RouterConfig()).reason == "router_off"
    assert should_escalate(0.3, RouterConfig(cascade=True, escalate_below=0.5))
    assert not should_escalate(0.3, RouterConfig(cascade=False))


def test_calibration_picks_the_cheapest_threshold_that_meets_the_floor() -> None:
    scores = [0.1, 0.2, 0.6, 0.9]
    cheap = [True, True, False, False]
    strong = [True, True, True, True]
    choice = calibrate_threshold(scores, cheap, strong, quality_floor=1.0)
    assert choice.threshold == 0.6 and choice.strong_share == 0.5
    relaxed = calibrate_threshold(scores, cheap, strong, quality_floor=0.5)
    assert relaxed.strong_share == 0.0
    with pytest.raises(ValueError):
        calibrate_threshold(scores, cheap, [False] * 4, quality_floor=0.9)
    with pytest.raises(ValueError):
        calibrate_threshold([], [], [], 0.5)


# -------------------------------------------------------------------- simulator
def one_slot(name: str = "strong") -> dict[str, ModelTier]:
    tier = STRONG.model_copy(update={"name": name, "slots": 1})
    return {"strong": tier, "cheap": CHEAP}


def test_requests_queue_when_slots_are_full() -> None:
    config = GatewayConfig(name="t")
    trace = (request("a", at=0), request("b", at=1))
    outcomes = Simulation(config, seed=1, tiers=one_slot()).run(trace)
    assert outcomes[0].queue_ms == 0
    assert outcomes[1].queue_ms > 1_000
    assert outcomes[1].ttft_ms > outcomes[1].queue_ms


def test_queue_limit_sheds_load() -> None:
    config = GatewayConfig(name="t", budget=BudgetConfig(max_queue_ms=100))
    trace = (request("a", at=0), request("b", at=1))
    outcomes = Simulation(config, seed=1, tiers=one_slot()).run(trace)
    assert outcomes[1].rejected == "queue_full"


def test_prefix_cache_needs_stable_prefix_first() -> None:
    trace = (request("a", at=0), request("b", text="Which currencies?", at=60_000))
    unordered = simulate(GatewayConfig(name="u"), trace, seed=1)
    ordered = simulate(GatewayConfig(name="o", stable_prefix_first=True), trace, seed=1)
    assert unordered[1].cached_input_tokens == 0
    assert ordered[0].cached_input_tokens == 0
    assert ordered[1].cached_input_tokens == 2_000
    assert ordered[1].cost_usd < unordered[1].cost_usd


def test_output_cap_truncates_marks_wrong_and_is_not_cached() -> None:
    config = GatewayConfig(
        name="cap",
        cache=CacheConfig(exact=True),
        budget=BudgetConfig(max_output_tokens=50),
    )
    trace = (request("a", at=0), request("b", at=60_000))
    outcomes = simulate(config, trace, seed=1)
    assert outcomes[0].finish == "length" and not outcomes[0].correct
    assert outcomes[0].output_tokens == 50
    assert outcomes[1].cache == "none"


def test_cache_hits_skip_budget_and_cost_nothing_but_lookup() -> None:
    config = GatewayConfig(
        name="c",
        cache=CacheConfig(exact=True),
        budget=BudgetConfig(tenant_tokens_per_minute=3_000, max_output_tokens=300),
    )
    trace = (
        request("a", at=0),
        request("b", at=30_000),
        request("c", text="Different?", at=30_001),
    )
    outcomes = simulate(config, trace, seed=1)
    assert outcomes[1].cache == "exact" and outcomes[1].cost_usd == 0
    assert outcomes[2].rejected == "tenant_budget"


def test_oversized_requests_are_rejected_first() -> None:
    config = GatewayConfig(name="s", budget=BudgetConfig(max_input_tokens=1_000))
    assert simulate(config, (request(),), seed=1)[0].rejected == "request_too_large"


def test_cascade_bills_both_calls_and_uses_strong_last() -> None:
    config = GatewayConfig(
        name="cascade",
        router=RouterConfig(enabled=True, cascade=True, escalate_below=1.0),
    )
    outcome = simulate(config, (request(),), seed=1)[0]
    assert outcome.models == ("cheap", "strong") and outcome.escalated
    alone = simulate(GatewayConfig(name="direct"), (request(),), seed=1)[0]
    assert outcome.cost_usd > alone.cost_usd


# ------------------------------------------------------------------- benchmark
def test_nearest_rank_percentiles() -> None:
    values = [float(v) for v in range(1, 101)]
    assert nearest_rank(values, 50) == 50
    assert nearest_rank(values, 95) == 95
    assert nearest_rank([3.0, 1.0, 2.0], 100) == 3.0
    with pytest.raises(ValueError):
        nearest_rank([], 50)
    with pytest.raises(ValueError):
        nearest_rank([1.0], 0)


def test_cost_per_request_counts_rejected_requests() -> None:
    config = GatewayConfig(
        name="tight", budget=BudgetConfig(tenant_tokens_per_minute=5_000)
    )
    summary = run_once(config, seed=1, requests=60, rate_rps=6.0)
    assert summary.rejected_rate > 0
    assert summary.served < summary.requests


def test_gateway_beats_direct_on_cost_and_tail_latency() -> None:
    configs = load_configs()
    direct = benchmark(configs["direct"], seeds=(1, 2))[0].metrics
    gateway = benchmark(configs["gateway"], seeds=(1, 2))[0].metrics
    assert (
        gateway["cost_per_request_usd"].mean < 0.5 * direct["cost_per_request_usd"].mean
    )
    assert gateway["p95_ms"].mean < direct["p95_ms"].mean
    assert gateway["false_hit_rate"].mean == 0


def test_config_file_rejects_unknown_keys(tmp_path: Path) -> None:
    bad = tmp_path / "bad.toml"
    bad.write_text("[configs.x]\nstable_prefix_frist = true\n")
    with pytest.raises(ValidationError):
        load_configs(bad)
    empty = tmp_path / "empty.toml"
    empty.write_text("")
    with pytest.raises(ValueError):
        load_configs(empty)


# ------------------------------------------------------------------------ gate
def stats(*values: float) -> MetricStats:
    import statistics

    return MetricStats(
        mean=statistics.fmean(values),
        stdev=statistics.stdev(values),
        n=len(values),
        values=values,
    )


def report(
    name: str, seeds: tuple[int, ...], **metrics: MetricStats
) -> BenchmarkReport:
    return BenchmarkReport(
        config=name, seeds=seeds, trace_requests=10, rate_rps=1.0, metrics=metrics
    )


def test_paired_standard_error_is_smaller_than_unpaired_for_correlated_runs() -> None:
    base = stats(100, 200, 300)
    cand = stats(101, 202, 299)
    assert standard_error(base, cand, paired=True) < standard_error(
        base, cand, paired=False
    )


def test_gate_passes_improvements_and_noise_and_fails_real_regressions() -> None:
    rule = (
        GateRule(metric="p95_ms", direction="lower_is_better", relative_slack=0.05),
    )
    base = report("b", (1, 2, 3), p95_ms=stats(100, 110, 120))
    better = report("c", (1, 2, 3), p95_ms=stats(80, 90, 100))
    noisy = report("c", (1, 2, 3), p95_ms=stats(103, 113, 124))
    worse = report("c", (1, 2, 3), p95_ms=stats(130, 141, 150))
    assert run_gate(base, better, rule).findings[0].reason == "improved"
    assert run_gate(base, noisy, rule).passed
    failed = run_gate(base, worse, rule)
    assert not failed.passed and failed.findings[0].reason == "regressed_beyond_noise"


def test_hard_limits_apply_whatever_the_noise() -> None:
    rule = (
        GateRule(metric="quality", direction="higher_is_better", k=50, hard_limit=0.95),
    )
    base = report("b", (1, 2, 3), quality=stats(0.97, 0.99, 0.95))
    cand = report("c", (1, 2, 3), quality=stats(0.94, 0.95, 0.93))
    finding = run_gate(base, cand, rule).findings[0]
    assert not finding.passed and finding.reason == "hard_limit"


def test_gate_refuses_different_workloads_and_falls_back_to_unpaired() -> None:
    rule = (GateRule(metric="p95_ms", direction="lower_is_better"),)
    base = report("b", (1, 2, 3), p95_ms=stats(1, 2, 3))
    other_seeds = report("c", (4, 5, 6), p95_ms=stats(1, 2, 3))
    assert run_gate(base, other_seeds, rule).findings[0].paired is False
    different = base.model_copy(update={"rate_rps": 2.0})
    with pytest.raises(ValueError):
        run_gate(different, other_seeds, rule)


def test_committed_baseline_is_fresh_and_cli_exit_codes_follow_the_gate() -> None:
    baseline = load_report()
    assert baseline.config == "gateway"
    assert benchmark(load_configs()["gateway"])[0].metrics == baseline.metrics
    assert demo.main(["gate", "--candidate", "gateway"]) == 0
    assert demo.main(["gate", "--candidate", "gateway-loose-cache"]) == 1
    assert demo.main(["gate", "--candidate", "gateway-no-cascade"]) == 1


# -------------------------------------------------------------------- capacity
def test_capacity_arithmetic() -> None:
    assert round(weight_gib(8, 16), 2) == 14.9
    assert littles_law_concurrency(6, 8) == 48
    assert replicas_needed(6, 8, 32, 0.7) == 3
    assert replicas_needed(0.1, 1, 32) == 1
    assert round(self_host_usd_per_mtok(2.5, 1, 3_500, 0.4), 3) == 0.496
    assert round(break_even_mtok_per_month(2.5, 1, 4.25), 1) == 429.4
    with pytest.raises(ValueError):
        replicas_needed(1, 1, 0)


def test_quantisation_choice_respects_memory_quality_and_runtime() -> None:
    gpu = choose_quantisation(QUANT_CANDIDATES, 0.912, 0.02, 10.0)
    assert gpu.chosen.name == "awq-int4"
    assert ("bf16", "does_not_fit") in gpu.rejected
    assert ("gguf-q2_k", "quality_drop") in gpu.rejected
    edge = choose_quantisation(QUANT_CANDIDATES, 0.912, 0.02, 6.0, runtime="llama.cpp")
    assert edge.chosen.name == "gguf-q4_k_m"
    with pytest.raises(ValueError):
        choose_quantisation(QUANT_CANDIDATES, 0.912, 0.0, 1.0)


# --------------------------------------------------------------------- service
def ask(client: TestClient, text: str, **extra: Any) -> Any:
    body = {"messages": [{"role": "user", "content": text}], "user": "acme", **extra}
    return client.post("/v1/chat/completions", json=body)


def test_service_caches_routes_and_scopes_by_tenant() -> None:
    client = TestClient(create_app(token_delay_s=0.0))
    first = ask(client, "How fast are small-business suppliers paid?")
    assert (
        first.headers["x-cache"] == "miss"
        and first.headers["x-routed-model"] == "cheap"
    )
    assert (
        ask(client, "How fast are small-business suppliers paid?").headers["x-cache"]
        == "exact"
    )
    assert (
        ask(client, "Hello! How fast are small-business suppliers paid?").headers[
            "x-cache"
        ]
        == "semantic"
    )
    other = ask(client, "How fast are small-business suppliers paid?", user="globex")
    assert other.headers["x-cache"] == "miss"
    hard = ask(
        client,
        "Compare early payment with standard terms and explain why",
        max_tokens=40,
    )
    assert hard.headers["x-routed-model"] == "strong"
    assert hard.json()["choices"][0]["finish_reason"] == "length"
    again = ask(
        client,
        "Compare early payment with standard terms and explain why",
        max_tokens=40,
    )
    assert again.headers["x-cache"] == "miss"  # truncated answers are never cached


def test_service_streams_server_sent_events() -> None:
    client = TestClient(create_app(token_delay_s=0.0))
    body = {
        "messages": [
            {"role": "user", "content": "Which currencies can suppliers invoice in?"}
        ],
        "stream": True,
    }
    with client.stream("POST", "/v1/chat/completions", json=body) as response:
        lines = [line for line in response.iter_lines() if line]
    assert response.headers["content-type"].startswith("text/event-stream")
    assert lines[0].startswith("data: {") and lines[-1] == "data: [DONE]"
    assert any('"finish_reason": "stop"' in line for line in lines)


def test_service_returns_429_when_tenant_budget_runs_out() -> None:
    app = create_app(token_delay_s=0.0)
    app.state.gateway.tenant_tokens_per_minute = 600
    client = TestClient(app)
    statuses = [
        ask(client, f"Question number {index} about invoices?").status_code
        for index in range(5)
    ]
    assert statuses[:2] == [200, 200] and 429 in statuses
    limited = ask(client, "Another new question about invoices?")
    assert limited.status_code == 429 and limited.headers["retry-after"] == "10"


# ------------------------------------------------------------------- load test
def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_open_loop_load_test_against_the_live_service() -> None:
    port = free_port()
    server = uvicorn.Server(
        uvicorn.Config(create_app(token_delay_s=0.001), port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.05)
    try:
        base_url = f"http://127.0.0.1:{port}/v1"
        # Warm the cache with one completed answer first. Entries become visible
        # only after an answer finishes, so concurrent first requests would all miss.
        warm = stream_once(
            base_url,
            "auto",
            "Which currencies can suppliers invoice in?",
            "acme",
            256,
            time.monotonic(),
        )
        assert warm.status == 200 and warm.cache == "miss"
        prompts = [("acme", "Which currencies can suppliers invoice in?")] * 6 + [
            ("acme", "Compare early payment with standard terms and explain why")
        ] * 2
        samples = run_load(base_url, "auto", prompts, rate_rps=20)
    finally:
        server.should_exit = True
        thread.join(timeout=10)
    summary = summarise_samples(samples)
    assert summary["ok"] == 8
    assert isinstance(summary["cache"], dict) and summary["cache"].get("exact", 0) == 6
    assert (
        0 < float(str(summary["ttft_p50_ms"])) <= float(str(summary["latency_p50_ms"]))
    )


# -------------------------------------------------------------- redis adapter
class FakeStore:
    def __init__(self, hits: list[dict[str, Any]]) -> None:
        self.hits = hits
        self.stored: list[dict[str, Any]] = []
        self.filters: list[Any] = []

    def check(self, *args: Any, **kwargs: Any) -> list[dict[str, Any]]:
        self.filters.append(kwargs["filter_expression"])
        return self.hits

    def store(self, *args: Any, **kwargs: Any) -> str:
        self.stored.append(kwargs)
        return "key-1"


def test_redis_adapter_filters_by_scope_and_keeps_the_entity_guard() -> None:
    hits = [
        {
            "prompt": "Do expense claims under 25 euros need a receipt?",
            "response": "No.",
        },
        {
            "prompt": "Do expense claims over 25 euros need a receipt",
            "response": "Yes.",
        },
    ]
    store = FakeStore(hits)
    cache = RedisSemanticCache(store, filter_builder=lambda scope: scope.tenant)
    assert (
        cache.lookup(ACME, "Do expense claims over 25 euros need a receipt?") == "Yes."
    )
    assert store.filters == ["acme"]
    cache.put(ACME, "q", "a")
    assert store.stored[0]["filters"] == {
        "tenant": "acme",
        "kb_version": "kb-1",
        "prompt_version": "p-1",
    }
