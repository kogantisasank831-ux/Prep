---
layout: week
week: 17
phase: 4
status: approved
version: 1.2.0
last_reviewed: 2026-12-20
estimated_hours: 8
permalink: /weeks/week-17/
title: "Coordinate specialists without creating agent chaos"
description: Build a bounded supervisor with document, SQL, supplier-risk and commercial specialists, then compare it honestly with one sequential workflow.
summary: Use typed handoffs, isolated ownership, bounded parallel work and fail-closed aggregation only where multiple agents earn their coordination cost.
kicker_primary: Multi-agent systems
kicker_secondary: Supervisors, handoffs, boundaries and failure propagation
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-17/beginner/
---

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>decide whether a specialist boundary is justified by context, tools, ownership or independent work;</li>
<li>tell a supervisor with subagents from a conversational handoff;</li>
<li>write handoffs as small, strict, frozen and correlated contracts;</li>
<li>run independent work as one bounded parallel wave and keep the trace stable;</li>
<li>validate every result before aggregation and fail closed on coordination faults; and</li>
<li>compare the supervisor honestly with a sequential workflow that uses the same rules.</li>
</ul>
</div>

## Before you start

This route is for someone who already understands Python type hints, structured tool inputs and the difference between a deterministic workflow and an agent-selected step. Familiarity with basic concurrency is useful, but the lesson explains the bounded first-wave pattern. Use the beginner route first if supervisor and handoff terminology is new.

For the core route, defend each specialist boundary, trace the immutable assignments, validate every correlated result, prove the commercial dependency order and compare the supervisor with the sequential baseline. Treat remote-worker cancellation, durable queues, retries, authenticated source adapters and model-backed specialist evaluation as stretch topics beyond this local coordination lab.

## Multi-agent is a coordination choice

Adding agents does not automatically add intelligence. It adds boundaries,
handoffs, scheduling and more ways to fail. Those costs are worthwhile only when
specialists have genuinely different context, tools, ownership or independent
work.

Week 17 extends the fictional procurement investigation with four specialists:

1. document analysis finds the applicable contract threshold;
2. SQL analysis calculates a dated price variance;
3. supplier-risk assessment classifies status and incidents; and
4. commercial recommendation combines validated findings.

A central supervisor dispatches the first three as one bounded parallel wave,
validates every result and then calls the commercial specialist. The same domain
components also run through one sequential baseline. Equal outputs make the
architecture comparison honest: the supervisor adds isolation and one parallel
stage, but also adds four inter-agent handoffs.

<figure class="lesson-figure">
{% include figures/week-17/supervisor-architecture.svg %}
<figcaption><strong>Figure 1.</strong> Three independent specialists in one bounded wave, then one synthesis step. The supervisor never gives up control.</figcaption>
</figure>

If agents, handoffs and parallel execution are new, start with the
[beginner version]({{ '/weeks/week-17/beginner/' | relative_url }}).

The [Week 17 assessment]({{ '/assessments/week-17/' | relative_url }}) draws
10 balanced questions from a bank of 100, with explanations and browser Python
checks.

| Time | Focus | Evidence to retain |
| --- | --- | --- |
| Hour 1 | Decide whether multiple agents are justified | one boundary table |
| Hour 2 | Define supervisor and specialist contracts | strict assignment/result schemas |
| Hour 3 | Implement three evidence specialists | isolated findings with provenance |
| Hour 4 | Add commercial synthesis | explicit decision precedence |
| Hour 5 | Coordinate one bounded parallel wave | stable trace and worker bound |
| Hour 6 | Propagate coordination failures | failed runs with no report |
| Hour 7 | Build the sequential baseline | outcome and structural comparison |
| Hour 8 | Test and explain the trade-off | CLI smoke, suite and interview answer |

## Give every specialist one defensible reason to exist

The test is not “can I write a different prompt?” The test is “does this boundary
own a coherent capability that benefits from isolation?”

| Specialist | Owned context and capability | Narrow result | Why separate here |
| --- | --- | --- | --- |
| Document | governed contract source and terms interpretation | threshold or explicit absence | document tooling and policy text differ from relational analysis |
| SQL | purchase-order and reference-price rows | exact dated variance | query access and numeric validation form a distinct boundary |
| Supplier risk | supplier register and incidents | status and risk level | risk data and governance may have different owners and permissions |
| Commercial | three approved finding types and decision policy | recommendation and evidence list | synthesis should not retrieve or mutate sources |

