# Week 38 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 38 — Kubernetes for GenAI
services: nodes, pods, scheduling, load balancers and autoscaling. On
2026-12-20 the owner asked for a week on Kubernetes covering worker nodes,
how pods are allocated relative to load balancers, the different kinds of
load balancer, pods, replicas and related topics. It is appended after
Week 37 so earlier URLs are unchanged; the roadmap says it can be taken any
time after Week 33.

Week 38 links to, rather than repeats, containers and CI/CD (Week 32),
serving and batching (Week 30), caching, routing and latency budgets
(Week 33), reliability (Week 34) and threat modelling (Week 31). Its
running example (a fictional tutoring company's homework assistant) and
every name, size and number are new and original.

The reviewed scope is two lessons, `labs/week_38/` (offline core, rendered
manifests and the optional `kind/` walkthrough), two test modules, a
100-item assessment and its page. All pages are `status: approved`.

## Coverage of the requested topics

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Cluster, control plane and worker nodes | API server, etcd, scheduler, controllers, cloud controller; kubelet, CRI runtime, CNI, kube-proxy, device plugins; allocatable; the path of `kubectl apply` | node failure and replacement tests |
| Pods | shared network namespace, init and sidecar containers, lifecycle, startup/readiness/liveness probes for model servers, requests, limits, QoS, in-place resize | readiness removes endpoints; probe and resource settings in rendered manifests; QoS and CPU-unit code questions |
| Replicas | ReplicaSet loop, Deployments, rolling-update arithmetic, GPU rollout deadlock, rollback, other controllers | reconcile, scale-down order, `rollout_plan` bounds and rounding tests |
| How pods are placed (and that load balancers do not place them) | filter and score, taints, selectors, affinity, topology spread, LeastAllocated vs MostAllocated, priority, GPUs, DRA, gang scheduling | Pending-message, spread vs pack, tie-break, anti-affinity tests |
| Services and how traffic reaches pods | selectors, EndpointSlices, ClusterIP and kube-proxy modes, DNS, headless, NodePort, LoadBalancer, externalTrafficPolicy, PreferSameZone, Ingress and Gateway API | exact traffic-share tests for Cluster and Local, zone fallback, HTTPRoute matching and weights |
| Kinds of load balancer | L4 vs L7, external vs internal, regional vs global, north-south vs east-west, client-side; algorithms (round robin, weighted, random, least requests, power of two, hashing, latency-aware) | seven-policy simulation on LLM-shaped traffic; consistent-hashing remap test |
| Autoscaling | HPA formula, tolerance, stabilisation, metric types, VPA, cluster autoscaler, cold-start chain, scheduled floors, scale to zero | HPA formula tests, CPU-never-fires test, four capacity plans, stabilisation-window test |
| Disruptions | node failure, cordon, drain, PDBs, graceful termination for streams | drain-under-PDB test; lint rule for budgets that block drains |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's file list.
- `tests/test_week38_kubernetes.py` (46) and `tests/test_week38_assessment.py`
  (65) pass.
- `python -m labs.week_38.demo smoke` passes.
- `scripts/verify_assessment.mjs` passes for `assessments/week-38.json`.
- Every code reference passes 5/5 checks; every starter scores 0; every
  plausible wrong solution loses marks. Single-choice answers are spread
  across all four positions.
- `labs/week_38/k8s/asktutor.yaml` and `labs/week_38/kind/whoami.yaml` pass
  `kubeconform -strict` (0.8.0) against Kubernetes 1.35 schemas and the
  Gateway API CRD schemas.
- Version-specific claims were checked against kubernetes.io on
  2026-12-20: nftables kube-proxy stable in 1.33, IPVS deprecated in 1.35
  with removal scheduled, DRA stable in 1.34, in-place pod resize stable
  in 1.35, PreferSameZone stable in 1.35, workload-aware scheduling core
  beta in 1.38, Ingress NGINX retired in March 2026.

## Independent review

Not yet run for this week. One can be run on request.

## Known limits

- The scheduler is a subset of kube-scheduler's plugins, ties break by
  name rather than at random, and node failure skips the five-minute
  not-ready wait.
- Workloads, node sizes and timings are illustrative, not measurements or
  cloud prices.
- The rendered manifests need a GatewayClass named `cloud-l7` and a
  custom-metrics adapter for `inflight_requests`, which the lab does not
  install.
- The kind walkthrough was not run end to end: the build environment could
  not start nested containers. The lesson and lab README say so.
