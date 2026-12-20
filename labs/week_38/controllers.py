"""Controllers: the loops that keep the cluster looking like the spec.

A ReplicaSet controller compares desired replicas with the pods that exist
and creates or deletes the difference. A Deployment owns ReplicaSets and
rolls from one to the next within ``maxSurge`` and ``maxUnavailable``. A
drain evicts pods one at a time and respects PodDisruptionBudgets. Nothing
here is clever; the point is that every action is a reaction to a
difference between desired and observed state.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass

from labs.week_38.config import LabConfig
from labs.week_38.scheduler import NodeState, Pod, Scheduler

LOG = logging.getLogger(__name__)


@dataclass(frozen=True)
class Event:
    kind: str
    object: str
    message: str

    def __str__(self) -> str:
        return f"{self.kind:<16} {self.object:<14} {self.message}"


class Cluster:
    """Nodes, pods and desired replica counts, driven by reconcile()."""

    def __init__(self, config: LabConfig, replicas: dict[str, int] | None = None):
        self.config = config
        self.nodes = [NodeState(spec) for spec in config.nodes]
        self.scheduler = Scheduler(
            self.nodes, config.cluster.scoring, config.cluster.zone_spread_weight
        )
        self.desired = {app.name: app.replicas for app in config.apps}
        if replicas:
            self.desired.update(replicas)
        self.pods: list[Pod] = []
        self._serial: dict[str, int] = {app.name: 0 for app in config.apps}
        self.pdb_min_available: dict[str, int] = {}

    # ----- observation -------------------------------------------------
    def node(self, name: str) -> NodeState:
        for node in self.nodes:
            if node.name == name:
                return node
        raise KeyError(name)

    def pods_of(self, app: str) -> list[Pod]:
        return [p for p in self.pods if p.app.name == app]

    def ready_count(self, app: str) -> int:
        return sum(p.ready for p in self.pods_of(app))

    def placement(self) -> dict[str, list[str]]:
        table: dict[str, list[str]] = {n.name: [] for n in self.nodes}
        table["(pending)"] = []
        for pod in self.pods:
            table[pod.node or "(pending)"].append(pod.name)
        return table

    # ----- the ReplicaSet loop ------------------------------------------
    def reconcile(self) -> list[Event]:
        events: list[Event] = []
        for app in self.config.apps:
            mine = self.pods_of(app.name)
            want = self.desired[app.name]
            for pod in [p for p in mine if p.phase == "Pending"]:
                decision = self.scheduler.bind(pod, self.pods)
                if decision.node:
                    events.append(Event("Scheduled", pod.name, f"to {decision.node}"))
            while len(mine) < want:
                self._serial[app.name] += 1
                pod = Pod(f"{app.name}-{self._serial[app.name]}", app)
                self.pods.append(pod)
                mine.append(pod)
                decision = self.scheduler.bind(pod, self.pods)
                if decision.node:
                    events.append(Event("Scheduled", pod.name, f"to {decision.node}"))
                else:
                    events.append(Event("FailedScheduling", pod.name, decision.message))
            if len(mine) > want:
                # Delete pending pods first, then not-ready ones, then the newest.
                order = sorted(
                    mine,
                    key=lambda p: (p.phase != "Pending", p.ready, -_serial_of(p)),
                )
                for pod in order[: len(mine) - want]:
                    self.pods.remove(pod)
                    events.append(Event("Killing", pod.name, "scaled down"))
        for event in events:
            LOG.debug("%s", event)
        return events

    def scale(self, app: str, replicas: int) -> list[Event]:
        self.desired[app] = replicas
        return self.reconcile()

    # ----- node lifecycle --------------------------------------------------
    def fail_node(self, name: str) -> list[Event]:
        """A node stops reporting. Its pods are gone and get replaced elsewhere.

        The real control plane waits about five minutes (the default
        not-ready toleration) before evicting; the lab skips the wait.
        """
        node = self.node(name)
        node.ready = False
        events = [Event("NodeNotReady", name, "kubelet stopped posting status")]
        for pod in [p for p in self.pods if p.node == name]:
            self.pods.remove(pod)
            events.append(Event("Evicted", pod.name, f"{name} is not ready"))
        return events + self.reconcile()

    def cordon(self, name: str) -> list[Event]:
        self.node(name).unschedulable = True
        return [Event("Cordoned", name, "no new pods will be scheduled here")]

    def drain(self, name: str) -> list[Event]:
        """Cordon, then evict each pod unless that would break its PDB."""
        events = self.cordon(name)
        for pod in sorted(
            [p for p in self.pods if p.node == name], key=lambda p: p.name
        ):
            floor = self.pdb_min_available.get(pod.app.name)
            if floor is not None and self.ready_count(pod.app.name) - 1 < floor:
                events.append(
                    Event(
                        "EvictionBlocked",
                        pod.name,
                        f"PDB needs {floor} ready {pod.app.name} pods",
                    )
                )
                continue
            self.pods.remove(pod)
            events.append(Event("Evicted", pod.name, f"draining {name}"))
            events.extend(self.reconcile())
        return events


def _serial_of(pod: Pod) -> int:
    return int(pod.name.rsplit("-", 1)[1])


# ----- Deployment rolling update -------------------------------------------
@dataclass(frozen=True)
class RolloutStep:
    step: int
    old: int
    new: int
    new_ready: int

    @property
    def total(self) -> int:
        return self.old + self.new

    @property
    def available(self) -> int:
        return self.old + self.new_ready


def resolve_bound(value: int | str, replicas: int, round_up: bool) -> int:
    """Turn maxSurge or maxUnavailable (a count or 'NN%') into a pod count.

    Kubernetes rounds maxSurge up and maxUnavailable down.
    """
    if isinstance(value, int):
        if value < 0:
            raise ValueError("must not be negative")
        return value
    if not value.endswith("%"):
        raise ValueError(f"expected an int or a percentage: {value!r}")
    exact = replicas * int(value[:-1]) / 100
    return math.ceil(exact) if round_up else math.floor(exact)


def rollout_plan(
    replicas: int, max_surge: int | str = "25%", max_unavailable: int | str = "25%"
) -> list[RolloutStep]:
    """Each step: new pods from the last step become ready, old pods are
    removed while availability allows, then new pods are added while the
    surge allows."""
    if replicas <= 0:
        raise ValueError("replicas must be positive")
    surge = resolve_bound(max_surge, replicas, round_up=True)
    unavailable = resolve_bound(max_unavailable, replicas, round_up=False)
    if surge == 0 and unavailable == 0:
        raise ValueError("maxSurge and maxUnavailable cannot both be zero")
    old, new, new_ready = replicas, 0, 0
    steps = [RolloutStep(0, old, new, new_ready)]
    while not (old == 0 and new_ready == replicas):
        new_ready = new
        removable = old + new_ready - (replicas - unavailable)
        old -= min(old, max(0, removable))
        room = replicas + surge - (old + new)
        new += min(replicas - new, max(0, room))
        steps.append(RolloutStep(len(steps), old, new, new_ready))
        if len(steps) > 4 * replicas + 4:
            raise RuntimeError("rollout did not converge")
    return steps