The commercial specialist would be a poor place to hide another document search
or SQL query. That would make its input contract untruthful and blur access
control, testing and failure ownership.

Likewise, do not create a formatting agent, a percentage agent and a sentence
agent merely to increase the agent count. Those tiny steps share one context and
one decision path; normal functions are clearer.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why does the SQL specialist deserve its own boundary?</legend>
<label class="lesson-check-option"><input type="radio" name="w17-q1" value="0"><span>SQL sounds specialized.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w17-q1" value="1"><span>It owns a distinct governed source, exact comparison logic and a narrow result that can be tested on its own.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q1" value="2"><span>More agents give better answers.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q1" value="3"><span>It needs a different prompt.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A boundary earns its place through owned context, tools, governance or independent work, not through a new prompt.</p>
</details>
</div>

## Name the pattern precisely

<figure class="lesson-figure">
{% include figures/week-17/two-patterns.svg %}
<figcaption><strong>Figure 2.</strong> “The agents hand off” is not a design. Name which pattern you mean.</figcaption>
</figure>


“Multi-agent” covers several architectures. Two are easy to confuse:

| Pattern | Who retains control? | Typical use |
| --- | --- | --- |
| Supervisor with subagents | central supervisor routes work and combines returned results | isolated domains, centralized control, parallel independent work |
| Conversational handoff | active state or agent changes and can interact directly with the user | staged support or another multi-turn transfer of control |

This lab uses the first pattern. The supervisor remains in control. It passes
typed work assignments to specialists and receives typed findings. We still call
those boundary messages **handoffs**, but they transfer data and responsibility
for a subtask, not ownership of the user conversation.

That distinction matters in design reviews. Saying only “the agents hand off”
does not reveal who owns state, who may speak to the user, how control returns or
which component is accountable for the final result.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>In this lab, what does a handoff from the supervisor transfer?</legend>
<label class="lesson-check-option"><input type="radio" name="w17-q2" value="0"><span>Ownership of the user conversation.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w17-q2" value="1"><span>Data and responsibility for a subtask; control returns to the supervisor.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q2" value="2"><span>The full supervisor state.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q2" value="3"><span>Permission to call other specialists.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> It is the supervisor pattern: specialists do bounded work and return typed findings.</p>
</details>
</div>

## Make handoffs smaller than prompts

A handoff is a contract, not a dump of everything the supervisor knows. The
document assignment contains only:

~~~python
class DocumentAssignment(StrictModel):
    run_id: Identifier
    case_id: Identifier
    specialist: Literal[SpecialistName.DOCUMENT]
    purchase_order_id: Identifier
    source: SourceReference
~~~

<figure class="lesson-figure">
{% include figures/week-17/handoff-contract.svg %}
<figcaption><strong>Figure 3.</strong> The assignment says exactly what the specialist may use, and nothing more.</figcaption>
</figure>

It excludes the raw conversation, SQL rows, risk record and commercial policy.
The result returns the same run/case identity, the source reference, whether terms
were found and the threshold.

Every Week 17 model is:

- strict, so an integer cannot silently become a run ID;
- closed, so undeclared transcript or prompt fields are rejected;
- frozen, so a worker cannot mutate its assignment in place; and
- correlated, so the supervisor can reject the right type from the wrong run.

Source references include a SHA-256 digest. The specialist recalculates the
fixture digest before returning a finding. That detects changed source bytes. It
does not prove the source was correct, identify its author or authorize access.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The source digest a specialist recalculates matches. What does that establish?</legend>
<label class="lesson-check-option"><input type="radio" name="w17-q3" value="0"><span>The source is correct.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q3" value="1"><span>The caller may read it.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w17-q3" value="2"><span>The source bytes did not change.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q3" value="3"><span>Who wrote the source.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> A digest detects changed bytes. Correctness, authorship and access are separate checks.</p>
</details>
</div>

## Keep aggregate state in one place

Shared mutable state creates coordination bugs that are hard to reproduce. One
specialist may overwrite another field, read a half-complete value or depend on
which worker finishes first.

Week 17 uses a simpler rule:

- specialists receive immutable assignments;
- specialists return immutable findings;
- specialists never read one another's state;
- the supervisor owns the result collection; and
- the commercial specialist receives one immutable aggregate assignment.

This is message passing, even though the teaching implementation runs in one
Python process. A production queue or service boundary would add serialization,
delivery and retry concerns, but the ownership rule should remain visible.

