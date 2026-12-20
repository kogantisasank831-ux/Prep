---
layout: week
week: 38
phase: 8
status: approved
version: 1.1.0
last_reviewed: 2026-12-20
estimated_hours: 10
permalink: /weeks/week-38/
title: "Run GenAI services on Kubernetes: nodes, pods, replicas, scheduling, Services, load balancers and autoscaling"
description: Learn how a Kubernetes cluster is built from a control plane and worker nodes, what pods, ReplicaSets and Deployments do, how the scheduler places pods, how Services and load balancers send traffic to them, which load-balancing algorithms suit LLM traffic, and how autoscaling works for GPU model servers. Build an offline cluster simulator and run a real cluster with kind.
summary: Kubernetes makes two separate decisions. The scheduler decides where a pod runs, from its requests and the rules you give it. Services and load balancers decide which ready pod gets each connection or request. Get both right, add autoscaling that reads the right signal, and keep spare capacity for the minutes autoscaling cannot cover.
kicker_primary: Kubernetes for GenAI
kicker_secondary: Clusters, pods, replicas, scheduling, Services, load balancers and autoscaling
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-38/beginner/
---

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>separate placement (the scheduler) from traffic (Services and load balancers), and trace <code>kubectl apply</code> through the control plane;</li>
<li>set probes, requests and limits for a model server, and bound a rolling update with surge and unavailability;</li>
<li>explain how the scheduler filters and scores nodes, and decode a Pending message;</li>
<li>choose between ClusterIP, NodePort, LoadBalancer, Gateway API routes and <code>externalTrafficPolicy</code> settings;</li>
<li>compare load-balancing algorithms on LLM-shaped traffic and explain inference-aware balancing; and</li>
<li>autoscale on the signal that saturates first, plan for cold starts, and drain nodes safely with disruption budgets.</li>
</ul>
</div>

## Before you start

Earlier weeks put a model behind an API and measured it: serving and
batching in [Week 30]({{ '/weeks/week-30/' | relative_url }}), containers,
CI/CD and monitoring in [Week 32]({{ '/weeks/week-32/' | relative_url }}),
caching, routing and latency budgets in
[Week 33]({{ '/weeks/week-33/' | relative_url }}), and retries and
fallbacks in [Week 34]({{ '/weeks/week-34/' | relative_url }}). This week
is about the platform most teams run those services on. You should be able
to build a container image and read YAML. You do not need a cloud account
or a GPU.

If *container*, *node* or *load balancer* are new, read the
[beginner version]({{ '/weeks/week-38/beginner/' | relative_url }}) first.

The [Week 38 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_38)
runs AskTutor, a homework-help assistant for the fictional Harbourlight
Tutors, on a five-node cluster: a gateway, a retriever and a GPU model
server. Its offline core models the scheduler, controllers, Services, load
balancers and autoscalers deterministically and runs in CI; it also renders
the real manifests from the same settings and lints them. An optional
`kind/` folder creates a real four-node cluster on your laptop. The
[Week 38 assessment]({{ '/assessments/week-38/' | relative_url }}) draws ten
balanced questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | Control plane and worker nodes | the path of `kubectl apply` drawn from memory |
| Hour 2 | Pods, probes, requests and limits | probe and resource settings for a model server, with reasons |
| Hour 3 | ReplicaSets and Deployments | the rollout table for your own surge and unavailable values |
| Hour 4 | The scheduler | a Pending message decoded, and the fix |
| Hour 5 | Services and kube-proxy | an EndpointSlice before and after a pod fails readiness |
| Hour 6 | External traffic and Gateway API | `Cluster` versus `Local` traffic shares, and your choice |
| Hour 7 | Load-balancing algorithms | the seven-policy comparison and what you would deploy |
| Hour 8 | Autoscaling | the exam-night results and a capacity plan |
| Hour 9 | Disruptions | a drain plan for a GPU node pool |
| Hour 10 | A real cluster | the kind walkthrough with your own output |

## Two decisions, not one

A common picture of Kubernetes is that the load balancer "allocates pods":
traffic arrives, and pods are placed where the traffic is. That is not how
it works, and the rest of the week is easier once the two decisions are
separate.

1. **Placement.** When a pod is created, the **scheduler** picks a node for
   it. It looks at what the pod *requests* (CPU, memory, GPUs), at the
   rules you set (taints, selectors, affinity, spreading) and at what is
   already reserved on each node. It does not look at traffic, and once a
   pod is placed it stays on that node until it is deleted.
2. **Traffic.** When a request arrives, a **Service** and whatever load
   balancer sits in front of it pick one of the *ready* pods that match the
   Service's label selector. They do not create or move pods.

<figure class="lesson-figure">
{% include figures/week-38/two-decisions.svg %}
<figcaption><strong>Figure 1.</strong> Most incidents here come from mixing the two up.</figcaption>
</figure>

The two meet in two places: the **autoscaler** turns traffic into more or
fewer pods (which the scheduler then places), and **readiness** decides
whether a placed pod receives traffic yet. Most production incidents in
this area come from mixing the two up: expecting a busy pod to "move", or
expecting a new pod to take traffic before it can serve.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>One model-server pod is overloaded while another idles. Does the load balancer move the busy pod to a quieter node?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q1" value="0"><span>Yes, automatically.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q1" value="1"><span>No. Load balancers choose among ready pods; only the scheduler places pods, once, and pods never move.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q1" value="2"><span>Only with a LoadBalancer Service.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q1" value="3"><span>Only on GPU nodes.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Fix it on the traffic side (a load-aware balancer) or by adding replicas through the autoscaler.</p>
</details>
</div>

## The cluster: control plane and worker nodes

A cluster is a set of machines (**nodes**) managed as one. Some run the
**control plane**, which stores and acts on what you asked for; the rest
are **worker nodes**, which run your containers.

### The control plane

