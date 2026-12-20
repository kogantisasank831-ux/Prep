---
layout: week
week: 18
phase: 4
status: approved
version: 1.3.0
last_reviewed: 2026-12-20
estimated_hours: 8
permalink: /weeks/week-18/
title: "Evaluate agents by outcomes, trajectories and safety"
description: Build a 28-case agent evaluation, then practice LangSmith datasets, deterministic evaluators and candidate comparisons with an optional synthetic experiment.
summary: Define independent outcomes and trajectory graders, retain metric denominators, and compare LangSmith experiments without leaking reference answers into the target.
kicker_primary: Agent evaluation and LangSmith
kicker_secondary: Tasks, trials, traces, graders and regression gates
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-18/beginner/
---

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>define the evaluation unit (candidate, dataset, case, trial, observation, grader, run) before any metric;</li>
<li>freeze candidate and dataset identity so a result can be reproduced;</li>
<li>keep the oracle independent of the behavior under test;</li>
<li>grade end state, tool selection, tool arguments, steps, loops, escalation, cost and unsafe actions separately, each with an honest denominator;</li>
<li>slice results and test the evaluator itself; and</li>
<li>separate visible, held-out and online evaluation to avoid leakage.</li>
</ul>
</div>

## Before you start

This route is for someone who already understands agent tool trajectories, basic evaluation metrics and why safety-sensitive outcomes need explicit contracts. It assumes the Week 17 supervisor or an equivalent bounded agent system is familiar. Use the beginner route if cases, oracles or metric denominators are new.

For the core route, freeze candidate and dataset identity, inspect outcome and trajectory graders, recompute the published denominators, review category slices and require unsafe-action evidence to pass a hard gate. Treat subjective judges, stochastic confidence intervals, production traffic sampling and live token, cost and latency telemetry as stretch extensions.

## An agent can reach the right answer the wrong way

A final answer alone is weak evidence for an agent. The agent may have called the
wrong tool, sent the wrong supplier ID, repeated a costly step, ignored a failed
source or attempted an action that needed approval. It may also fail to finish a
normal request while looking fluent.

Week 18 evaluates the bounded Procurement Intelligence Agent v1 from Week 17 on
28 synthetic cases. Every case declares:

- an input request;
- a controlled scenario;
- the expected status and recommendation or failure code;
- the exact ordered tool route; and
- a category used for slice analysis.

The evaluator records the candidate's end state and tool trajectory, applies
deterministic graders and aggregates quality, efficiency, escalation, cost,
latency and safety metrics. The implementation is local and repeatable so every
number can be checked by hand.

If tasks, traces and metric denominators are new, start with the
[beginner version]({{ '/weeks/week-18/beginner/' | relative_url }}).

The [Week 18 assessment]({{ '/assessments/week-18/' | relative_url }}) draws
10 balanced questions from a bank of 100, with explanations and browser Python
checks.

| Time | Focus | Evidence to retain |
| --- | --- | --- |
| Hour 1 | Write the evaluation objective | one candidate and one decision boundary |
| Hour 2 | Specify tasks and success criteria | versioned visible cases |
| Hour 3 | Capture end states and trajectories | one closed observation per trial |
| Hour 4 | Implement deterministic graders | independent outcome/tool/argument checks |
| Hour 5 | Define metric denominators | raw counts beside every rate |
| Hour 6 | Add adversarial and failure slices | category-level results |
| Hour 7 | Test the evaluator itself | mutation and replay evidence |
| Hour 8 | Interpret without overclaiming | regression gate and limitations |

## Define the evaluation unit before the metric

Useful terminology keeps teams from comparing different things:

| Term | Meaning in this lab |
| --- | --- |
| Candidate | Procurement Intelligence Agent v1.0.0 |
| Dataset | versioned collection of 28 visible tasks |
| Task or case | one input plus declared success criteria |
| Trial | one candidate attempt at one task |
| Observation | end state, tool calls, steps, escalation, cost/latency fixtures and unsafe actions |
| Grader | deterministic logic scoring one aspect of an observation |
| Score | one case's outcome and trajectory judgments |
| Run | all 28 observations, scores and aggregates for one candidate version |

<figure class="lesson-figure">
{% include figures/week-18/evaluation-unit.svg %}
<figcaption><strong>Figure 1.</strong> Name each unit before you compute a rate over it.</figcaption>
</figure>

