"""A small kube-scheduler: filter the nodes a pod cannot use, score the rest.

The real scheduler runs many plugins. This one keeps the ones that explain
most "why is my pod Pending?" incidents, in the same order of thought:

1. Filter: cordoned or NotReady nodes, untolerated taints, the pod's
   nodeSelector, not enough free CPU, memory or GPU (requests, not usage),
   and hard anti-affinity (one pod of an app per node).
2. Score the nodes that are left: LeastAllocated spreads load,
   MostAllocated packs it, and a zone-spread score prefers the zone with
   the fewest pods of the same app.
3. Bind to the highest score. Ties go to the alphabetically first node so
   runs are reproducible; the real scheduler breaks ties at random.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Literal

from labs.week_38.config import AppSpec, NodeSpec, Scoring

Phase = Literal["Pending", "Running"]


@dataclass(frozen=True)
class Resources:
    cpu_m: int = 0
    memory_mi: int = 0
    gpu: int = 0

    def __add__(self, other: Resources) -> Resources:
        return Resources(
            self.cpu_m + other.cpu_m,
            self.memory_mi + other.memory_mi,
            self.gpu + other.gpu,
        )

    def __sub__(self, other: Resources) -> Resources:
        return Resources(
            self.cpu_m - other.cpu_m,
            self.memory_mi - other.memory_mi,
            self.gpu - other.gpu,
        )


def requests_of(app: AppSpec) -> Resources:
    return Resources(app.cpu_m, app.memory_mi, app.gpu)


def capacity_of(node: NodeSpec) -> Resources:
    return Resources(node.cpu_m, node.memory_mi, node.gpu)


@dataclass
class NodeState:
    spec: NodeSpec
    ready: bool = True
    unschedulable: bool = False

    @property
    def name(self) -> str:
        return self.spec.name

    @property
    def zone(self) -> str:
        return self.spec.zone


@dataclass
class Pod:
    name: str
    app: AppSpec
    node: str | None = None
    phase: Phase = "Pending"
    ready: bool = False
    message: str = ""


@dataclass(frozen=True)
class Decision:
    pod: str
    node: str | None
    scores: dict[str, int] = field(default_factory=dict)
    rejected: dict[str, str] = field(default_factory=dict)
    message: str = ""


def allocated(node: str, pods: list[Pod]) -> Resources:
    total = Resources()
    for pod in pods:
        if pod.node == node:
            total = total + requests_of(pod.app)
    return total


def filter_reason(node: NodeState, app: AppSpec, pods: list[Pod]) -> str | None:
    """Return why ``node`` cannot run a pod of ``app``, or None if it can."""
    if node.unschedulable:
        return "node(s) were unschedulable"
    if not node.ready:
        return "node(s) were not ready"
    untolerated = [k for k in node.spec.taint_keys() if k not in app.tolerations]
    if untolerated:
        return "node(s) had untolerated taint {" + untolerated[0] + "}"
    for key, value in app.node_selector.items():
        if node.spec.labels.get(key) != value:
            return "node(s) didn't match Pod's node affinity/selector"
    free = capacity_of(node.spec) - allocated(node.name, pods)
    need = requests_of(app)
    if need.cpu_m > free.cpu_m:
        return "Insufficient cpu"
    if need.memory_mi > free.memory_mi:
        return "Insufficient memory"
    if need.gpu > free.gpu:
        return "Insufficient nvidia.com/gpu"
    if app.one_per_node and any(
        p.node == node.name and p.app.name == app.name for p in pods
    ):
        return "node(s) didn't match pod anti-affinity rules"
    return None


def resource_score(
    node: NodeState, app: AppSpec, pods: list[Pod], scoring: Scoring
) -> int:
    """0-100 from CPU and memory after placing the pod (GPU is filtered, not scored)."""
    cap = capacity_of(node.spec)
    used = allocated(node.name, pods) + requests_of(app)
    used_share = (used.cpu_m / cap.cpu_m + used.memory_mi / cap.memory_mi) / 2
    share = used_share if scoring == "MostAllocated" else 1 - used_share
    return round(100 * share)


def zone_score(
    node: NodeState,
    app: AppSpec,
    pods: list[Pod],
    zones: set[str],
    zone_of: dict[str, str],
) -> int:
    """100 for the zone with the fewest pods of this app, 0 for the most."""
    if app.spread != "zone":
        return 0
    counts = Counter(
        zone_of[p.node] for p in pods if p.app.name == app.name and p.node in zone_of
    )
    per_zone = {z: counts.get(z, 0) for z in zones}
    low, high = min(per_zone.values()), max(per_zone.values())
    if high == low:
        return 100
    return round(100 * (high - per_zone[node.zone]) / (high - low))


def unavailable_message(total: int, rejected: dict[str, str]) -> str:
    grouped = Counter(rejected.values())
    parts = [f"{count} {reason}" for reason, count in sorted(grouped.items())]
    return f"0/{total} nodes are available: " + ", ".join(parts) + "."


class Scheduler:
    def __init__(
        self,
        nodes: list[NodeState],
        scoring: Scoring = "LeastAllocated",
        zone_spread_weight: int = 40,
    ) -> None:
        self.nodes = nodes
        self.scoring: Scoring = scoring
        self.zone_spread_weight = zone_spread_weight
        self.zone_of = {node.name: node.zone for node in nodes}

    def decide(self, pod: Pod, pods: list[Pod]) -> Decision:
        """Choose a node for ``pod`` given the pods already bound."""
        others = [p for p in pods if p is not pod and p.node is not None]
        rejected: dict[str, str] = {}
        feasible: list[NodeState] = []
        for node in self.nodes:
            reason = filter_reason(node, pod.app, others)
            if reason is None:
                feasible.append(node)
            else:
                rejected[node.name] = reason
        if not feasible:
            return Decision(
                pod.name,
                None,
                rejected=rejected,
                message=unavailable_message(len(self.nodes), rejected),
            )
        zones = {n.zone for n in feasible}
        scores = {
            node.name: resource_score(node, pod.app, others, self.scoring)
            + round(
                self.zone_spread_weight
                * zone_score(node, pod.app, others, zones, self.zone_of)
                / 100
            )
            for node in feasible
        }
        best = sorted(scores, key=lambda name: (-scores[name], name))[0]
        return Decision(pod.name, best, scores=scores, rejected=rejected)

    def bind(self, pod: Pod, pods: list[Pod]) -> Decision:
        decision = self.decide(pod, pods)
        if decision.node is None:
            pod.node, pod.phase, pod.ready = None, "Pending", False
            pod.message = decision.message
        else:
            pod.node, pod.phase, pod.ready = decision.node, "Running", True
            pod.message = ""
        return decision