| Component | Job |
| --- | --- |
| kube-apiserver | The front door. Every read and write, from `kubectl`, controllers and kubelets, goes through it: it authenticates, authorises, validates and runs admission checks, then stores the object. |
| etcd | A consistent key-value store (Raft consensus) holding every object. Only the API server talks to it. Lose etcd without a backup and you lose the cluster's state. |
| kube-scheduler | Watches for pods with no node and binds each one to a node. |
| kube-controller-manager | Runs the control loops: ReplicaSet, Deployment, Node, Job, EndpointSlice and more. |
| cloud-controller-manager | Talks to the cloud: creates load balancers for `LoadBalancer` Services, labels nodes with their zone, removes deleted machines. |

On a managed service (EKS, GKE, AKS and others) the provider runs the
control plane across zones; you see only the API endpoint. You still need
to understand it, because its behaviour explains yours: everything is an
object in the API, and every change happens because a controller noticed a
difference between the object's `spec` (what you want) and its `status`
(what is true).

### Worker nodes

Each worker runs:

- **kubelet**, the node agent. It watches the API for pods bound to its
  node, asks the container runtime to start them, runs their probes, and
  reports their status and the node's health back.
- a **container runtime** that speaks the Container Runtime Interface
  (CRI), usually containerd or CRI-O.
- **networking**: a CNI plugin gives every pod its own IP address, and
  kube-proxy (or an eBPF data plane such as Cilium) makes Service virtual
  IPs work. More on that below.
- for GPU nodes, a **device plugin** (or a DRA driver) that tells kubelet
  how many GPUs the node has.

A node's **allocatable** resources are its capacity minus what is reserved
for the operating system, the kubelet and eviction headroom. The scheduler
places pods against allocatable, not raw capacity.

### What happens on `kubectl apply`

1. `kubectl` sends a Deployment to the API server, which validates it and
   stores it in etcd.
2. The Deployment controller sees a Deployment with no ReplicaSet and
   creates one. The ReplicaSet controller sees zero pods where three are
   wanted and creates three pod objects, with no node yet.
3. The scheduler sees three unbound pods and binds each to a node.
4. Each chosen node's kubelet sees a pod bound to it, pulls the image and
   starts the containers.
5. When a pod's readiness probe passes, the EndpointSlice controller marks
   it ready in its Service's EndpointSlice, and kube-proxy on every node
   starts sending traffic to it.

<figure class="lesson-figure">
{% include figures/week-38/kubectl-apply.svg %}
<figcaption><strong>Figure 2.</strong> Only the API server talks to etcd.</figcaption>
</figure>

No component calls another directly. Each watches the API and acts on what
it sees. That is why Kubernetes heals itself (a missing pod is just another
difference) and also why it is eventually consistent: for a few seconds the
objects and reality disagree.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>After <code>kubectl apply</code> of a Deployment with three replicas, which component creates the three pod objects?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q2" value="0"><span>The scheduler</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q2" value="1"><span>The ReplicaSet controller</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q2" value="2"><span>The kubelet</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q2" value="3"><span>kubectl</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The Deployment controller creates the ReplicaSet; the ReplicaSet controller creates pods; the scheduler only binds them.</p>
</details>
</div>

## Pods

A **pod** is the smallest thing Kubernetes runs: one or more containers
that share a network namespace (one IP address, one `localhost`) and can
share volumes. Usually a pod has one main container; extra containers are
**init containers** (run to completion before the main one starts, for
example to download weights) or **sidecars** (run alongside it, for example
a log shipper or a proxy).

Pods are cattle, not pets. A pod is never repaired or moved: if its node
dies, it is gone, and a controller creates a *new* pod with a new name and
IP somewhere else. That is why you never point anything at a pod's IP and
never run bare pods in production.

### Lifecycle and probes

A pod moves through `Pending` (accepted, not yet running: waiting for a
node, or pulling an image), `Running`, and `Succeeded` or `Failed`.
Within `Running`, three probes tell Kubernetes how the container is doing:

| Probe | Question | On failure |
| --- | --- | --- |
| startup | Has it finished starting? | Keep waiting, up to `failureThreshold x periodSeconds`; then restart. Liveness and readiness wait until it passes. |
| readiness | Can it take traffic now? | Remove the pod from Service endpoints. The container keeps running. |
| liveness | Is it stuck beyond recovery? | Restart the container. |

For a model server these matter more than for a web app. Loading tens of
gigabytes of weights can take minutes, so give it a **startup probe** long
enough to cover that, or liveness will kill it mid-load in a loop. Make
**readiness** mean "can serve a request now": weights loaded, warm-up done,
and optionally "queue not full", so an overloaded replica sheds new traffic
instead of queuing it. Keep **liveness** cheap and narrow: a liveness check
that calls the model will fail under load and restart your busiest pod.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A liveness probe sends a prompt to the model and fails under heavy load. What happens?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q3" value="0"><span>Traffic is shed gracefully.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q3" value="1"><span>Kubernetes restarts your busiest pods, making the overload worse.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q3" value="2"><span>Nothing.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q3" value="3"><span>The pod is moved to another node.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Keep liveness cheap and narrow; use readiness to shed traffic and a long startup probe for weight loading.</p>
</details>
</div>

### Requests, limits and quality of service

Each container states **requests** (what the scheduler reserves for it) and
**limits** (the most it may use).

- **CPU** is compressible. A container over its CPU limit is throttled,
  not killed. Throttling shows up as latency spikes with low average CPU,
  which is why many teams set CPU requests but no CPU limit for
  latency-sensitive services.
- **Memory** is not compressible. A container over its memory limit is
  killed (`OOMKilled`). Setting the memory limit equal to the request means
  a pod is never killed for using what it asked for.
- **GPUs** and other extended resources are whole units, cannot be
  overcommitted, and must have limits equal to requests.

From these, each pod gets a **QoS class**: *Guaranteed* (every container
has requests equal to limits for CPU and memory), *Burstable* (some
requests set) or *BestEffort* (none). When a node runs short of memory,
kubelet evicts BestEffort pods first and Guaranteed pods last.