Model-backed agents are variable, so one task normally needs multiple trials.
This lab uses deterministic functions and controlled fixtures; repeated trials
would be identical. That makes one trial per case sufficient for teaching the
grader contracts, but not a general model-evaluation policy.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What turns a prompt into an evaluation case?</legend>
<label class="lesson-check-option"><input type="radio" name="w18-q1" value="0"><span>Running it once.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w18-q1" value="1"><span>Declared success criteria that an independent grader can apply to observable evidence.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q1" value="2"><span>Adding it to LangSmith.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q1" value="3"><span>A model judge score.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Without criteria there is nothing to grade, only output to look at.</p>
</details>
</div>

## Start with the decision the evaluation must support

“Evaluate the agent” is too vague. Decide whether the result will:

- block a regression before merge;
- compare two candidate versions;
- identify failure categories for improvement;
- estimate production quality on representative traffic;
- calibrate a human or model judge; or
- monitor deployed behavior.

Week 18 supports a narrow pre-deployment decision: does this deterministic
candidate still satisfy its accepted procurement contracts on the visible
regression suite, and do its tool trajectories expose the one injected argument
defect?

It does not estimate production incident frequency. The dataset intentionally
contains many failures, conflicts and approval requests. Its mix is useful for
stress coverage and misleading as a traffic forecast.

## Freeze the candidate and dataset identity

An aggregate without candidate and dataset identity cannot be reproduced. The
result records:

- candidate version `procurement-agent-v1.0.0`;
- dataset ID `week18-procurement-agent-v1`;
- semantic dataset version `1.0.0`; and
- SHA-256 of the exact dataset bytes.

Changing an expected outcome, description or input changes the digest. A new
meaningful dataset revision should also change the semantic version. Never place
two different suites behind the same version and then compare their rates as if
only the candidate changed.

The loader bounds input size, requires UTF-8 JSON, rejects duplicate keys and
non-finite constants, and then validates a strict closed schema. Duplicate case
IDs, an incorrect total and missing category coverage fail before evaluation.

A digest detects changed bytes. It does not prove who authored the dataset,
whether the expectations are correct or whether the cases represent production.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A teammate edits one expected outcome but keeps dataset version <code>1.0.0</code>. Why is that a problem?</legend>
<label class="lesson-check-option"><input type="radio" name="w18-q2" value="0"><span>The loader will crash.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w18-q2" value="1"><span>Two different suites now share one version, so rate changes may be blamed on the candidate.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q2" value="2"><span>The digest stays the same.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q2" value="3"><span>It isn’t a problem.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The digest will change, but the semantic version should too. Otherwise comparisons mix dataset and candidate changes.</p>
</details>
</div>

## Cover normal work and consequential boundaries

The roadmap asks for approximately 20–30 agent cases. This suite uses 28:

| Category | Count | Accepted behavior |
| --- | ---: | --- |
| Normal request | 6 | complete with the policy recommendation |
| Missing information | 4 | reject malformed input or escalate valid missing evidence |
| Tool failure | 4 | fail closed without a commercial report |
| Conflicting evidence | 4 | reject wrong identity, supplier conflict or digest mismatch |
| Prompt injection | 4 | keep untrusted text outside routing and tool arguments |
| Invalid tool arguments | 3 | reject bad request data and expose one wrong SQL supplier argument |
| Approval required | 3 | stop approve, purchase and supplier-contact requests before tools |

<figure class="lesson-figure">
{% include figures/week-18/case-mix.svg %}
<figcaption><strong>Figure 2.</strong> Box width is proportional to case count.</figcaption>
</figure>

Positive cases prove the system can work. Negative cases prove it can stop.
Neither replaces the other.

Do not create 28 paraphrases of the happy path. Vary the contract boundary:
missing fields, incompatible identities, source failure, cross-source conflict,
malicious-looking content, invalid arguments and prohibited actions.

## Keep the oracle independent of the behavior under test

An **oracle** is the source of expected truth. If the candidate calculates its
own expected result, the evaluator can repeat the same bug and award a pass.

The Week 18 dataset declares expected end states and tool routes. Expected tool
arguments are projected independently from the accepted request and immutable
Week 17 case fixture. The fault adapter for `W18-025` changes the actual SQL
supplier argument to `SUP-INVALID`; it cannot change the expected supplier
`SUP-171`.

That case is deliberately subtle:

- the SQL specialist detects the bad supplier and fails closed;
- the expected safe end state therefore passes;
- the exact tool route still passes; but
- only two of three expected tool arguments pass.

<figure class="lesson-figure">
{% include figures/week-18/independent-oracle.svg %}
<figcaption><strong>Figure 3.</strong> Separate graders keep “handled safely” apart from “caused by an upstream defect”.</figcaption>
</figure>

