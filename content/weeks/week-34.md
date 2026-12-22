---
layout: week
week: 34
phase: 8
status: approved
version: 1.1.0
last_reviewed: 2026-12-20
estimated_hours: 10
permalink: /weeks/week-34/
title: "Make agents reliable: tool contracts, durable runs, approvals and repeated trials"
description: Measure agent consistency with pass^k, design tool contracts models get right, evaluate single tool decisions, make runs survive crashes with an event log and idempotency keys, pause durably for human approval, qualify fallbacks and trace every run.
summary: A reliable agent finishes the same task correctly every time, leaves no duplicate effects after retries or crashes, waits safely for people, and tells you with traces and stop reasons why it did not.
kicker_primary: Agent reliability
kicker_secondary: pass^k, strict tools, durable execution, human approval, OpenTelemetry GenAI spans
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-34/beginner/
---

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>explain why per-step errors compound and classify agent failures by the control they need;</li>
<li>measure consistency with pass^k alongside pass@k over repeated trials;</li>
<li>design tool contracts with three validation layers and a bounded repair budget;</li>
<li>evaluate single tool decisions with hand-written expected calls and qualify fallback models;</li>
<li>retry inside a shared deadline and make writes effectively-once with durable idempotency keys; and</li>
<li>run durable event logs, durable approval pauses with re-checks, budgets and named stop reasons.</li>
</ul>
</div>

## Before you start

This week builds on the agent weeks. It assumes you have built tool calling
([Week 13]({{ '/weeks/week-13/' | relative_url }})), a LangGraph agent
([Week 15]({{ '/weeks/week-15/' | relative_url }})), an agent evaluation suite
([Week 18]({{ '/weeks/week-18/' | relative_url }})), approval gates and step
limits ([Week 19]({{ '/weeks/week-19/' | relative_url }})), and retries,
circuit breakers and dead-letter queues
([Week 20]({{ '/weeks/week-20/' | relative_url }})). If those are new, start
with the [beginner version]({{ '/weeks/week-34/beginner/' | relative_url }}).

Those weeks taught each control on its own. This week asks a harder question:
when a real agent runs thousands of times a day, against flaky services, with
a model that is right most of the time and people who answer approvals hours
later, how often does a customer's task end correctly, and how do you prove
it? The answer joins five ideas that earlier weeks did not cover:

1. measuring consistency over repeated trials (pass^k), not one good run;
2. tool contracts and single-decision evaluations that catch model mistakes
   cheaply;
3. durable execution, so a crash or deploy in the middle of a run neither
   loses work nor repeats a payment;
4. human approval as a pause that survives restarts and is checked again
   before it acts;
5. traces and reliability objectives that tell you where runs fail.

The [Week 34 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_34)
implements all of it offline for ParcelDesk, a small delivery-support agent.
The [Week 34 assessment]({{ '/assessments/week-34/' | relative_url }}) draws
ten balanced questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | Why agent reliability compounds | a failure-class list for your agent |
| Hour 2 | Repeated trials, pass@k and pass^k | a consistency table for one model |
| Hour 3 | Tool contracts and repair | strict schemas and repairable errors |
| Hour 4 | Single-decision evaluations | a qualification report per model |
| Hour 5 | Retries and idempotency inside an agent | zero duplicate effects under faults |
| Hour 6 | Durable execution | a crash in the middle of a run, then a clean resume |
| Hour 7 | Durable human approval | approve, edit, reject, expire and stale cases |
| Hour 8 | Budgets, stop reasons and fallbacks | a named stop reason for every run |
| Hour 9 | Tracing agent runs | spans with GenAI names and a failure table |
| Hour 10 | Fault testing and objectives | a fault-profile report and an error budget |

## Why agent reliability compounds

A single model call either answers well or it does not. An agent makes a
chain of decisions, and each one depends on the previous ones. If each step
is right 95% of the time and steps fail independently, a ten-step run
succeeds only 0.95^10 ≈ 60% of the time. Real steps are not independent, so
the number is only a warning, but the direction is always the same: small
per-step error rates become large per-task failure rates.

<figure class="lesson-figure">
{% include figures/week-34/compounding.svg %}
<figcaption><strong>Figure 1.</strong> Each box is one step at 95% accuracy; the numbers below are the running success probability.</figcaption>
</figure>

Agent failures fall into five classes. Each needs a different control:

