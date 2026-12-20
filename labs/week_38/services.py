"""How traffic finds pods: EndpointSlices, Service types and HTTP routes.

* A Service selects pods by label. Only Running pods that pass their
  readiness probe are put in its EndpointSlice as ready endpoints.
* ClusterIP gives the Service one virtual IP inside the cluster. kube-proxy
  (or an eBPF data plane) on every node turns connections to that IP into
  connections to one ready endpoint, chosen per connection, not per request.
* NodePort opens the same port on every node; LoadBalancer asks the cloud
  for an external load balancer that sends traffic to those node ports (or
  straight to pod IPs on clouds that support it).
* externalTrafficPolicy decides what a node does with that traffic:
  ``Cluster`` forwards to any ready endpoint (maybe on another node, and the
  client IP is replaced), ``Local`` only to endpoints on the same node (the
  client IP survives, and nodes without one fail the load balancer's health
  check).
* trafficDistribution ``PreferSameZone`` keeps in-cluster traffic in the
  client's zone when that zone has a ready endpoint.
* A Gateway API HTTPRoute is layer 7: it matches host, path and headers per
  request and can split traffic by weight, for example for a canary.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Literal

from labs.week_38.controllers import Cluster

TrafficPolicy = Literal["Cluster", "Local"]


@dataclass(frozen=True)
class Endpoint:
    pod: str
    node: str
    zone: str
    ready: bool


def endpoint_slice(cluster: Cluster, app: str) -> tuple[Endpoint, ...]:
    """Endpoints for a Service whose selector is ``app=<app>``."""
    zone_of = {n.name: n.zone for n in cluster.nodes}
    return tuple(
        Endpoint(p.name, p.node, zone_of[p.node], p.ready)
        for p in sorted(cluster.pods_of(app), key=lambda p: p.name)
        if p.phase == "Running" and p.node is not None
    )


def routable(
    endpoints: tuple[Endpoint, ...],
    client_zone: str | None = None,
    prefer_same_zone: bool = False,
) -> tuple[Endpoint, ...]:
    """Ready endpoints a client may be sent to, honouring PreferSameZone."""
    ready = tuple(e for e in endpoints if e.ready)
    if prefer_same_zone and client_zone is not None:
        local = tuple(e for e in ready if e.zone == client_zone)
        if local:
            return local
    return ready


@dataclass(frozen=True)
class ExternalTraffic:
    policy: TrafficPolicy
    lb_targets: tuple[str, ...]
    pod_share: dict[str, Fraction]
    cross_node_share: Fraction
    client_ip_preserved: bool
    dropped_share: Fraction = field(default=Fraction(0))


def external_traffic(
    cluster: Cluster, app: str, policy: TrafficPolicy
) -> ExternalTraffic:
    """Exact share of external traffic each pod receives behind a cloud LB.

    The cloud load balancer spreads connections evenly over the nodes that
    pass its health check. With ``Cluster`` every ready node passes and then
    forwards evenly to all ready endpoints. With ``Local`` only nodes that
    host a ready endpoint pass, and each node uses only its own endpoints.
    """
    ready_nodes = [n.name for n in cluster.nodes if n.ready]
    endpoints = routable(endpoint_slice(cluster, app))
    by_node: dict[str, list[Endpoint]] = defaultdict(list)
    for endpoint in endpoints:
        by_node[endpoint.node].append(endpoint)
    if policy == "Cluster":
        targets = tuple(ready_nodes)
    else:
        targets = tuple(n for n in ready_nodes if by_node.get(n))
    share: dict[str, Fraction] = {e.pod: Fraction(0) for e in endpoints}
    cross = Fraction(0)
    dropped = Fraction(0)
    if not targets:
        return ExternalTraffic(policy, (), share, cross, policy == "Local", Fraction(1))
    per_node = Fraction(1, len(targets))
    for node in targets:
        candidates = endpoints if policy == "Cluster" else tuple(by_node[node])
        if not candidates:
            dropped += per_node
            continue
        for endpoint in candidates:
            part = per_node / len(candidates)
            share[endpoint.pod] += part
            if endpoint.node != node:
                cross += part
    return ExternalTraffic(policy, targets, share, cross, policy == "Local", dropped)


# ----- Gateway API: layer 7 routing --------------------------------------
@dataclass(frozen=True)
class Backend:
    service: str
    weight: int = 1


@dataclass(frozen=True)
class RouteRule:
    path_prefix: str
    backends: tuple[Backend, ...]
    header: tuple[str, str] | None = None


@dataclass(frozen=True)
class HTTPRoute:
    hostnames: tuple[str, ...]
    rules: tuple[RouteRule, ...]


@dataclass(frozen=True)
class Request:
    host: str
    path: str
    headers: dict[str, str] = field(default_factory=dict)
    request_id: str = ""


def bucket(request_id: str, total: int) -> int:
    digest = hashlib.sha256(request_id.encode()).digest()
    return int.from_bytes(digest[:8], "big") % total


def route(http_route: HTTPRoute, request: Request) -> str | None:
    """Pick a backend Service, or None for a 404.

    The most specific rule wins: a rule with a header match beats one
    without, then the longest path prefix. Weighted backends split traffic
    by a hash of the request id, so the same id always lands in the same
    place.
    """
    if request.host not in http_route.hostnames:
        return None
    matches = [
        rule
        for rule in http_route.rules
        if _prefix_match(rule.path_prefix, request.path)
        and (
            rule.header is None or request.headers.get(rule.header[0]) == rule.header[1]
        )
    ]
    if not matches:
        return None
    rule = max(matches, key=lambda r: (r.header is not None, len(r.path_prefix)))
    total = sum(b.weight for b in rule.backends)
    if total == 0:
        return None
    point = bucket(request.request_id, total)
    for backend in rule.backends:
        if point < backend.weight:
            return backend.service
        point -= backend.weight
    raise AssertionError("unreachable")


def _prefix_match(prefix: str, path: str) -> bool:
    """Gateway API PathPrefix matches whole path segments: /v1 matches
    /v1 and /v1/chat but not /v10."""
    if prefix == "/":
        return True
    trimmed = prefix.rstrip("/")
    return path == trimmed or path.startswith(trimmed + "/")


ASKTUTOR_ROUTE = HTTPRoute(
    hostnames=("asktutor.harbourlight.example",),
    rules=(
        RouteRule("/", (Backend("gateway"),)),
        RouteRule(
            "/v1/answer", (Backend("gateway", 90), Backend("gateway-canary", 10))
        ),
        RouteRule(
            "/v1/answer", (Backend("gateway-canary"),), header=("x-canary", "always")
        ),
        RouteRule("/v1/search", (Backend("retriever"),)),
    ),
)
