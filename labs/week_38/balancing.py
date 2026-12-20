"""Load-balancing policies for LLM replicas, compared on one seeded workload.

Each replica can run ``slots`` requests at once (its batch); extra requests
wait in its queue. The score is time to first token (queue wait plus
prefill), the latency a streaming user feels. LLM requests vary a lot in length, so the policy that
decides which replica gets each request matters far more than it does for
short, uniform web requests.

Policies:

* ``l4-connection``: what a plain Service gives you. kube-proxy picks a
  backend per TCP connection; clients keep HTTP/2 connections open, so all
  of a client's requests go to one replica.
* ``round-robin``, ``random``: per request, blind to load.
* ``least-request``: per request, the replica with the fewest in flight.
* ``power-of-two``: sample two replicas, take the less loaded one.
* ``session-hash``: consistent hashing on the session id; good for the
  prefix cache, blind to load.
* ``cache-aware``: the session's hashed replica unless it is busier than
  the least-loaded one by more than ``spill`` requests, then least-request.
  This is the idea behind inference-aware gateways.
"""

from __future__ import annotations

import bisect
import hashlib
import heapq
import random
import statistics
from collections import OrderedDict
from dataclasses import dataclass
from typing import Literal

Policy = Literal[
    "l4-connection",
    "round-robin",
    "random",
    "least-request",
    "power-of-two",
    "session-hash",
    "cache-aware",
]
POLICIES: tuple[Policy, ...] = (
    "l4-connection",
    "round-robin",
    "random",
    "least-request",
    "power-of-two",
    "session-hash",
    "cache-aware",
)


@dataclass(frozen=True)
class Workload:
    requests: int = 3000
    rate_per_s: float = 2.8
    sessions: int = 40
    clients: int = 12
    prompt_tokens: int = 4000
    prefill_ms_per_token: float = 0.15
    cached_fraction: float = 0.9
    decode_ms_per_token: float = 25.0
    output_tokens: tuple[int, ...] = (40, 80, 150, 300, 900)
    output_weights: tuple[int, ...] = (30, 30, 20, 15, 5)
    seed: int = 38


@dataclass(frozen=True)
class Fleet:
    replicas: int = 4
    slots: int = 4
    cache_sessions: int = 12
    spill: int = 1


@dataclass(frozen=True)
class Arrival:
    at_ms: float
    session: int
    output_tokens: int


def arrivals(workload: Workload) -> list[Arrival]:
    rng = random.Random(workload.seed)
    clock = 0.0
    result = []
    # A few sessions are busy, most are occasional (roughly Zipf).
    weights = [1 / (rank + 1) for rank in range(workload.sessions)]
    for _ in range(workload.requests):
        clock += rng.expovariate(workload.rate_per_s) * 1000
        session = rng.choices(range(workload.sessions), weights=weights)[0]
        tokens = rng.choices(workload.output_tokens, weights=workload.output_weights)[0]
        result.append(Arrival(clock, session, tokens))
    return result


class HashRing:
    """Consistent hashing with virtual nodes."""

    def __init__(self, members: list[str], vnodes: int = 64) -> None:
        self.points: list[tuple[int, str]] = sorted(
            (_hash(f"{member}#{i}"), member)
            for member in members
            for i in range(vnodes)
        )
        self.keys = [point for point, _ in self.points]

    def owner(self, key: str) -> str:
        index = bisect.bisect(self.keys, _hash(key)) % len(self.points)
        return self.points[index][1]


def _hash(text: str) -> int:
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def remapped_share(
    keys: list[str], before: list[str], after: list[str]
) -> dict[str, float]:
    """Share of keys that move when the member list changes: modulo vs ring."""
    ring_a, ring_b = HashRing(before), HashRing(after)
    modulo = sum(_hash(k) % len(before) != _hash(k) % len(after) for k in keys)
    ring = sum(ring_a.owner(k) != ring_b.owner(k) for k in keys)
    return {
        "modulo": round(modulo / len(keys), 3),
        "consistent_hash": round(ring / len(keys), 3),
    }


