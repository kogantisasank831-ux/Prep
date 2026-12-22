---
layout: week
week: 37
phase: 8
status: approved
version: 1.1.0
last_reviewed: 2026-12-20
estimated_hours: 10
permalink: /weeks/week-37/
title: "Pass the GenAI system design round: a full interview loop across the roadmap"
description: Run timed 45- and 60-minute GenAI design rounds that draw on every week of the roadmap, with an estimation sheet you can do on a whiteboard, a trade-off catalogue, three fully worked designs, three outlines, follow-up ladders and a level-calibrated rubric.
summary: Week 23 taught one answer spine. This week turns it into an interview loop. Ask the five questions that change the design, say numbers that survive a recompute, spend most of the time on the hardest requirement, and finish with failure, rollout and cost.
kicker_primary: System design interviews
kicker_secondary: Timed rounds, estimation, trade-offs, worked designs and a rubric
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-37/beginner/
---

## From one answer to a whole round

In [Week 23]({{ '/weeks/week-23/' | relative_url }}) you learned a twelve-part
answer spine and practised it on six RAG and agent cases. That is the right
start, and it is not yet an interview. A real round adds four pressures the
spine alone does not handle:

- **A clock.** You have 45 or 60 minutes, and the interviewer expects to see
  scoping, numbers, a sketch, a deep dive, quality, failure and rollout.
- **An interviewer who steers.** They will interrupt, change an assumption,
  or pick the area they want to go deep on.
- **Breadth across the stack.** Since Week 23 the roadmap added security
  (Week 31), LLMOps (32), serving at scale (33), agent reliability (34),
  fine-tuning (35) and multimodal and voice systems (36). Senior interviews
  now expect you to pull from all of them.
- **Calibration.** The same design can earn a mid-level or a staff-level
  signal depending on how you justify it, what you rejected and how you
  plan for change.

This week is the capstone. You will:

- learn what interviewers are actually scoring and what separates levels;
- run a timed round with a plan you can rehearse;
- carry an estimation sheet you can redo on a whiteboard without a calculator
  app;
- use a trade-off catalogue that maps the recurring decisions to the weeks
  that taught them;
- read three fully worked designs and three outlines, all new cases;
- practise follow-up ladders, twists and recovery from mistakes; and
- score yourself with a rubric and a lab that recomputes your numbers.

Every company in this week is fictional. Every number is an assumption you
declare, not a fact about a real vendor. Prices are illustrative; check
current prices before quoting any in a real interview.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>name the signals interviewers score and what separates mid, senior and staff answers;</li>
<li>run a 45-minute round to a plan, open with the questions that change the design and name the hardest requirement;</li>
<li>redo traffic, concurrency, token cost, KV cache, batch and latency estimates on a whiteboard;</li>
<li>state a default, a switch condition and the evidence for the recurring GenAI trade-offs;</li>
<li>work a voice, a document and a multi-tenant design end to end, with failure tables and rollout triggers; and</li>
<li>handle follow-up ladders and twists, and score your answer with the rubric.</li>
</ul>
</div>

## Before you start

This week assumes you completed Phases 1 to 6, Week 23 in particular, and
have at least read Weeks 31 to 36. If a term below is unfamiliar, the
linked week teaches it. If system design interviews are new to you, start
with the [beginner version]({{ '/weeks/week-37/beginner/' | relative_url }}).

The [Week 37 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_37)
holds the six cases, a round planner, the estimation formulas, a rubric that
recomputes the numbers in your written answer, and a deterministic
interviewer that picks follow-ups. The
[Week 37 assessment]({{ '/assessments/week-37/' | relative_url }}) draws ten
balanced questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | What interviewers score; level signals | your own red-flag list from past answers |
| Hour 2 | The round plan and the opening five minutes | a recorded 5-minute opening for two cases |
| Hour 3 | Estimation sheet | one page of arithmetic you can redo from memory |
| Hour 4 | Trade-off catalogue | a default and a switch condition for ten decisions |
| Hour 5 | Worked design: outage voice agent | the lab review of your own written answer |
| Hour 6 | Worked design: claim intake | a prompt-versus-fine-tune decision with costs |
| Hour 7 | Worked design: tenant copilot | an isolation and noisy-neighbour plan |
| Hour 8 | Outlines: code review, catalogue batch, alert triage | three 20-minute timed sketches |
| Hour 9 | Follow-up ladders and twists | answers to the lab's five follow-ups |
| Hour 10 | Full mock with a partner | a scored round and a list of what you changed |

## What interviewers are scoring

Interviewers rarely score "the right architecture". Most GenAI design
prompts have several good answers. They score signals that predict how you
will behave on a real project:

| Signal | What it looks like in the room |
| --- | --- |
| Scoping | You ask the questions that change the design, state assumptions with numbers, and name non-goals |
| Quantitative sense | You estimate traffic, tokens, latency and cost, with units, and the numbers are right |
| Structure | You draw the request path, the data path and the trust boundaries before the details |
| Judgement | You name what you rejected and why, and what evidence would change your mind |
| Quality discipline | You define "good" before launch, watch it after launch, and gate releases on it |
| Reliability | Every dependency you do not control has a failure, a user effect and a control |
| Security | Authorisation lives in code, not in the prompt; untrusted content cannot drive tools |
| Operability | You roll out in stages with rollback triggers and know the cost per unit of work |
| Communication | You signpost, keep time, check in with the interviewer and adapt when they steer |