Requests are a promise to the scheduler, not a measurement. Set them from
observed usage at your target load, not from a guess: too low and nodes
are overpacked and pods get OOMKilled or throttled; too high and you pay
for idle reservations. Since Kubernetes 1.35, a running pod's CPU and
memory can be resized in place without a restart, which makes correcting
them less disruptive.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A container exceeds its CPU limit, another its memory limit. What happens to each?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q4" value="0"><span>Both are killed.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q4" value="1"><span>CPU is throttled; memory is OOMKilled.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q4" value="2"><span>Both are throttled.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q4" value="3"><span>CPU is killed; memory is throttled.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> CPU is compressible and memory is not. Throttling shows as latency spikes with low average CPU.</p>
</details>
</div>

## Replicas: ReplicaSets and Deployments

You almost never create pods directly. You create a controller that keeps
the right number of them.

- A **ReplicaSet** keeps `replicas` copies of a pod template running. Its
  loop is: count the pods matching my selector; if too few, create; if too
  many, delete. That is all.
- A **Deployment** owns ReplicaSets. When you change the pod template (a
  new image, a new setting), it creates a new ReplicaSet and shifts pods
  from the old one to the new one: a **rolling update**. Old ReplicaSets
  are kept (scaled to zero) so `kubectl rollout undo` can go back.

### Rolling updates

Two numbers bound a rollout:

- `maxSurge`: how many pods *above* `replicas` may exist at once.
  Percentages round **up**.
- `maxUnavailable`: how many pods *below* `replicas` may be unready at
  once. Percentages round **down**. Both cannot be zero.

The lab's `rollout` command prints each step. With four replicas and the
defaults (25 % each, so one surge pod and one unavailable pod), the
controller removes one old pod and adds two new ones, then swaps the rest
once those are ready:

| Step | Old | New | New ready | Total | Available |
| --- | --- | --- | --- | --- | --- |
| 0 | 4 | 0 | 0 | 4 | 4 |
| 1 | 3 | 2 | 0 | 5 | 3 |
| 2 | 1 | 4 | 2 | 5 | 3 |
| 3 | 0 | 4 | 4 | 4 | 4 |

<figure class="lesson-figure">
{% include figures/week-38/rollout.svg %}
<figcaption><strong>Figure 3.</strong> Surge adds at most one pod; unavailability removes at most one.</figcaption>
</figure>

For a CPU service, `maxSurge: 25%` and `maxUnavailable: 0` is a safe
default: capacity never drops. For a **GPU** service it can deadlock: the
surge pod needs a free GPU, and if every GPU is busy it stays Pending and
the rollout never moves. Either keep a spare GPU, or use `maxSurge: 0` and
`maxUnavailable: 1` and accept one replica less during the rollout. The
lab's manifests choose the second.

A rollout only checks readiness. It will happily roll out a model that
loads and answers badly. Put quality checks before the rollout (an
evaluation gate, as in Week 32) or use a canary with traffic weights (below)
and watch quality metrics before going further.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A GPU model server uses <code>maxSurge: 25%</code>, <code>maxUnavailable: 0</code>, and every GPU is busy. What happens on rollout?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q5" value="0"><span>It completes normally.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q5" value="1"><span>The surge pod stays Pending for lack of a GPU, and the rollout never moves.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q5" value="2"><span>Old pods are deleted first.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q5" value="3"><span>The scheduler shares a GPU.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Keep a spare GPU, or use maxSurge 0 and maxUnavailable 1 and accept one replica less during the rollout.</p>
</details>
</div>

### The other workload controllers

| Controller | Use it for | GenAI example |
| --- | --- | --- |
| Deployment | Stateless replicas | gateway, retriever, model servers |
| StatefulSet | Stable names and per-pod volumes, ordered start | a vector database, Redis |
| DaemonSet | One pod per node | GPU device plugin, log and metrics agents |
| Job / CronJob | Run to completion, once or on a schedule | batch embedding, nightly evaluation |
| LeaderWorkerSet (add-on) | Groups of pods that start and scale together | one model sharded across several GPU nodes |

## How the scheduler places pods

For each unbound pod the scheduler runs two phases.

**Filter**: drop nodes that cannot run the pod at all.

- The node is cordoned (`unschedulable`) or not ready.
- The node has a **taint** the pod does not **tolerate**. GPU nodes are
  usually tainted (`nvidia.com/gpu=present:NoSchedule`) so ordinary pods
  stay off expensive hardware; GPU pods carry the matching toleration.
- The pod's **nodeSelector** or required **node affinity** does not match
  the node's labels (for example `pool=gpu` or a GPU model).
- The node does not have enough *unreserved* CPU, memory or GPUs for the
  pod's **requests**. Actual usage does not count; a node at 5 % CPU with
  all CPU reserved is full.
