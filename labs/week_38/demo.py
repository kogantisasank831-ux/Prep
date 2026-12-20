"""CLI for the Week 38 Kubernetes lab (offline, deterministic).

python -m labs.week_38.demo schedule     # place every pod, show scores and a Pending GPU pod
python -m labs.week_38.demo failover     # a worker node dies; the ReplicaSet replaces its pods
python -m labs.week_38.demo drain        # drain a GPU node under a PodDisruptionBudget
python -m labs.week_38.demo rollout      # rolling update steps for maxSurge / maxUnavailable
python -m labs.week_38.demo services     # ClusterIP, NodePort/LoadBalancer traffic shares, routes
python -m labs.week_38.demo balance      # seven load-balancing policies on LLM traffic
python -m labs.week_38.demo autoscale    # HPA and cluster autoscaler through an exam-night spike
python -m labs.week_38.demo lint         # pre-apply checks, clean and deliberately broken
python -m labs.week_38.demo render       # rewrite k8s/asktutor.yaml from cluster.toml
python -m labs.week_38.demo smoke        # everything, with assertions, for CI
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter

from labs.week_38.autoscale import compare as autoscale_compare
from labs.week_38.balancing import Outcome, compare as balance_compare, remapped_share
from labs.week_38.config import LabConfig, load_config
from labs.week_38.controllers import Cluster, rollout_plan
from labs.week_38.lint import MUTATIONS, broken, lint
from labs.week_38.manifests import RENDERED, render_all, render_text
from labs.week_38.services import (
    ASKTUTOR_ROUTE,
    Request,
    endpoint_slice,
    external_traffic,
    route,
    routable,
)


def schedule_payload(config: LabConfig) -> dict[str, object]:
    cluster = Cluster(config)
    cluster.reconcile()
    pending = cluster.scale("llm", 3)
    packing: dict[str, dict[str, int]] = {}
    for scoring in ("LeastAllocated", "MostAllocated"):
        variant = config.model_copy(
            update={
                "cluster": config.cluster.model_copy(
                    update={"scoring": scoring, "zone_spread_weight": 0}
                )
            }
        )
        trial = Cluster(variant, {"gateway": 6})
        trial.reconcile()
        packing[scoring] = dict(
            Counter(p.node for p in trial.pods_of("gateway") if p.node)
        )
    return {
        "placement": cluster.placement(),
        "llm_3": [str(e) for e in pending],
        "gateway_x6_by_scoring_without_zone_spread": packing,
    }


def failover_payload(config: LabConfig) -> dict[str, object]:
    cluster = Cluster(config)
    cluster.reconcile()
    before = cluster.placement()
    events = cluster.fail_node("cpu-a1")
    return {
        "before": before,
        "events": [str(e) for e in events],
        "after": cluster.placement(),
        "ready": {a.name: cluster.ready_count(a.name) for a in config.apps},
    }


def drain_payload(config: LabConfig) -> dict[str, object]:
    cluster = Cluster(config)
    cluster.reconcile()
    # From the rendered PDBs: llm maxUnavailable 1 -> at least replicas-1 ready.
    cluster.pdb_min_available = {"llm": 1, "gateway": 2, "retriever": 1}
    first = cluster.drain("gpu-a1")
    second = cluster.drain("gpu-b1")
    return {
        "drain_gpu_a1": [str(e) for e in first],
        "drain_gpu_b1": [str(e) for e in second],
        "llm_ready": cluster.ready_count("llm"),
    }


def rollout_payload() -> dict[str, object]:
    cases: dict[str, tuple[int, int | str, int | str]] = {
        "4 pods, 25%/25% (default)": (4, "25%", "25%"),
        "3 pods, surge 1, unavailable 0 (CPU)": (3, 1, 0),
        "2 GPU pods, surge 0, unavailable 1": (2, 0, 1),
    }
    return {
        label: [
            {"step": s.step, "old": s.old, "new": s.new, "new_ready": s.new_ready}
            for s in rollout_plan(*args)
        ]
        for label, args in cases.items()
    }


def _shares(cluster: Cluster, policy: str) -> dict[str, object]:
    assert policy in ("Cluster", "Local")
    report = external_traffic(cluster, "gateway", policy)  # type: ignore[arg-type]
    return {
        "lb_targets": list(report.lb_targets),
        "pod_share": {pod: str(share) for pod, share in report.pod_share.items()},
        "cross_node_share": str(report.cross_node_share),
        "client_ip_preserved": report.client_ip_preserved,
    }


def services_payload(config: LabConfig) -> dict[str, object]:
    cluster = Cluster(config, {"gateway": 4})
    cluster.reconcile()
    slice_ = endpoint_slice(cluster, "retriever")
    zones = sorted({n.zone for n in cluster.nodes})
    splits = Counter(
        route(
            ASKTUTOR_ROUTE,
            Request("asktutor.harbourlight.example", "/v1/answer", request_id=f"r{i}"),
        )
        for i in range(1000)
    )
    return {
        "gateway_pods_by_node": {
            n: [p for p in pods if p.startswith("gateway")]
            for n, pods in cluster.placement().items()
            if any(p.startswith("gateway") for p in pods)
        },
        "external_traffic_policy": {
            "Cluster": _shares(cluster, "Cluster"),
            "Local": _shares(cluster, "Local"),
        },
        "retriever_endpoints": {e.pod: e.zone for e in slice_},
        "retriever_prefer_same_zone": {
            f"client in {zone}": [
                e.pod for e in routable(slice_, client_zone=zone, prefer_same_zone=True)
            ]
            for zone in zones
        },
        "route_v1_answer_x1000": dict(
            sorted(splits.items(), key=lambda kv: str(kv[0]))
        ),
        "route_header_canary": route(
            ASKTUTOR_ROUTE,
            Request(
                "asktutor.harbourlight.example",
                "/v1/answer",
                {"x-canary": "always"},
                "x",
            ),
        ),
        "route_v10_path": route(
            ASKTUTOR_ROUTE,
            Request("asktutor.harbourlight.example", "/v10/search", request_id="y"),
        ),
        "route_unknown_host": route(
            ASKTUTOR_ROUTE, Request("other.example", "/", request_id="z")
        ),
    }


def _outcome(o: Outcome) -> dict[str, object]:
    return {
        "p50_ttft_ms": o.p50_ttft_ms,
        "p95_ttft_ms": o.p95_ttft_ms,
        "p99_ttft_ms": o.p99_ttft_ms,
        "mean_wait_ms": o.mean_wait_ms,
        "busiest_replica_share": o.busiest_share,
        "prefix_cache_hit_rate": o.cache_hit_rate,
    }


def balance_payload() -> dict[str, object]:
    keys = [f"session-{i}" for i in range(2000)]
    return {
        "policies": {o.policy: _outcome(o) for o in balance_compare()},
        "keys_moved_when_4_replicas_become_5": remapped_share(
            keys,
            ["llm-0", "llm-1", "llm-2", "llm-3"],
            ["llm-0", "llm-1", "llm-2", "llm-3", "llm-4"],
        ),
    }


def autoscale_payload(config: LabConfig) -> dict[str, object]:
    return {
        r.variant: {
            "slo_breach_minutes": r.breach_minutes,
            "peak_ready_pods": r.peak_ready_pods,
            "peak_gpu_nodes": r.peak_nodes,
            "gpu_node_hours": r.gpu_node_hours,
            "first_scale_up_s": r.first_scale_up_s,
        }
        for r in autoscale_compare(config)
    }


def lint_payload(config: LabConfig) -> dict[str, object]:
    docs = render_all(config)
    return {
        "clean": [f.rule for f in lint(docs)],
        "broken": {
            rule: [
                f"{f.rule}: {f.object}: {f.message}" for f in lint(broken(docs, rule))
            ]
            for rule in MUTATIONS
        },
    }


def render_payload(config: LabConfig) -> dict[str, object]:
    text = render_text(config)
    RENDERED.parent.mkdir(exist_ok=True)
    RENDERED.write_text(text, encoding="utf-8")
    return {"wrote": str(RENDERED), "documents": text.count("\n---\n") + 1}


def smoke(config: LabConfig) -> dict[str, object]:
    def check(condition: bool, message: str) -> None:
        if not condition:
            raise SystemExit(f"smoke: {message}")

    cluster = Cluster(config)
    cluster.reconcile()
    placement = cluster.placement()
    pending = cluster.scale("llm", 3)
    check(pending[0].kind == "FailedScheduling", "a third GPU pod should be Pending")
    failed = Cluster(config)
    failed.reconcile()
    failed.fail_node("cpu-a1")
    check(
        {a.name: failed.ready_count(a.name) for a in config.apps}
        == {"gateway": 3, "retriever": 2, "llm": 2},
        "failover should restore every app",
    )
    drained = Cluster(config)
    drained.reconcile()
    drained.pdb_min_available = {"llm": 1}
    drained.drain("gpu-a1")
    check(
        drained.drain("gpu-b1")[-1].kind == "EvictionBlocked",
        "the PDB should block the second GPU drain",
    )
    check(len(rollout_payload()) == 3, "three rollout cases")
    spread = Cluster(config, {"gateway": 4})
    spread.reconcile()
    check(
        external_traffic(spread, "gateway", "Local").cross_node_share == 0,
        "Local policy never crosses nodes",
    )
    bal = {o.policy: o for o in balance_compare()}
    check(
        bal["least-request"].p95_ttft_ms
        < bal["round-robin"].p95_ttft_ms
        < bal["l4-connection"].p95_ttft_ms,
        "least-request should beat round-robin, which should beat connection pinning",
    )
    check(
        bal["cache-aware"].cache_hit_rate > bal["least-request"].cache_hit_rate,
        "cache-aware routing should raise the prefix-cache hit rate",
    )
    auto = {r.variant: r for r in autoscale_compare(config)}
    check(
        auto["cpu-hpa"].first_scale_up_s is None,
        "a CPU HPA should never fire on a GPU server",
    )
    check(
        auto["inflight-hpa+scheduled-floor"].breach_minutes == 0,
        "the scheduled floor should hold the SLO",
    )
    docs = render_all(config)
    check(lint(docs) == [], "the rendered manifests should lint clean")
    check(
        all([f.rule for f in lint(broken(docs, rule))] == [rule] for rule in MUTATIONS),
        "every lint rule should fire on its own mutation",
    )
    check(
        RENDERED.read_text(encoding="utf-8") == render_text(config),
        "k8s/asktutor.yaml is stale: run `python -m labs.week_38.demo render`",
    )
    return {
        "placement": placement,
        "policies_p95_ttft_ms": {k: v.p95_ttft_ms for k, v in bal.items()},
        "autoscale_breach_minutes": {k: v.breach_minutes for k, v in auto.items()},
        "lint_rules_exercised": len(MUTATIONS),
    }


COMMANDS = (
    "schedule",
    "failover",
    "drain",
    "rollout",
    "services",
    "balance",
    "autoscale",
    "lint",
    "render",
    "smoke",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("command", choices=COMMANDS, nargs="?", default="smoke")
    args = parser.parse_args(argv)
    config = load_config()
    payload: object
    if args.command == "schedule":
        payload = schedule_payload(config)
    elif args.command == "failover":
        payload = failover_payload(config)
    elif args.command == "drain":
        payload = drain_payload(config)
    elif args.command == "rollout":
        payload = rollout_payload()
    elif args.command == "services":
        payload = services_payload(config)
    elif args.command == "balance":
        payload = balance_payload()
    elif args.command == "autoscale":
        payload = autoscale_payload(config)
    elif args.command == "lint":
        payload = lint_payload(config)
    elif args.command == "render":
        payload = render_payload(config)
    else:
        payload = smoke(config)
    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
