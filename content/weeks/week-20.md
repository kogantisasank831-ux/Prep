---
layout: week
week: 20
phase: 5
status: approved
version: 1.2.0
last_reviewed: 2026-12-20
estimated_hours: 8
permalink: /weeks/week-20/
title: "Design failure as a controlled state, not a surprise"
description: Build a deterministic queue worker with classified retries, capped backoff, deadlines, dependency-scoped circuit breakers, visible model and tool fallbacks, partial-batch continuation and dead-letter handling.
summary: Reliability comes from finite budgets, explicit contracts and inspectable degraded states—not from retrying every error until it disappears.
kicker_primary: Reliability and failure handling
kicker_secondary: Retry budgets, circuits, fallbacks, queues and dead letters
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-20/beginner/
---

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>classify failures before choosing to retry, fall back or stop;</li>
<li>set deadlines and bounded, capped retries only for safe operations;</li>
<li>treat idempotency as a business contract and honor rate limits with a cap;</li>
<li>scope circuit breakers to real failure domains;</li>
<li>declare fallbacks as visible degraded states with compatible contracts; and</li>
<li>process work through a queue that preserves partial success and owns its dead-letter workflow.</li>
</ul>
</div>

## Before you start

This route is for someone who already understands service boundaries, exception handling and the basic semantics of queues and idempotency. It assumes safe tool execution is familiar and concentrates on finite failure policies and observable degraded states. Use the beginner route if retry or circuit-breaker terminology is new.

For the core route, trace failure classification through retry and deadline budgets, verify per-dependency circuit transitions, inspect compatible fallback contracts, follow lease/acknowledge/dead-letter states and preserve independent batch results. Treat broker durability, atomic side-effect/acknowledgement design, concurrent half-open probes, jitter, SLOs and production capacity evidence as stretch work.

## Failure is part of the interface

A procurement agent can have correct prompts, safe tools and strong evaluation
and still fail because a provider is unavailable, a database is slow, an API
changes shape, retrieval disappears or a dependency asks it to slow down.
Reliability is not the claim that those events never happen. It is the ability to
end each unit of work in a controlled, observable state.

Week 20 extends the Week 19 execution boundary with one deterministic queue
worker. It handles five required failures through the same policy path rather
than hiding them inside five unrelated demonstrations. Every accepted job ends
as:

- `completed`: the primary dependency produced a valid result;
- `degraded`: a declared fallback produced a valid but visibly reduced result;
  or
- `dead_letter`: processing stopped and retained safe diagnostic metadata.

<figure class="lesson-figure">
{% include figures/week-20/terminal-states.svg %}
<figcaption><strong>Figure 1.</strong> Three terminal states, one policy path for all five incidents.</figcaption>
</figure>

If retries, queues and circuit breakers are new, start with the
[beginner version]({{ '/weeks/week-20/beginner/' | relative_url }}).

The [Week 20 assessment]({{ '/assessments/week-20/' | relative_url }}) draws
10 balanced questions from a bank of 100, with explanations and browser Python
checks.

| Time | Focus | Evidence to retain |
| --- | --- | --- |
| Hour 1 | Define failure contracts | transient/permanent classification and terminal states |
| Hour 2 | Add deadlines and retry budgets | finite attempts, capped delay and safe operation list |
| Hour 3 | Add circuit breakers | dependency-scoped closed/open/half-open transitions |
| Hour 4 | Design model and tool fallbacks | compatible contracts and visible degradation |
| Hour 5 | Process work through a queue | lease, acknowledgement, idempotency and redelivery |
| Hour 6 | Isolate partial failure | per-item result and continued batch processing |
| Hour 7 | Quarantine terminal failures | minimal DLQ record, alert and redrive policy |
| Hour 8 | Exercise all five incidents | tests, smoke output and production gap review |

## Start with a failure taxonomy

“Something failed” is not enough information to choose a safe action. Classify
the outcome before deciding whether to retry, fall back or stop.

| Class | Examples | Same-request retry? | Week 20 behavior |
| --- | --- | --- | --- |
| transient availability | connection reset, temporary provider outage | sometimes, within a budget | backoff; circuit may open |
| overload or throttling | rate limit with `Retry-After` | sometimes, after bounded delay | honor bounded delay, then retry |
| deadline exceeded | call did not finish in the accepted time | only if the operation is safe and budget remains | discard late response; backoff |
| contract invalid | missing required fields, wrong type or impossible value | no; the unchanged response is not likely to heal | stop or use a declared compatible fallback |
| authorization/configuration | denied permission, invalid key, bad endpoint | generally no | fail and repair configuration or authority |
| ambiguous write outcome | timeout after a consequential call began | not automatically | reconcile state; require domain idempotency or fresh approval |

