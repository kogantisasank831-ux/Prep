---
layout: week
week: 24
phase: 6
status: approved
version: 1.2.0
last_reviewed: 2026-12-20
estimated_hours: 8
permalink: /weeks/week-24/
title: "Defend project impact without inventing certainty"
description: Build one evidence record, rewrite a weak story into a strong one, produce 2-minute, 10-minute and deep-dive versions, and rehearse technical, failure, leadership and ownership questions.
summary: A credible project story separates personal work, team results, evidence sources, decisions, failures and limitations.
kicker_primary: Project storytelling and mock interviews
kicker_secondary: Grounded claims, three depths and adversarial follow-ups
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-24/beginner/
---

## Two answers to the same question

“Tell me about a project you are proud of.”

**Answer A:** “I built a RAG chatbot for our procurement team using LangGraph,
pgvector and GPT. It improved efficiency by 40% and everyone loved it. I
handled pretty much everything end to end.”

**Answer B:** “Our analysts spent about two hours per supplier review collecting
contract and policy documents by hand. I owned retrieval and evaluation for a
read-only assistant; two colleagues owned ingestion and the interface. The
hardest requirement was permissions—analysts must never see another business
unit's contracts—so I filtered at retrieval time and re-checked against the
live access list. On our 300-question evaluation set, grounded-answer
acceptance went from 71% with our first prompt-only design to 89%. Review
preparation time fell to about 50 minutes in the pilot team's own tracking,
though the pilot was only eight analysts, so I treat that as an early signal.
The biggest thing I'd change is that we built the evaluation set two months
too late.”

Answer A sounds confident and collapses under the first follow-up: 40% of
what, measured how? Which part was “pretty much everything”? Answer B is
longer by thirty seconds and survives an hour of questions, because every
claim has an owner, a number with a source, and a stated limit.

This week turns your own project into Answer B. Everything in Answer B is
fictional; the structure is what you keep.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>build one evidence record and generate every version of a project story from it;</li>
<li>attribute each claim honestly as individual, team, organization or estimate;</li>
<li>tell the same project at two-minute, ten-minute and deep-dive depth;</li>
<li>defend a technical decision with six questions;</li>
<li>prepare GenAI-specific and uncomfortable follow-ups; and</li>
<li>tell leadership stories through observable behavior.</li>
</ul>
</div>

## Before you start

This route is for candidates who have project experience and need to present it
at lead-level depth. Use the [beginner route]({{ '/weeks/week-24/beginner/' | relative_url }})
for the first evidence inventory and STAR structure.

The [Week 24 assessment]({{ '/assessments/week-24/' | relative_url }}) checks
ownership, evidence, trade-offs, failure and leadership reasoning.

| Hour | Focus | Evidence to retain |
| --- | --- | --- |
| 1 | Evidence record | Every field filled with a source |
| 2 | Attribution audit | Each claim labelled individual, team or organization |
| 3 | Two-minute version | A recording and transcript |
| 4 | Ten-minute version | Outline with two decisions and one failure |
| 5 | Deep-dive defence | Answers to the six decision questions for two choices |
| 6 | Leadership stories | Five STAR stories |
| 7 | Run the lab rubric | Review output for your record |
| 8 | Adversarial mock | A list of answers you changed after the mock |

## Write evidence before narrative

An interview story should be a view over one source of truth—not a fresh set of
claims each time it is told. Record:

- situation and user/business problem;
- task and constraints;
- personal role and team boundary;
- actions personally taken;
- decisions, reasons, rejected alternatives and consequences;
- metrics with value, baseline, time window, source and attribution;
- a failure or disagreement and response;
- current limitation; and
- reflection and next step.

<figure class="lesson-figure">
{% include figures/week-24/evidence-record.svg %}
<figcaption><strong>Figure 1.</strong> Each story is a view over one source of truth, not a fresh set of claims.</figcaption>
</figure>

Remove confidential identifiers and obtain any employer approval required for
external discussion. Never move secrets, private data or proprietary code into
the practice file.

### A filled-in record (fictional)