- Required **pod anti-affinity** forbids it (for example "no two gateway
  pods on the same node").

**Score**: rank the nodes that are left and bind the pod to the best.

- **LeastAllocated** (the default) prefers emptier nodes, which spreads
  pods and leaves headroom. **MostAllocated** prefers fuller nodes, which
  packs pods so the cluster autoscaler can remove empty nodes. Spread for
  latency and resilience, pack for cost.
- **Topology spread constraints** prefer (or require) an even count of an
  app's pods across zones or nodes, so one zone failure does not take most
  replicas with it.
- **Preferred** affinities and image locality add smaller nudges.

<figure class="lesson-figure">
{% include figures/week-38/scheduler.svg %}
<figcaption><strong>Figure 4.</strong> Filters use reserved requests, not actual usage.</figcaption>
</figure>

If no node passes the filters, the pod stays **Pending** with an event
that explains why. The lab reproduces the format:

```text
0/5 nodes are available: 2 Insufficient nvidia.com/gpu,
3 node(s) didn't match Pod's node affinity/selector.
```

Read it as a census: two nodes are the right kind but have no free GPU;
three are the wrong kind. The fix is a new GPU node (the cluster autoscaler
does that), not a change to the pod. Compare `had untolerated taint`
(missing toleration), `Insufficient memory` (requests too high or nodes too
small) and `didn't match pod anti-affinity rules` (more replicas than
allowed nodes).

**Priority and preemption.** Pods can have a PriorityClass. When a
high-priority pod cannot be placed, the scheduler may evict lower-priority
pods to make room. Teams use this for "placeholder" pods that hold spare
capacity: real pods preempt them instantly, and the placeholders go
Pending, which makes the cluster autoscaler add a node in the background.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A node shows 5% CPU usage, but the scheduler says <code>Insufficient cpu</code>. Why?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q6" value="0"><span>The metrics are stale.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q6" value="1"><span>Scheduling counts reserved requests, not actual usage; the node’s CPU is fully requested.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q6" value="2"><span>The node is cordoned.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q6" value="3"><span>The pod has no toleration.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Requests are a promise to the scheduler. Set them from observed usage at target load.</p>
</details>
</div>

### GPUs

A GPU is exposed to Kubernetes as an extended resource (`nvidia.com/gpu`)
by a device plugin, usually installed by a vendor operator. A pod asks for
whole GPUs, and the scheduler counts them like any other resource. Three
refinements matter for GenAI:

- **Sharing.** A small model does not need a whole GPU. Hardware
  partitioning (for example NVIDIA MIG) exposes isolated slices as separate
  resources; time-slicing lets pods share a GPU without isolation.
- **Dynamic Resource Allocation (DRA)**, stable since Kubernetes 1.34, lets
  a pod claim devices by attributes (model, memory, interconnect) through
  ResourceClaims instead of a plain count.
- **Gang scheduling.** A model sharded across four nodes is useless until
  all four pods are placed. Placing one pod at a time can strand GPUs on
  half-started groups. LeaderWorkerSet and the workload-aware scheduling
  work in recent releases (its core reached beta in 1.38) address this;
  until then, queueing systems such as Kueue are common.

## Services: how traffic reaches pods

Pod IPs change every time a pod is replaced. A **Service** gives a stable
name and address to "whichever pods currently carry these labels".

### Selectors, EndpointSlices and readiness

A Service has a label selector, such as
`app.kubernetes.io/name: retriever`. The EndpointSlice controller keeps a
list of the matching pods' IPs and ports and marks each one ready or not
ready from its readiness probe. Only ready endpoints get new traffic.

This is the link between the pod lifecycle and traffic. A pod that is
starting, loading weights or failing readiness simply drops out of the
list; when it passes again it is back in. If a Service has no endpoints,
check the selector first: a typo in one label means the Service selects
nothing, and nothing errors.

### ClusterIP and kube-proxy

The default Service type, **ClusterIP**, gets a virtual IP that exists only
inside the cluster, plus a DNS name such as
`retriever.asktutor.svc.cluster.local`. No process listens on that IP.
Instead, kube-proxy on every node programs the kernel (iptables or
nftables rules) so that a new connection to the virtual IP is rewritten to
one ready endpoint. The nftables mode is stable since Kubernetes 1.33 and
scales better than iptables in large clusters; the IPVS mode was deprecated
in 1.35 and its removal has been scheduled. eBPF data planes such as Cilium
can replace kube-proxy entirely.

Two consequences matter for LLM services:

1. **Balancing is per connection, not per request.** The choice is made
   once, when the TCP connection opens. A client that keeps one HTTP/2 or
   gRPC connection open sends every request to the same pod. A few busy
   clients with long-lived connections can overload one replica while
   others idle. The lab's `l4-connection` policy shows how bad this gets.
2. **The choice is blind to load.** In iptables and nftables modes the
   endpoint is chosen at random. It does not know that one replica has
   eight long generations in flight and another has none.

Both are reasons to put a layer-7 proxy (a gateway or a mesh) in front of
model servers, as the next sections explain.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>One gRPC client keeps a single HTTP/2 connection to a ClusterIP Service. Where do its requests go?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q7" value="0"><span>Spread evenly across pods.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q7" value="1"><span>All to the same pod, because kube-proxy balances per connection.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q7" value="2"><span>To the least-loaded pod.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q7" value="3"><span>To the nearest zone.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Layer-4 balancing picks once per connection, at random. Use a layer-7 proxy or client-side balancing.</p>
</details>
</div>

### DNS and headless Services

Inside the cluster, CoreDNS resolves a Service name to its ClusterIP. A
**headless** Service (`clusterIP: None`) has no virtual IP: DNS returns
every ready pod IP instead. Use it when the client should choose the pod
itself (client-side balancing in gRPC) or when each pod has an identity, as
in a StatefulSet (`vectordb-0.vectordb.asktutor.svc`).

### NodePort and LoadBalancer

To reach a Service from outside:

- **NodePort** opens the same port (by default in 30000-32767) on every
  node; traffic to any node's IP on that port is forwarded to a ready
  endpoint, wherever it runs.
- **LoadBalancer** builds on NodePort: the cloud-controller-manager asks
  the cloud for an external load balancer whose targets are the nodes (or,
  on clouds that support it, the pod IPs directly) and puts its address in
  the Service's status.

When a load balancer sends traffic to nodes, **externalTrafficPolicy**
decides what each node does with it:

- **Cluster** (the default): the node forwards to any ready endpoint in
  the cluster, often on another node. Load is even across pods, but many
  requests take a second hop and the pod sees the node's IP instead of the
  client's.
- **Local**: the node only uses endpoints on itself. The client IP is
  preserved and there is no second hop. Nodes without a local endpoint fail
  the load balancer's health check and get no traffic. But the load
  balancer splits by *node*, not by pod, so uneven placement means uneven
  load.

The lab's `services` command shows the trade-off exactly. With four gateway
pods on three nodes (two on `cpu-a1`):

| Policy | Load balancer targets | Share per pod | Crosses nodes | Client IP |
| --- | --- | --- | --- | --- |
| Cluster | all 5 nodes | 1/4 each | 4/5 of traffic | lost |
| Local | 3 nodes with a gateway pod | 1/6, 1/6, 1/3, 1/3 | none | kept |

<figure class="lesson-figure">
{% include figures/week-38/traffic-policy.svg %}
<figcaption><strong>Figure 5.</strong> Shares from the lab’s <code>services</code> command; the load balancer splits by node under Local.</figcaption>
</figure>

With `Local`, spread pods evenly across nodes (topology spread or
anti-affinity), or use a load balancer that targets pod IPs directly.

### Keeping traffic in the zone

Cross-zone traffic costs money on most clouds and adds latency.
`trafficDistribution: PreferSameZone` on a Service (stable since 1.35;
`PreferClose` is its older name) tells kube-proxy to prefer ready endpoints
in the client's zone and fall back to all endpoints only when the zone has
none. `PreferSameNode` goes further. It is a preference, not balancing: if
one zone has one replica and most of the clients, that replica gets most of
the load. Spread replicas with the traffic.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You need the client’s IP address in the gateway pods’ logs. Which setting keeps it?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q8" value="0"><span><code>externalTrafficPolicy: Cluster</code></span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q8" value="1"><span><code>externalTrafficPolicy: Local</code>, with pods spread evenly across nodes</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q8" value="2"><span>A headless Service</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q8" value="3"><span><code>trafficDistribution: PreferSameZone</code></span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Local avoids the second hop and the source rewrite, but the load balancer splits by node, not by pod.</p>
</details>
</div>

### Ingress and the Gateway API

Layer-4 Services cannot route by URL, host or header, terminate TLS, or
split traffic by percentage. For that you need a layer-7 entry point.

**Ingress** was the original API for this: host and path rules, served by
an ingress controller. It still works but is frozen, and the widely used
community Ingress NGINX controller was retired in March 2026. New work
should use the **Gateway API**, which splits responsibilities:

- a **GatewayClass** (which implementation: a cloud L7 load balancer,
  Envoy, a mesh), owned by the platform team;
- a **Gateway** (listeners: hostnames, ports, TLS), owned by the cluster
  operator;
- **HTTPRoute** and **GRPCRoute** (match host, path, headers; choose
  backends; set weights), owned by application teams.

The lab's HTTPRoute model sends 90 % of `/v1/answer` to the stable gateway
and 10 % to a canary, sends requests with `x-canary: always` to the canary,
and matches `PathPrefix` by whole path segments (`/v1/search` matches
`/v1/search/x` but not `/v1/searching`). A route is how you canary a new
model version: start with a small weight, compare quality and latency, and
shift the weight.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>How do you send 10% of <code>/v1/answer</code> traffic to a new model version?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q9" value="0"><span>Scale the canary Deployment to 10% of pods behind the same Service.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q9" value="1"><span>An HTTPRoute with weighted backends: 90 to stable, 10 to canary.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q9" value="2"><span>A NodePort.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q9" value="3"><span>A PodDisruptionBudget.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Layer-4 Services cannot split by percentage; the Gateway API route can, and you then shift the weight as quality holds.</p>
</details>
</div>

## Load balancers in depth

"Load balancer" covers several different things. Classify them on three
axes.

### Layer 4 or layer 7

| | Layer 4 (transport) | Layer 7 (application) |
| --- | --- | --- |
| Sees | IP addresses, ports, TCP/UDP connections | HTTP methods, paths, headers, cookies, gRPC methods |
| Balances | connections | requests |
| Can do | very high throughput, any protocol, client IP pass-through | TLS termination, routing by path or header, retries, weights, rate limits, auth |
| Cannot do | route by URL, rebalance requests within a connection | carry non-HTTP protocols (usually), match L4 throughput per cost |
| Kubernetes examples | kube-proxy, `LoadBalancer` Service on a network load balancer | Gateway API implementations, ingress controllers, service meshes |

### Where it sits

- **External** (internet-facing) or **internal** (private network only).
  Clouds select this with Service annotations or the GatewayClass.
- **Regional** (one region's zones) or **global** (anycast, sends users to
  the nearest healthy region).
- **North-south** (into the cluster) or **east-west** (between services
  inside it). East-west traffic is balanced by kube-proxy, or by a service
  mesh (sidecar proxies or a node-level proxy) when you need request-level
  balancing, retries and mutual TLS between services.
- **Client-side**: the client gets every endpoint (a headless Service) and
  balances itself, common with gRPC.

### Algorithms

| Algorithm | How it picks | Good for | Weakness |
| --- | --- | --- | --- |
| Round robin | next in turn | uniform, short requests | ignores load and request size |
| Weighted round robin | in turn, more often for bigger weights | mixed instance sizes, canaries | static weights |
| Random | uniformly | simplicity, no shared state | variance on small fleets |
| Least connections / least requests | fewest in flight | variable request length | needs fresh load data; many balancers each see only their own share |
| Power of two choices | sample two, take the less loaded | near least-request with little coordination | slightly worse than full least-request on small fleets |
| Hashing (ring, Maglev) | hash of a key (client IP, session, prompt prefix) | stickiness, cache affinity | hot keys overload one backend; blind to load |
| Latency-aware (EWMA) | lowest recent response time | heterogeneous backends | can herd onto one backend after a quiet spell |

**Consistent hashing** matters when stickiness matters. With plain
`hash(key) % N`, adding a fifth replica to four moves about 80 % of keys
(the lab measures 81 %); a hash ring with virtual nodes moves about a fifth
(the lab measures 19 %), so most sessions keep their cache.

### Why LLM traffic breaks naive balancing

Web requests take milliseconds and look alike. LLM requests take from a
fraction of a second to a minute, depending on how many tokens are
generated, and each replica can only batch so many at once. Three effects
follow:

1. **Request length varies by 20x or more**, so counting requests (round
   robin) is not counting work. A replica that drew three long generations
   queues the next request while its neighbour idles.
2. **Connections are long-lived** (streaming responses, HTTP/2), so
   layer-4 balancing locks clients to replicas.
3. **Prefix caches reward affinity.** A replica that has already processed
   a long system prompt and document for a session can skip most of the
   prefill if the next request goes to it. Pure affinity, though, sends a
   hot session's traffic to one replica.

The lab's `balance` command runs 3,000 seeded requests (4,000-token
prompts, outputs from 40 to 900 tokens) against four replicas with four
batch slots and a small prefix cache, and scores time to first token:

