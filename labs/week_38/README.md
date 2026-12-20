# Week 38 Kubernetes lab

Run AskTutor, a homework-help assistant for the fictional Harbourlight
Tutors, on a Kubernetes cluster: a gateway, a retriever and a GPU model
server. The lab has two halves.

1. **Offline core (runs in CI).** A small, deterministic model of the parts
   of Kubernetes that decide where pods run and where traffic goes: the
   scheduler, ReplicaSets and Deployments, drains and disruption budgets,
   Services and EndpointSlices, external load balancers, Gateway API routes,
   load-balancing algorithms, the Horizontal Pod Autoscaler and the cluster
   autoscaler. It also renders real manifests from the same settings and
   lints them. The rules are in [`LOGIC.md`](LOGIC.md).
2. **A real cluster on your laptop (optional).** `kind/` creates a
   four-node cluster in Docker and runs a tiny web app so you can watch
   scheduling, Services, rolling updates and drains happen for real.

Harbourlight Tutors, AskTutor and every name and number are fictional. Node
sizes and timings are illustrative planning numbers, not a cloud's prices.

## Offline core

```shell
python -m labs.week_38.demo schedule    # placement, scores, and why the third GPU pod is Pending
python -m labs.week_38.demo failover    # a worker dies; the ReplicaSet replaces its pods
python -m labs.week_38.demo drain       # drain GPU nodes under a PodDisruptionBudget
python -m labs.week_38.demo rollout     # rolling-update steps for maxSurge and maxUnavailable
python -m labs.week_38.demo services    # externalTrafficPolicy, PreferSameZone, HTTPRoute
python -m labs.week_38.demo balance     # seven load-balancing policies on LLM traffic
python -m labs.week_38.demo autoscale   # HPA and cluster autoscaler through an exam-night spike
python -m labs.week_38.demo lint        # pre-apply checks: clean, then twelve broken variants
python -m labs.week_38.demo render      # rewrite k8s/asktutor.yaml from cluster.toml
python -m pytest tests/test_week38_kubernetes.py -q
```

Everything reads [`cluster.toml`](cluster.toml). Change it (add a node,
change a request, set `scoring = "MostAllocated"`) and run the commands
again. If you change anything that affects the manifests, run `render`; a
test fails while [`k8s/asktutor.yaml`](k8s/asktutor.yaml) is stale.

What to look for:

- `schedule`: the third llm pod's message,
  `0/5 nodes are available: 2 Insufficient nvidia.com/gpu, 3 node(s) didn't match Pod's node affinity/selector.`
  Read it as "two nodes are the right kind but full, three are the wrong
  kind". Then compare LeastAllocated (spread) with MostAllocated (pack).
- `drain`: the first GPU drain succeeds but its replacement pod has nowhere
  to go; the second is blocked by the budget. Draining GPU nodes needs a
  spare GPU.
- `services`: with `externalTrafficPolicy: Local` one node hosts two
  gateway pods, so each of them gets 1/6 of the traffic while the others get
  1/3. With `Cluster` the split is even but 4/5 of requests take an extra
  hop and lose the client IP.
- `balance`: per-connection balancing (`l4-connection`) and pure session
  hashing overload one replica; `least-request` has the best tail;
  `cache-aware` keeps most of the prefix-cache hits without the hot spot.
- `autoscale`: an HPA on CPU never fires on a GPU server. An HPA on
  in-flight requests fires but cannot beat a seven-minute cold start
  (node boot plus weight loading) on a five-minute ramp. A scheduled floor
  for a predictable peak holds the SLO for less than a fixed fleet costs.

The rendered manifests validate against the Kubernetes 1.35 JSON schemas
and the Gateway API CRD schemas with kubeconform 0.8.0 (`-strict`). They
assume two things a real cluster must provide: a GatewayClass named
`cloud-l7`, and a custom-metrics adapter (for example Prometheus Adapter or
KEDA) that publishes the model server's `inflight_requests` gauge.