The lab's rubric checks the first eight structurally. Communication needs a
person, which is why the last hour of this week is a partnered mock.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You say: “I chose a workflow over an agent; an agent would add cost with no measured gain on these cases.” Which signal does that mostly earn?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q1" value="0"><span>Scoping</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q1" value="1"><span>Judgement: a choice, a rejected alternative and the reason</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q1" value="2"><span>Operability</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q1" value="3"><span>Communication only</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Judgement is naming what you rejected, why, and what evidence would change your mind.</p>
</details>
</div>

### Level signals

The same case is used for several levels. What changes is depth and
ownership:

| | Mid-level | Senior | Staff |
| --- | --- | --- | --- |
| Scoping | Asks questions when prompted | Drives scoping, picks the hardest requirement | Questions the goal itself and finds the cheaper problem |
| Numbers | Estimates traffic | Traffic, tokens, latency budget and cost per unit, all correct | Uses numbers to kill options and to size the team's risk |
| Trade-offs | Names options | Chooses with a reason and a rejected alternative | Adds when to revisit and how to keep the choice reversible |
| Failure | Mentions retries | Failure table per dependency, degraded mode | Failure drills, error budgets, who gets paged |
| Quality | One accuracy number | Offline, online and release gates | Evaluation as a shared platform other teams reuse |
| Scope over time | This launch | This launch and the next quarter | A year of evolution, ownership and migration paths |

These descriptions are this course's practice bar, not any company's
published standard. Companies differ, so ask your recruiter what the round
covers and at what level you are being assessed.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What most distinguishes a staff-level answer from a senior one on trade-offs?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q2" value="0"><span>More options listed.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q2" value="1"><span>Adding when to revisit the choice and how to keep it reversible.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q2" value="2"><span>A bigger diagram.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q2" value="3"><span>Naming vendors.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Senior chooses with a reason; staff also plans for change over a year.</p>
</details>
</div>

### Red flags

Six habits reliably cost candidates the round. The lab flags each one:

1. **No clarifying questions.** Jumping to components signals you will build
   the wrong thing confidently.
2. **Wrong arithmetic.** One number off by a factor of ten undermines every
   later decision. Show the inputs so the interviewer can follow.
3. **Authorisation in the prompt.** "The system prompt tells the model not to
   show other tenants' data" is a security bug, not a control
   ([Week 11]({{ '/weeks/week-11/' | relative_url }}),
   [Week 31]({{ '/weeks/week-31/' | relative_url }})).
4. **No rollback.** A launch plan without a trigger to go back is a hope.
5. **One average metric.** "Accuracy is high" hides the slice that hurts
   people ([Week 9]({{ '/weeks/week-09/' | relative_url }}),
   [Week 29]({{ '/weeks/week-29/' | relative_url }})).
6. **Running out of time.** Finishing the sketch at minute 40 means no
   deep dive, no failure plan and no rollout.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A candidate says “the system prompt tells the model not to show other tenants’ data”. How does that score?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q3" value="0"><span>As a good security control.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q3" value="1"><span>As a red flag: authorisation must be enforced in code, outside the model.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q3" value="2"><span>As neutral.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q3" value="3"><span>As a reliability control.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A prompt is an instruction the model may not follow, and attackers can override it.</p>
</details>
</div>

## Run the round

### The 45-minute plan

| Minute | Phase | What to produce |
| --- | --- | --- |
| 0–5 | Clarify | Five questions that change the design; assumptions on the board |
| 5–9 | Numbers | Peak traffic, tokens per request, latency budget, cost per unit |
| 9–17 | Sketch | Request path, data path, trust boundaries, external dependencies |
| 17–31 | Deep dive | The hardest requirement, chosen with the interviewer |
| 31–37 | Quality and safety | Offline and online metrics, release gate, threats and controls |
| 37–42 | Failure and rollout | Failure rows, degraded mode, staged rollout with rollback triggers |
| 42–45 | Wrap-up | Biggest risk, what you would build next, your questions |

<figure class="lesson-figure">
{% include figures/week-37/round-plan.svg %}
<figcaption><strong>Figure 1.</strong> Box widths are to scale; the deep dive is where levels separate.</figcaption>
</figure>

The 60-minute plan in the lab adds a second deep dive and a longer wrap-up
for evolution over a year. Both plans spend at least 30% of the time in deep
dives, because that is where interviewers separate levels.

Run `python -m labs.week_37.demo plan --minutes 45` to print it, and keep a
visible clock in mocks. Say the phase out loud as you enter it: "I have the
numbers; let me sketch the request path." That one sentence is the cheapest
communication signal you can give.

### The opening five minutes

Week 23 listed the categories of clarifying questions. Under time pressure,
ask in this order, because each answer constrains the next:

1. **Who uses it and what decision does it support?** Sets the quality bar.
2. **What happens when it is wrong?** Sets where strictness goes. This is the
   question candidates most often skip.
3. **How much, how fast?** Daily volume, peak shape, latency tolerance.
4. **What data and tools, and who owns them?** Sets trust boundaries and
   freshness.
5. **What already exists?** Existing systems, people and budgets.

Then say: "I'll assume the following; tell me if any is wrong," write the
numbers, and move on. If the interviewer will not answer, choose a plausible
number and say why. Do not stall.

Finish the opening by naming the **hardest requirement**. Every case in the
lab has one. Saying it early gives the deep dive a target and tells the
interviewer you can find risk.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which clarifying question do candidates most often skip, though it sets where strictness goes?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q4" value="0"><span>How many users?</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q4" value="1"><span>What happens when it is wrong?</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q4" value="2"><span>Which cloud?</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q4" value="3"><span>Which model?</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The cost of a wrong answer decides where the design must be strict, such as hazard calls that must reach a human.</p>
</details>
</div>

### Steering the deep dive