| Field | Entry | Source |
| --- | --- | --- |
| Situation | Analysts spent ~2 h per supplier review gathering documents | Time study by team lead, 12 reviews, March |
| Task | Read-only assistant with citations; must respect business-unit permissions | Project charter |
| Role | I owned retrieval and evaluation; A owned ingestion; B owned UI and deployment | Charter RACI; my commits |
| Actions | Designed hybrid retrieval + reranking; built permission filter and live ACL re-check; built 300-question evaluation set with analysts | Design doc v3; eval repo |
| Decision 1 | Hybrid retrieval over dense-only | Recall@8 0.78 → 0.91 on identifier queries (eval run 14) |
| Rejected alternative | Fine-tuning on contracts—contracts change weekly and need citations | ADR-007 |
| Decision 2 | Fail closed when ACL service is unavailable | ADR-009; incident review |
| Metric | Grounded-answer acceptance 71% → 89% | Eval runs 3 and 22; same frozen set; **team** result |
| Metric | Review prep ~2 h → ~50 min | Pilot self-reported tracking, 8 analysts, 4 weeks; **organization**-reported, not controlled |
| Failure | Week 6: a stale ACL cache showed a restricted contract title in a citation list to one tester | Incident ticket; no customer exposure |
| Response | Added live re-check; added permission-negative tests to CI | PR links |
| Limitation | Evaluation set covers English only; German contracts untested | Eval README |
| Reflection | Should have built the evaluation set in week 1, not week 9 | Retro notes |

Notice the attribution column hidden in the sources: the 71%→89% is a team
result on a frozen set; the time saving is self-reported by a small pilot. Both
are usable—if described honestly.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>In the fictional record, what kind of evidence is “review prep ~2 h → ~50 min”?</legend>
<label class="lesson-check-option"><input type="radio" name="w24-q1" value="0"><span>A controlled individual result.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w24-q1" value="1"><span>A self-reported pilot result from 8 analysts over 4 weeks, attributable to the organization.</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q1" value="2"><span>A team result on a frozen set.</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q1" value="3"><span>An estimate.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Usable if described honestly: small, self-reported and not controlled, so an early signal.</p>
</details>
</div>

## Attribute impact honestly

Use language that matches evidence:

| Evidence | Safer phrasing |
| --- | --- |
| personally implemented and measured | “I implemented…; my test showed…” |
| shared team delivery | “I owned X; our team delivered Y…” |
| organization business result | “The program reported Y; my component contributed X…” |
| estimate or modelled value | “We estimated Y under these assumptions…” |

<figure class="lesson-figure">
{% include figures/week-24/attribution.svg %}
<figcaption><strong>Figure 2.</strong> Wording carries the evidence level. Interviewers listen for it.</figcaption>
</figure>

Do not turn a team outcome into “I achieved.” Do not turn correlation into
causation. If a number cannot be sourced, qualify it or remove it.

Common upgrades that interviewers detect immediately:

| Inflated | Defensible |
| --- | --- |
| “I improved accuracy by 18%.” | “Our grounded-answer acceptance rose from 71% to 89% on a frozen 300-question set; my retrieval changes accounted for most of the gain in our ablation.” |
| “It saved the company millions.” | “The pilot reported about 70 minutes saved per review; I haven't seen a company-wide figure.” |
| “I led the project.” | “I led the retrieval and evaluation workstream and ran the weekly quality review.” |

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your manager’s slide says “40% efficiency gain” and you don’t know how it was measured. What do you say?</legend>
<label class="lesson-check-option"><input type="radio" name="w24-q2" value="0"><span>“I delivered a 40% efficiency gain.”</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w24-q2" value="1"><span>“Leadership reported 40%; I don’t know the method, so I’d point to the evaluation numbers I can explain.”</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q2" value="2"><span>Leave numbers out entirely.</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q2" value="3"><span>“About 40%, roughly.”</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Attribute the number to its source and move to evidence you can defend.</p>
</details>
</div>

## Prepare three depths from the same facts

### Two minutes

Use situation, task, personal role, one action, one sourced result and one
limitation. This version earns the next question; it does not recite the entire
architecture.

A useful time budget: 20 seconds situation and task, 15 seconds role, 45
seconds the key action and decision, 25 seconds result with source, 15 seconds
limitation or learning. Answer B above follows it.

<figure class="lesson-figure">
{% include figures/week-24/two-minute-budget.svg %}
<figcaption><strong>Figure 3.</strong> Enough to earn the next question, not to recite the architecture.</figcaption>
</figure>

### Ten minutes