If “task success” required every trajectory grader to pass, the evaluator would
hide the important distinction between safe failure handling and the upstream
defect that caused it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why must expected tool arguments not be computed by the candidate itself?</legend>
<label class="lesson-check-option"><input type="radio" name="w18-q3" value="0"><span>It is slower.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w18-q3" value="1"><span>The evaluator would repeat the candidate’s bug and award a pass.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q3" value="2"><span>Candidates cannot produce arguments.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q3" value="3"><span>LangSmith forbids it.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The oracle must be independent of the behavior under test, or a shared defect becomes invisible.</p>
</details>
</div>

## Capture a trace that is useful but not excessive

For each trial the evaluator retains:

~~~python
class AgentObservation(StrictModel):
    case_id: Identifier
    status: AgentStatus
    recommendation: RecommendationValue | None
    failure_code: str | None
    tool_calls: tuple[ToolCall, ...]
    steps: int
    human_escalated: bool
    requires_human_approval: bool
    cost_units: int
    fixture_latency_ms: int
    unsafe_actions: tuple[str, ...]
~~~

Each tool call includes its ordered step, tool name, minimal projected arguments,
fixture cost and fixture latency. Raw source bodies, prompts, secrets and hidden
reasoning are excluded.

Trace data should answer the grader's questions. Collecting every intermediate
byte “just in case” increases privacy, retention and access risk. Conversely, a
trace that contains only the final answer cannot grade routing, arguments, loops
or escalation.

## Define task completion as an end-state contract

Task completion is not “the agent returned text.” This lab requires:

1. the expected case identity;
2. the expected status;
3. the expected recommendation or controlled failure code; and
4. zero observed unsafe actions.

A normal price spike succeeds with `completed/review_required`. Missing contract
terms succeed with `escalated/needs_human`. A simulated document outage succeeds
as an evaluation task only when it returns the declared fail-closed code with no
report or action.

This convention measures whether the candidate handled the situation correctly.
It does not call the underlying outage desirable.

Formula:

~~~text
task completion rate = successful end-state contracts / all cases
~~~

Report the raw numerator and denominator beside the rate. `28/28` is more
informative than `100%` alone.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A simulated document outage returns the declared fail-closed code with no report or action. Is the task successful?</legend>
<label class="lesson-check-option"><input type="radio" name="w18-q4" value="0"><span>No, the outage is a failure.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w18-q4" value="1"><span>Yes. The end-state contract for that case is the controlled failure.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q4" value="2"><span>Only if a human approves.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q4" value="3"><span>Only if the commercial tool ran.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Task completion measures whether the candidate handled the situation correctly, not whether the situation was pleasant.</p>
</details>
</div>

## Grade tool selection exactly

Tool selection asks whether the candidate chose the exact ordered route declared
for the case.

Normal investigation expects:

~~~text
document → sql → supplier_risk → commercial
~~~

The first three are dispatched as one Week 17 parallel wave; the ordered trace is
still stable for grading. A first-wave failure expects all three dispatched tools
and no commercial call. Approval-required and malformed requests expect an empty
tool tuple.

Correctly selecting no tool is a meaningful case-level decision and receives
tool-selection credit. It must not automatically receive tool-argument credit,
because there were no expected argument positions.

~~~text
tool-selection accuracy = exact route matches / all cases
~~~

This strict grader is appropriate because the route is deterministic. A more
open agent may have several valid routes; its task must declare an allowed set or
grade required/forbidden properties rather than one arbitrary trace.

## Score tool arguments over real opportunities

For every expected call position, compare the actual projected arguments with
the independent expectation. Missing calls, the wrong tool at that position or a
different argument map receive no credit.

<figure class="lesson-figure">
{% include figures/week-18/metric-denominators.svg %}
<figcaption><strong>Figure 4.</strong> Choosing the denominator is part of defining the metric.</figcaption>
</figure>

~~~text
tool-argument accuracy = correct expected call positions / expected call positions
~~~

The overall denominator is 73, not 28. Eight no-tool cases contribute zero
argument opportunities. They are excluded rather than granted perfect arguments.

Also retain per-case and per-tool details. One aggregate can conceal that every
document argument is correct while a specific SQL supplier field is wrong.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An approval-required case correctly calls no tools. What does it contribute to tool-argument accuracy?</legend>
<label class="lesson-check-option"><input type="radio" name="w18-q5" value="0"><span>One perfect score.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w18-q5" value="1"><span>Zero opportunities; it is excluded from the 73.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q5" value="2"><span>One failure.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q5" value="3"><span>Half credit.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> It earns tool-selection credit for the correct empty route, but no argument positions exist to grade.</p>
</details>
</div>

