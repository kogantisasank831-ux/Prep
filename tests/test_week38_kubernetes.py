"""Week 38 lab contracts: scheduling, controllers, Services, balancing, autoscaling, manifests."""

from __future__ import annotations

import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import ValidationError

from labs.week_38.autoscale import (
    VARIANTS,
    Variant,
    compare,
    cpu_percent,
    hpa_desired,
    simulate,
)
from labs.week_38.balancing import (
    POLICIES,
    HashRing,
    Workload,
    arrivals,
    remapped_share,
)
from labs.week_38.balancing import compare as balance_compare
from labs.week_38.config import AppSpec, LabConfig, NodeSpec, load_config
from labs.week_38.controllers import Cluster, resolve_bound, rollout_plan
from labs.week_38.lint import MUTATIONS, broken, lint
from labs.week_38.manifests import RENDERED, render_all, render_text, scalar, to_yaml
from labs.week_38.scheduler import (
    NodeState,
    Pod,
    Scheduler,
    filter_reason,
    unavailable_message,
)
from labs.week_38.services import (
    ASKTUTOR_ROUTE,
    Backend,
    HTTPRoute,
    Request,
    RouteRule,
    endpoint_slice,
    external_traffic,
    route,
    routable,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def config() -> LabConfig:
    return load_config()


def app(**overrides: object) -> AppSpec:
    base: dict[str, object] = {
        "name": "web",
        "image": "example/web:1.0.0",
        "replicas": 1,
        "cpu_m": 500,
        "memory_mi": 256,
        "port": 8080,
    }
    base.update(overrides)
    return AppSpec.model_validate(base)


def node(**overrides: object) -> NodeState:
    base: dict[str, object] = {
        "name": "n1",
        "zone": "z1",
        "cpu_m": 1000,
        "memory_mi": 1024,
    }
    base.update(overrides)
    return NodeState(NodeSpec.model_validate(base))


# ----- configuration --------------------------------------------------------
def test_config_loads_and_rejects_bad_values(config: LabConfig) -> None:
    assert [n.name for n in config.nodes] == [
        "cpu-a1",
        "cpu-b1",
        "cpu-c1",
        "gpu-a1",
        "gpu-b1",
    ]
    assert config.app("llm").gpu == 1
    with pytest.raises(ValidationError):
        app(image="example/web")  # no tag
    with pytest.raises(ValidationError):
        app(image="example/web:latest")
    with pytest.raises(ValidationError):
        app(name="Web_1")
    with pytest.raises(ValidationError):
        NodeSpec.model_validate(
            {"name": "n", "zone": "z", "cpu_m": 1, "memory_mi": 1, "taints": ["gpu"]}
        )
    raw = config.model_dump()
    raw["autoscale"]["llm_target_inflight"] = 99
    with pytest.raises(ValidationError):
        LabConfig.model_validate(raw)


# ----- scheduler ------------------------------------------------------------
def test_filters_explain_why_a_node_is_rejected() -> None:
    web = app()
    assert filter_reason(node(), web, []) is None
    assert filter_reason(node(cpu_m=100), web, []) == "Insufficient cpu"
    assert filter_reason(node(memory_mi=100), web, []) == "Insufficient memory"
    assert filter_reason(node(), app(gpu=1), []) == "Insufficient nvidia.com/gpu"
    tainted = node(taints=["nvidia.com/gpu=present:NoSchedule"])
    assert (
        filter_reason(tainted, web, [])
        == "node(s) had untolerated taint {nvidia.com/gpu}"
    )
    assert filter_reason(tainted, app(tolerations=["nvidia.com/gpu"]), []) is None
    assert (
        filter_reason(node(), app(node_selector={"pool": "gpu"}), [])
        == "node(s) didn't match Pod's node affinity/selector"
    )
    cordoned = node()
    cordoned.unschedulable = True
    assert filter_reason(cordoned, web, []) == "node(s) were unschedulable"
    lonely = app(one_per_node=True)
    existing = [Pod("web-1", lonely, node="n1", phase="Running", ready=True)]
    assert (
        filter_reason(node(), lonely, existing)
        == "node(s) didn't match pod anti-affinity rules"
    )


def test_requests_not_usage_decide_fit() -> None:
    web = app(cpu_m=600)
    placed = [Pod("web-1", web, node="n1", phase="Running", ready=True)]
    assert filter_reason(node(), web, placed) == "Insufficient cpu"


def test_pending_message_groups_reasons() -> None:
    message = unavailable_message(
        5,
        {
            "a": "Insufficient cpu",
            "b": "Insufficient cpu",
            "c": "node(s) were not ready",
        },
    )
    assert (
        message
        == "0/5 nodes are available: 2 Insufficient cpu, 1 node(s) were not ready."
    )


def test_initial_placement_spreads_and_isolates_gpus(config: LabConfig) -> None:
    cluster = Cluster(config)
    cluster.reconcile()
    placement = cluster.placement()
    assert placement["gpu-a1"] == ["llm-1"] and placement["gpu-b1"] == ["llm-2"]
    zones = {
        n.zone
        for n in cluster.nodes
        for p in cluster.pods_of("gateway")
        if p.node == n.name
    }
    assert len(zones) == 3
    assert not any(p.startswith(("gateway", "retriever")) for p in placement["gpu-a1"])


def test_third_gpu_pod_is_pending_with_reason(config: LabConfig) -> None:
    cluster = Cluster(config)
    cluster.reconcile()
    events = cluster.scale("llm", 3)
    assert events[0].kind == "FailedScheduling"
    assert "2 Insufficient nvidia.com/gpu" in events[0].message
    assert "3 node(s) didn't match Pod's node affinity/selector" in events[0].message


def test_least_allocated_spreads_and_most_allocated_packs(config: LabConfig) -> None:
    def gateways(scoring: str) -> dict[str, int]:
        variant = config.model_copy(
            update={
                "cluster": config.cluster.model_copy(
                    update={"scoring": scoring, "zone_spread_weight": 0}
                )
            }
        )
        cluster = Cluster(variant, {"gateway": 6})
        cluster.reconcile()
        counts: dict[str, int] = {}
        for pod in cluster.pods_of("gateway"):
            assert pod.node is not None
            counts[pod.node] = counts.get(pod.node, 0) + 1
        return counts

    assert gateways("LeastAllocated") == {"cpu-a1": 2, "cpu-b1": 2, "cpu-c1": 2}
    assert gateways("MostAllocated") == {"cpu-a1": 6}


def test_ties_break_by_name() -> None:
    nodes = [node(name="n2"), node(name="n1")]
    decision = Scheduler(nodes).decide(Pod("web-1", app()), [])
    assert decision.node == "n1"


# ----- controllers ----------------------------------------------------------
def test_reconcile_creates_and_deletes_the_difference(config: LabConfig) -> None:
    cluster = Cluster(config)
    cluster.reconcile()
    cluster.scale("gateway", 5)
    assert len(cluster.pods_of("gateway")) == 5
    events = cluster.scale("gateway", 2)
    assert [e.object for e in events] == ["gateway-5", "gateway-4", "gateway-3"]
    assert cluster.reconcile() == []


def test_node_failure_replaces_pods(config: LabConfig) -> None:
    cluster = Cluster(config)
    cluster.reconcile()
    events = cluster.fail_node("cpu-a1")
    kinds = [e.kind for e in events]
    assert kinds[0] == "NodeNotReady" and kinds.count("Evicted") == 2
    assert cluster.placement()["cpu-a1"] == []
    assert cluster.ready_count("gateway") == 3 and cluster.ready_count("retriever") == 2


def test_drain_respects_the_disruption_budget(config: LabConfig) -> None:
    cluster = Cluster(config)
    cluster.reconcile()
    cluster.pdb_min_available = {"llm": 1}
    first = cluster.drain("gpu-a1")
    assert [e.kind for e in first] == ["Cordoned", "Evicted", "FailedScheduling"]
    second = cluster.drain("gpu-b1")
    assert second[-1].kind == "EvictionBlocked"
    assert cluster.ready_count("llm") == 1


@pytest.mark.parametrize(
    ("value", "replicas", "up", "expected"),
    [
        ("25%", 4, True, 1),
        ("25%", 3, True, 1),
        ("25%", 3, False, 0),
        (2, 9, False, 2),
        ("50%", 5, False, 2),
    ],
)
def test_percent_bounds_round_like_kubernetes(
    value: int | str, replicas: int, up: bool, expected: int
) -> None:
    assert resolve_bound(value, replicas, up) == expected


def test_rollout_respects_surge_and_availability() -> None:
    cases: list[tuple[int, int | str, int | str]] = [
        (4, "25%", "25%"),
        (3, 1, 0),
        (2, 0, 1),
        (10, "30%", "10%"),
    ]
    for replicas, surge, unavailable in cases:
        steps = rollout_plan(replicas, surge, unavailable)
        max_total = replicas + resolve_bound(surge, replicas, True)
        min_available = replicas - resolve_bound(unavailable, replicas, False)
        assert steps[-1].old == 0 and steps[-1].new_ready == replicas
        for step in steps:
            assert step.total <= max_total
            assert step.available >= min_available
    assert len(rollout_plan(3, 1, 0)) == 5
    with pytest.raises(ValueError):
        rollout_plan(3, 0, 0)
    with pytest.raises(ValueError):
        rollout_plan(3, "1/4", 0)


# ----- Services and routing ---------------------------------------------------
def test_not_ready_pods_leave_the_endpoint_slice(config: LabConfig) -> None:
    cluster = Cluster(config)
    cluster.reconcile()
    cluster.pods_of("gateway")[0].ready = False
    endpoints = endpoint_slice(cluster, "gateway")
    assert len(endpoints) == 3
    assert [e.pod for e in routable(endpoints)] == ["gateway-2", "gateway-3"]


def test_prefer_same_zone_falls_back_when_zone_is_empty(config: LabConfig) -> None:
    cluster = Cluster(config)
    cluster.reconcile()
    endpoints = endpoint_slice(cluster, "retriever")
    zones = {e.zone for e in endpoints}
    empty = ({"eu-west-a", "eu-west-b", "eu-west-c"} - zones).pop()
    local = next(iter(zones))
    assert {e.zone for e in routable(endpoints, local, prefer_same_zone=True)} == {
        local
    }
    assert len(routable(endpoints, empty, prefer_same_zone=True)) == 2
    assert len(routable(endpoints, local, prefer_same_zone=False)) == 2


def test_external_traffic_policy_trade_off(config: LabConfig) -> None:
    cluster = Cluster(config, {"gateway": 4})
    cluster.reconcile()
    spread = external_traffic(cluster, "gateway", "Cluster")
    local = external_traffic(cluster, "gateway", "Local")
    assert len(spread.lb_targets) == 5 and set(spread.pod_share.values()) == {
        Fraction(1, 4)
    }
    assert spread.cross_node_share > 0 and not spread.client_ip_preserved
    assert len(local.lb_targets) == 3 and local.cross_node_share == 0
    assert local.client_ip_preserved
    assert sorted(local.pod_share.values()) == [
        Fraction(1, 6),
        Fraction(1, 6),
        Fraction(1, 3),
        Fraction(1, 3),
    ]
    assert sum(local.pod_share.values()) == 1


def test_http_route_matching_and_weights() -> None:
    host = "asktutor.harbourlight.example"
    picks = [
        route(ASKTUTOR_ROUTE, Request(host, "/v1/answer", request_id=f"r{i}"))
        for i in range(2000)
    ]
    canary = picks.count("gateway-canary") / len(picks)
    assert 0.07 < canary < 0.13
    assert (
        route(ASKTUTOR_ROUTE, Request(host, "/v1/answer", request_id="r7")) == picks[7]
    )
    assert (
        route(ASKTUTOR_ROUTE, Request(host, "/v1/answer", {"x-canary": "always"}, "a"))
        == "gateway-canary"
    )
    assert (
        route(ASKTUTOR_ROUTE, Request(host, "/v1/search/x", request_id="a"))
        == "retriever"
    )
    assert (
        route(ASKTUTOR_ROUTE, Request(host, "/v1/searching", request_id="a"))
        == "gateway"
    )
    assert route(ASKTUTOR_ROUTE, Request("evil.example", "/", request_id="a")) is None
    empty = HTTPRoute(("h",), (RouteRule("/api", (Backend("x", 0),)),))
    assert route(empty, Request("h", "/api", request_id="a")) is None
    assert route(empty, Request("h", "/other", request_id="a")) is None


# ----- load balancing ---------------------------------------------------------
def test_workload_is_seeded() -> None:
    assert arrivals(Workload(requests=50)) == arrivals(Workload(requests=50))
    assert arrivals(Workload(requests=50)) != arrivals(Workload(requests=50, seed=1))


def test_policy_ranking_on_llm_traffic() -> None:
    results = {o.policy: o for o in balance_compare()}
    assert set(results) == set(POLICIES)
    p95 = {name: o.p95_ttft_ms for name, o in results.items()}
    assert (
        p95["least-request"] < p95["power-of-two"] < p95["round-robin"] < p95["random"]
    )
    assert p95["round-robin"] < p95["l4-connection"]
    assert results["round-robin"].busiest_share == 0.25
    assert results["l4-connection"].busiest_share > 0.35
    assert results["session-hash"].cache_hit_rate > 0.95
    assert results["session-hash"].p95_ttft_ms > 10 * p95["least-request"]
    aware = results["cache-aware"]
    assert aware.cache_hit_rate > results["least-request"].cache_hit_rate + 0.1
    assert aware.p50_ttft_ms < results["least-request"].p50_ttft_ms
    assert aware.p95_ttft_ms < 1.1 * p95["least-request"]


def test_consistent_hashing_moves_few_keys() -> None:
    keys = [f"k{i}" for i in range(3000)]
    moved = remapped_share(keys, ["a", "b", "c", "d"], ["a", "b", "c", "d", "e"])
    assert moved["modulo"] > 0.7
    assert 0.1 < moved["consistent_hash"] < 0.3
    ring = HashRing(["a", "b"])
    assert ring.owner("x") == HashRing(["a", "b"]).owner("x")


# ----- autoscaling --------------------------------------------------------------
@pytest.mark.parametrize(
    ("current", "metric", "target", "expected"),
    [
        (2, 9.0, 6.0, 3),
        (2, 6.5, 6.0, 2),
        (4, 3.0, 6.0, 2),
        (3, 100.0, 6.0, 10),
        (5, 0.0, 6.0, 1),
    ],
)
def test_hpa_formula(current: int, metric: float, target: float, expected: int) -> None:
    assert hpa_desired(current, metric, target, 1, 10) == expected


def test_cpu_is_the_wrong_signal_for_a_gpu_server(config: LabConfig) -> None:
    assert (
        cpu_percent(config.autoscale.llm_capacity_inflight * 2)
        < config.autoscale.llm_cpu_target_percent
    )
    results = {r.variant: r for r in compare(config)}
    assert [v.name for v in VARIANTS] == list(results)
    assert results["cpu-hpa"].first_scale_up_s is None
    assert results["cpu-hpa"].breach_minutes > 15
    reactive = results["inflight-hpa"]
    assert 5 < reactive.breach_minutes < 12
    assert (
        results["inflight-hpa+2-spare-nodes"].breach_minutes < reactive.breach_minutes
    )
    assert results["inflight-hpa+scheduled-floor"].breach_minutes == 0
    assert results["fixed-6"].breach_minutes == 0
    assert (
        results["inflight-hpa+scheduled-floor"].gpu_node_hours
        < results["fixed-6"].gpu_node_hours
    )
    assert reactive.gpu_node_hours < results["fixed-6"].gpu_node_hours


def test_scale_down_waits_for_the_stabilisation_window(config: LabConfig) -> None:
    settings = config.autoscale
    result = simulate(Variant("x", "inflight"), settings, startup_s=150)
    peak = max(t.desired for t in result.ticks)
    # First tick where the formula alone would ask for fewer pods than the peak.
    lower = next(
        t
        for t in result.ticks
        if t.second > 25 * 60 and -(-t.demand // settings.llm_target_inflight) < peak
    )
    window = settings.scale_down_stabilisation_s
    held = [
        t
        for t in result.ticks
        if lower.second <= t.second < lower.second + window - settings.tick_s
    ]
    assert held and all(t.desired == peak for t in held)
    assert (
        next(t for t in result.ticks if t.second == lower.second + window).desired
        < peak
    )
    assert result.ticks[-1].desired == 2


# ----- manifests and lint -------------------------------------------------------
def test_rendered_manifests_are_fresh_and_lint_clean(config: LabConfig) -> None:
    assert RENDERED.read_text(encoding="utf-8") == render_text(config)
    docs = render_all(config)
    assert [d["kind"] for d in docs].count("Deployment") == 3
    assert lint(docs) == []
    llm = next(
        d for d in docs if d["kind"] == "Deployment" and d["metadata"]["name"] == "llm"
    )
    container = llm["spec"]["template"]["spec"]["containers"][0]
    assert container["resources"]["limits"]["nvidia.com/gpu"] == 1
    assert "startupProbe" in container
    assert llm["spec"]["strategy"]["rollingUpdate"] == {
        "maxSurge": 0,
        "maxUnavailable": 1,
    }
    assert "replicas" not in llm["spec"]


@pytest.mark.parametrize("rule", sorted(MUTATIONS))
def test_each_lint_rule_fires_on_its_mutation(config: LabConfig, rule: str) -> None:
    findings = lint(broken(render_all(config), rule))
    assert [f.rule for f in findings] == [rule]


def test_yaml_writer_quotes_what_yaml_would_misread() -> None:
    assert scalar("yes") == '"yes"'
    assert scalar("25%") == '"25%"'
    assert scalar("8000") == '"8000"'
    assert scalar("ghcr.io/x/y:1.2.3") == "ghcr.io/x/y:1.2.3"
    assert scalar(True) == "true" and scalar(3) == "3"
    text = to_yaml({"a": [{"b": 1, "c": [1, 2]}, "x"], "d": {}, "e": []})
    assert text == "a:\n  - b: 1\n    c:\n      - 1\n      - 2\n  - x\nd: {}\ne: []\n"


def test_cli_smoke() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "labs.week_38.demo", "smoke"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(completed.stdout)
    assert payload["lint_rules_exercised"] == len(MUTATIONS)