Offer the interviewer a choice anchored on the hardest requirement: "The two
places I would go deep are the latency budget and the escalation path. The
escalation path is where people can get hurt, so I'd start there unless you
prefer latency." Most interviewers accept; some redirect. Either way you
look like the person driving.

Inside a deep dive, follow a small loop: state the decision, show the
number or evidence behind it, name the rejected option, then describe how
it fails and what happens next.

<figure class="lesson-figure">
{% include figures/week-37/deep-dive-loop.svg %}
<figcaption><strong>Figure 2.</strong> One pass per decision; then offer the interviewer the next one.</figcaption>
</figure>

### Take-home and design-document variants

Some companies replace the live round with a written design document or a
take-home followed by a discussion. The same rubric applies, but the bar on
numbers and trade-offs rises because you had time. Include an assumptions
table, the arithmetic, a "considered and rejected" section, a failure table
and a rollout plan. The lab's TOML answer format is a skeleton for exactly
that document.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The live round becomes a written design document. What changes?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q5" value="0"><span>Nothing.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q5" value="1"><span>The bar on numbers and trade-offs rises, because you had time: include assumptions, arithmetic, rejected options, failures and rollout.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q5" value="2"><span>Numbers are no longer expected.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q5" value="3"><span>Only the diagram matters.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The same rubric applies, with less forgiveness.</p>
</details>
</div>

## The estimation sheet

Interviewers do not expect exact numbers. They expect the right order of
magnitude, units and visible inputs. Learn these ten formulas until you can
redo them on a whiteboard. Each is in `labs/week_37/estimates.py`.

### Traffic

```text
peak requests/s = daily requests / (active hours × 3600) × peak factor
```

Spread traffic over the hours people actually use the system, then multiply
by a peak factor. A business tool used 10 hours a day with a peak factor of
2.5 turns 450,000 questions a day into 31 requests per second, not the 5 per
second you get by dividing by 86,400.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>450,000 questions a day, used 10 hours a day, peak factor 2.5. Peak requests per second?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q6" value="0"><span>About 5</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q6" value="1"><span>About 12.5</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q6" value="2"><span>About 31</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q6" value="3"><span>About 450</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> 450,000 / 36,000 = 12.5 per second on average in active hours, × 2.5 = 31.</p>
</details>
</div>

### Concurrency and replicas

Little's law says the number of requests in the system equals the arrival
rate times the time each spends there:

```text
in flight = requests/s × seconds per request
replicas  = ceil(in flight / (slots per replica × target utilisation))
```

At 31 requests per second and 4 seconds per streamed answer, 125 requests
are in flight. If one replica serves 32 concurrent sequences and you plan
for 70% utilisation, you need ceil(125 / 22.4) = 6 replicas before
headroom for a zone failure. Slots per replica is a measured number from a
load test ([Week 33]({{ '/weeks/week-33/' | relative_url }})); say so.

<figure class="lesson-figure">
{% include figures/week-37/capacity.svg %}
<figcaption><strong>Figure 3.</strong> Show every input so the interviewer can follow the arithmetic.</figcaption>
</figure>

### Tokens and cost

```text
tokens/day = requests/day × (input + output tokens)
cost/day   = requests/day × (fresh input × input price
                             + cached input × cached price
                             + output × output price) / 1,000,000
```

Prices are per million tokens. Separate input from output, because output
often costs several times more, and cached input much less
([Week 21]({{ '/weeks/week-21/' | relative_url }}),
[Week 33]({{ '/weeks/week-33/' | relative_url }})). Always finish with
**cost per unit of work**: per call, per claim, per tenant per month. That
is the number a business decision uses.

### KV cache

```text
KV bytes per token = 2 × layers × KV heads × head dimension × bytes per value
```

The 2 is keys and values. An 8B-class model with grouped-query attention
(for example 32 layers, 8 KV heads of dimension 128, in 16-bit) holds
131,072 bytes, or 128 KiB, per token. Thirty-two sequences of 3,300 tokens
need about 12.9 GiB of KV cache on top of the weights. Grouped-query
attention is why this is 4 times smaller than the same model with 32 full
heads, and why long contexts fill memory faster than people expect.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>KV bytes per token for 32 layers, 8 KV heads of dimension 128, in 16-bit?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q7" value="0"><span>32,768</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q7" value="1"><span>65,536</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q7" value="2"><span>131,072 (128 KiB)</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q7" value="3"><span>1,048,576</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> 2 × 32 × 8 × 128 × 2 = 131,072. The leading 2 is keys and values.</p>
</details>
</div>

### Batch throughput

```text
hours = items × tokens per item / (tokens/s per GPU × GPUs) / 3600
```

Use this for overnight jobs. Throughput per GPU is a measured number that
depends heavily on the model, the input-to-output ratio and batch size;
quote it as an assumption.

### Latency budgets

Write the budget as a sum of stages and check it against the target:

```text
voice turn = end-of-speech detection + final transcript
           + model time to first token + text-to-speech first audio + network
           = 200 + 80 + 280 + 120 + 80 = 760 ms   (target 800 ms)
```

<figure class="lesson-figure">
{% include figures/week-37/voice-budget.svg %}
<figcaption><strong>Figure 4.</strong> Stage widths to scale; the model is the largest single slice.</figcaption>
</figure>

People in conversation usually leave gaps of a few hundred milliseconds
between turns, so voice systems feel slow long before chat systems do
([Week 36]({{ '/weeks/week-36/' | relative_url }})). For chat, budget time
to first token and tokens per second separately.

### Numbers worth carrying

Carry relationships, not vendor prices:

- 86,400 seconds in a day; 2.6 million in a month.
- Roughly 0.75 English words per token for common tokenisers.
- 16-bit weights take 2 bytes per parameter; 4-bit about 0.5
  ([Week 35]({{ '/weeks/week-35/' | relative_url }})).