| Policy | p50 TTFT | p95 TTFT | Busiest replica | Prefix-cache hits |
| --- | --- | --- | --- | --- |
| l4-connection | 1.0 s | 208 s | 42 % | 98 % |
| round-robin | 0.6 s | 9.9 s | 25 % | 60 % |
| random | 0.6 s | 13.0 s | 26 % | 59 % |
| least-request | 0.28 s | 2.4 s | 29 % | 60 % |
| power-of-two | 0.6 s | 3.0 s | 26 % | 61 % |
| session-hash | 5.4 s | 249 s | 42 % | 98 % |
| cache-aware | 0.06 s | 2.4 s | 27 % | 76 % |

<figure class="lesson-figure">
{% include figures/week-38/balancing.svg %}
<figcaption><strong>Figure 6.</strong> Pinning overloads a replica whatever the cache; load-aware choices fix the tail; cache-aware keeps both.</figcaption>
</figure>

Read it in three lines. Pinning by connection or by session overloads one
replica so badly its queue never drains, whatever the cache hit rate.
Load-aware choices (least-request, power of two) fix the tail. Combining
affinity with a load check (cache-aware: go to the session's replica unless
it is busier than the least-loaded one) keeps the tail and wins back most
of the cache.

This is the idea behind **inference-aware gateways**. The Gateway API
Inference Extension adds an InferencePool (a set of model-server pods) and
an endpoint picker that a compatible gateway consults per request; it can
use each server's queue length, KV-cache use, loaded LoRA adapters and
prefix-cache state to choose. Serving frameworks expose these as metrics;
the gateway does the choosing.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Sessions are pinned with <code>hash(key) % N</code>. You go from four replicas to five. About how many sessions move?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q10" value="0"><span>About 20%</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q10" value="1"><span>About 50%</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q10" value="2"><span>About 80%</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q10" value="3"><span>None</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Modulo hashing remaps most keys (the lab measures 81%). A hash ring with virtual nodes moves about a fifth.</p>
</details>
</div>