The lab retries only `unavailable`, `rate_limited` and `timeout`. An apparently
successful supplier response missing `supplier_id` and `risk` becomes
`invalid_response` and is not replayed.

This classification belongs in trusted adapter code. A model should not decide
that its own failed write is safe to repeat.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A supplier API returns 200 but the body lacks <code>supplier_id</code> and <code>risk</code>. Should the worker retry?</legend>
<label class="lesson-check-option"><input type="radio" name="w20-q1" value="0"><span>Yes, three times.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w20-q1" value="1"><span>No. It is <code>invalid_response</code>; replaying the same contract failure is unlikely to heal.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q1" value="2"><span>Yes, with jitter.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q1" value="3"><span>Only if the circuit is closed.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Only unavailable, rate-limited and timeout outcomes are retried here.</p>
</details>
</div>

## Put a deadline on every remote call

Without a deadline, slow work holds threads, tasks, sockets, connection-pool
slots and queue leases. Enough slow calls can make the caller fail even while
the dependency eventually returns data.

A useful timeout design distinguishes:

- connection establishment from the end-to-end request;
- one attempt's deadline from the caller's total deadline;
- cancellation from merely stopping your wait;
- a confirmed failure from an unknown side-effect outcome; and
- dependency latency from time already spent in queue and backoff.

The lab's `timeout_ms=100` is a policy fixture. A database response with
`elapsed_ms=250` is classified as a timeout and its late data is ignored. No
socket exists, so this proves classification only. Production adapters must use
the client's real timeout/cancellation mechanism and release resources.

Choose deadlines from the user journey and measured dependency latency—not from
a convenient round number. A downstream attempt cannot consume more time than
the remaining upstream budget.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A database call takes 250 ms against a 100 ms deadline, then returns valid data. What does the worker use?</legend>
<label class="lesson-check-option"><input type="radio" name="w20-q2" value="0"><span>The late data, since it is valid.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w20-q2" value="1"><span>Nothing from it; the attempt is a timeout and the late response is discarded.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q2" value="2"><span>The data, marked degraded.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q2" value="3"><span>Half of it.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Late data still held resources past the budget. Classification happens at the deadline.</p>
</details>
</div>

## Retry less than your first instinct

A retry spends more dependency capacity. It helps when a rare transient fault
lands on a healthy system. It hurts when many callers repeat work against an
overloaded system.

Every retry policy needs at least:

1. a closed set of retryable outcomes;
2. a safe operation contract;
3. a maximum attempt or elapsed-time budget;
4. capped backoff between attempts;
5. randomized jitter in a real multi-client system;
6. one deliberate retry layer; and
7. metrics for attempts, recovery and exhaustion.

The lab uses capped exponential delay:

~~~text
delay(n) = min(max_backoff, base_backoff * 2 ** (n - 1))
~~~

<figure class="lesson-figure">
{% include figures/week-20/backoff.svg %}
<figcaption><strong>Figure 2.</strong> Production clients add jitter so callers that failed together don’t retry together.</figcaption>
</figure>

It omits jitter so exact virtual delays can be asserted in tests. A production
client should normally use a proven SDK that adds jitter, preventing clients
that failed together from retrying together.

Do not add independent three-attempt loops in the SDK, repository, service,
worker and broker. Those budgets multiply. Pick the layer that understands the
operation and owns the remaining deadline.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The SDK, repository, service, worker and broker each retry three times. How many attempts can one failure cause?</legend>
<label class="lesson-check-option"><input type="radio" name="w20-q3" value="0"><span>3</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q3" value="1"><span>15</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w20-q3" value="2"><span>Up to 3⁵ = 243, because the budgets multiply.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q3" value="3"><span>5</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Choose one deliberate retry layer that owns the operation and the remaining deadline.</p>
</details>
</div>

## Idempotency is a business contract

An operation is safe to retry when repeating the same intent cannot duplicate
an unwanted effect. Reads are often idempotent. “Create payment,” “send email”
and “approve purchase” are not automatically safe.

An idempotency key helps only when the receiver durably binds that key to the
semantic request and its terminal result. It must detect a key reused for
different work, survive process restarts and coordinate concurrent callers.

The local queue binds an idempotency key to `(tenant, scenario)`. An identical
replay is suppressed; reuse across another tenant or scenario is rejected. This
is an in-memory demonstration, not exactly-once delivery.