- Full fine-tuning with Adam in mixed precision costs about 16 bytes per
  trainable parameter before activations.
- A cache hit is only free if it is correct; quote the hit rate you measured
  or the one you assume ([Week 33]({{ '/weeks/week-33/' | relative_url }})).

Try them now:

```shell
python -m labs.week_37.demo estimate peak_rps daily_requests=450000 active_hours=10 peak_factor=2.5
python -m labs.week_37.demo estimate replicas rps=31.25 latency_s=4 slots_per_replica=32 utilisation=0.7
python -m labs.week_37.demo estimate kv_cache_gib layers=32 kv_heads=8 head_dim=128 \
    bytes_per_value=2 tokens_per_sequence=3300 sequences=32
```

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You have computed cost per day. Which number should you finish on?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q8" value="0"><span>Tokens per second.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q8" value="1"><span>Cost per unit of work, such as per call, per claim or per tenant per month.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q8" value="2"><span>Cost per GPU.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q8" value="3"><span>Monthly cost of the largest model.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> That is the number a business decision uses.</p>
</details>
</div>

## The trade-off catalogue

The same dozen decisions come up in almost every GenAI design. Have a
default, a condition that makes you switch, and the evidence you would
collect. The week that teaches each one is in brackets.

| Decision | Default | Switch when | Evidence |
| --- | --- | --- | --- |
| Prompt, RAG, fine-tune or long context [4, 5–9, 35] | Prompt, then RAG for knowledge | Behaviour or format still fails after a good prompt; cost of a long prompt dominates | Base, prompted and RAG baselines on a held-out set |
| Workflow or agent [14] | Workflow | Steps cannot be known in advance and the tool set is small and safe | Task success and cost per task on the same cases |
| One model or routing [21, 33] | One model | Traffic mixes easy and hard requests with a measurable quality cliff | Quality by slice for each model; router accuracy |
| Hosted API or self-hosted [12, 30, 33] | Hosted | Data residency, steady high volume, or a fine-tuned open model | Cost per unit at real utilisation, including the on-call team |
| Cascade or speech-to-speech [36] | Cascade | Latency target cannot be met and you can still audit and enforce safety | First-audio p95, safety recall on recorded calls |
| Synchronous or batch [21, 33] | Synchronous if a person waits | Nobody waits; batch pricing or throughput wins | Freshness requirement vs cost per item |
| Semantic cache [33] | Exact-match cache only | High repeat rate and answers that do not depend on the user | Measured hit rate and wrong-hit rate on replayed traffic |
| Where guardrails run [19, 31] | Deterministic checks in code around the model | Policy needs language understanding; then a classifier plus code | Recall on a red-team set; latency added |
| Single or multi-agent [17] | Single agent with tools | Independent sub-tasks with separate tools and permissions | Success, cost and failure isolation on the same tasks |
| Durable or in-memory runs [34] | Durable for anything with side effects or approvals | Short, read-only, idempotent requests | Duplicate side effects in fault-injection runs |
| Build or buy evaluation [9, 18, 32] | Own golden set, bought tooling | Tooling cannot express your gate | Time to add a new gate; reviewer agreement |
| Shared or per-tenant models [31, 35] | Shared model, per-tenant data | A contract or measured gap needs per-tenant behaviour | Per-tenant evaluation; adapter serving cost |

In an interview, use the catalogue in one sentence: "I'd start with a
workflow, not an agent, because the steps are known; I'd switch if we found
cases where the order genuinely depends on intermediate results, and I'd
measure that on the replay set." That sentence earns a judgement signal.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What is the catalogue’s default for “workflow or agent”, and when do you switch?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q9" value="0"><span>Agent; switch when it is too slow.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q9" value="1"><span>Workflow; switch when the steps cannot be known in advance and the tool set is small and safe.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q9" value="2"><span>Multi-agent always.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q9" value="3"><span>Agent; switch for compliance.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A default, a switch condition and the evidence you would collect make one judgement sentence.</p>
</details>
</div>

## The roadmap as a question bank

Each week you studied answers a question an interviewer might ask inside a
design. Use this map when you prepare: pick two weeks per phase and make
sure you can answer their question in two minutes.

| Weeks | Question it lets you answer |
| --- | --- |
| 1–2 | How do you model the data and keep the service testable? |
| 3–4 | Why this model and output format; how do you get valid structured output? |
| 5–8 | How do you retrieve, rank and fit the right context? |
| 9–10 | How do you know retrieval and answers are good, and see what happened? |
| 11–12 | How do you stop data leaks and prompt injection; how do you deploy? |
| 13–17 | Which tools, workflow or agent, what memory, how many agents? |
| 18–20 | How do you evaluate an agent, keep it safe, and survive failures? |
| 21–22 | What does it cost, how fast is it, how do tools interoperate? |
| 23–24 | How do you structure the answer and tell the story of your project? |
| 25–30 | When do you train or tune a model, and how do you evaluate and serve it? |
| 31 | What is the threat model and how do you red-team it? |
| 32 | How do you version, gate, deploy and monitor prompts and models? |
| 33 | How do you serve at scale: caching, routing, cost and latency gates? |
| 34 | How does an agent stay consistent, resume after failure and wait for approval? |
| 35 | Which fine-tuning method, how much memory, and does it beat the prompt? |
| 36 | How do images, documents and voice change the pipeline and the latency budget? |

## Worked design 1: power-outage phone agent

**Prompt.** "Gridline Power wants callers to report outages and hear
restoration estimates from a voice agent. Design it."