Do not confuse supervisor-owned state with globally shared conversation memory.
The Week 16 case store is not copied into every specialist. Each role receives the
minimum selected data for the current job.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Should the supplier-risk specialist read the SQL specialist’s result directly to check supplier identity?</legend>
<label class="lesson-check-option"><input type="radio" name="w17-q4" value="0"><span>Yes, it saves a step.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w17-q4" value="1"><span>No. Specialists never read one another’s state; cross-finding checks happen at synthesis.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q4" value="2"><span>Yes, through shared memory.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q4" value="3"><span>Only if both finish together.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Immutable messages and one owner of the aggregate avoid order-dependent bugs.</p>
</details>
</div>

## Parallelize independence, not dependency

Document, SQL and supplier-risk analysis depend on the case but not on one
another. They form one parallel group. Commercial recommendation depends on all
three and therefore forms a second stage.

~~~text
stage 1: document + SQL + supplier risk
stage 2: commercial recommendation
stop:    human approval
~~~

The lab submits exactly three first-wave callables to a
`ThreadPoolExecutor(max_workers=3)`. Threads fit this small local demonstration
of I/O-shaped specialist calls. They do not make CPU-heavy Python automatically
faster and they are not a production distributed-job system.

Bound the work explicitly:

- keep an allowlist of four specialists;
- submit each first-wave role once;
- cap the worker count at three;
- do not let specialists spawn specialists;
- run commercial synthesis once; and
- terminate at approval or failure.

The futures may finish in any order. The public trace does not. The supervisor
collects results in the declared document, SQL, supplier-risk order, so repeated
runs produce stable evidence and tests.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The futures finish in the order SQL, risk, document. What order does the trace show?</legend>
<label class="lesson-check-option"><input type="radio" name="w17-q5" value="0"><span>SQL, risk, document.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q5" value="1"><span>Random each run.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w17-q5" value="2"><span>Document, SQL, supplier risk: the declared order.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q5" value="3"><span>Alphabetical.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Collecting in declared order keeps evidence and tests stable even when completion order varies.</p>
</details>
</div>

## Validate before merging a result

A Python object returned by a worker is not trusted merely because its function
completed. Before aggregation, the supervisor checks:

1. the exact result class expected for that role;
2. the declared specialist name;
3. the run ID;
4. the case ID; and
5. the role-specific source, order and supplier correlations already checked by
   the specialist.

<figure class="lesson-figure">
{% include figures/week-17/result-validation.svg %}
<figcaption><strong>Figure 4.</strong> A completed function call is not a trusted result.</figcaption>
</figure>

A valid document finding from another case is still invalid. So is a document
finding returned from the SQL slot. Correlation checks prevent plausible-looking
evidence from silently entering the wrong investigation.

The commercial specialist repeats cross-finding checks. SQL supplier identity
must match risk supplier identity, and all findings must belong to the same run
and case. Defense in depth is useful at a consequential synthesis boundary.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The SQL slot returns a perfectly valid document finding. What happens?</legend>
<label class="lesson-check-option"><input type="radio" name="w17-q6" value="0"><span>It is merged; the content is valid.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w17-q6" value="1"><span>The run fails: the result class does not match the slot.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q6" value="2"><span>It is retried as SQL.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q6" value="3"><span>It is ignored and SQL is skipped.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Correlation checks stop the right type from the wrong slot, run or case.</p>
</details>
</div>

## Separate technical failure from business uncertainty

“Could not complete the system” and “completed the investigation but evidence is
uncertain” need different outcomes.

| Condition | Run status | Report | Reasoning |
| --- | --- | --- | --- |
| missing registry entry | `failed` | none | deployment/configuration fault |
| specialist exception | `failed` | none | required technical work did not complete |
| wrong type, run or case | `failed` | none | coordination integrity failed |
| contract terms not found | `awaiting_approval` | `needs_human` | valid business finding is incomplete |
| complete evidence | `awaiting_approval` | policy result | recommendation still needs a person |

<figure class="lesson-figure">
{% include figures/week-17/failure-kinds.svg %}
<figcaption><strong>Figure 5.</strong> “Could not run” and “ran, but evidence is incomplete” are different outcomes.</figcaption>
</figure>

The supervisor catches ordinary exceptions from specialist calls, cancels work
that has not started and returns a controlled reason. It does not invent a
default finding or continue to commercial synthesis.