Week 19 approvals remain one-use. If an approved write times out after dispatch,
do not feed it into this read-like retry loop. Reconcile whether the effect
happened and obtain a fresh decision where policy requires it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An approved write times out after dispatch. Should it enter the retry loop?</legend>
<label class="lesson-check-option"><input type="radio" name="w20-q4" value="0"><span>Yes, it was approved.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w20-q4" value="1"><span>No. Reconcile whether the effect happened and get a fresh decision where policy requires.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q4" value="2"><span>Yes, with the same idempotency key in memory.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q4" value="3"><span>Only once.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Approvals are one-use and the outcome is unknown, so automatic replay could duplicate the effect.</p>
</details>
</div>

## Respect rate limits without parking forever

A throttling response often tells the client when to try again. The lab combines
that signal with its own backoff:

~~~text
delay = max(exponential_backoff, min(retry_after, retry_after_cap))
~~~

The catalog API asks for 300 virtual milliseconds. The worker advances its
manual clock by 300 ms and the next primary call succeeds. The result is
`completed/recovered_after_retry`, not degraded, because no fallback ran.

Cap the accepted value. A malformed or extreme `Retry-After` must not hold a
worker indefinitely. In production, also consider a global retry budget, queue
age and the caller's remaining deadline before scheduling another attempt.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The catalog API returns <code>Retry-After: 300</code> and the next primary call succeeds. What is the result?</legend>
<label class="lesson-check-option"><input type="radio" name="w20-q5" value="0"><span><code>degraded/fallback_used</code>.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w20-q5" value="1"><span><code>completed/recovered_after_retry</code>, because no fallback ran.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q5" value="2"><span><code>dead_letter</code>.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q5" value="3"><span><code>completed</code> with no record of the retry.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Degraded means a fallback ran. Here the primary dependency recovered.</p>
</details>
</div>

## Stop calling a dependency that is probably down

A circuit breaker remembers recent failure state for one dependency. It starts
closed, opens when the failure threshold is reached and moves to half-open after
the recovery interval. A successful probe closes it; a failed probe opens it
again.

- **Closed:** calls flow; successes reset consecutive failures.
- **Open:** calls fail fast without spending a dependency attempt.
- **Half-open:** a limited probe tests recovery.

<figure class="lesson-figure">
{% include figures/week-20/circuit-breaker.svg %}
<figcaption><strong>Figure 3.</strong> A circuit remembers recent failure for one dependency. It does not repair anything.</figcaption>
</figure>

The LLM provider, database and vector store each open after two failures in the
lab. Their state is isolated: a broken vector store must not block the catalog
API. A healthy fallback has its own circuit.

Circuit scope is a design decision. One global database circuit can block every
shard because one shard failed. One circuit per request learns too little to be
useful. Choose an endpoint/shard/region/tenant scope that matches independent
failure domains, and coordinate half-open probes under concurrency.

A circuit is not an exception handler, health check or repair mechanism. Record
state changes, alert on them and still return a controlled caller result.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why not use one global circuit for the whole database?</legend>
<label class="lesson-check-option"><input type="radio" name="w20-q6" value="0"><span>It is too slow.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w20-q6" value="1"><span>One failed shard would block every shard; scope circuits to independent failure domains.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q6" value="2"><span>Circuits must be per request.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q6" value="3"><span>Global circuits never open.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Too wide blocks healthy work; too narrow learns nothing. Match the scope to how things actually fail.</p>
</details>
</div>

## Fallback is a different product state

A fallback is safe only when it has a declared contract, known quality and
capacity for outage traffic. “Try another thing” is not a design.

| Primary failure | Declared fallback | Contract preserved | Visible reduction |
| --- | --- | --- | --- |
| primary model unavailable | secondary model | `answer` and `model` | different model selected |
| database exceeds deadline | bounded cache | `orders`, `source`, `freshness` | data is 45 seconds old |
| vector store unavailable | lexical search | `documents`, `retrieval` | semantic retrieval is absent |

<figure class="lesson-figure">
{% include figures/week-20/fallbacks.svg %}
<figcaption><strong>Figure 4.</strong> A fallback has a contract, known quality and a visible label, or it is not a fallback.</figcaption>
</figure>

The worker labels all three `degraded/fallback_used` and names the selected
dependency. That prevents stale cache data or lower-recall retrieval from being
mistaken for the normal path.

The invalid supplier API has no declared fallback, so it stops. Fabricating
default supplier risk would be less reliable than an honest failure.