This case is in the lab as `outage-voice`, and
`labs/week_37/answers/outage-voice-strong.toml` is this design written in
the lab's answer format.

### Clarify

| Question | Assumed answer | Why it matters |
| --- | --- | --- |
| Volume? | 3,000 calls on a normal day; 60,000 on a storm day over 6 hours, peak factor 3 | A 20x burst decides capacity and cost |
| Latency tolerance? | Callers hang up after about 1.5 s of silence; target first audio under 800 ms | Sets the voice budget |
| What if it is wrong? | Telling someone a downed line is safe can injure them | Safety recall beats everything else |
| Data? | Outage map API by address; account lookup by phone number | Two external dependencies, one with personal data |
| What exists? | 120 human agents on storm days; queue already 40 minutes | The agent must deflect safely, not just answer |

**Hardest requirement:** hazard reports (downed lines, fire, medical
equipment) must reach a human within 2 minutes, every time, during a 20x
burst, inside an 800 ms voice budget.

**Non-goals:** no billing changes by voice; no restoration promises beyond
the outage system's estimate.

### Numbers

- Peak arrivals: 60,000 / (6 × 3600) × 3 = **8.3 calls/s**.
- Concurrent calls: 8.3 calls/s × 180 s average call = **1,500 calls**.
- Model requests: 8 turns per call means 1,500 × 8 / 180 = 67 requests/s;
  at 1.2 s each, **80 in flight**.
- Voice budget: 200 + 80 + 280 + 120 + 80 = **760 ms** first audio, against
  800 ms.
- Storm-day model cost: 480,000 requests × (1,500 input tokens, 70% cached;
  60 output) at USD 0.40, 0.10 and 1.60 per million = **about USD 183**, or
  about USD 0.003 per call. If you assume speech-to-text and text-to-speech
  cost about USD 0.03 per three-minute call, speech is ten times the model
  cost, so it is the first place to optimise.

That last observation is the kind of thing numbers are for: they redirect
the design.

### Sketch

<figure class="lesson-figure">
{% include figures/week-37/outage-sketch.svg %}
<figcaption><strong>Figure 5.</strong> The model may add an escalation, never remove one; the hazard report is queued before the transfer starts.</figcaption>
</figure>

Trust boundaries: the caller's speech is untrusted input; the outage API and
account lookup are external systems; the safety classifier and escalation
path are code, not prompts.

### Deep dive: the escalation path

- **Detection.** A small classifier and a keyword list run on *partial*
  transcripts so a hazard is caught mid-sentence. It is tuned for recall; a
  false escalation costs a few minutes of a human's time, a miss can cost a
  life.
- **Decision.** The orchestrator, a state machine
  ([Week 34]({{ '/weeks/week-34/' | relative_url }})), escalates when the
  classifier fires. The model may *add* an escalation; it cannot remove one.
- **Durability.** The hazard report is written to the dispatch queue
  *before* the transfer starts, so a failed transfer does not lose it.
- **Evidence.** A replay set of 400 recorded and synthetic calls, including
  120 hazard calls across accents, noise and indirect phrasing. Release gate:
  zero misses on hazard calls.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The classifier fires on a downed-line report, but the model thinks it is not a hazard. What happens?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q10" value="0"><span>The model decides.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q10" value="1"><span>Escalation proceeds: the model may add an escalation but can never remove one.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q10" value="2"><span>The caller is asked to confirm.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q10" value="3"><span>The call is dropped.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Tune for recall; a false escalation costs minutes of a human’s time, a miss can cost a life.</p>
</details>
</div>

### Trade-offs

- **Cascade over speech-to-speech.** A cascade gives a transcript the
  classifier and audit trail can use, and still fits 800 ms. Revisit when a
  speech-to-speech model exposes reliable text and tool calls under 500 ms.
- **Template over generated estimates.** Restoration times are read from the
  outage API and spoken from a template so they match the system of record.
- **Small fast model over a large one.** The language task is narrow; latency
  and burst cost dominate. A larger model sits behind the gateway as a
  fallback only for unrecognised requests.

### Failure and rollout

| Dependency | Failure | Caller hears | Control |
| --- | --- | --- | --- |
| Outage API | 4 s responses in storms | Silence | Holding phrase at 700 ms; 60 s cached area estimate; then live value |
| Model gateway | Provider timeout | Silence | Fail over after 600 ms; scripted menu if both fail |
| Speech-to-text | Noisy line | Repeated questions | Read back the address; keypad entry after two failures |
| Telephony | Transfer fails | Lost hazard report | Report already queued; dispatcher calls back |
| Text-to-speech | Service down | No audio | Second vendor; prerecorded prompts |

Roll out as shadow on recorded storm calls, then 5% of one region on normal
days, then all regions on normal days, then storm days. Each partial stage
has a rollback trigger: any missed hazard, hazard recall below 99.5%,
abandonment up 2 points, or p95 first audio over 900 ms for 15 minutes.

## Worked design 2: insurance claim intake

**Prompt.** "Harbourne Mutual wants to turn claim photos, PDFs and emails
into a structured claim for adjusters. Design it."

### Clarify and number

| Question | Assumed answer |
| --- | --- |
| Volume? | 18,000 claims a day; average 6 images and 2 documents of 3 pages each |
| Latency? | A draft within 10 minutes; nobody waits on the line |
| Quality bar? | Field accuracy must beat the 4% error rate of manual keying |
| Data? | Two years of keyed claims as labels; images contain faces and number plates |
| Harm? | A wrong amount or policy number delays payment; fraud flags need a human |

**Hardest requirement:** beat manual field accuracy at a cost the business
accepts, with an explanation for every flagged claim.