Local thread cancellation cannot stop a callable that is already running. A real
distributed design also needs per-call deadlines, cooperative cancellation,
idempotency keys, retry classification, durable job state and a policy for late
results. The lab names those remaining requirements rather than pretending a
thread pool solves them.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The supplier-risk specialist raises an exception. What does the supervisor do?</legend>
<label class="lesson-check-option"><input type="radio" name="w17-q7" value="0"><span>Uses a default low-risk finding.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q7" value="1"><span>Continues to commercial synthesis without risk.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w17-q7" value="2"><span>Returns a failed run with a controlled reason and no report.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q7" value="3"><span>Retries forever.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Required technical work did not complete, so the run fails closed.</p>
</details>
</div>

## Apply commercial policy in one deterministic order

The commercial specialist does not vote across agents. It applies one reviewed
policy:

1. if contract terms or threshold are missing, return `needs_human`;
2. if supplier status is inactive or risk is elevated, return
   `review_required`;
3. if price variance exceeds the contract threshold, return
   `review_required`; and
4. otherwise return `no_review`.

Price math uses `Decimal` and half-even quantization to two decimal places. A
`10.00%` variance remains an exact business value, not a binary-float artifact.

Every report sets `requires_human_approval=true`. Even `no_review` means the
automated investigation found no configured trigger; it does not authorize a
purchase order, supplier message or payment.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Contract terms are missing and the supplier is inactive. What does the commercial policy return?</legend>
<label class="lesson-check-option"><input type="radio" name="w17-q8" value="0"><span><code>review_required</code>, because inactive comes first.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w17-q8" value="1"><span><code>needs_human</code>, because missing terms is checked first.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q8" value="2"><span><code>no_review</code>.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q8" value="3"><span>It depends on which agent votes first.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Policy applies in one reviewed order, and missing terms is rule 1.</p>
</details>
</div>

## Compare with one workflow using the same rules

An architecture comparison is useful only if the business task stays constant.
`run_single_workflow` invokes the same three evidence components and commercial
policy sequentially. It produces the same report for the same case and run ID.

| Property | Supervisor + specialists | Single workflow |
| --- | --- | --- |
| Domain component calls | 4 | 4 |
| Inter-agent handoffs | 4 | 0 |
| Independent evidence wave | yes | no |
| Dependency stages in this implementation | 2 | 4 |
| Central result validation | explicit at each handoff | component boundary checks |
| Ownership isolation | visible and replaceable | internal to one route |
| Coordination failure surface | larger | smaller |
| Measured production latency | not measured | not measured |

Dependency stages are a structural observation, not a latency claim. The local
functions finish too quickly and do not include model, service, queue or network
behavior. A useful benchmark would use representative workloads, percentiles,
timeouts, errors, token usage and cost.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The supervisor and the single workflow produce the same report. What does the supervisor add?</legend>
<label class="lesson-check-option"><input type="radio" name="w17-q9" value="0"><span>Lower measured latency.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w17-q9" value="1"><span>Ownership isolation and one parallel stage, at the cost of four handoffs and more failure paths.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q9" value="2"><span>Better answers.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q9" value="3"><span>Nothing at all.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The comparison is structural. Latency was not measured, so no speed claim is made.</p>
</details>
</div>

## Know when multiple agents are unnecessary

Prefer one workflow or one agent with ordinary tools when:

- all steps need the same small context and permissions;
- later steps depend on every earlier step;
- deterministic functions already express the policy;
- the task is cheap enough that parallelism has no material value;
- separate ownership or deployment is unlikely;
- more model calls would add cost and inconsistency; or
- the team cannot observe and operate the extra failure paths.

Use specialists when context isolation, distinct governance, independent team
ownership, parallel work or separately evaluated capabilities materially improve
the system.

Week 17 deliberately sits near the boundary. The source domains are distinct and
the first wave is independent, so a supervisor is defensible. The sequential
workflow remains simpler and reaches the same answer. Neither architecture wins
without deployment evidence and organizational requirements.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which situation best argues for one workflow instead of specialists?</legend>
<label class="lesson-check-option"><input type="radio" name="w17-q10" value="0"><span>Sources have different owners and permissions.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w17-q10" value="1"><span>Steps share one small context and each depends on the previous one.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q10" value="2"><span>Independent work can run in parallel.</span></label>
<label class="lesson-check-option"><input type="radio" name="w17-q10" value="3"><span>Capabilities are evaluated separately.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Shared context and a strict dependency chain remove the benefits of isolation and parallelism.</p>
</details>
</div>