@dataclass(frozen=True)
class Outcome:
    policy: Policy
    p50_ttft_ms: int
    p95_ttft_ms: int
    p99_ttft_ms: int
    mean_wait_ms: int
    busiest_share: float
    cache_hit_rate: float


class _Replica:
    def __init__(self, slots: int, cache_sessions: int) -> None:
        self.free_at = [0.0] * slots  # min-heap of slot free times
        self.finishes: list[float] = []  # min-heap of in-flight finish times
        self.cache: OrderedDict[int, None] = OrderedDict()
        self.cache_sessions = cache_sessions
        self.served = 0

    def in_flight(self, now: float) -> int:
        while self.finishes and self.finishes[0] <= now:
            heapq.heappop(self.finishes)
        return len(self.finishes)

    def cached(self, session: int) -> bool:
        return session in self.cache

    def touch(self, session: int) -> None:
        self.cache[session] = None
        self.cache.move_to_end(session)
        while len(self.cache) > self.cache_sessions:
            self.cache.popitem(last=False)


def simulate(
    policy: Policy, workload: Workload | None = None, fleet: Fleet | None = None
) -> Outcome:
    workload = workload or Workload()
    fleet = fleet or Fleet()
    rng = random.Random(workload.seed + 1)
    names = [f"llm-{i}" for i in range(fleet.replicas)]
    replicas = [_Replica(fleet.slots, fleet.cache_sessions) for _ in names]
    ring = HashRing(names)
    connection = [rng.randrange(fleet.replicas) for _ in range(workload.clients)]
    ttfts: list[float] = []
    waits: list[float] = []
    hits = 0
    cursor = 0
    for request in arrivals(workload):
        now = request.at_ms
        loads = [r.in_flight(now) for r in replicas]
        home = names.index(ring.owner(f"session-{request.session}"))
        if policy == "l4-connection":
            pick = connection[request.session % workload.clients]
        elif policy == "round-robin":
            pick, cursor = cursor, (cursor + 1) % fleet.replicas
        elif policy == "random":
            pick = rng.randrange(fleet.replicas)
        elif policy == "least-request":
            pick = min(range(fleet.replicas), key=lambda i: (loads[i], i))
        elif policy == "power-of-two":
            a, b = rng.sample(range(fleet.replicas), 2)
            pick = a if (loads[a], a) <= (loads[b], b) else b
        elif policy == "session-hash":
            pick = home
        else:
            least = min(range(fleet.replicas), key=lambda i: (loads[i], i))
            pick = home if loads[home] - loads[least] <= fleet.spill else least
        replica = replicas[pick]
        hit = replica.cached(request.session)
        hits += hit
        replica.touch(request.session)
        uncached = workload.prompt_tokens * (1 - workload.cached_fraction if hit else 1)
        prefill = uncached * workload.prefill_ms_per_token
        service = prefill + request.output_tokens * workload.decode_ms_per_token
        start = max(now, heapq.heappop(replica.free_at))
        finish = start + service
        heapq.heappush(replica.free_at, finish)
        heapq.heappush(replica.finishes, finish)
        replica.served += 1
        waits.append(start - now)
        ttfts.append(start - now + prefill)
    cuts = statistics.quantiles(ttfts, n=100, method="inclusive")
    return Outcome(
        policy,
        round(cuts[49]),
        round(cuts[94]),
        round(cuts[98]),
        round(statistics.fmean(waits)),
        round(max(r.served for r in replicas) / len(ttfts), 3),
        round(hits / len(ttfts), 3),
    )


def compare(
    workload: Workload | None = None, fleet: Fleet | None = None
) -> list[Outcome]:
    return [simulate(policy, workload, fleet) for policy in POLICIES]
