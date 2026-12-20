"""Horizontal Pod Autoscaler and cluster autoscaler for a GPU model server.

Two loops work together:

* The HPA changes the number of llm pods:
  ``desired = ceil(current * metric / target)``, skipped when the ratio is
  within a 10 % tolerance, clamped to [min, max]. Scale-up acts at once;
  scale-down uses the highest recommendation of the last stabilisation
  window so a brief dip does not throw away warm pods.
* The cluster autoscaler adds a GPU node when a pod is Pending because no
  node has a free GPU, and removes a node that has been empty for ten
  minutes. A new node takes ``gpu_node_boot_s`` to join; then the pod still
  needs ``startup_s`` to pull its image and load weights.

The scenario is an exam-night spike for AskTutor. Each tick the demand is
the number of requests that want to be in flight; each ready pod carries an
equal share. A tick where that share exceeds the pod's capacity breaks the
SLO. GPU servers are bound by the GPU, so their CPU barely moves: an HPA on
CPU never fires, which is the main lesson.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from typing import Literal

from labs.week_38.config import AutoscaleSettings, LabConfig

Metric = Literal["cpu", "inflight", "fixed"]


def hpa_desired(
    current: int,
    metric: float,
    target: float,
    min_replicas: int = 1,
    max_replicas: int = 10,
    tolerance: float = 0.1,
) -> int:
    """The HPA formula with its tolerance band and bounds."""
    if current <= 0:
        return min_replicas
    if target <= 0:
        raise ValueError("target must be positive")
    ratio = metric / target
    if abs(ratio - 1) <= tolerance:
        desired = current
    else:
        desired = math.ceil(current * ratio)
    return max(min_replicas, min(max_replicas, desired))


def demand_at(second: int) -> float:
    """In-flight requests AskTutor wants over a 45-minute evening."""
    minute = second / 60
    if minute < 10:
        return 8.0
    if minute < 15:
        return 8.0 + (minute - 10) / 5 * 32.0
    if minute < 30:
        return 40.0
    if minute < 33:
        return 40.0 - (minute - 30) / 3 * 30.0
    return 10.0


def cpu_percent(inflight_per_pod: float) -> float:
    """A GPU-bound server: tokenising and HTTP use a little CPU, decoding none."""
    return min(100.0, 12.0 + 1.5 * inflight_per_pod)


@dataclass(frozen=True)
class Variant:
    name: str
    metric: Metric
    spare_nodes: int = 0
    fixed_pods: int = 0
    target: float | None = None
    scheduled_floor: tuple[int, int, int] | None = None  # (from_s, to_s, min pods)


VARIANTS = (
    Variant("cpu-hpa", "cpu"),
    Variant("inflight-hpa", "inflight"),
    Variant("inflight-hpa+2-spare-nodes", "inflight", spare_nodes=2),
    Variant("inflight-hpa+scheduled-floor", "inflight", scheduled_floor=(120, 2100, 5)),
    Variant("fixed-6", "fixed", fixed_pods=6),
)


@dataclass(frozen=True)
class Tick:
    second: int
    demand: float
    desired: int
    ready_pods: int
    nodes: int
    per_pod: float
    breach: bool


@dataclass(frozen=True)
class Result:
    variant: str
    breach_minutes: float
    peak_ready_pods: int
    peak_nodes: int
    gpu_node_hours: float
    first_scale_up_s: int | None
    ticks: tuple[Tick, ...]


@dataclass
class _Node:
    ready_at: int
    empty_since: int | None = None


@dataclass
class _Pod:
    node: int | None
    ready_at: int | None


def simulate(
    variant: Variant,
    settings: AutoscaleSettings,
    startup_s: int,
    min_pods: int = 2,
    horizon_s: int = 45 * 60,
) -> Result:
    tick = settings.tick_s
    max_pods = settings.llm_max_replicas
    start = variant.fixed_pods or min_pods
    nodes: list[_Node] = [_Node(0) for _ in range(start + variant.spare_nodes)]
    pods: list[_Pod] = [_Pod(i, 0) for i in range(start)]
    window: deque[int] = deque(
        maxlen=max(1, settings.scale_down_stabilisation_s // tick)
    )
    ticks: list[Tick] = []
    first_up: int | None = None
    node_seconds = 0
    for now in range(0, horizon_s, tick):
        demand = demand_at(now)
        ready = [p for p in pods if p.ready_at is not None and p.ready_at <= now]
        per_pod = demand / max(1, len(ready))
        # 1. HPA recommendation from the metric averaged over ready pods.
        if variant.metric == "fixed":
            desired = variant.fixed_pods
        else:
            if variant.metric == "cpu":
                value, target = (
                    cpu_percent(per_pod),
                    float(settings.llm_cpu_target_percent),
                )
            else:
                value = per_pod
                target = variant.target or settings.llm_target_inflight
            floor = min_pods
            if variant.scheduled_floor:
                begin, end, pods_min = variant.scheduled_floor
                if begin <= now < end:
                    floor = pods_min
            raw = hpa_desired(max(1, len(ready)), value, target, floor, max_pods)
            window.append(raw)
            desired = raw if raw >= len(pods) else max(window)
        if desired > len(pods) and first_up is None:
            first_up = now
        # 2. Scale pods: newest (least warm) pods go first.
        while len(pods) > desired:
            pods.pop()
        while len(pods) < desired:
            pods.append(_Pod(None, None))
        # 3. Bind pending pods to joined nodes with a free GPU.
        used = {p.node for p in pods if p.node is not None}
        for pod in pods:
            if pod.node is None:
                free = [
                    i
                    for i, n in enumerate(nodes)
                    if n.ready_at <= now and i not in used
                ]
                if free:
                    pod.node = free[0]
                    pod.ready_at = now + startup_s
                    used.add(free[0])
        # 4. Cluster autoscaler: add nodes for pending pods plus the spare.
        pending = sum(p.node is None for p in pods)
        booting = sum(n.ready_at > now for n in nodes)
        idle_joined = sum(
            1 for i, n in enumerate(nodes) if n.ready_at <= now and i not in used
        )
        want_extra = pending + variant.spare_nodes - booting - idle_joined
        for _ in range(max(0, min(want_extra, settings.gpu_node_max - len(nodes)))):
            nodes.append(_Node(now + settings.gpu_node_boot_s))
        # 5. Remove nodes that have been empty for ten minutes (keep the spare).
        keep_idle = variant.spare_nodes
        for i, node in enumerate(nodes):
            if i in used or node.ready_at > now:
                node.empty_since = None
            elif node.empty_since is None:
                node.empty_since = now
        removable = [
            i
            for i, n in enumerate(nodes)
            if n.empty_since is not None and now - n.empty_since >= 600
        ]
        idle_total = sum(1 for n in nodes if n.empty_since is not None)
        for i in sorted(removable, reverse=True)[: max(0, idle_total - keep_idle)]:
            nodes.pop(i)
            for pod in pods:
                if pod.node is not None and pod.node > i:
                    pod.node -= 1
        node_seconds += len(nodes) * tick
        ticks.append(
            Tick(
                now,
                round(demand, 1),
                desired,
                len(ready),
                len(nodes),
                round(per_pod, 2),
                per_pod > settings.llm_capacity_inflight,
            )
        )
    return Result(
        variant.name,
        sum(t.breach for t in ticks) * tick / 60,
        max(t.ready_pods for t in ticks),
        max(t.nodes for t in ticks),
        round(node_seconds / 3600, 2),
        first_up,
        tuple(ticks),
    )


def compare(config: LabConfig) -> list[Result]:
    startup = config.app("llm").startup_s
    return [simulate(v, config.autoscale, startup) for v in VARIANTS]