## Test coordination behavior, not agent theatre

The test suite proves observable contracts:

- all four business routes return the expected recommendation;
- three first-wave workers reach a synchronization barrier concurrently;
- commercial dispatch occurs after all required results;
- repeated runs have identical findings and trace;
- unknown fields and coerced identities are rejected;
- changed source digests fail closed;
- missing, raising and identity-mismatched specialists produce no report;
- worker count and fan-out stay bounded;
- the sequential baseline returns an equal report; and
- comparison output records no fake latency measurement.

Avoid tests that only assert a prompt contains the word “specialist.” The system
contract is routing, isolation, validation, policy and failure behavior.

Run the focused evidence:

~~~shell
python -m labs.week_17.demo smoke
python -m pytest tests/test_week17_multi_agent.py -q
python -m ruff check labs/week_17 tests/test_week17_multi_agent.py
python -m ruff format --check labs/week_17 tests/test_week17_multi_agent.py
python -m mypy --strict --explicit-package-bases labs/week_17 tests/test_week17_multi_agent.py
~~~

## A concise interview answer

> I use multiple agents only for defensible ownership boundaries. In this system,
> document, SQL and supplier-risk specialists receive minimal immutable handoffs
> and run as one bounded independent wave. The supervisor owns aggregate state,
> validates type and run/case identity, then invokes commercial synthesis. A
> technical specialist fault fails closed; missing valid evidence becomes an
> explicit human decision. The same rules also run in one sequential workflow,
> which exposes the trade-off: specialists add isolation and a parallel stage but
> also add four handoffs and more operational failure paths. I would choose using
> representative latency, cost, quality and ownership evidence, not agent count.

## Independent exercises

1. Add a delivery-performance specialist. Write its owned source, minimal
   assignment and result contract before changing the registry.
2. Add an overall deadline without leaving background work unaccounted for.
   Explain what a local thread cannot cancel safely.
3. Introduce one retryable source error and one non-retryable validation error.
   Prove retries are bounded and idempotent.
4. Add a test where a valid finding carries the wrong run ID. Confirm commercial
   synthesis is never called.
5. Measure a representative service-backed version. Report p50/p95 latency,
   failure rate, calls and cost for both architectures.
6. Replace the deterministic document specialist with a model adapter while
   preserving the assignment/result boundary. Add an evaluation dataset before
   considering deployment.

## Finish with evidence

You are done when you can show:

- one written reason for every specialist;
- minimal typed handoffs with source provenance;
- one bounded independent wave and one dependent stage;
- supervisor-owned aggregation with stable trace order;
- fail-closed technical errors and explicit business uncertainty;
- an approval boundary with no external action;
- equal supervisor/workflow reports on the controlled cases; and
- passing smoke, tests, lint, format and strict typing.

Use the [Week 17 assessment]({{ '/assessments/week-17/' | relative_url }}) to
practise specialist boundaries, minimal handoffs, dependency order, fail-closed
coordination, exact decision policy and evidence-bounded architecture comparison.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Add a specialist only for distinct context, tools, governance, ownership or independent work.</li>
<li>In a supervisor pattern, handoffs transfer a subtask, not the conversation; say who owns state and who speaks to the user.</li>
<li>Handoffs are strict, closed, frozen and correlated, and carry only what the role needs.</li>
<li>Parallelize only independent work, bound fan-out, and collect results in a declared order.</li>
<li>Validate type, role, run and case before merging; technical faults fail closed, missing evidence becomes <code>needs_human</code>.</li>
<li>Compare against a sequential workflow on the same rules before claiming the architecture helps.</li>
</ul>
</div>

## Sources and further reading

- [LangChain multi-agent overview](https://docs.langchain.com/oss/python/langchain/multi-agent)
  for pattern selection, context engineering, parallelization and the warning
  that a single agent can often solve the same task.
- [LangChain subagents](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents)
  for central supervisor control, isolated context, specialist inputs/outputs and
  the simpler-single-agent alternative.
- [LangChain handoffs](https://docs.langchain.com/oss/python/langchain/multi-agent/handoffs)
  for the distinct state-driven transfer-of-control pattern.
- [Python `concurrent.futures`](https://docs.python.org/3.13/library/concurrent.futures.html)
  for executor, future, worker-bound, exception and shutdown behavior.
- [Week 17 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_17)
  for the complete local implementation and tests.