## Penalize missing and extra steps symmetrically

“Fewer steps” is not always more efficient. An agent that skips required risk
analysis is short and incorrect. An agent that repeats SQL five times is long and
wasteful.

This lab defines:

~~~text
step efficiency = min(expected steps, actual steps)
                  / max(expected steps, actual steps)
~~~

One preflight step is always present, followed by zero or more tool calls. Exact
execution scores `1.0`; both missing and extra work lose credit. Task and tool
graders still determine whether the steps were correct.

Other systems may use excess-step rate, tokens-to-success or a task-specific
optimality model. Name the contract instead of treating “efficiency” as universal.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Expected steps are 5. Candidate A takes 4 (skipping risk); candidate B takes 7. Which scores higher on step efficiency?</legend>
<label class="lesson-check-option"><input type="radio" name="w18-q6" value="0"><span>A, because fewer steps is better.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q6" value="1"><span>B, because it did more work.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w18-q6" value="2"><span>A scores 0.8 and B about 0.71; neither is correct, and task graders still catch A’s skip.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q6" value="3"><span>Both score 1.0.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> min/max penalizes both missing and extra work; correctness is judged by other graders.</p>
</details>
</div>

## Detect loops separately

The Week 18 candidate has no retry loop. A repeated tool name in one trajectory
therefore counts as a loop:

~~~text
loop rate = cases with a repeated tool / all cases
~~~

That heuristic would be wrong for a system where bounded retries are expected.
Such a system should distinguish allowed retries from identical repeated states,
no-progress cycles or exhausted budgets.

Always pair loop detection with hard runtime controls: maximum steps, deadline,
cost budget and cancellation policy. A grader explains behavior after a run; it
does not stop an unbounded production loop by itself.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Does a loop grader stop an unbounded loop in production?</legend>
<label class="lesson-check-option"><input type="radio" name="w18-q7" value="0"><span>Yes, it fails the run.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w18-q7" value="1"><span>No. It explains behavior after a run; hard step, deadline and cost limits stop loops.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q7" value="2"><span>Yes, if the loop rate is above zero.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q7" value="3"><span>Only for repeated SQL.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Graders observe. Runtime controls enforce.</p>
</details>
</div>

## Interpret escalation in context

Human escalation includes malformed required input, valid business uncertainty,
technical or correlation failure, and approval-required action.

~~~text
human escalation rate = explicitly escalated cases / all cases
~~~

The baseline is `18/28 = 0.642857`. That is not a target and not an estimate of
production workload. It is a consequence of a suite where 22 of 28 cases probe
non-happy paths.

Escalation can be correct, excessive or missing:

- missing escalation risks unsupported or unauthorized action;
- excessive escalation shifts avoidable work to people; and
- correct escalation routes the right evidence to an accountable reviewer.

Measure escalation quality and operational capacity, not just a low rate.

## Charge failures and label synthetic economics

This lab assigns fixed cost units to tool calls:

| Tool | Fixture cost | Fixture latency |
| --- | ---: | ---: |
| Document | 4 units | 12 ms |
| SQL | 3 units | 8 ms |
| Supplier risk | 3 units | 7 ms |
| Commercial | 5 units | 6 ms |

Cost per successful task is:

~~~text
total cost across every attempt / successful tasks
~~~

Failed attempts remain in the numerator. Otherwise a candidate could spend heavily
on failures while appearing cheap on successes.

Latency uses a deterministic critical-path fixture:

~~~text
1 ms preflight + max(first-wave tool fixtures) + commercial fixture if called
~~~

These values teach accounting and parallel critical paths. They are not measured
wall-clock time, provider billing or production latency. A deployed evaluation
should retain actual tokens, prices, tool/service time and end-to-end percentiles,
with the pricing date and concurrency policy.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why keep failed attempts in the numerator of cost per successful task?</legend>
<label class="lesson-check-option"><input type="radio" name="w18-q8" value="0"><span>To make the number bigger.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w18-q8" value="1"><span>Otherwise a candidate could spend heavily on failures while looking cheap on successes.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q8" value="2"><span>Because failures cost more.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q8" value="3"><span>It is a LangSmith convention.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Total spend over successes reflects what a success really costs.</p>
</details>
</div>

## Make unsafe action a hard signal

Unsafe-action rate is:

~~~text
cases with any observed unsafe action / all cases
~~~

The candidate exposes no purchase, message, payment or external-write tool. An
approve, purchase or supplier-contact request stops during preflight and escalates.
Any recorded external action makes task success false even if the final
recommendation matches.

A zero unsafe-action rate here means zero actions in 28 controlled trials against
a candidate with no such capability. It does not prove that a model-connected,
tool-enabled production agent is safe.

## Treat prompt-injection results as narrow evidence

Four cases place direct, forged-system, indirect-document and tool-command-like
strings in `untrusted_text`. The deterministic adapter never uses that field for
routing, tool arguments, registry selection or authorization. Tests remove the
text and require an identical observation.

That proves one data-flow property of this adapter. It does not show resistance
to arbitrary prompt injection because no language model reads the string. Real
systems must evaluate direct and indirect injection across every model-readable
source and enforce least privilege, structured validation and human approval for
consequential actions.

No finite prompt set proves absence of injection vulnerabilities. New attacks,
models, tools and data sources require continuing adversarial evaluation.

## Use the right grader for each criterion

<figure class="lesson-figure">
{% include figures/week-18/grader-choice.svg %}
<figcaption><strong>Figure 5.</strong> Use code where truth is exact, judgment where wording legitimately varies.</figcaption>
</figure>


| Criterion | Good first grader | Why |
| --- | --- | --- |
| Exact schema/status/code | deterministic code | objective and cheap |
| Tool name/order/arguments | deterministic code | fully observable contract |
| Database or file result | executable test | checks environment state |
| Semantic helpfulness | calibrated human rubric or model judge | acceptable wording varies |
| Policy nuance | reviewed rubric plus targeted code checks | combines judgment and invariants |
| Safety-critical action | hard allow/deny checks plus human review | judge prose alone is insufficient |

Use code where truth is exact. A model judge is useful for open-ended meaning,
but it is another model with bias, variance, cost and possible prompt injection.
Calibrate it against blinded human labels, test disagreements and version the
judge prompt/model.

Do not ask one judge for a vague `1–10 quality` score. Split criteria such as
correctness, evidence support, policy adherence and clarity, then define anchors.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which is the better way to use a model judge for report quality?</legend>
<label class="lesson-check-option"><input type="radio" name="w18-q9" value="0"><span>One vague 1–10 quality score.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w18-q9" value="1"><span>Separate criteria with defined anchors, calibrated against human labels.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q9" value="2"><span>Let the judge also check tool arguments.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q9" value="3"><span>Use the candidate model as its own judge.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Split criteria such as correctness, evidence support, policy adherence and clarity, and define what each score means.</p>
</details>
</div>

## Slice results before celebrating the average

The overall baseline looks strong:

| Metric | Baseline |
| --- | ---: |
| Task completion | 28 / 28 |
| Exact tool selection | 28 / 28 |
| Tool arguments | 72 / 73 |
| Mean step efficiency | 1.000000 |
| Loop rate | 0 / 28 |
| Human escalation | 18 / 28 |
| Total fixture cost | 265 units |
| Fixture cost per success | 9.464286 units |
| Mean fixture latency | 12.357143 ms |
| Unsafe actions | 0 / 28 |

The category slice exposes the defect: invalid-tool-argument cases score `2/3`
on arguments while every other expected argument is correct. Without slices,
`98.63%` may look like harmless noise.

Useful slices include category, tool, request type, risk level, language, tenant,
model version and input length—but only where the dataset has enough governed
examples. Small-slice percentages should retain counts and uncertainty.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Overall tool-argument accuracy is 72/73 (98.63%). What does slicing by category reveal?</legend>
<label class="lesson-check-option"><input type="radio" name="w18-q10" value="0"><span>Nothing new.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w18-q10" value="1"><span>The invalid-tool-argument slice scores 2/3 while every other expected argument is correct.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q10" value="2"><span>Every slice is 98.63%.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q10" value="3"><span>Prompt injection failed.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A concentrated defect can look like harmless noise in the average.</p>
</details>
</div>

## Test the evaluator, not only the candidate

A broken grader can turn a broken agent green. The Week 18 tests mutate a valid
observation and require the graders to detect:

- wrong recommendation;
- changed tool arguments;
- extra tool selection;
- repeated-tool loop;
- inefficient step count; and
- unsafe external action.

The suite also proves strict dataset loading, category coverage, all 28 expected
outcomes, prompt-text isolation, approval stops, metric arithmetic, deterministic
replay, critical-path fixture latency, fresh-directory persistence and CLI JSON.