Model fallback needs the same scrutiny as tool fallback. Check structured output
shape, context limits, safety behavior, supported features, latency, cost and
quality. A secondary provider that depends on the same region or quota may share
the primary failure.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The secondary model shares the primary’s region and quota. What is the risk?</legend>
<label class="lesson-check-option"><input type="radio" name="w20-q7" value="0"><span>None; it is a different model.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w20-q7" value="1"><span>It may fail for the same reason, so the fallback adds little.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q7" value="2"><span>It will always be slower.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q7" value="3"><span>It breaks the circuit breaker.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Check shared failure domains as well as output shape, context limits, safety and cost.</p>
</details>
</div>

## Queue work to isolate time and failure

Queue-based processing separates accepting work from executing it. The worker
uses four explicit transitions:

| Transition | Meaning |
| --- | --- |
| submit | record one semantic job and idempotency key |
| lease | give one worker temporary responsibility and increment delivery count |
| acknowledge | persist a terminal completed/degraded result and remove the lease |
| requeue or dead-letter | schedule another bounded delivery, or quarantine terminal work |

<figure class="lesson-figure">
{% include figures/week-20/queue.svg %}
<figcaption><strong>Figure 5.</strong> Accepting work and executing it are separate steps with separate failures.</figcaption>
</figure>

Real brokers usually provide at-least-once delivery: a worker can finish an
effect and crash before acknowledgement, so the message appears again. The
consumer must expect duplicates.

The local queue is single-process and deterministic. Production needs durable
messages, lease/visibility renewal, crash-safe result storage, backpressure,
queue-age limits and a safe relationship between acknowledgement and side
effects. An outbox/inbox or conditional domain write is often more honest than
claiming “exactly once.”

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A worker completes an effect and crashes before acknowledging. What happens next with a typical broker?</legend>
<label class="lesson-check-option"><input type="radio" name="w20-q8" value="0"><span>The message is lost.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w20-q8" value="1"><span>The message is delivered again, so the consumer must handle duplicates.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q8" value="2"><span>The broker marks it done.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q8" value="3"><span>It goes straight to the DLQ.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> At-least-once delivery means duplicates are normal; idempotency handles them.</p>
</details>
</div>

## Preserve partial success

A batch is a collection of item outcomes, not one boolean. If job three has an
invalid response, jobs four and five may still be independent and useful.

`python -m labs.week_20.demo batch` produces five ordered results:

| Position | Scenario | Terminal state |
| --- | --- | --- |
| 1 | LLM-provider outage | degraded through secondary model |
| 2 | database timeout | degraded through bounded cache |
| 3 | invalid API result | dead letter |
| 4 | vector-store failure | degraded through lexical search |
| 5 | rate-limit errors | completed after retry |

This is deliberate partial failure. The caller can show four useful outcomes and
one precise problem instead of discarding all work or pretending everything
succeeded.

For dependent items, encode that dependency explicitly. Continuing after a
prerequisite failed can be worse than stopping. The rule is “isolate independent
work,” not “always continue.”

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Job 3 in a five-job batch dead-letters. Jobs 4 and 5 are independent. What should the batch return?</legend>
<label class="lesson-check-option"><input type="radio" name="w20-q9" value="0"><span>One failure for the whole batch.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w20-q9" value="1"><span>Five ordered item outcomes: four useful results and one precise problem.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q9" value="2"><span>Only the successes.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q9" value="3"><span>Retry the whole batch.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Isolate independent work. For dependent items, encode the dependency and stop.</p>
</details>
</div>

## Treat the dead-letter queue as an operating workflow

A dead-letter queue isolates work that exceeded a delivery budget or failed
permanently. It prevents a poison item from blocking the main queue and retains
evidence for diagnosis.

The lab's invalid API job enters the DLQ on its first delivery because replaying
the same contract-invalid result is not useful. Its record contains only:

- job and tenant identifiers;
- scenario and controlled code;
- delivery count; and
- dependency-attempt count.

A production DLQ needs ownership:

1. alert when entries arrive or age;
2. retain them long enough for diagnosis under a data policy;
3. inspect code, configuration and payload class safely;
4. repair the cause;
5. authorize and rate-limit redrive; and
6. verify idempotency before replay.

Blind automatic redrive creates a loop between source and DLQ. Storing raw
secrets or arbitrary exception text creates a second sensitive data system.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why not redrive the DLQ automatically every hour?</legend>
<label class="lesson-check-option"><input type="radio" name="w20-q10" value="0"><span>It is too slow.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w20-q10" value="1"><span>Without a repaired cause and verified idempotency it loops between source and DLQ.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q10" value="2"><span>DLQs cannot be redriven.</span></label>
<label class="lesson-check-option"><input type="radio" name="w20-q10" value="3"><span>It would lose the alert.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Redrive is an authorized, rate-limited step after diagnosis and repair.</p>
</details>
</div>