Assume each image costs about 800 input tokens and each document page about
1,500 (image token counts vary by model; measure yours,
[Week 36]({{ '/weeks/week-36/' | relative_url }})). One claim is then
6 × 800 + 6 × 1,500 = 13,800 input tokens and about 600 output tokens.

A prompted frontier vision model at an assumed USD 3 input and 15 output per
million tokens costs 18,000 × (13,800 × 3 + 600 × 15) / 1,000,000 =
**USD 907 a day**, about USD 0.05 a claim. If the budget is a sixth of that,
the twist in the lab, you need a different plan.

### The decision this case is really about

This is a prompt-versus-fine-tune decision with real labels, which is
exactly the Week 35 question:

1. **Baseline.** Measure field accuracy for the prompted frontier model and
   for a document-OCR pipeline plus a small text model, on a held-out month
   of claims split by claim type, not by random row.
2. **Gap.** Suppose the frontier model reaches the bar and the OCR pipeline
   does not, but cost is 6 times too high.
3. **Fine-tune.** Use QLoRA on a small open vision-language model with the
   two years of keyed claims, after removing faces and plates
   ([Week 35]({{ '/weeks/week-35/' | relative_url }})). Two self-hosted GPUs
   at an assumed USD 2 an hour cost about USD 96 a day if their measured
   throughput covers the peak.
4. **Gate.** Ship only if per-field accuracy beats both the 4% manual
   baseline and the prompted model's lower confidence bound, with no slice
   (claim type, document type) worse than manual.

<figure class="lesson-figure">
{% include figures/week-37/claim-cost.svg %}
<figcaption><strong>Figure 6.</strong> Assumed prices and token counts; the decision is Week 35’s prompt-versus-fine-tune question with real labels.</figcaption>
</figure>

### What else earns signal

- **Per-field confidence and routing.** Low-confidence fields go to an
  adjuster; high-value claims always get a human check. The draft is
  advisory, never an automatic payment.
- **Explainability.** Store which image and region each field came from, so
  a regulator's question becomes a lookup, not a guess
  ([Week 32]({{ '/weeks/week-32/' | relative_url }}) lineage).
- **Layout change.** A new form version is a data-drift event: detect it,
  route it to the prompted model as a fallback, collect labels, and retrain.
- **Privacy.** Redact faces and plates before anything leaves the secure
  boundary; restrict who can view originals.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why split the held-out evaluation by claim type rather than by random row?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q11" value="0"><span>It is faster.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q11" value="1"><span>A random split hides weak claim types inside the average; the gate needs every slice to beat manual keying.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q11" value="2"><span>Random splits leak labels by design.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q11" value="3"><span>Adjusters prefer it.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> One average metric is a red flag; slices are where harm hides.</p>
</details>
</div>

## Worked design 3: per-customer copilot in a B2B SaaS

**Prompt.** "Ledgerly, an accounting SaaS with 9,000 business customers,
wants an assistant that answers questions over each customer's own books."

### Clarify and number

- 9,000 tenants; the top 50 produce 40% of traffic.
- 450,000 questions a day over 10 business hours, peak factor 2.5:
  **31 requests/s**.
- 4 s per streamed answer: **125 in flight**; at 32 slots and 70%
  utilisation, **6 replicas** if self-hosted.
- 3,000 input tokens (schema, retrieved rows and documents) and 300 output.
  At USD 0.40 and 1.60 per million: 450,000 × (1,200 + 480) / 1,000,000 =
  **USD 756 a day**, about USD 2.50 per tenant per month on average, far
  more for the top 50.
- Self-hosted KV cache at 3,300 tokens and 32 sequences on an 8B-class
  grouped-query model: about **12.9 GiB** per replica on top of the weights.

**Hardest requirement:** one tenant must never see another tenant's numbers,
while one tenant's spike must not slow everyone else.

### Isolation in depth

- **Identity from the session, not the text.** The tenant ID comes from the
  authenticated session and is attached by code to every query. The model
  never chooses a tenant.
- **Data access through narrow tools.** The model calls
  `query_ledger(question)`; the tool builds parameterised SQL against the
  tenant's shard with row-level security. It cannot run arbitrary SQL
  ([Week 13]({{ '/weeks/week-13/' | relative_url }})).
- **Per-tenant indexes or filters enforced in the retriever**, not by
  metadata the model can change
  ([Week 11]({{ '/weeks/week-11/' | relative_url }})).
- **Caches keyed by tenant.** A shared semantic cache is a leak waiting to
  happen; if you cache, key by tenant and permission set
  ([Week 33]({{ '/weeks/week-33/' | relative_url }})).
- **Red-team the boundary.** Cross-tenant probes are a release gate
  ([Week 31]({{ '/weeks/week-31/' | relative_url }})).

### Fairness and cost

- Per-tenant rate limits and token budgets at the gateway; weighted fair
  queueing so a 30x spike from one tenant queues behind its own budget.
- Cost attribution by tagging every request with the tenant ID in traces
  ([Week 10]({{ '/weeks/week-10/' | relative_url }}),
  [Week 32]({{ '/weeks/week-32/' | relative_url }})), giving finance cost
  per tenant per month directly.

### The "own fine-tuned model" twist

Sales promised one enterprise tenant its own model. First ask what gap they
want closed: terminology and report style are usually a prompt and a few
examples. If a measured gap remains, a per-tenant LoRA adapter on the shared
base model keeps serving cheap: one base, many small adapters loaded on
demand ([Week 35]({{ '/weeks/week-35/' | relative_url }})). Train it only on
that tenant's data, evaluate it on that tenant's held-out questions, and
version it like any other release. A separate full model per tenant is the
rejected option: the cost scales with tenants, not traffic.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Is a shared semantic cache across tenants acceptable for the copilot?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q12" value="0"><span>Yes, it saves money.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q12" value="1"><span>No. Key any cache by tenant and permission set, or one tenant’s numbers can reach another.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q12" value="2"><span>Only for the top 50 tenants.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q12" value="3"><span>Only at night.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Isolation is enforced by code at every layer: session identity, narrow tools, retriever filters and caches.</p>
</details>
</div>