## A real cluster with kind (optional)

You need Docker, [kind](https://kind.sigs.k8s.io/) and kubectl.

```shell
kind create cluster --name w38 --config labs/week_38/kind/kind-config.yaml
kubectl get nodes -L topology.kubernetes.io/zone

kubectl apply -f labs/week_38/kind/whoami.yaml
kubectl -n w38 rollout status deploy/whoami
kubectl -n w38 get pods -o wide                     # one pod per zone
kubectl -n w38 get endpointslices -l kubernetes.io/service-name=whoami
```

**Per-connection balancing.** Each `curl` below opens a new connection, so
kube-proxy picks a pod each time:

```shell
kubectl -n w38 exec client -- sh -c \
  'for i in $(seq 1 30); do curl -s whoami/ | grep Hostname; done' | sort | uniq -c
```

Now send ten requests over one kept-alive connection. They all land on the
same pod, because a Service balances connections, not requests:

```shell
kubectl -n w38 exec client -- sh -c \
  'curl -s $(for i in $(seq 1 10); do printf "whoami/ "; done) | grep Hostname' | sort | uniq -c
```

**Headless Service.** DNS returns every pod IP instead of one virtual IP:

```shell
kubectl -n w38 exec client -- nslookup whoami-headless.w38.svc.cluster.local
kubectl -n w38 exec client -- nslookup whoami.w38.svc.cluster.local
```

**NodePort.** Every node answers on port 30080, even one without a pod:

```shell
for n in w38-worker w38-worker2 w38-worker3; do docker exec $n curl -s localhost:30080 | grep Hostname; done
```

**Self-healing, scaling and rollouts.**

```shell
kubectl -n w38 delete pod -l app.kubernetes.io/name=whoami --wait=false \
  --field-selector spec.nodeName=w38-worker
kubectl -n w38 get pods -o wide -w                   # a replacement appears (Ctrl-C to stop)
kubectl -n w38 scale deploy/whoami --replicas 6
kubectl -n w38 set image deploy/whoami whoami=traefik/whoami:v1.11.0
kubectl -n w38 rollout status deploy/whoami
kubectl -n w38 rollout undo deploy/whoami
```

**A Pending pod.** Ask for more CPU than any node has:

```shell
kubectl -n w38 create deployment greedy --image=traefik/whoami:v1.12.0
kubectl -n w38 set resources deploy/greedy --requests=cpu=100
kubectl -n w38 get events --field-selector reason=FailedScheduling
kubectl -n w38 delete deploy/greedy
```

**Drain under a disruption budget.**

```shell
kubectl -n w38 scale deploy/whoami --replicas 3
kubectl -n w38 create pdb whoami --selector=app.kubernetes.io/name=whoami --min-available=3
kubectl drain w38-worker --ignore-daemonsets --timeout=30s   # blocked: no pod may leave
kubectl -n w38 delete pdb whoami
kubectl -n w38 create pdb whoami --selector=app.kubernetes.io/name=whoami --max-unavailable=1
kubectl drain w38-worker --ignore-daemonsets                 # now it evicts and reschedules
kubectl uncordon w38-worker
```

Clean up with `kind delete cluster --name w38`.

## What has and has not been verified

Verified on 2026-12-20: the offline core, its tests and the CLI;
`k8s/asktutor.yaml` and `kind/whoami.yaml` pass `kubeconform -strict`
against Kubernetes 1.35 schemas (and the Gateway API CRD schemas for the
Gateway and HTTPRoute).

Not verified here: the kind walkthrough. The build environment could not
start nested containers (kind 0.31 reached "Starting control-plane" and
the node's container runtime failed), so the commands above were not run
end to end. If a command behaves differently on your machine, note what you
saw. On a host that still uses cgroup v1, kubelet 1.35 refuses to start by
default; use a cgroup v2 host (current Docker Desktop and most current
Linux distributions are).