## Make degraded behavior observable

Reliability patterns can hide incidents if they turn every failure into a 200
response. Record dimensions that explain the path:

- dependency, operation and classified outcome;
- attempt number, backoff and remaining deadline;
- circuit state and transition;
- primary versus fallback selection;
- queue age, delivery count and lease duration;
- completed, degraded and dead-letter rates; and
- DLQ age, size, cause and redrive result.

Avoid high-cardinality raw payloads and secret-bearing errors. Correlation IDs
and controlled codes usually provide better operational joins.

Define service objectives around user-visible success and freshness. A response
from stale cache may satisfy an availability objective while missing a
freshness objective. Count it honestly.

## Run and inspect the lab

From the repository root:

~~~shell
python -m pip install -r requirements-dev.txt
python -m labs.week_20.demo case --scenario llm-provider-outage
python -m labs.week_20.demo case --scenario database-timeout
python -m labs.week_20.demo case --scenario invalid-api-result
python -m labs.week_20.demo case --scenario vector-store-failure
python -m labs.week_20.demo case --scenario rate-limit-errors
python -m labs.week_20.demo batch
python -m labs.week_20.demo smoke
~~~

In each JSON result, inspect `status`, `code`, `selected_dependency`, `warnings`,
`attempts` and `delivery_count`. For each attempt, check whether a call actually
ran, how it was classified, its virtual delay and the circuit state afterward.

Run the focused verification:

~~~shell
python -m pytest tests/test_week20_reliability.py -q
python -m ruff check labs/week_20 tests/test_week20_reliability.py
python -m ruff format --check labs/week_20 tests/test_week20_reliability.py
python -m mypy --strict --explicit-package-bases labs/week_20 tests/test_week20_reliability.py
~~~

The tests cover strict boundary rejection, retry classification and caps,
`Retry-After`, deadline handling, circuit transitions and isolation, fallback
contracts, queue state transitions, idempotency conflict, partial continuation,
DLQ minimization, deterministic replay and every CLI scenario.

## Production readiness checklist

Before applying these patterns to a real dependency, answer:

- Which outcomes are transient, permanent or ambiguous?
- Is the exact operation idempotent, and who durably enforces that?
- Where is the one retry layer, and what is its attempt/time/load budget?
- Do timeouts cover connection, request and cancellation cleanup?
- Does backoff include jitter and respect the caller's remaining deadline?
- What resource scope owns the circuit, and how are probes coordinated?
- Does each fallback preserve shape, authority and acceptable semantics?
- Can the fallback handle primary-outage traffic, and is degradation visible?
- Are queue acknowledgement and effects safe across worker crashes?
- Who owns DLQ alerts, retention, diagnosis and authorized redrive?
- Do metrics distinguish normal, recovered, degraded and terminal outcomes?
- Have failure paths been exercised under realistic concurrency and load?

The deterministic lab answers policy questions. It does not prove real provider
availability, cancellation, broker durability, fallback quality or capacity.

Use the [Week 20 assessment]({{ '/assessments/week-20/' | relative_url }}) to
practise failure classification, bounded retry timing, circuit transitions,
fallback evidence, idempotent queue handling, partial failure and dead letters.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Every accepted job ends as <code>completed</code>, <code>degraded</code> or <code>dead_letter</code>.</li>
<li>Classify first; retry only transient outcomes for safe operations, within a deadline and a capped budget, in one layer.</li>
<li>Idempotency is a durable business contract; ambiguous writes are reconciled, not replayed.</li>
<li>Honor <code>Retry-After</code> with a cap, and scope circuit breakers to real failure domains.</li>
<li>A fallback is a declared, visible, degraded state; with no fallback, stop honestly.</li>
<li>Queues give at-least-once delivery: preserve partial success and run the DLQ as an owned workflow.</li>
</ul>
</div>

## Further reading

- AWS Builders' Library:
  [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- AWS Well-Architected Framework:
  [Control and limit retry calls](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel_mitigate_interaction_failure_limit_retries.html)
- Microsoft Azure Architecture Center:
  [Circuit Breaker pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker)
- Amazon SQS:
  [Using dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)
- Google SRE:
  [Addressing cascading failures](https://sre.google/sre-book/addressing-cascading-failures/)