## Three outlines

Practise these as 20-minute sketches. Each lists the hardest requirement,
the key numbers and the decisions an interviewer will probe.

### Code-review agent that can push fixes

- **Hardest requirement:** untrusted pull-request text drives an agent with
  write access.
- **Numbers:** 4,000 pull requests a day; median diff 220 lines, p95 3,000.
  The p95 diff does not fit a useful prompt, so review per file with a
  summary pass.
- **Decisions:** read-only review by default; fixes go to a new branch, never
  a protected one; pushing needs a human approval that expires if the branch
  moves ([Week 34]({{ '/weeks/week-34/' | relative_url }})). PR text is data,
  never instructions; tool permissions are fixed in code
  ([Week 19]({{ '/weeks/week-19/' | relative_url }})).
- **Quality:** precision of comments matters more than recall; developers
  mute noisy bots. Gate on accepted-comment rate per repository.

### Overnight catalogue enrichment

- **Hardest requirement:** throughput and cost at scale, with quality you
  can only sample.
- **Numbers:** backfill 20 million × 1,150 tokens = 23 billion tokens. At
  assumed batch prices of USD 0.20 input and 0.80 output per million, about
  **USD 7,600**, inside the USD 15,000 budget. Nightly 400,000 listings is
  about USD 150. Self-hosted, 460 million tokens in 6 hours needs about
  21,000 tokens/s; at an assumed 5,000 tokens/s per GPU, 5 GPUs finish in
  about **5.1 hours**.
- **Decisions:** checkpoint by listing ID so a crash resumes, not restarts;
  stratified sampling per category for human review
  ([Week 29]({{ '/weeks/week-29/' | relative_url }})); canary a prompt change
  on one category and watch returns, not just sampled scores
  ([Week 32]({{ '/weeks/week-32/' | relative_url }})).

### Security alert triage copilot

- **Hardest requirement:** consequential tool actions where both a wrong
  isolation and a missed alert are expensive.
- **Numbers:** 25,000 alerts a day around the clock; with a peak factor of
  4, about 1.2 alerts/s. Deduplicate and cluster first; most alerts are
  repeats.
- **Decisions:** the copilot gathers evidence and recommends; isolating a
  production server needs an analyst's approval, a laptop may be isolated
  automatically under a narrow policy. Log lines are attacker-controlled
  text; treat them as data ([Week 31]({{ '/weeks/week-31/' | relative_url }})).
  Every action and its evidence goes to an audit log
  ([Week 10]({{ '/weeks/week-10/' | relative_url }})).
- **Failure:** if the model provider is down during an incident, the queue
  falls back to rules-based triage and analysts see the raw alerts.

## Follow-up ladders and twists

Interviewers probe the same area at increasing depth. The lab's
`followups.py` holds three rungs for each of the eight areas. For security:

1. "Who may see which data, and where exactly is that checked?"
2. "How would an attacker use the content the model reads?"
3. "How do you red-team this before and after launch?"

A good answer at each rung names a mechanism, not an intention. "We'd be
careful about permissions" fails rung one. "The tenant ID comes from the
session and every query runs under row-level security" passes it.

**Twists** change an assumption mid-answer: the API slows down, volume
doubles, a regulator asks a question. Handle them in three moves: say what
breaks first, say the cheapest change that fixes it, and say what you would
measure to confirm. Do not redesign from scratch.

When you do not know something, say what you would do to find out: "I don't
know the exact throughput of that model on this GPU; I'd load-test it with
our real prompt lengths before committing to the replica count." That
answer scores better than a confident guess.

When you notice your own mistake, fix it out loud: "Wait, I divided by 24
hours, but traffic is in a 6-hour window. Peak is 8.3 per second, not 0.7,
so I need more capacity." Interviewers count self-correction as a strength.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Mid-answer the interviewer says volume has doubled. What is the best response?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q13" value="0"><span>Redesign from scratch.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q13" value="1"><span>Say what breaks first, the cheapest change that fixes it, and what you would measure to confirm.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q13" value="2"><span>Ignore it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q13" value="3"><span>Ask for more time.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Twists test adaptation, not a new design.</p>
</details>
</div>

## Score your answer

The rubric has eight areas scored 0 to 3. Use it after every mock.

| Area | 3 points means |
| --- | --- |
| Scoping | Three or more clarifying questions, two or more numeric assumptions, requirements and a non-goal |
| Estimation | Three or more numbers that recompute from declared inputs, none wrong |
| Architecture | Four or more components with a purpose, trust boundaries and external dependencies marked |
| Trade-offs | Two or more decisions with the rejected option and reason, and a revisit condition |
| Quality | An offline metric, an online metric and a release gate, each with a target |
| Reliability | Three or more complete failure rows covering every external dependency |
| Security | Two or more threats with controls, including authorisation enforced outside the model |
| Operations | Staged rollout with rollback triggers and a cost per unit of work |

Level calibration in the lab: **staff** needs 21 or more, no red flags,
every area at 2 or more, full trade-off marks and two evolution items;
**senior** needs 16 or more, no red flags, estimation and trade-offs at 2 or
more; **mid** needs 10 or more with at most one red flag.

The rubric checks structure and arithmetic. It cannot tell whether an idea
is wise. A well-formed answer with a bad architecture still scores well, so
pair it with a human mock.