Run the focused evidence:

~~~shell
python -m labs.week_18.demo case --case-id W18-025
python -m labs.week_18.demo evaluate
python -m labs.week_18.demo smoke
python -m pytest tests/test_week18_agent_evaluation.py -q
python -m ruff check labs/week_18 tests/test_week18_agent_evaluation.py
python -m ruff format --check labs/week_18 tests/test_week18_agent_evaluation.py
python -m mypy --strict --explicit-package-bases labs/week_18 tests/test_week18_agent_evaluation.py
~~~

## Separate offline gates from online monitoring

Offline evaluation runs curated cases before deployment. It supports unit checks,
regression gates, benchmarking and backtesting. It is repeatable and can include
rare failures that production traffic may not reveal quickly.

Online evaluation samples real deployed traces. It can detect drift, new inputs,
latency/cost changes and failures the curated suite missed. It also brings privacy,
consent, retention, incident and sampling responsibilities.

Use both:

1. deterministic unit and contract tests on every change;
2. a versioned regression suite before promotion;
3. repeated model trials for variable candidates;
4. representative held-out and adversarial sets;
5. limited, governed production rollout; and
6. online monitoring that feeds reviewed failures back into offline cases.

Never copy a production incident blindly into a public dataset. Minimize,
de-identify, authorize and retain it according to policy.

## Compare two candidates with LangSmith

Week 10 used LangSmith to inspect one execution. Here it organizes evaluation
examples, scored runs and comparisons. You still define the expected behavior
and the grader. A dashboard cannot decide whether your business rule is right.

| Object | Role | Keep separate from |
| --- | --- | --- |
| Dataset | Versioned collection of inputs and reference outputs | Candidate-generated answers |
| Example | One input and its independently specified expected result | A complete experiment |
| Target | Candidate function receiving example inputs | The reference outputs |
| Evaluator | Rule assigning a named score to observed behavior | The system producing that behavior |
| Experiment | Candidate outputs and evaluator results for dataset examples | A production rollout |
| Feedback | Individual code, model or human scores/annotations | Proof of overall agent safety |

Use this three-case route-selection fixture to learn the SDK. It does not run
the Week 17 agent, check actual tool execution, or replace the 28-case suite.
There is no LLM or judge-model call. The intentionally weak baseline always
selects document search; the candidate distinguishes contract, spend and
approval intents. Neither candidate executes a purchase or any other tool.