## Autoscaling

Three autoscalers act on different things.

### Horizontal Pod Autoscaler

The HPA changes a workload's replica count from a metric:

```text
desired = ceil(current_replicas x current_metric / target_metric)
```

It skips changes when the ratio is within a tolerance (10 % by default),
stays within `minReplicas` and `maxReplicas`, checks every 15 seconds by
default, and for scale-down uses the highest recommendation over a
**stabilisation window** (300 seconds by default) so a short dip does not
remove warm pods. Metrics can be:

- `Resource`: CPU or memory utilisation as a percentage of requests;
- `Pods`: a per-pod custom metric such as in-flight requests or queue
  length, served by a metrics adapter (Prometheus Adapter, KEDA, a cloud
  adapter);
- `Object` and `External`: a metric of another object or system, such as
  the depth of a message queue.

When an HPA manages a Deployment, remove `spec.replicas` from the
Deployment's manifest. Otherwise every `kubectl apply` resets the count to
the file's number. The lab's lint rule `replicas-with-hpa` catches it.

**Pick the signal that saturates first.** For a GPU model server that is
the GPU, and the GPU's queue, not CPU. The lab models a server whose CPU
use only reaches about 24 % at full load: an HPA targeting 70 % CPU never
fires. Scale on in-flight requests or queue length per pod, with a target
below the point where latency breaks.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Four llm pods average 9 in-flight requests each; the HPA target is 6. What does it ask for?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q11" value="0"><span>4 replicas</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q11" value="1"><span>5 replicas</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q11" value="2"><span>6 replicas</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q11" value="3"><span>9 replicas</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> ceil(4 × 9 / 6) = 6. The 10% tolerance does not apply, because the ratio is 1.5.</p>
</details>
</div>

### Vertical scaling

The Vertical Pod Autoscaler recommends (or applies) better requests from
observed usage. With in-place resize (stable since 1.35) changes no longer
need a restart for CPU and memory. Do not let a VPA and an HPA act on the
same metric.

### Cluster autoscaling

The HPA only creates pods. If they are Pending because no node fits, a
**cluster autoscaler** (the Kubernetes Cluster Autoscaler, or Karpenter)
adds nodes, and later removes nodes that have been underused for a while
(ten minutes by default in Cluster Autoscaler).

### The cold-start chain

For a GPU model server, a scale-up is a chain of waits:

<figure class="lesson-figure">
{% include figures/week-38/cold-start.svg %}
<figcaption><strong>Figure 7.</strong> A reactive HPA cannot beat a seven-minute cold start on a five-minute ramp; a scheduled floor can.</figcaption>
</figure>

The lab's `autoscale` command runs AskTutor through an exam-night spike:
in-flight demand goes from 8 to 40 between minutes 10 and 15 and stays
there for a quarter of an hour. A node takes 5 minutes to join and a pod
2.5 minutes to load:

| Variant | SLO breach | Peak GPU nodes | GPU node-hours |
| --- | --- | --- | --- |
| HPA on CPU | 21 min (never scales) | 2 | 1.50 |
| HPA on in-flight requests | 8.75 min | 6 | 3.68 |
| plus two warm spare nodes | 7.0 min | 8 | 4.89 |
| plus a scheduled floor of 5 pods | 0 min | 6 | 4.17 |
| fixed fleet of 6 | 0 min | 6 | 4.50 |

