---
layout: week
week: 38
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-20
estimated_hours: 10
permalink: /weeks/week-38/beginner/
title: "Run an AI app on many computers: Kubernetes step by step"
description: Learn what a Kubernetes cluster is, what worker nodes and pods are, how replicas keep an app running, how Kubernetes decides which computer runs each pod, and how load balancers share requests between pods. Run a small simulated cluster and, if you like, a real one on your laptop.
summary: Kubernetes keeps the number of copies of your app you asked for running on a group of computers. One part decides which computer each copy runs on. Another part shares incoming requests between the copies that are ready. They are separate jobs, and knowing which is which explains most surprises.
kicker_primary: Beginner path
kicker_secondary: Clusters, nodes, pods, replicas and load balancers
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-38/
---

## Before you start

This route is for someone who has built an AI app that runs on one
computer, perhaps in a container, and wonders how companies run it on many
computers at once. You should be able to run Python commands and read a
short YAML or JSON file. You do not need a cloud account or a GPU.

If *container* is new, the idea is enough for now: a container is your app
packed together with everything it needs, so it runs the same way on any
computer. When you are comfortable with this page, the
[production version]({{ '/weeks/week-38/' | relative_url }}) goes deeper,
and the [Week 38 assessment]({{ '/assessments/week-38/' | relative_url }})
checks your understanding.

The lab runs AskTutor, a homework-help assistant for a made-up company
called Harbourlight Tutors. It has three parts:

- a **gateway** that receives questions from students;
- a **retriever** that finds the right pages of the course notes;
- an **llm** server that writes the answer on a GPU.

Everything in the lab is fictional.

## The big idea: you describe, Kubernetes keeps it true

Without Kubernetes, you log in to computers and start programs. If a
computer dies at 3 a.m., your app is down until someone wakes up.

With Kubernetes, you write down what you want, for example "three copies
of the gateway, each with half a CPU", and Kubernetes keeps checking that
reality matches. If a copy disappears, it starts a new one. If you change
the version, it swaps copies over gradually. You describe the *desired
state*; Kubernetes works to make it true, over and over.

## The cluster: a team of computers

A **cluster** is a group of computers that Kubernetes manages as one.
Each computer is a **node**. There are two kinds of job:

- The **control plane** is the manager. It stores what you asked for,
  decides where things run and notices when something breaks. On cloud
  services it is run for you.
- **Worker nodes** do the work: they run your app. Each worker has a small
  agent called the **kubelet** that starts your containers and reports how
  they are doing.

The AskTutor cluster has five workers: three ordinary ones (in three
different data-centre buildings, called **zones**) and two expensive ones
with a GPU each.

## Pods: the thing that runs

A **pod** is one running copy of your app. Usually it is one container,
with its own address on the cluster's network.

Pods are disposable. If the node a pod is on breaks, that pod is gone for
good. Kubernetes does not repair it; it makes a *new* pod with a new name
somewhere else. So you never rely on one particular pod.

Each pod says how much it needs:

- a **request**: "please reserve this much CPU and memory for me";
- a **limit**: "never let me use more than this".

If a pod uses more memory than its limit it is stopped and restarted. If it
uses more CPU than its limit it is slowed down.

Pods also answer three health questions, called **probes**:

- *startup*: "have I finished starting?" (an AI model can take minutes to
  load);
- *readiness*: "can I take requests right now?";
- *liveness*: "am I stuck and in need of a restart?".

## Replicas: keeping copies running

You rarely create pods by hand. You create a **Deployment** that says "keep
three replicas (copies) of this pod". Behind it, a **ReplicaSet** keeps
counting:

```text
want 3, have 2  ->  create 1
want 3, have 4  ->  delete 1
want 3, have 3  ->  do nothing
```

That simple loop is why Kubernetes heals itself.

When you release a new version, the Deployment does a **rolling update**:
it adds some new pods, waits for them to be ready, removes some old ones,
and repeats, so the app never fully goes down. Two settings control how
fast: `maxSurge` (how many extra pods it may add) and `maxUnavailable` (how
many may be missing at once).

## Where does each pod run? The scheduler

When a new pod appears, the **scheduler** picks a node for it in two
steps.

1. **Rule out** nodes that cannot take it: not enough free CPU, memory or
   GPU left to reserve; the node is marked "GPU only" and the pod is not a
   GPU pod; the pod asked for a GPU node and this is not one.
2. **Rank** the rest and pick the best: by default the emptiest node, and
   preferably a zone that does not already have a copy, so one building
   losing power does not take every copy.

If no node is left after step 1, the pod waits as **Pending** and
Kubernetes tells you why:

```text
0/5 nodes are available: 2 Insufficient nvidia.com/gpu,
3 node(s) didn't match Pod's node affinity/selector.
```

In plain words: two nodes are the right kind but their GPUs are taken, and
three nodes are the wrong kind. The fix is another GPU node.

**Important:** the scheduler decides where a pod lives using what it
*asked for*, not how busy it is or how much traffic it gets. A pod does not
move because it is busy.

## How requests reach pods: Services

Pods come and go, and their addresses change. A **Service** gives a group
of pods one stable name, for example `retriever`. Other parts of the app
just call `retriever`, and the Service sends each connection to one of the
pods that are **ready**. A pod that is still loading, or failing its
readiness check, is left out until it is ready.

There are a few kinds of Service:

| Kind | Who can reach it | Plain meaning |
| --- | --- | --- |
| ClusterIP | only things inside the cluster | an internal phone number |
| NodePort | anyone who can reach a node, on a fixed port | every node answers on the same port |
| LoadBalancer | the internet (or your private network) | the cloud builds a load balancer in front |
| Headless | inside the cluster | gives you the list of pods instead of one number |

To route by web address (for example `/answer` to one service and
`/search` to another), you add a **Gateway** with **routes** on top.

## Load balancers: sharing the work

A **load balancer** decides which copy gets each piece of work. There are
two main kinds:

- **Layer 4** load balancers see connections, not web requests. They are
  very fast, but once a connection is open, everything on it goes to the
  same copy.
- **Layer 7** load balancers understand web requests. They can look at the
  web address and headers, and choose a copy for *each* request.

And there are different ways to choose:

| Way | How it chooses |
| --- | --- |
| Round robin | take turns: 1, 2, 3, 1, 2, 3 |
| Random | pick any copy |
| Least requests | pick the copy with the fewest requests in progress |
| Power of two | look at two random copies, pick the less busy one |
| Hashing | the same user always goes to the same copy |

For ordinary websites, round robin is fine because every request is quick.
AI answers are different: one answer takes half a second, another takes
twenty. Taking turns can give one copy three long answers in a row while
another sits idle. Choosing the least busy copy works much better. The lab
measures this.

## Autoscaling: more copies when it is busy

The **Horizontal Pod Autoscaler** watches a number, such as "requests in
progress per copy", and adds or removes copies to keep it near a target.
If each copy should have about 6 requests and there are 2 copies with 9
each, it asks for 3 copies.

Two lessons from the lab:

1. **Watch the right number.** An AI server is busy on its GPU, not its
   CPU. If you scale on CPU, it never scales.
2. **New copies are slow to arrive.** A new GPU computer can take five
   minutes to start, and the model a few more to load. If you know a busy
   time is coming (an exam evening), add copies *before* it starts.

## Step 1: run the offline lab

From the repository folder:

```shell
python -m labs.week_38.demo schedule
```

You will see which node each pod landed on, and the Pending message for a
third AI server that has no GPU left.

## Step 2: break a node

```shell
python -m labs.week_38.demo failover
```

The lab switches off `cpu-a1`. Its gateway and retriever pods disappear and
new ones are created on another node. You did nothing; the replica loop
did.

## Step 3: see where traffic goes

```shell
python -m labs.week_38.demo services
```

Look at `external_traffic_policy`. With `Local`, one node has two gateway
pods, and those two each get half as much traffic as the others, because
the cloud load balancer shares by *node*, not by pod.

## Step 4: compare load balancers

```shell
python -m labs.week_38.demo balance
```

Look at `p95_ttft_ms`: the waiting time that 95 % of students beat before
the first word of their answer appears. "Least request" is fast. Keeping
one connection per client, or always sending a student to the same copy,
makes one copy so busy that some students wait minutes.

## Step 5: survive a busy evening

```shell
python -m labs.week_38.demo autoscale
```

| Plan | Minutes too slow | GPU cost (node-hours) |
| --- | --- | --- |
| Scale on CPU | 21 | 1.5 |
| Scale on requests in progress | 8.75 | 3.7 |
| Add copies before the evening, then scale | 0 | 4.2 |
| Always run 6 copies | 0 | 4.5 |

Planning ahead for a busy time you know about beats reacting to it, and
costs less than running at full size all day.

## Step 6: try a real cluster (optional)

If you have Docker, follow the "real cluster with kind" section of
`labs/week_38/README.md`. It creates a small cluster on your laptop and
lets you watch pods spread across nodes, a Service share requests, a
crashed pod come back and a rolling update happen.

## Avoid these beginner mistakes

### Pointing at a pod instead of a Service

Pod addresses change. Always call the Service name.

### Forgetting requests

Without requests the scheduler cannot tell when a node is full, and pods
crowd onto one node.

### No readiness check

Without one, traffic reaches a model server before the model has loaded.

### Using `:latest` as the version

You cannot tell what is running or go back. Use a real version number.

### Scaling an AI server on CPU

Its CPU stays low while the GPU is overloaded. Scale on requests in
progress or queue length.

### Expecting the load balancer to move pods

Load balancers share traffic between pods that already exist. The
scheduler places pods; the autoscaler adds them.

### A disruption budget that allows nothing

A PodDisruptionBudget that says "never lose a copy" stops every planned
maintenance. Allow at least one copy to be moved.

## Practice questions

1. What is the difference between the control plane and a worker node?
2. What does a pod's readiness check decide?
3. A Deployment wants 3 replicas and has 2. What happens?
4. Why might a GPU pod be Pending while CPU nodes are almost empty?
5. Does the load balancer decide which node a pod runs on? Who does?
6. What is the difference between a ClusterIP and a LoadBalancer Service?
7. Why does a layer-4 load balancer send all requests on one connection to
   the same pod?
8. Why is round robin a poor choice for AI answers of very different
   lengths?
9. Each copy should have 6 requests in progress. There are 4 copies with
   9 each. How many copies does the autoscaler want? (ceil(4 x 9 / 6) = 6.)
10. Why add copies before an exam evening instead of waiting for the
    autoscaler?

## Read alongside the lab

- [`labs/week_38/README.md`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_38)
  for every command and the kind walkthrough.
- [`labs/week_38/LOGIC.md`](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_38/LOGIC.md)
  for the exact rules and numbers.
- The [production version]({{ '/weeks/week-38/' | relative_url }}) for how
  each part works in more depth.