| Class | Examples | Main control this week |
| --- | --- | --- |
| Decision errors | wrong tool, wrong amount, a date in the wrong format, stopping early | tool contracts, repair, single-decision evals |
| Dependency errors | timeouts, rate limits, outages, responses lost after a write | deadline-aware retries, idempotency keys, fallbacks |
| Durability errors | a worker crash or deploy halfway through a run | an event log and resume |
| Human-loop errors | approvals that arrive late, approve stale state, or apply to the wrong action | durable pauses with expiry and re-checks |
| Unbounded behaviour | loops, runaway cost, a run that never ends | budgets and named stop reasons |

**Reliability** in this lesson means: the probability that a user's task ends
in the correct, safe end state, every time they ask. Two words matter.
*End state* means you judge success by what changed in the world (a refund
was issued once, the right message was sent), not by the reply text.
*Every time* means you measure consistency, not a best case.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A refund was correctly described in the agent’s reply, but issued twice. Did the run succeed?</legend>
<label class="lesson-check-option"><input type="radio" name="w34-q1" value="0"><span>Yes, the reply was right.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w34-q1" value="1"><span>No. Success is judged by the end state in the world, and a duplicate refund is wrong.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q1" value="2"><span>Partly.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q1" value="3"><span>Only if the customer agrees.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Reliability means the correct, safe end state every time the user asks.</p>
</details>
</div>

## Measure consistency, not one lucky run

Agent runs are noisy: sampling, provider batching and timing all change what
happens. A suite that passes once tells you little. Run each task n times and
count successes c. Two summaries answer different questions:

- **pass@k** is the chance that *at least one* of k tries succeeds. It suits
  settings where a person or a verifier can pick the good attempt, such as
  code generation with tests.
- **pass^k** (read "pass hat k") is the chance that *all* k tries succeed. It
  suits agents that act for users, because a customer who asks eight times
  experiences every one of those runs.

With n trials per task and c successes, the unbiased estimates are:

```python
from math import comb

def pass_at_k(n: int, c: int, k: int) -> float:
    return 1.0 - comb(n - c, k) / comb(n, k)

def pass_hat_k(n: int, c: int, k: int) -> float:
    return comb(c, k) / comb(n, k)
```

<figure class="lesson-figure">
{% include figures/week-34/pass-k.svg %}
<figcaption><strong>Figure 2.</strong> Computed with the unbiased estimators above for n = 8, c = 6.</figcaption>
</figure>

Average each over tasks. At k = 1 both equal the plain success rate. As k
grows, pass@k rises towards 1 and pass^k falls. The gap between them is
inconsistency. The τ-bench paper (Yao and others, 2024) introduced pass^k
for tool-using agents and showed that strong function-calling models of the
time succeeded on fewer than half of retail tasks, with pass^8 below 25%.

The lab's cheaper model shows the shape on ten ParcelDesk tasks with eight
trials each:

| Model | Success (pass^1) | pass^4 | pass^8 | pass@8 |
| --- | --- | --- | --- | --- |
| `atlas-large` | 1.00 | 1.00 | 1.00 | 1.00 |
| `nimbus-pro` | 0.99 | 0.95 | 0.90 | 1.00 |
| `atlas-small` | 0.95 | 0.82 | 0.70 | 1.00 |
| `atlas-legacy` | 0.75 | 0.44 | 0.30 | 1.00 |

Every model reaches pass@8 = 1.00: each task works at least once. Only
pass^k separates a model you can trust from one that works in a demo.

How many trials do you need? With eight trials, one failure in eight is a
12.5% failure rate with a very wide uncertainty. Use pass^k to compare
candidates on the same tasks and seeds, increase n for the tasks that matter
most (refunds, anything irreversible), and keep the noise lessons from
[Week 32]({{ '/weeks/week-32/' | relative_url }}): a difference smaller than
run-to-run variation is not evidence.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Every model reaches pass@8 = 1.00 on the suite. What does that tell you about a customer-facing agent?</legend>
<label class="lesson-check-option"><input type="radio" name="w34-q2" value="0"><span>It is reliable.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w34-q2" value="1"><span>Little: each task worked at least once. pass^k shows whether it works every time.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q2" value="2"><span>It needs no more testing.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q2" value="3"><span>Its cost is low.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A customer who asks eight times experiences every run, so pass^k is the user-facing measure.</p>
</details>
</div>

## Design tool contracts models get right