The reactive HPA cannot beat a seven-minute cold start on a five-minute
ramp. Spare nodes help a little (they skip the node boot, not the weight
load). A predictable peak, such as exam evenings or a product launch, is
best met with a **scheduled floor**: raise `minReplicas` before the peak
(a CronJob that patches the HPA, or KEDA's cron scaler) and let the HPA
handle the surprises on top. To shorten the chain itself: keep images and
weights on node-local disk or a fast cache, pre-pull images onto new nodes,
and use smaller or quantised models for burst capacity.

Scale-to-zero (KEDA, Knative) saves money for rarely used models, at the
price of a full cold start on the first request. Use it for internal tools
and batch, not for user-facing chat.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Exam evenings are a predictable peak. What closes the SLO gap at the lowest cost in the lab?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q12" value="0"><span>HPA on CPU.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q12" value="1"><span>A scheduled floor of replicas before the peak, with the HPA on in-flight requests on top.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q12" value="2"><span>Two warm spare nodes only.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q12" value="3"><span>Scale to zero.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The floor gives 0 minutes of breach with fewer GPU node-hours than a fixed fleet; spares skip the node boot but not the weight load.</p>
</details>
</div>

## Disruptions and failure

Pods disappear for two kinds of reasons.

- **Involuntary**: a node crashes or loses its network. The node
  controller marks it NotReady; after a toleration period (five minutes by
  default) its pods are evicted and controllers replace them. The lab's
  `failover` command shows the replacement events.
- **Voluntary**: an operator drains a node for an upgrade, or the cluster
  autoscaler removes one. A drain cordons the node and evicts pods through
  the Eviction API, which respects **PodDisruptionBudgets**.

A PDB says how many of an app's pods must stay available
(`minAvailable`) or may be down (`maxUnavailable`) during voluntary
disruptions. Two traps:

- A PDB that allows no evictions at the normal replica count
  (`minAvailable` equal to replicas, or `maxUnavailable: 0`) blocks every
  drain and every node upgrade. The lab's lint flags it.
- A PDB cannot create capacity. The lab's `drain` command drains one GPU
  node: the eviction is allowed, but the replacement pod is Pending because
  the only other GPU is in use. Draining the second GPU node is then
  blocked by the budget. Before draining a GPU pool, add a spare GPU node.

**Graceful termination** matters for streaming responses. On deletion a
pod is removed from endpoints and its containers get SIGTERM, then SIGKILL
after `terminationGracePeriodSeconds` (30 by default). A model server
should stop accepting new requests, finish (or cleanly end) the streams in
flight, then exit; give it a grace period longer than your longest
expected generation, or clients see cut-off answers during every rollout.

Spread replicas across zones and set budgets so one zone outage or one
node upgrade never removes most of a service.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A PodDisruptionBudget sets <code>minAvailable</code> equal to the replica count. What happens on a node upgrade?</legend>
<label class="lesson-check-option"><input type="radio" name="w38-q13" value="0"><span>Pods are evicted one at a time.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w38-q13" value="1"><span>Every drain is blocked, because no eviction is allowed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q13" value="2"><span>The PDB creates spare capacity.</span></label>
<label class="lesson-check-option"><input type="radio" name="w38-q13" value="3"><span>Only GPU nodes are affected.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Allow at least one disruption, and add spare GPU capacity before draining a GPU pool: a PDB cannot create capacity.</p>
</details>
</div>

## Configuration and security in brief

- **Namespaces** group objects and scope names, quotas and access.
- **ConfigMaps** hold settings; **Secrets** hold credentials (base64, not
  encrypted, unless you enable encryption at rest or use an external
  secrets manager).
- **RBAC** grants API permissions to people and service accounts; give
  each workload its own service account with the least it needs.
- **NetworkPolicies** restrict which pods may talk to which; for example,
  only the gateway may call the model server.
- **ResourceQuotas** and **LimitRanges** stop one team's namespace from
  taking the cluster's GPUs.

[Week 31]({{ '/weeks/week-31/' | relative_url }}) covers threat modelling;
the same thinking applies to who can change these objects.

## Run the lab

```shell
python -m labs.week_38.demo schedule
python -m labs.week_38.demo failover
python -m labs.week_38.demo drain
python -m labs.week_38.demo rollout
python -m labs.week_38.demo services
python -m labs.week_38.demo balance
python -m labs.week_38.demo autoscale
python -m labs.week_38.demo lint
python -m pytest tests/test_week38_kubernetes.py -q
```

What to look for:

- `schedule` places three gateways (one per zone), two retrievers and two
  llm pods (one per GPU node), then shows why a third llm pod is Pending.
  Without zone spreading, LeastAllocated spreads six gateways two per node
  and MostAllocated packs all six onto one node.
- `failover` kills `cpu-a1`; its gateway and retriever are recreated on
  `cpu-c1`, the least-allocated node that fits.
- `services` shows the `Cluster` versus `Local` shares above, which
  retriever endpoints each zone prefers, and roughly 91/9 for a 90/10
  canary route over 1,000 request ids.
- `lint` passes the rendered manifests and then breaks them twelve ways:
  a selector that matches nothing, `replicas` next to an HPA, missing
  requests, no readiness probe, `:latest`, a GPU without a limit or a
  toleration, a Service with no pods, a wrong target port, an HPA on a
  missing Deployment, inverted HPA bounds, and a PDB that blocks drains.

Then, if you have Docker, follow the kind walkthrough in
`labs/week_38/README.md`. The most instructive two minutes are the
per-connection test: thirty separate `curl` calls spread across pods; ten
requests on one kept-alive connection all reach the same pod.

## Evaluate and decide

Write down three decisions for AskTutor, with the lab output that supports
each:

1. **Entry and balancing.** A Gateway API HTTPRoute in front of the
   gateway pods, and a request-level, load-aware balancer (least-request,
   or an inference-aware picker) in front of the model servers, because
   per-connection balancing and pure affinity both overload a replica.
2. **Autoscaling.** An HPA on in-flight requests per llm pod (target 6,
   capacity 8), a scheduled floor for known peaks, and a cluster
   autoscaler with one spare GPU node, because CPU never moves and a cold
   start takes longer than a ramp.
3. **Disruption.** `maxSurge: 0, maxUnavailable: 1` for GPU rollouts, a
   PDB of `maxUnavailable: 1`, and a spare GPU before draining, because
   otherwise rollouts deadlock and drains stall.

For each, also write the cost: the floor and the spare node are paid for
even when idle; that is the price of the SLO.

## Know what this lab proves

It proves the logic: how filters and scores choose nodes, how reconcile
loops replace pods, how surge and unavailability bound a rollout, how
readiness, `externalTrafficPolicy` and `trafficDistribution` change who
receives traffic, how balancing policies behave on LLM-shaped workloads,
and how the HPA formula and cold starts interact. Every number comes from a
deterministic model under test.

It does not prove how a real cluster performs. The scheduler is a
simplified subset (the real one has many more plugins and breaks ties at
random), node failure skips the five-minute wait, and the workloads and
timings are illustrative. The rendered manifests validate against the
Kubernetes 1.35 and Gateway API schemas, but they need a GatewayClass and a
custom-metrics adapter that the lab does not install. The kind walkthrough
was not run end to end in the build environment, which cannot start nested
containers. Your own cluster's output is the evidence that counts.

## Interview answer

"A user's request to our LLM feature is slow. Walk me through how it gets
to a model server on Kubernetes, and where you would look."

> DNS sends the user to a cloud load balancer created by our Gateway. It
> terminates TLS and matches an HTTPRoute by host and path, which picks
> the gateway Service's backends, possibly with a canary weight. The
> gateway pod calls the retriever and the model server through their
> Services; inside the cluster that's a ClusterIP, which kube-proxy maps to
> one ready endpoint per connection, or a layer-7 proxy if we've added
> one. Only pods that pass readiness are in the EndpointSlice. The model
> server queues the request into its batch, prefills and streams tokens.
> Where pods run was decided earlier by the scheduler from their requests,
> taints and spread rules; the load balancer doesn't move them. For
> slowness, I'd check time to first token by replica: if one replica's
> queue is long and others are idle, it's balancing (long-lived
> connections or affinity), and I'd move to least-request or an
> inference-aware picker. If all queues are long, it's capacity: is the
> HPA scaling on in-flight requests, are new pods Pending for GPUs, how
> long is our cold start, and do we need a floor for this peak? I'd also
> rule out throttling from CPU limits and pods restarting from a liveness
> probe that fails under load.

