# Week 38 logic

The lab runs AskTutor (fictional Harbourlight Tutors) on a five-node cluster:
three CPU workers in zones a, b and c, and two GPU workers in zones a and b,
each with one GPU and a `nvidia.com/gpu=present:NoSchedule` taint. Apps are
a gateway (3 pods), a retriever (2) and an llm model server (2, one GPU
each). Everything is offline and deterministic; `cluster.toml` drives the
simulator and the rendered manifests alike.

- **Scheduling.** Filters run in this order and the first failure is the
  node's reason: cordoned, NotReady, untolerated taint, nodeSelector
  mismatch, insufficient CPU, memory or GPU (sum of requests of bound pods,
  never usage), hard anti-affinity (`one_per_node`). The Pending message
  groups reasons like kube-scheduler: `0/N nodes are available: <count>
  <reason>, ...`, reasons sorted. Score = resource score (0-100; mean of
  CPU and memory share after placement, free share for LeastAllocated,
  used share for MostAllocated) + `zone_spread_weight` x zone score / 100
  (zone score 100 for the zone with fewest pods of the app among feasible
  zones, 0 for the most, linear between). Ties go to the first node name;
  the real scheduler picks at random.
- **ReplicaSet.** `reconcile()` retries Pending pods, creates missing pods
  (named `<app>-<serial>`) and deletes extras: Pending first, then
  not-ready, then the highest serial. A failed node's pods are removed at
  once (the real control plane waits about five minutes) and replaced.
- **Drain.** Cordon, then evict pods in name order. An eviction is refused
  when it would leave fewer ready pods than the PDB's minimum; the lab
  treats `maxUnavailable: 1` on a 2-replica app as a minimum of 1.
- **Rolling update.** Percentages resolve like Kubernetes: maxSurge rounds
  up, maxUnavailable rounds down; both zero is an error. Each step: pods
  created in the previous step become ready, old pods are removed while
  `old + new_ready >= replicas - maxUnavailable`, then new pods are added
  while `old + new <= replicas + maxSurge`. GPU apps use surge 0 and
  unavailable 1 because a surge pod would need a spare GPU.
- **Services.** EndpointSlices list Running pods; only ready ones are
  routable. PreferSameZone returns same-zone ready endpoints when there
  are any, else all. External traffic: the cloud LB splits evenly over
  nodes that pass its health check (every ready node for `Cluster`; nodes
  with a ready local endpoint for `Local`); each node splits evenly over all
  ready endpoints (`Cluster`) or its own (`Local`). Shares are exact
  fractions; `Cluster` reports the share that crosses nodes and loses the
  client IP.
- **HTTPRoute.** Host must match. Among matching rules a header match beats
  none, then the longest PathPrefix (whole segments: `/v1/search` matches
  `/v1/search/x`, not `/v1/searching`). Weighted backends split by
  SHA-256 of the request id modulo the total weight.
- **Balancing.** 3,000 seeded requests at 2.8 per second over 40 sessions
  (Zipf-like); 4,000-token prompts (0.15 ms per prefill token, 90 % saved on
  a prefix-cache hit) and output lengths 40/80/150/300/900 tokens weighted
  30/30/20/15/5 at 25 ms per token. Four replicas with four slots each and
  a 12-session LRU prefix cache. The score is time to first token (queue
  wait + prefill). `l4-connection` pins 12 client connections to random
  replicas; `cache-aware` uses the session's ring owner unless it has more
  than one request in flight more than the least-loaded replica.
- **Autoscaling.** 15-second ticks over 45 minutes. Demand (requests that
  want to be in flight) is 8, ramps to 40 between minutes 10 and 15, holds
  until 30, falls to 10 by 33. Each ready pod carries demand / ready pods;
  above 8 is an SLO breach. HPA: `ceil(ready x metric / target)` with a
  10 % tolerance, min 2, max 6; scale-down uses the maximum recommendation
  over the last 300 s. CPU of an llm pod is `12 + 1.5 x in-flight` percent
  (GPU-bound), target 70 %. One llm pod per GPU node; a new node takes
  300 s to join (max 8), a pod 150 s to become ready; nodes empty for 600 s
  are removed except the requested spares. Variants: CPU HPA, in-flight
  HPA (target 6), plus two warm spare nodes, plus a scheduled floor of 5
  pods from minute 2 to 35, and a fixed fleet of 6.
- **Manifests and lint.** Deployments omit `spec.replicas` (the HPA owns
  it), set CPU and memory requests, memory limit = request, no CPU limit,
  GPU limit = request, readiness and liveness probes, a startup probe when
  startup takes over 30 s, zone spread, tolerations and nodeSelector. Twelve
  lint rules each have one mutation that must trigger exactly that rule.