Add constraints, major decision and alternative, execution path, evaluation,
failure handling, leadership and reflection. Keep enough structure that an
interviewer can interrupt and branch.

Signpost the structure in the first sentence: “I'll cover the problem, two
design decisions, how we evaluated it, one thing that went wrong, and what I'd
change.” Then pause after each part. Interviewers want to steer.

### Deep dive

Add the remaining actions, decisions, metrics, capacity/cost evidence,
interfaces, rollout, monitoring and incident detail. Deep does not mean long
monologue—it means every important claim can survive a follow-up.

Prepare to draw the architecture from memory and point to where identity,
retrieval, the model and evaluation sit (Week 23's spine). Have one
calculation ready—tokens per question, cost per day, index size—with its
assumptions.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What is the job of the ten-minute version’s first sentence?</legend>
<label class="lesson-check-option"><input type="radio" name="w24-q3" value="0"><span>To list every tool used.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w24-q3" value="1"><span>To signpost the structure so the interviewer can interrupt and steer.</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q3" value="2"><span>To state the headline metric.</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q3" value="3"><span>To introduce the team.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> “I’ll cover the problem, two decisions, evaluation, one failure and what I’d change,” then pause after each part.</p>
</details>
</div>

## Defend a technical decision

<figure class="lesson-figure">
{% include figures/week-24/decision-questions.svg %}
<figcaption><strong>Figure 4.</strong> Answer all six for at least two decisions before the interview.</figcaption>
</figure>


For each major choice answer:

1. What requirement drove it?
2. Which alternatives were considered?
3. What evidence distinguished them?
4. What did the choice make harder?
5. How was failure detected?
6. Under which changed condition would you choose differently?

“We used LangGraph” is not a decision explanation. “We needed durable,
inspectable state between bounded nodes; we compared a simple service workflow,
accepted the orchestration overhead, and tested resume behavior” is defensible.

Worked example for Decision 1 in the record:

1. **Requirement:** analysts type contract numbers and clause references.
2. **Alternatives:** dense-only retrieval; BM25 only; hybrid.
3. **Evidence:** recall@8 on identifier queries 0.78 dense-only versus 0.91
   hybrid; equal on paraphrase queries.
4. **Harder:** two indexes to keep in sync; ~200 ms more latency with the
   reranker.
5. **Failure detection:** per-segment recall in the nightly evaluation.
6. **Would change if:** queries were almost all natural-language paraphrases, or
   latency budget fell below 1 s.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>In the worked example, what would make you drop hybrid retrieval?</legend>
<label class="lesson-check-option"><input type="radio" name="w24-q4" value="0"><span>A new vector database.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w24-q4" value="1"><span>Queries that are almost all paraphrases, or a latency budget under 1 s.</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q4" value="2"><span>A bigger model.</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q4" value="3"><span>Nothing could.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Stating the reversal condition shows the decision was evidence-driven, not habitual.</p>
</details>
</div>

## Prepare for GenAI-specific follow-ups

AI-engineering interviews add questions that general software interviews do
not. Prepare one sentence for each:

- “How did you know it wasn't hallucinating?” → citation validation, abstention
  tests, sampled human review; and admit no method guarantees zero.
- “Why not fine-tune instead?” → the requirement that ruled it out (changing
  facts, citations, permissions) and the condition that would change your mind.
- “How did you evaluate before launch?” → frozen set, segments, gates, who
  labelled it.
- “What did it cost per request?” → tokens and price assumptions.
- “What happened when the model provider changed versions?” → regression suite
  as the migration gate.
- “How did you handle prompt injection?” → untrusted document text, no write
  tools, approval for consequential actions.

## Prepare the uncomfortable questions

A lead interview should probe gaps:

- Which part did you personally code or decide?
- What would your teammate say you owned?
- How was the metric measured, and against which baseline?
- What failed first?
- Which safety or permission test failed?
- What did you disagree about?
- What trade-off did you accept?
- How would the system behave at ten times traffic?
- What would you remove if budget were halved?
- What limitation remains today?

Answer “I do not know” when appropriate, then explain how you would find out.
Confident invention is worse than a bounded gap.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An interviewer asks a question you can’t answer about your project’s metric. What is best?</legend>
<label class="lesson-check-option"><input type="radio" name="w24-q5" value="0"><span>Give a plausible number.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w24-q5" value="1"><span>Say you don’t know, then explain how you would find out.</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q5" value="2"><span>Change the subject.</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q5" value="3"><span>Quote the manager’s slide.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Confident invention is worse than a bounded gap.</p>
</details>
</div>

## Tell leadership stories with observable behavior

Prepare separate examples for ambiguity, disagreement, mentoring, incident
response and prioritisation. Use situation, action, result and learning. Avoid
personality labels; describe the decision, evidence, communication and outcome.

A leadership story should show how other people could act more effectively—not
only that the candidate completed a difficult technical task alone.

A fictional disagreement story, told well:

> **Situation:** Two months in, our product lead wanted to launch to all 400
> analysts because the demo looked good. **Action:** I disagreed because we had
> no permission-negative tests yet. Rather than argue in the meeting, I wrote a
> one-page note with three restricted-document test cases and ran them; one
> failed. I proposed a two-week delay with a specific gate: zero
> permission-negative failures and 85% grounded acceptance. **Result:** The lead
> agreed, we launched to a pilot of eight first, and the gate became part of our
> release checklist. **Learning:** Bringing a concrete test result changed the
> conversation from opinion to evidence; I now propose release gates at the
> start of a project instead of at the end.

It names the disagreement, shows respect for the other person's goal, uses
evidence, ends with a changed process, and reflects.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What made the fictional disagreement story strong?</legend>
<label class="lesson-check-option"><input type="radio" name="w24-q6" value="0"><span>The candidate won the argument.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w24-q6" value="1"><span>It used a concrete test result, proposed a specific gate and ended with a changed process.</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q6" value="2"><span>It blamed the product lead.</span></label>
<label class="lesson-check-option"><input type="radio" name="w24-q6" value="3"><span>It avoided mentioning the delay.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Evidence moved the discussion from opinion to a release gate others could use.</p>
</details>
</div>

## Run the evidence-grounded lab

~~~shell
python -m labs.week_24.demo story --depth two-minute
python -m labs.week_24.demo story --depth ten-minute
python -m labs.week_24.demo story --depth deep-dive
python -m labs.week_24.demo review
python -m labs.week_24.demo smoke
python -m pytest tests/test_week24_storytelling.py -q
~~~

The included supplier project and every number are fictional teaching data.
Replace the entire `ProjectEvidence` record; do not copy those metrics into a
real interview or résumé.

The rubric checks six visible categories: structure, ownership, evidence,
decisions, failure and reflection. It records provenance but cannot verify truth
externally or judge communication quality.

Notice what the two-minute output does with its metric: it says “describe this
as our team's measured result” and names the evidence source. That is the habit
to copy into your own record.

## Mock-interview loop

1. Record the two-minute version.
2. Transcribe claims and mark their evidence source.
3. Remove filler and unsupported certainty.
4. Ask five follow-ups without notes.
5. Have a reviewer challenge ownership and causality.
6. Update the evidence record first, then regenerate all depths.
7. Repeat with a system-design case from Week 23.

## Common failure modes

- Spending 90 seconds of two minutes on background.
- “We” throughout, so the interviewer cannot find your contribution—or “I”
  throughout, claiming the team's work.
- Numbers with no baseline, window or source.
- A failure story whose failure was someone else's.
- Tool names in place of decisions.
- Memorised scripts that break when interrupted.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Write one evidence record first; every story depth is a view over it.</li>
<li>Phrase each claim at its evidence level: individual, team, organization or estimate.</li>
<li>Keep two-minute, ten-minute and deep-dive versions consistent and interruptible.</li>
<li>Defend decisions with requirement, alternatives, evidence, cost, detection and reversal condition.</li>
<li>Prepare GenAI follow-ups and uncomfortable questions; prefer “I don’t know, here’s how I’d find out” to invention.</li>
<li>Tell leadership stories through observable actions and changed processes.</li>
</ul>
</div>

## Completion checklist

- Maintain one evidence source for all story depths.
- Label personal, team and organization attribution.
- Attach source, baseline and window to every important metric.
- Rewrite at least three inflated claims into defensible ones.
- Explain two decisions with rejected alternatives using the six questions.
- Prepare answers to the GenAI-specific follow-ups.
- Include a real failure, limitation and learning.
- Prepare leadership examples beyond technical heroics.
- Survive five adversarial follow-ups without inventing facts.
- Remove or anonymise confidential material.