## Run the lab

```shell
python -m labs.week_37.demo cases
python -m labs.week_37.demo mock tenant-copilot --seed 11
python -m labs.week_37.demo review labs/week_37/answers/outage-voice-weak.toml
python -m labs.week_37.demo review labs/week_37/answers/outage-voice-strong.toml
python -m pytest tests/test_week37_interview_lab.py -q
```

The weak answer shows all six red flags: no questions, a peak computed over
24 hours instead of 6, authorisation in the prompt, no rollback, one metric
and 52 minutes in a 45-minute round. Its follow-ups start at the shallow
rung of its weakest areas. The strong answer scores 24 of 24 and gets the
deepest rung in every area.

Then write your own. Run `mock` for a case, answer it aloud against the
clock, write the answer into a TOML file and `review` it. `review` exits 1
until you meet your target level.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your answer scores 24 of 24 on the lab rubric. Is the architecture good?</legend>
<label class="lesson-check-option"><input type="radio" name="w37-q14" value="0"><span>Yes, by definition.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w37-q14" value="1"><span>Not necessarily: the rubric checks structure and arithmetic, not whether ideas are wise. Pair it with a human mock.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q14" value="2"><span>Only if staff level.</span></label>
<label class="lesson-check-option"><input type="radio" name="w37-q14" value="3"><span>Only if under 45 minutes.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A well-formed answer with a bad architecture still scores well.</p>
</details>
</div>

## Practise with a partner

The interviewer runs `python -m labs.week_37.demo case <id> --facts` and
reveals facts only when asked. Their script:

1. Read the prompt and stop talking.
2. Answer questions from the facts; for anything else, say "you decide".
3. At minute 20, read the twist from `mock`.
4. Ask the follow-ups one at a time; push one rung deeper on any vague
   answer.
5. At minute 45, stop, and score with the rubric table above before
   discussing.

Swap roles. Interviewing teaches as much as answering, because you see how
vague answers sound from the other side.

## Interview answer: "Here's the prompt. Where do you start?"

"Before I draw anything I'd like to ask a few questions, because the answers
change the design. Who calls this, and what happens if it gives a wrong
answer? How many calls on a normal day and on the worst day, and how long
will a caller wait? Where do the outage estimates come from? ... Thanks. So
I'll assume 60,000 calls over a 6-hour storm with a peak factor of 3, which
is about 8 calls a second and 1,500 concurrent calls. The hardest
requirement is that a hazard report reaches a human within 2 minutes every
time, inside an 800 millisecond voice budget. I'll sketch the call path,
then I'd like to go deep on the escalation path, unless you'd prefer to
start with latency."

## Independent exercises

1. Answer `tenant-copilot` with a hosted API instead of self-hosting. Redo
   the cost per tenant per month and say at what traffic self-hosting wins.
2. In `catalogue-batch`, the API price rises 40%. Recompute backfill and
   nightly cost, and decide whether to switch to self-hosting.
3. Take `pr-review-agent` and write the full failure table, including what
   happens when an approval arrives after the branch has moved.
4. For `soc-triage`, design a red-team set of 50 cases. Which ten would you
   put in the release gate?
5. Write a design document for `claims-intake` in the lab's TOML format and
   reach `staff` with no red flags.
6. Pick the project you built in this roadmap. Present it as a design-round
   answer in 15 minutes, using the rubric to find its weakest area.

## Finish with evidence

You are done when you can show:

- a 45-minute recording of yourself answering a case you had not seen, with
  the round plan followed within 5 minutes;
- two written answers that reach `senior` or better in the lab with no red
  flags;
- a page of estimates you can redo from memory: traffic, Little's law,
  tokens and cost, KV cache, batch hours and a latency budget;
- your default and switch condition for every decision in the trade-off
  catalogue;
- answers to the third rung of every follow-up ladder for one case; and
- a scored partner mock and the list of what you will change next time.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Interviewers score signals: scoping, numbers, structure, judgement, quality, reliability, security, operability and communication.</li>
<li>Run the round to a plan, ask what happens when it is wrong, and name the hardest requirement early.</li>
<li>Show the inputs: traffic over active hours, Little’s law, cost per unit of work, KV bytes and stage budgets.</li>
<li>For every decision, give a default, a switch condition and the evidence you would collect.</li>
<li>Keep safety and authorisation in code, give every dependency a failure row, and roll out with triggers.</li>
<li>Answer follow-ups with mechanisms, handle twists in three moves, and correct yourself out loud.</li>
</ul>
</div>

## Sources and further reading

- [Week 23: GenAI system design]({{ '/weeks/week-23/' | relative_url }}) for
  the twelve-part answer spine this week builds on.
- [A Proof for the Queuing Formula: L = λW](https://doi.org/10.1287/opre.9.3.383)
  (Little, 1961).
- [Universals and cultural variation in turn-taking in conversation](https://doi.org/10.1073/pnas.0903616106)
  (Stivers et al., 2009) for typical gaps between conversational turns.
- [GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints](https://arxiv.org/abs/2305.13245)
  (Ainslie et al., 2023) for grouped-query attention and its KV cache saving.
- [Efficient Memory Management for Large Language Model Serving with PagedAttention](https://arxiv.org/abs/2309.06180)
  (Kwon et al., 2023) for KV cache as the serving bottleneck.
- [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/)
  for the threat categories used in the security area.
- [Service Level Objectives](https://sre.google/sre-book/service-level-objectives/)
  in Google's *Site Reliability Engineering* for SLOs and error budgets.
- [Week 37 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_37)
  for the cases, formulas, rubric, follow-ups and tests.