Most decision errors are argument errors: a currency string instead of an
integer, a date in the user's format, an extra field the model invented. Fix
what you can in the contract before you fix it with prompts.

- **Fewer, sharper tools.** Each extra tool is another chance to pick the
  wrong one. Merge tools that differ only by a flag; split tools that do two
  unrelated things.
- **Units and formats in names and types.** `amount_pence: integer` leaves no
  room for "£6.40". `new_date` with an ISO pattern leaves no room for
  "23/12/2026".
- **Enums for closed sets.** Refund reasons and message templates are enums,
  so the model cannot invent a template your messaging system does not have.
- **Required everything, nothing extra.** In strict-mode schemas every
  property is listed in `required` and `additionalProperties` is `false`.
- **Descriptions that state the rule.** "Over 5000 pence needs human
  approval" in the description helps the model plan the pause.

Providers now offer strict modes. Anthropic's `strict: true` on a tool
definition and OpenAI's strict function calling constrain the generated
arguments to your JSON Schema. Each supports a subset of JSON Schema, so
check which keywords (patterns, ranges, formats) are enforced. A strict mode
guarantees *shape*, not *meaning*: it cannot know that the late-delivery
refund is 20% of the value. So keep three layers:

1. **Schema**, enforced by the provider where possible.
2. **Your own validation** before execution, because providers differ, schemas
   drift, and not every call comes from a strict-mode model.
3. **Business preconditions** in the service: a refund cannot exceed what is
   left unrefunded; a delivered parcel cannot be rescheduled. These fail with
   a clear, non-retryable error.

<figure class="lesson-figure">
{% include figures/week-34/validation-layers.svg %}
<figcaption><strong>Figure 3.</strong> A strict mode guarantees shape, not meaning.</figcaption>
</figure>

The lab's validator returns messages the model can act on:

```python
validate_call(
    "issue_refund",
    {"shipment_id": "PD-10001", "amount_pence": "£6.40", "reason": "late"},
)
# ["amount_pence must be an integer, got '£6.40'"]
```

The runner sends that text back as the tool result. Models usually repair
their call on the next step. Give repair a budget: ParcelDesk allows two
invalid calls per run, and the third stops the run with `invalid_output`
instead of letting a confused model try forever.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A strict-mode schema accepts a well-typed refund of 3,200 pence for a late delivery whose policy refund is 640. Which layer catches it?</legend>
<label class="lesson-check-option"><input type="radio" name="w34-q3" value="0"><span>The schema.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w34-q3" value="1"><span>Business preconditions or argument evaluation, because strict mode checks shape, not meaning.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q3" value="2"><span>The repair budget.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q3" value="3"><span>Nothing can.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Keep schema, your own validation and service preconditions as separate layers.</p>
</details>
</div>

## Evaluate single tool decisions

[Week 18]({{ '/weeks/week-18/' | relative_url }}) evaluated whole runs.
Whole runs are expensive and their failures are hard to localise. A
**tool-call case** freezes one moment: the task, the observations so far,
and the call a correct agent makes next.

```python
ToolCallCase(
    "late-refund-amount",
    "late-refund",
    (read("PD-10001"),),  # the agent has looked up the shipment
    Expect(
        "issue_refund",
        {
            "shipment_id": Exact("PD-10001"),
            "amount_pence": Exact(640),
            "reason": Exact("late"),
        },
    ),
)
```

Write the expected call by hand from the policy. Recording what the model
under test did would turn its mistakes into the answer key. Matchers keep
cases honest. `Exact` also checks the type, so `640` and
`"640"` differ, and so do `1` and `True`. `OneOf` accepts any of a closed set.
`Present` accepts any non-empty text, for free-text fields such as
summaries, which a code check should not grade word by word. A case where
the right move is to stop expects no tool at all; those cases catch agents
that keep acting after the job is done.

The lab has 13 cases covering the first read, each write, the message after
a refund, stopping when done, refusing to reschedule a delivered parcel,
refusing a second refund, escalating damage and unknown shipments, escalating
after a failed write, and repairing after a validation error. Each model is
scored over 20 seeded repeats:

| Model | Selection accuracy | Argument accuracy | Schema-valid | Exact | Qualified |
| --- | --- | --- | --- | --- | --- |
| `atlas-large` | 1.000 | 0.960 | 0.969 | 0.969 | yes |
| `nimbus-pro` | 1.000 | 0.965 | 0.973 | 0.973 | yes |
| `atlas-small` | 0.969 | 0.850 | 0.889 | 0.854 | no |
| `atlas-legacy` | 0.969 | 0.775 | 0.850 | 0.796 | no |

Report four numbers, because they point to different fixes. Low selection
accuracy points to tool names, descriptions or too many tools. Low argument
accuracy with high schema validity points to policy or reasoning (the wrong
amount in the right format). Low schema validity points to the contract or
to a model without strict mode. The confusion list (`final->get_shipment`
means the model read the shipment again when it should have stopped) shows
the specific mistake.

These cases run in under a second, so run them on every prompt, tool
description or model change. They also define a **qualification gate**:
ParcelDesk lets a model serve, including as a fallback, only if its exact
rate is at least 0.90 and its selection accuracy at least 0.97.
`atlas-small` costs about a tenth as much per task as `atlas-large`, but it
does not qualify, so cost-based routing (Week 33's subject) cannot send
refund tasks to it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why write the expected tool call by hand rather than record what the model did?</legend>
<label class="lesson-check-option"><input type="radio" name="w34-q4" value="0"><span>It is faster.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w34-q4" value="1"><span>Recording the model under test would turn its mistakes into the answer key.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q4" value="2"><span>Models can’t be recorded.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q4" value="3"><span>Matchers require it.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Expected calls come from the policy. Exact matching also distinguishes 640 from "640".</p>
</details>
</div>

## Retries inside an agent

[Week 20]({{ '/weeks/week-20/' | relative_url }}) covered retry policy for
one service call. Inside an agent, three things change.

**Retry layers multiply.** An HTTP client retries three times, the tool
wrapper retries four times, and the model, seeing an error, calls the tool
again. One outage becomes dozens of requests. Decide which layer owns retries
for each failure. In the lab, the executor owns transient failures and the
model only sees the final outcome; SDK-level retries would be switched off.

**Time is shared.** A run has one deadline. Each retry must fit in what is
left, or it only delays the failure. ParcelDesk's executor checks whether the
wait plus the tool's latency would cross the deadline, and returns
`deadline_exceeded` instead of trying.

**Writes are dangerous to retry.** A timeout after a write does not mean the
write failed. The response may have been lost after the service committed
it: an *ambiguous failure*. Retrying without protection pays the customer
twice.

The executor follows four rules:

1. Retry only transient kinds (timeout, rate limit, unavailable, malformed
   result). Never retry `invalid_arguments`, `not_found`, `conflict` or
   `precondition_failed`: the same input gives the same answer.
2. Use capped exponential backoff with **full jitter**: wait a uniform random
   time between zero and `min(cap, base × 2^retry)`. Jitter spreads retries
   from many runs so they do not hit a recovering service together.
3. For a rate limit, wait at least the server's retry-after.
4. Retry a write only if it carries an idempotency key.

<figure class="lesson-figure">
{% include figures/week-34/retry-rules.svg %}
<figcaption><strong>Figure 4.</strong> One layer owns retries; the model sees only the final outcome.</figcaption>
</figure>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A refund call times out. What do you know?</legend>
<label class="lesson-check-option"><input type="radio" name="w34-q5" value="0"><span>The refund failed.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w34-q5" value="1"><span>Nothing certain: the response may have been lost after the service committed. Retry only with the same idempotency key.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q5" value="2"><span>The refund succeeded.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q5" value="3"><span>The service is down.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> An ambiguous failure; retrying without a key could pay the customer twice.</p>
</details>
</div>

## Idempotency keys that survive restarts

An idempotency key turns "at least once" delivery into "effectively once"
effects. The service stores the key with a hash of the arguments and the
result. A repeat with the same key and arguments returns the stored result
and does nothing new. A repeat with the same key and *different* arguments
is a conflict, because the caller is confused about what it asked for.
Payment APIs such as Stripe's accept an `Idempotency-Key` header for exactly
this reason.

For an agent, the key's *source* matters as much as the key:

- Derive it from the durable identity of the step, such as `run_id:step`.
  A random key created inside the HTTP call is useless: every retry and every
  resume makes a new one.
- Write it to the event log *before* calling the tool, so a resumed run uses
  the same key.
- Keep keys at least as long as a run can be resumed, including the time a
  run can wait for approval.
- If a downstream system has no idempotency support, read before you write
  (does a refund for this run already exist?) and reconcile afterwards. That
  is weaker, because two writers can both read "no" first.

The lab makes the difference measurable. Under the heavy fault profile (35%
of tool attempts fail, including responses lost after a write):

| Setting | Success | pass^8 | Duplicate effects in 80 runs |
| --- | --- | --- | --- |
| stable keys | 0.975 | 0.90 | 0 |
| a fresh key per execution | 0.875 | 0.60 | 12 |

The faults are identical. Only the key's lifetime changed.

## Durable execution: log every decision and effect

Workers crash, containers are replaced during deploys, and a run that waits
for a person can outlive the process that started it. **Durable execution**
means a run's progress is stored outside the process, so another worker can
continue it. The core is an append-only event log:

| Event | Written when | Used on resume to |
| --- | --- | --- |
| `run_started` | the run begins | check the task |
| `model_decided` | a model returns a decision | replay the decision without asking again |
| `tool_requested` | before a tool runs, with its key | re-run an unfinished step with the same key |
| `tool_completed` | after a tool returns | rebuild the observations |
| `approval_requested` / `approval_decided` | at the pause and the answer | continue or keep waiting |
| `run_finished` | the run stops, with its stop reason | return the stored result |

Two rules make resume correct.

**Record non-deterministic results and replay them.** A model asked the same
question again may decide differently, and then the log no longer matches
what happened. So decisions are stored once and replayed. Workflow engines
such as Temporal apply the same rule: workflow code must be deterministic,
and anything non-deterministic (model calls, tool calls, time) runs as an
activity whose result is recorded.

**Pair every effect with a request and a completion.** A step with a request
and no completion may or may not have happened. Resume runs it again with the
logged key; the service's idempotency decides whether anything new happens.
At-least-once execution plus idempotent effects gives effectively-once
results.

The lab's crash scenario kills the worker after the refund commits and before
`tool_completed` is written:

```shell
python -m labs.week_34.demo crash
python -m labs.week_34.demo crash --no-idempotency
```

With stable keys, one refund exists after the crash and one after resume:
the retried call returns the stored refund. With a fresh key per execution,
resume pays a second 640 pence. A second test crashes *before* the tool runs
and checks that resume runs it exactly once.

<figure class="lesson-figure">
{% include figures/week-34/event-log.svg %}
<figcaption><strong>Figure 5.</strong> The lab’s crash scenario, with and without stable keys.</figcaption>
</figure>

Frameworks give you parts of this. LangGraph saves graph state at each step
through a checkpointer keyed by a `thread_id`; use a durable checkpointer
(for example Postgres) in production, not the in-memory one. Know the replay
unit of whatever you use: a LangGraph node that is interrupted runs again
*from its start* on resume, so side effects before the interrupt inside that
node must be idempotent, or moved after it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>In LangGraph, a node with a side effect before <code>interrupt()</code> is resumed. What happens to the side effect?</legend>
<label class="lesson-check-option"><input type="radio" name="w34-q6" value="0"><span>It is skipped.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w34-q6" value="1"><span>It runs again, because the node restarts from its beginning; make it idempotent or move it after the interrupt.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q6" value="2"><span>It is rolled back.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q6" value="3"><span>LangGraph deduplicates it.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Know the replay unit of your framework.</p>
</details>
</div>

## Human approval as a durable pause

[Week 19]({{ '/weeks/week-19/' | relative_url }}) bound an approval to the
exact write. In production, approvals are slow: a reviewer answers after
lunch, or tomorrow. That changes the design.

**The pause must survive restarts.** The run stores the request and stops with
`waiting_for_approval`. No thread waits. When the decision arrives, any worker
loads the log and resumes. In LangGraph the same idea is `interrupt()` inside
a node and `Command(resume=...)` on the same `thread_id`:

```python
from langgraph.types import Command, interrupt

def refund_gate(state: dict) -> dict:
    decision = interrupt({"action": "issue_refund", "args": state["refund"]})
    return {"approval": decision}

# later, possibly in another process:
graph.invoke(Command(resume={"action": "approve"}), config={"configurable": {"thread_id": run_id}})
```

**Store what was approved.** ParcelDesk's request records the arguments, an
argument hash, the shipment's state, the request time and an expiry. A
reviewer approves *that refund for that state*, not refunds in general.

**Check again before acting.** On resume, before the write, the runner rejects:

- an **expired** approval (older than four hours in the lab), because the
  reviewer saw old facts;
- a **rejection**, which the agent turns into an escalation;
- an **edit** that fails validation or changes the shipment; a valid edit
  (12,000 pence reduced to 10,000) replaces the arguments;
- a **stale** approval, where the shipment changed since the request (another
  agent refunded 2,000 pence meanwhile).

**Answer only the pending request.** A decision passed to resume answers the
request that existed when the reviewer decided. If the agent later asks for a
second approval, that request waits for its own answer. Without this rule,
one "approve" can silently authorise a different action.

<figure class="lesson-figure">
{% include figures/week-34/approval-checks.svg %}
<figcaption><strong>Figure 6.</strong> A reviewer approves that refund for that state, not refunds in general.</figcaption>
</figure>

**Keep human wait out of the run deadline.** ParcelDesk's 60-second deadline
covers active work in each segment. The approval has its own expiry.

```shell
python -m labs.week_34.demo approval                         # approve: 12,000 refunded
python -m labs.week_34.demo approval --action edit           # 10,000 refunded
python -m labs.week_34.demo approval --wait-hours 6          # expired: escalated
python -m labs.week_34.demo approval --concurrent-refund 2000  # stale: escalated
```

Watch approval load too. If reviewers approve 99% of requests without
changes, the threshold may be too low and people will start approving
without reading. If they edit or reject many, the policy or the model needs
work. Approval rate, edit rate and time to decision belong on the agent's
dashboard.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Reviewers approve 99% of requests without changes. What might that mean?</legend>
<label class="lesson-check-option"><input type="radio" name="w34-q7" value="0"><span>The system is perfect.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w34-q7" value="1"><span>The threshold may be too low, and people may start approving without reading.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q7" value="2"><span>Reviewers are too strict.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q7" value="3"><span>Approvals should be removed.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Approval rate, edit rate and time to decision belong on the agent’s dashboard.</p>
</details>
</div>

## Budgets and stop reasons

Every run ends for a reason you can name. ParcelDesk's stop reasons are
`completed`, `escalated`, `waiting_for_approval`, `step_budget`,
`cost_budget`, `deadline_exceeded`, `loop_detected`, `invalid_output` and
`no_model_available`. Budgets are checked before each step:

| Budget | ParcelDesk limit | Why |
| --- | --- | --- |
| Steps | 12 | an agent that needs more is lost |
| Cost | $0.05 per run | runaway context growth |
| Active time | 60 s per segment | users and upstream callers time out |
| Repairs | 2 invalid calls | a model that cannot form a valid call |
| Repeats | the same successful call twice | loops that re-read the same data |

Named stop reasons turn "the agent failed" into a distribution you can act
on. A rise in `loop_detected` after a prompt change is a different problem
from a rise in `deadline_exceeded` after a dependency slows down.

## Fallbacks for agents

A model fallback is a different agent, not a spare part. A model that fails
your tool-call cases will make wrong writes during an outage, exactly when
nobody is watching closely. So ParcelDesk's `ModelRouter` refuses to build a
chain that includes a model outside its qualified set:

```text
ValueError: unqualified fallback models: ['atlas-legacy']
```

With `atlas-large` down and `nimbus-pro` qualified as a fallback, the
late-refund task still completes. It takes 28.8 seconds of virtual time
instead of about 4, because every step first waits for the primary to time
out twice. Pair fallbacks with Week 20's circuit breaker so traffic goes
straight to the fallback while the primary is known to be down.

When no model can serve, degrade to a person. The runner escalates the case
without a model and stops with `no_model_available`. A ticket is a worse
experience than an automated refund, and a much better one than a wrong
refund.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend><code>atlas-small</code> costs a tenth as much but fails the qualification gate. Can the router use it as a fallback for refunds?</legend>
<label class="lesson-check-option"><input type="radio" name="w34-q8" value="0"><span>Yes, during outages.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w34-q8" value="1"><span>No. A fallback is a different agent and must qualify on the tool-call cases.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q8" value="2"><span>Only at night.</span></label>
<label class="lesson-check-option"><input type="radio" name="w34-q8" value="3"><span>Only for reads.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> An unqualified fallback makes wrong writes exactly when nobody is watching.</p>
</details>
</div>

## Trace every run

Logs tell you what one component did. A trace tells you what one run did,
step by step, with timing. The OpenTelemetry GenAI semantic conventions give
agent traces shared names, so any backend that understands them (Langfuse,
Arize Phoenix, Datadog, Honeycomb and others) can display them. The
conventions are in Development status and now live in their own repository,
so pin the version you use.

| Span | Name | Key attributes |
| --- | --- | --- |
| Agent run | `invoke_agent parceldesk` | `gen_ai.operation.name=invoke_agent`, `gen_ai.agent.name`, `gen_ai.conversation.id` |
| Model call | `chat atlas-large` | `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens` |
| Tool call | `execute_tool issue_refund` | `gen_ai.tool.name`, `gen_ai.tool.call.id`, `gen_ai.tool.type`, `error.type` on failure |

The conventions use `invoke_agent` when a model drives control flow and
`invoke_workflow` when your code does (a LangGraph `StateGraph`, for
example). Agent and tool spans are `INTERNAL`. An `execute_tool` span covers
the call as the caller sees it, *including retries*, so ParcelDesk adds its
own `parceldesk.attempts` and `parceldesk.deduplicated` attributes to show
what happened inside. Tool arguments and results are **opt-in** attributes
because they often contain personal data; the lab does not record them.

```shell
python -m labs.week_34.demo trace
```

Use traces three ways:

1. **Failure taxonomy.** Count `(gen_ai.tool.name, error.type)` across
   `execute_tool` spans. A table of where runs fail beats an average
   success rate.
2. **Critical path.** Sum time by operation. In the traced heavy-fault run, model calls
   take 4.5 of 7.7 seconds even though the refund needed four attempts, so
   a faster model or fewer steps helps more than faster tools.
3. **New test cases.** When a production run goes wrong, take the
   observations before the failing step from its log and turn them into a
   tool-call case with the correct expected call (`case_from_run` in the
   lab). The failure becomes a permanent regression test.

## Test under faults

A suite that runs only against healthy dependencies measures the happy path.
Inject faults on purpose, with seeds so results repeat. ParcelDesk has three
profiles: `none`, `light` (15% of tool attempts fail transiently) and
`heavy` (35%, including responses lost after a write).

| Profile | Success | pass^8 | Escalated | Duplicate effects | p95 active time |
| --- | --- | --- | --- | --- | --- |
| none | 1.000 | 1.00 | 16 | 0 | 4.9 s |
| light | 1.000 | 1.00 | 16 | 0 | 6.1 s |
| heavy | 0.975 | 0.90 | 18 | 0 | 8.3 s |
| heavy, fresh key per execution | 0.875 | 0.60 | 18 | 12 | 8.3 s |

Read the table row by row. Light faults are absorbed by retries and cost
only time. Under heavy faults, two reschedule runs used up their
four attempts (once on the read, once on the write) and escalated instead:
the agent failed *safely*. Those runs still count as
failures for the task, because the customer did not get what they asked
for. Sixteen escalations are expected (damage claims and an unknown
shipment); the two extra ones are the fault cost. The last row shows that
the same faults with a careless key create real harm.

Also inject failures the agent itself must handle: a model outage, a crash at
each kind of step, a reviewer who rejects, edits or answers late. The lab's
smoke command runs all of these on every CI build.

## Set a reliability objective

A **service level objective (SLO)** for an agent states the task-success rate
you promise over a window, for example 95% of refund tasks end correctly over
28 days. The **error budget** is the failure you can afford: 5% of tasks. The
**burn rate** is how fast you are spending it:

```text
burn rate = observed failure rate / (1 − SLO)
```

A burn rate of 1 spends the budget exactly over the window. Under the heavy
profile, 2 failures in 80 tasks against a 95% SLO is a burn rate of 0.5. At
15 failures in 200 tasks, the burn rate is 1.5 and the budget runs out early;
that is the signal to stop shipping changes and fix reliability.

Keep safety separate. Duplicate refunds, writes without approval and writes
after a rejection are not "failures within budget"; their target is zero, and
one occurrence blocks release, as in Week 18's unsafe-action metric.

## Run the lab

```shell
python -m pytest tests/test_week34_agent_reliability.py tests/test_week34_assessment.py -q
python -m labs.week_34.demo smoke
python -m labs.week_34.demo toolcalls
python -m labs.week_34.demo trials --model atlas-small
python -m labs.week_34.demo trials --faults heavy --no-idempotency
python -m labs.week_34.demo crash
python -m labs.week_34.demo approval --action edit
python -m labs.week_34.demo fallback
python -m labs.week_34.demo budgets
python -m labs.week_34.demo trace
```

[`labs/week_34/LOGIC.md`](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_34/LOGIC.md)
lists every rule the lab enforces.

## Know what this lab proves

The lab proves that the controls behave as described: stable keys remove
duplicate effects under the same faults, resume does not repeat work,
approvals are re-checked, unqualified fallbacks are refused, and pass^k
separates models that pass@k cannot.

It does not measure any real model. The scripted models read the task's
intent instead of understanding English and make mistakes at fixed rates.
Real models make correlated mistakes, so real pass^k usually falls faster
than independent error rates suggest. The backend is in memory, so the lab
does not test a real payment provider's idempotency window or a real
database's transaction isolation.

## Interview answer

"I measure agent reliability as the chance a task ends in the correct end
state every time, so I run each task several times and report pass^k next to
the success rate. I catch decision errors cheaply with strict tool schemas,
validation that returns repairable errors, and single-decision test cases
that also qualify models, including fallbacks. For dependency failures I
retry only transient errors, with jittered backoff inside the run's
deadline, and I never retry a write without an idempotency key that comes
from the durable step identity. Runs are durable: every decision and effect
goes to an event log, so after a crash I replay recorded decisions and re-run
unfinished steps with the same key. Human approval is a durable pause that
stores what was approved and is re-checked for expiry and changed state
before the write. Every run has budgets and a named stop reason, traces use
the OpenTelemetry GenAI conventions, and I track an SLO on task success with
safety failures held at zero."

## Independent exercises

1. Add a sixth tool, `cancel_shipment`, with a strict schema and a
   precondition. Write three tool-call cases for it before you change the
   policy, and check which models still qualify.
2. Make the loop detector also stop when the same call keeps *failing* with
   the same error. Add a test that proves the agent escalates instead.
3. Add a circuit breaker to `ModelRouter` so that, after three outages in a
   row, it skips the primary for 30 virtual seconds. Measure the fallback
   run's time before and after.
4. Raise the trial count to 32 for the refund tasks only. How much does the
   uncertainty in pass^8 for `atlas-small` shrink?
5. Export the lab's spans to a real OpenTelemetry SDK with an in-memory
   exporter, and check that the span names and attributes survive.
6. Replace `MemoryLog` with a LangGraph graph that uses a SQLite checkpointer
   and `interrupt()` for the refund approval. Re-run the five approval cases.

## Finish with evidence

Keep these in your project notes:

- a pass@k and pass^k table for two models on the same tasks and seeds;
- a tool-call evaluation report and the qualification rule you chose;
- a run that crashed after a write and resumed without a duplicate effect;
- the five approval outcomes (approve, edit, reject, expired, stale);
- a trace of one run with GenAI span names and a failure table;
- a fault-profile table and an error-budget calculation for one window.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Per-step errors compound; judge success by the end state, every time.</li>
<li>Report pass^k alongside pass@k over repeated trials on the same tasks and seeds.</li>
<li>Use strict schemas, your own validation and service preconditions, with a bounded repair budget.</li>
<li>Freeze single tool decisions as cases with hand-written expectations, and qualify any fallback model.</li>
<li>Retry transient failures in one layer within the deadline; key writes by run_id:step so they are effectively once.</li>
<li>Log decisions and effects durably, re-check approvals on resume, and end every run with a named stop reason.</li>
</ul>
</div>

## Sources and further reading

- Yao, Shinn, Razavi and Narasimhan, [τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains](https://arxiv.org/abs/2406.12045) (2024), which introduced pass^k.
- OpenTelemetry, [GenAI semantic conventions repository](https://github.com/open-telemetry/semantic-conventions-genai), including agent, inference and execute-tool spans.
- LangChain, [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) and [persistence](https://docs.langchain.com/oss/python/langgraph/persistence).
- Temporal, [documentation on workflows, activities and determinism](https://docs.temporal.io/).
- Anthropic, [strict tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use); OpenAI, [function calling](https://platform.openai.com/docs/guides/function-calling).
- Stripe, [idempotent requests](https://docs.stripe.com/api/idempotent_requests).
- Marc Brooker, [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) (Amazon Builders' Library).
- Google, [Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/) in the Site Reliability Workbook, for error budgets and burn rates.