Follow-ups to prepare: what the scheduler does when no node fits (Pending,
event, cluster autoscaler); `Cluster` versus `Local`
(even load and an extra hop versus client IP and node-weighted load); why
an HPA on CPU fails for GPU servers; how you would roll out a new model
safely (canary weights, an evaluation gate, a GPU-safe rollout strategy);
and why a PDB can block a node upgrade.

## Independent exercises

1. Add a third GPU node in `cluster.toml` and re-run `schedule` and
   `drain`. Explain what changes and why.
2. Give the gateway `one_per_node = true` and scale it to five with
   `Cluster(config, {"gateway": 5})`. Read the Pending message and suggest
   two fixes with their trade-offs.
3. Add a weighted least-request policy for a fleet where one replica has
   twice the slots. Show that plain least-request underuses the big one.
4. Change the spike in `autoscale.py` to a slow ramp over 30 minutes. Does
   the reactive HPA still breach? Find the longest cold start it can absorb.
5. Add a lint rule that warns when an HPA's `maxReplicas` needs more GPUs
   than the GPU node pool can have, with a mutation and a test.
6. On kind, watch the `whoami` EndpointSlice while you delete one pod.
   Record how long the old address stays listed, how long until the
   replacement is ready, and what a client sees in between.

## Finish with evidence

Keep these in your portfolio:

- a diagram of the control plane, worker nodes and the path of
  `kubectl apply`;
- the `schedule` output and the Pending message decoded in your own words;
- the rollout table for your own service's surge and unavailable values;
- the `services` traffic shares and your `externalTrafficPolicy` choice;
- the `balance` comparison and the policy you would deploy, with reasons;
- the `autoscale` comparison and a capacity plan with its cost;
- your kind output for the per-connection test and a blocked drain.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>The scheduler places pods once from requests and rules; Services and load balancers send traffic to ready pods.</li>
<li>Controllers reconcile spec with status through the API server; nothing calls anything directly.</li>
<li>Give model servers a long startup probe, a meaningful readiness probe and a cheap liveness probe; set requests from measurements.</li>
<li>Bound rollouts with surge and unavailability; GPU rollouts need a spare GPU or maxSurge 0.</li>
<li>Balance LLM traffic per request and by load, with cache affinity as a preference; layer 4 pins connections.</li>
<li>Autoscale on queue or in-flight requests, add a scheduled floor for known peaks, and drain with budgets and spare capacity.</li>
</ul>
</div>

## Sources and further reading

- Kubernetes documentation: [Cluster architecture](https://kubernetes.io/docs/concepts/architecture/), [Pods](https://kubernetes.io/docs/concepts/workloads/pods/), [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/).
- Kubernetes documentation: [Kubernetes scheduler](https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/), [Taints and tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/), [Pod topology spread constraints](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/).
- Kubernetes documentation: [Resource management for pods and containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/), [Liveness, readiness and startup probes](https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/).
- Kubernetes documentation: [Service](https://kubernetes.io/docs/concepts/services-networking/service/), [Virtual IPs and service proxies](https://kubernetes.io/docs/reference/networking/virtual-ips/), [Gateway API](https://kubernetes.io/docs/concepts/services-networking/gateway/).
- Kubernetes documentation: [Horizontal Pod Autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/), [Disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/).
- Kubernetes blog: [Ingress NGINX retirement: what you need to know](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/) and [Introducing the Gateway API Inference Extension](https://kubernetes.io/blog/2025/06/05/introducing-gateway-api-inference-extension/).
- Kubernetes blog: [In-place pod resize graduates to stable](https://kubernetes.io/blog/2025/12/19/kubernetes-v1-35-in-place-pod-resize-ga/) and [Scheduling the removal of the kube-proxy IPVS backend](https://kubernetes.io/blog/2026/11/16/ipvs-removal/).
- [Gateway API Inference Extension](https://gateway-api-inference-extension.sigs.k8s.io/) documentation.
- Mitzenmacher, [The Power of Two Choices in Randomized Load Balancing](https://www.eecs.harvard.edu/~michaelm/postscripts/tpds2001.pdf).
- Eisenbud et al., [Maglev: A Fast and Reliable Software Network Load Balancer](https://research.google/pubs/maglev-a-fast-and-reliable-software-network-load-balancer/).
- [kind](https://kind.sigs.k8s.io/), [Karpenter](https://karpenter.sh/), [KEDA](https://keda.sh/) and [LeaderWorkerSet](https://github.com/kubernetes-sigs/lws).