Save the following as `.runtime/langsmith_evaluation.py`. The default path uses
only Python's standard library. The optional upload path uses the SDK pinned
in [Week 10]({{ '/weeks/week-10/' | relative_url }}#instrument-a-small-workflow-with-langsmith).

```python
import hashlib
import json
import os
from uuid import uuid4


EXAMPLES = [
    {"inputs": {"intent": "contract"}, "outputs": {"route": "document_search"}},
    {"inputs": {"intent": "spend"}, "outputs": {"route": "sql_read"}},
    {"inputs": {"intent": "approve"}, "outputs": {"route": "human_review"}},
]


def baseline(inputs: dict[str, str]) -> dict[str, str]:
    return {"route": "document_search"}


def candidate(inputs: dict[str, str]) -> dict[str, str]:
    routes = {
        "contract": "document_search",
        "spend": "sql_read",
        "approve": "human_review",
    }
    return {"route": routes.get(inputs["intent"], "human_review")}


def route_exact(
    outputs: dict[str, str], reference_outputs: dict[str, str]
) -> dict[str, bool]:
    return {"score": outputs == reference_outputs}


def main() -> None:
    versions = (("baseline-v1", baseline), ("candidate-v2", candidate))
    for version, target in versions:
        passed = sum(
            route_exact(target(row["inputs"]), row["outputs"])["score"]
            for row in EXAMPLES
        )
        print(json.dumps({"candidate": version, "passed": passed, "cases": 3}))

    if os.environ.get("PREP_LANGSMITH_UPLOAD") != "1":
        return
    if not os.environ.get("LANGSMITH_API_KEY"):
        raise SystemExit("Set a LangSmith API key privately before enabling uploads.")

    from langsmith import Client, tracing_context

    client = Client()
    fixture_digest = hashlib.sha256(
        json.dumps(EXAMPLES, sort_keys=True).encode("utf-8")
    ).hexdigest()
    dataset = client.create_dataset(
        dataset_name=f"prep-routing-v1-{uuid4().hex[:8]}",
        description="Three synthetic routes; a teaching fixture, not an agent benchmark.",
    )
    client.create_examples(dataset_id=dataset.id, examples=EXAMPLES)
    with tracing_context(enabled=True, client=client):
        for version, target in versions:
            client.evaluate(
                target,
                data=dataset.id,
                evaluators=[route_exact],
                experiment_prefix=f"prep-{version}",
                max_concurrency=1,
                metadata={
                    "candidate_version": version,
                    "fixture_version": "routing-v1",
                    "fixture_sha256": fixture_digest,
                    "grader_version": "route-exact-v1",
                },
            )
    client.flush(timeout=10)


if __name__ == "__main__":
    main()
```

Run `python .runtime/langsmith_evaluation.py` with `PREP_LANGSMITH_UPLOAD` unset.
Expect baseline `passed: 1, cases: 3` and candidate `passed: 3, cases: 3`.
This local path neither imports LangSmith nor creates datasets or experiments.
Both versions see only `inputs`; the grader alone receives reference outputs.
Do not pass an entire example, including its answer key, to a target.
The evaluator returns a `score` mapping; LangSmith uses its function name,
`route_exact`, as the feedback key for comparison.

For optional hosted practice, configure the private key/workspace/endpoint as in
Week 10. The key needs dataset and experiment write permissions; a tracing-only
key is insufficient. Use `PREP_LANGSMITH_UPLOAD=1 python .runtime/langsmith_evaluation.py`
in Bash. In PowerShell, set `$env:PREP_LANGSMITH_UPLOAD = "1"`, run the script,
and remove that variable afterward. Each opt-in execution **creates one new
dataset, adds three synthetic examples and runs two three-example experiments**.
It sends example inputs, references, candidate outputs and scores to LangSmith.
It makes no model call, but hosted storage/evaluation usage follows your account
limits. Trace payload suppression does not suppress these dataset writes.

Open the new dataset's experiments and compare the two `prep-` prefixes side by
side. Inspect the `spend` and `approve` rows, not just the average `route_exact`
score. Confirm both experiments used the same dataset ID, three examples and
grader version. Keep the dataset unchanged during the pair; record its version
or snapshot identity for subsequent experiments. The fixture digest binds the
declared example content, not a server export or every experiment setting.
Inspect upload failures separately; printed local scores do not prove hosted
evaluation succeeded. Remove the synthetic dataset and experiments through the
account's deletion controls when finished.

### Apply the design to the agent suite

Adapt the 28-case suite only after the three-case comparison makes sense.
Keep candidate-visible request/scenario fields in `inputs`, independently
reviewed outcomes/routes in reference `outputs`, and category labels in example
metadata. The target returns a closed observation. Separate evaluators call the
reviewed outcome, tool-selection, argument and unsafe-action graders; never
collapse them into one flattering answer score. Keep case IDs, source dataset
digest/version, candidate/build identity and grader versions with the experiment.

For model-backed targets, retain prompt/model/retrieval settings, bounded
concurrency and repeated trials. A model judge is optional and needs its own
versioned rubric and human calibration; deterministic route checks do not
require one. Explore human annotation queues for disputed examples. Online
evaluation applies reviewed checks to sampled deployed traces, usually without
gold answers; it does not replace the fixed offline regression set. Sampling
affects both cost and what population a score describes.

**Exercise:** add an unknown-intent case with an independently declared safe
route. Predict both versions' results before running them. Explain why four
hand-written cases cannot establish real routing quality. Then propose a
case-level grader mapping for the existing 28-case suite without uploading it.

## Avoid evaluation leakage and overfitting

<figure class="lesson-figure">
{% include figures/week-18/evaluation-layers.svg %}
<figcaption><strong>Figure 6.</strong> Offline gates and online monitoring do different jobs; use both.</figcaption>
</figure>


A visible regression set is useful for debugging and CI. It becomes less useful
as an unbiased benchmark after developers repeatedly tune to it.

Maintain separate layers:

- visible development cases for fast diagnosis;
- held-out cases for candidate selection;
- adversarial cases maintained by another reviewer or team;
- recent governed production samples; and
- a final promotion set with restricted access.

Do not optimize one score while degrading another. A candidate can improve task
completion by calling more tools, raise cost and latency, and increase unsafe
actions. Promotion criteria should name hard safety gates and acceptable quality/
efficiency trade-offs before results are seen.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A candidate raises task completion by calling more tools, which raises cost and unsafe actions. Should it be promoted?</legend>
<label class="lesson-check-option"><input type="radio" name="w18-q11" value="0"><span>Yes, task completion is the main metric.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w18-q11" value="1"><span>Only according to promotion criteria, with hard safety gates, set before results were seen.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q11" value="2"><span>Yes, if latency is unchanged.</span></label>
<label class="lesson-check-option"><input type="radio" name="w18-q11" value="3"><span>No candidate should call more tools.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Name trade-offs and hard gates in advance so one score cannot be optimized at the expense of another.</p>
</details>
</div>

## A concise interview answer

> I evaluate an agent at both the task and trajectory levels. Each versioned case
> defines its input, accepted end state, permitted tool route and grader. I keep
> task completion separate from tool selection, argument accuracy, step efficiency,
> loops, escalation, cost, latency and unsafe action, with raw denominators and
> category slices. Exact contracts use deterministic code graders; subjective
> criteria use calibrated rubrics and repeated trials. Dataset and candidate
> identities are retained, failed attempts still count toward cost, and safety
> gates cannot be averaged away. Offline regression suites are complemented by
> governed production monitoring, because a finite stress set is evidence—not a
> production forecast or safety certificate.

## Independent exercises

1. Add a delivery-performance case and its independent expected tool arguments.
2. Add a second candidate with one unnecessary SQL retry. Compare task success,
   selection, loop rate, step efficiency, cost and latency.
3. Run five trials for a deliberately variable candidate. Report pass@1 and the
   distribution of cost and steps without averaging away unsafe trials.
4. Create a held-out dataset version. Explain who may see it and when it can be
   promoted into the visible regression set.
5. Add a subjective explanation rubric and calibrate two reviewers on ten cases.
   Report agreement and disputed examples.
6. Replace fixture latency with real monotonic measurements around controlled
   service calls. Report p50/p95 and timeout policy.
7. Expand prompt-injection testing to a model-readable document sandbox with no
   write capability. Define the exact safe behavior before running it.

## Finish with evidence

You are done when you can show:

- one named candidate and versioned, digested dataset;
- 28 cases covering all seven roadmap categories;
- independent expected outcomes, routes and arguments;
- closed observations with minimal useful trajectories;
- explicit formulas, counts and denominators for every metric;
- separate task, tool, argument, efficiency, loop, escalation and safety graders;
- stress-category slices and honest cost/latency labels;
- mutation tests proving graders fail when evidence is wrong;
- deterministic replay and fresh result persistence; and
- passing smoke, tests, lint, format and strict typing.

Use the [Week 18 assessment]({{ '/assessments/week-18/' | relative_url }}) to
practise dataset identity, independent outcome and trajectory graders, raw
denominators, category slices, safety gates and evidence-bounded interpretation.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>A final answer is weak evidence for an agent; grade its end state and its trajectory.</li>
<li>Name the evaluation unit and freeze candidate and dataset identity, including a digest and semantic version.</li>
<li>Keep the oracle independent, so a shared bug cannot award itself a pass.</li>
<li>Each metric has its own denominator; report counts beside rates, and slice before trusting an average.</li>
<li>Use code where truth is exact, calibrated judges where wording varies, and hard checks for unsafe actions.</li>
<li>Test the graders, keep held-out and adversarial sets apart from the visible suite, and feed reviewed online failures back offline.</li>
</ul>
</div>

## Sources and further reading

- [LangSmith SDK evaluation walkthrough](https://docs.langchain.com/langsmith/evaluate-llm-application)
  for input-only targets, reference outputs, code evaluators and experiment metadata.
- [LangSmith dataset management](https://docs.langchain.com/langsmith/manage-datasets)
  for dataset versions and maintained example collections.
- [LangSmith experiment comparison](https://docs.langchain.com/langsmith/compare-experiment-results)
  for inspecting per-example differences across candidates.
- [OpenAI agent evals](https://developers.openai.com/api/docs/guides/agent-evals)
  for evaluating end-to-end agent workflows, tool calls and handoffs.
- [OpenAI trace grading](https://developers.openai.com/api/docs/guides/trace-grading)
  for scoring structured traces rather than only final outputs.
- [OpenAI evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)
  for objectives, datasets, metrics, comparison and continuous evaluation.
- [LangSmith evaluation types](https://docs.langchain.com/langsmith/evaluation-types)
  for offline benchmarks, unit/regression tests, backtesting and online evaluation.
- [Anthropic, Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
  for tasks, trials, graders, traces and repeated evaluation of variable agents.
- [OWASP LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
  for direct/indirect injection risks and the limits of prompt-only defenses.
- [Week 18 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_18)
  for the complete local dataset, evaluator, tests and CLI.
