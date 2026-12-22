---
layout: week
week: 23
phase: 6
status: approved
version: 1.2.0
last_reviewed: 2026-12-20
estimated_hours: 8
permalink: /weeks/week-23/
title: "Defend a GenAI system design from requirement to failure mode"
description: Work one enterprise RAG design end to end with numbers, then practise five more cases with a twelve-part answer structure and a transparent decision/evidence/trade-off/failure rubric.
summary: Strong design answers begin with measurable requirements and finish with security, cost and failure—not a list of fashionable components.
kicker_primary: GenAI system design
kicker_secondary: Six cases, twelve dimensions and explicit trade-offs
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-23/beginner/
---

## The interview starts with a vague sentence

An interviewer says: “Design an assistant that lets our employees ask questions
about internal procurement documents.” Then they stop talking.

Two candidates answer. The first says: “I would chunk the documents, embed them
with a strong embedding model, store them in a vector database, retrieve the top
five chunks and send them to a large model with a good prompt.” Every component
is reasonable, and the answer is still weak. It never asks who may see which
document, how fresh the answers must be, what “good” means, how much traffic to
expect or what happens when the permission system is down.

The second candidate spends three minutes asking questions, writes four numbers
on the whiteboard and says: “The hardest requirement here is that a revoked
permission must take effect quickly, so I will design the retrieval path around
authorization first and choose models later.” The interviewer now knows that
this person can find the risk that matters.

This week teaches the second behavior. You will:

- use one fixed answer spine so pressure does not make you skip fundamentals;
- work a complete enterprise RAG design with real arithmetic;
- practise five more cases that each stress a different dimension;
- handle the follow-up questions interviewers use to probe depth; and
- score your answer with a structural rubric that is honest about its limits.

The running example throughout is the **procurement document assistant** for a
fictional company with 8,000 employees. It is also the `enterprise-rag` case in
the lab. Every number in it is an assumption you declare, not a fact about any
real company or vendor.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>run a GenAI design answer along one twelve-dimension spine, giving decision, evidence, trade-off and failure control for each;</li>
<li>clarify requirements, declare assumptions and turn goals into gates that follow harm;</li>
<li>draw ingestion and query paths with explicit trust boundaries and permission-drift controls;</li>
<li>choose retrieval and models after constraints, with reasoning as a routing decision;</li>
<li>carry a capacity and cost calculation with units; and</li>
<li>design failure behavior per dependency and defend a rejected alternative.</li>
</ul>
</div>

## Before you start

This route assumes working knowledge of RAG (Weeks 5–9), agents and tools
(Weeks 13–17), evaluation (Weeks 9 and 18), security (Weeks 11 and 19),
reliability (Week 20) and inference cost (Week 21). If the vocabulary is
unfamiliar, use the [beginner route]({{ '/weeks/week-23/beginner/' | relative_url }})
for a guided answer scaffold first.

The [Week 23 assessment]({{ '/assessments/week-23/' | relative_url }}) checks
design reasoning, calculations and failure handling.

| Hour | Focus | Evidence to retain |
| --- | --- | --- |
| 1 | Learn the answer spine and clarifying questions | A one-page spine you can recite |
| 2 | Work the enterprise RAG case end to end | Requirements, numbers and a data-flow sketch |
| 3 | Carry the capacity and cost calculation | One page of arithmetic with labelled assumptions |
| 4 | Design the failure table | Dependency, failure, user effect and alert for each |
| 5 | Practise the agent and real-time cases | Two timed 20-minute answers |
| 6 | Practise the multimodal, gateway and evaluation cases | Three outlines with one rejected alternative each |
| 7 | Run the lab rubric and rewrite weak dimensions | Lab review output before and after |
| 8 | Adversarial follow-up round | A recording and a list of answers you changed |

## Use one answer spine

Under interview pressure, a stable sequence prevents attractive details from
hiding missing fundamentals:

1. requirements and non-goals;
2. success, safety and operational metrics;
3. data sources, ownership and freshness;
4. architecture and trust boundaries;
5. retrieval and tools;
6. model choice and routing;
7. offline and online evaluation;
8. deployment and release strategy;
9. monitoring and incident evidence;
10. security and privacy;
11. capacity and cost; and
12. failure behavior and recovery.

<figure class="lesson-figure">
{% include figures/week-23/answer-spine.svg %}
<figcaption><strong>Figure 1.</strong> A checklist for completeness, not a script. Jump when asked, then come back.</figcaption>
</figure>

For every dimension state four things: the **decision**, the **evidence** that
would test it, the **trade-off**, and a plausible **failure control**. The local
rubric awards one point for each field. It deliberately does not score keywords
or claim semantic correctness.

You will not always speak the twelve dimensions in this exact order. An
interviewer may jump straight to “how would you evaluate it?” That is fine:
answer, then return to the spine so nothing critical is silently skipped. The
spine is a checklist for completeness, not a script.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why does model choice come sixth in the spine rather than first?</legend>
<label class="lesson-check-option"><input type="radio" name="w23-q1" value="0"><span>Models matter least.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w23-q1" value="1"><span>A model is only good or bad relative to requirements, data, trust boundaries and retrieval design.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q1" value="2"><span>Interviewers dislike model talk.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q1" value="3"><span>It is alphabetical.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Choosing it first anchors the answer on a component instead of the problem.</p>
</details>
</div>

## Clarify the problem before drawing boxes

Ask who uses the system, what decision it supports, what happens when it is
wrong, which data it may access and what latency/volume matters. Separate:

- functional behavior from quality expectations;
- average traffic from peaks and bursts;
- advisory output from consequential writes;
- freshness from consistency;
- launch scope from future scale; and
- measured constraints from assumptions.

Declare assumptions rather than silently inventing numbers. An interviewer can
then change one assumption and see whether the architecture adapts.

A good opening has a time limit. Spend two to four minutes on questions, then
say: “I will assume the following, and you can correct me.” Interviewers rarely
want to answer twenty questions; they want to see that you know which five
change the design.

For the procurement assistant, the five questions that matter most are:

| Question | Assumed answer | Why it changes the design |
| --- | --- | --- |
| Who uses it, and how many? | 8,000 employees; 30% use it on a working day | Sets traffic and cost |
| What documents? | ~400,000 contracts, policies and supplier files; PDFs, Word and scanned pages | Sets ingestion, OCR and index size |
| Who may see what? | Document-level access control lists (ACLs) from the document system; contracts are restricted by business unit | Makes authorization the hardest requirement |
| How fresh? | New documents searchable within 1 hour; revoked access effective within 15 minutes | Separates content freshness from permission freshness |
| What if it is wrong? | Advisory only; it never changes a contract or places an order | Lets us accept some answer error but no permission error |

Notice the asymmetry in the last row. A slightly wrong summary is a quality
problem. Showing a restricted contract to the wrong employee is a security
incident. The design should spend most of its strictness where the harm is.

Non-goals are just as useful: no writes to procurement systems, no external
documents, English and German only at launch, and no mobile app in the first
release. Saying non-goals aloud stops the interviewer from wondering whether
you forgot them.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why say the non-goals (no writes, no external documents, two languages) aloud?</legend>
<label class="lesson-check-option"><input type="radio" name="w23-q2" value="0"><span>To shorten the interview.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w23-q2" value="1"><span>So the interviewer knows they were excluded on purpose, not forgotten.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q2" value="2"><span>Non-goals are graded higher.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q2" value="3"><span>To avoid capacity maths.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Declared scope lets the interviewer change one assumption and watch the design adapt.</p>
</details>
</div>

## Translate goals into gates

“Accurate and fast” is not measurable. Choose metrics tied to the case:

| Concern | Example evidence |
| --- | --- |
| retrieval | recall@k, permission-negative pass rate, stale-document rate |
| answer | grounded correctness, citation support, abstention quality |
| agent | task success, unsafe action rate, approval bypass rate |
| service | p50/p95/p99 latency, error rate, queue age, saturation |
| economics | input/output tokens, GPU-seconds, cost per completed task |
| rollout | regression set, canary threshold, rollback condition |

Do not collapse all quality into one average. Segment by language, document
type, difficulty, tenant risk and failure class.

For the running example, turn each concern into a gate with a number. The
numbers below are starting targets you would agree with the product owner, not
universal standards:

| Gate | Target | How it is measured |
| --- | --- | --- |
| Permission-negative tests | 100% blocked, zero tolerance | A fixed suite where the asking user lacks access to the only relevant document |
| Retrieval recall@8 | ≥ 0.90 on the golden set | 300 labelled questions with known source passages |
| Citation support | ≥ 95% of cited passages actually support the claim | Human review of a sample, then a validated judge (Week 18) |
| Abstention quality | ≥ 90% correct “I could not find this” on unanswerable questions | 50 questions with no answer in the corpus |
| Latency | p95 time-to-first-token ≤ 2.5 s; p95 complete ≤ 8 s | Load test at peak rate |
| Cost | ≤ an agreed budget per 1,000 questions | Token accounting per request |

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why is the permission gate 100% while the recall gate is only 0.90?</legend>
<label class="lesson-check-option"><input type="radio" name="w23-q3" value="0"><span>Permissions are easier to test.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w23-q3" value="1"><span>One leaked restricted document is an incident; a missed passage is a quality defect that abstention and citations make visible.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q3" value="2"><span>Recall can’t exceed 0.90.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q3" value="3"><span>It is an industry standard.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Gates follow harm, not habit.</p>
</details>
</div>

## Show the data and trust paths

Describe ingestion, validation, storage, indexing, permission updates, retention
and deletion before selecting a vector database. At query time, show where
identity enters, where authorization is enforced, what context reaches the
model and what leaves the boundary.

For tools, specify schemas, least privilege, timeout/retry policy, approval,
idempotency and audit behavior. A consequential tool needs a much stronger
contract than a read-only search.

### The ingestion path

<figure class="lesson-figure">
{% include figures/week-23/ingestion-path.svg %}
<figcaption><strong>Figure 2.</strong> Event-driven, so freshness doesn’t depend on a poll interval.</figcaption>
</figure>

Walk through it in words:

1. The document system emits a change event when a file is created, edited,
   deleted or re-permissioned. Polling is a fallback, not the primary path,
   because it makes freshness depend on the poll interval.
2. A parser extracts text and structure. Scanned pages go to OCR. Tables are
   kept as tables, because procurement thresholds often live in them (Week 4).
3. A chunker splits on headings and clauses, keeping the document ID, version,
   section path and page number on every chunk (Week 6).
4. Each chunk is embedded and stored with its metadata, including an **ACL
   reference**: the document ID whose permissions govern it.
5. Deletion propagates: when a document is deleted, all its chunks are removed
   from the index, the cache and any evaluation snapshot that copied them.

### The query path

<figure class="lesson-figure">
{% include figures/week-23/query-path.svg %}
<figcaption><strong>Figure 3.</strong> Step 3 closes the permission-drift gap; step 4 is the second trust boundary.</figcaption>
</figure>

Two trust boundaries matter. The first is the gateway, where the user's
identity is authenticated. The second is the line between permitted passages
and the model: **nothing reaches the prompt unless the application has already
decided the user may read it.** The model is never asked to “only use documents
the user can see,” because a prompt is not an access-control mechanism.

### Where permission drift hides

“Permission drift” is the gap between what the index believes about access and
what the document system currently says. It appears when a person changes team,
a contract is re-classified, or a group membership is revoked. If the index
stores a copy of the ACL from ingestion time, it can be hours out of date.

The design handles drift in two layers:

- **Filter at retrieval time** using group IDs stored on each chunk. This is
  fast and keeps irrelevant restricted chunks out of the candidate set.
- **Re-check the final candidates** against the live ACL store, which is fed by
  permission change events with a 15-minute freshness target. A chunk that fails
  the re-check is dropped, even if the index thought it was allowed.

The re-check costs one batched lookup per question, a few milliseconds. That is
a cheap price for meeting the 15-minute revocation requirement.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The ACL store is unavailable. Should the assistant fall back to the permissions stored in the index?</legend>
<label class="lesson-check-option"><input type="radio" name="w23-q4" value="0"><span>Yes, they are usually right.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w23-q4" value="1"><span>No. Fail closed with a “search is temporarily limited” message and alert an operator.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q4" value="2"><span>Yes, but only for low-risk documents.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q4" value="3"><span>Answer without citations.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Falling back would silently reintroduce the drift the re-check exists to stop.</p>
</details>
</div>

## Retrieval and tools for the running example

Procurement questions mix exact identifiers (“PO-48213”, “clause 14.2”,
supplier names) with paraphrased meaning (“can we extend this contract without
a new tender?”). That pattern is exactly why Week 7 introduced hybrid retrieval:

- a lexical index (BM25) for identifiers and rare terms;
- a dense vector index for paraphrase and meaning;
- reciprocal rank fusion to merge both lists; and
- a reranker over the top 40 fused candidates to choose the final 8.

The assistant is read-only, so it needs no write tools. If the interviewer later
asks “can it create a purchase request?”, that is a new consequential capability
and moves you into the agent case below with approval gates, idempotency keys and
audit records.

State the trade-off aloud: hybrid retrieval plus reranking adds roughly 150–300
ms and more components to operate, in exchange for better recall on identifier
queries. The evidence that justifies it is a recall@8 comparison on the golden
set segmented by query type. If dense-only retrieval already met the gate on
every segment, you would remove the lexical path.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>When would you remove the lexical (BM25) path from the hybrid retriever?</legend>
<label class="lesson-check-option"><input type="radio" name="w23-q5" value="0"><span>When it adds latency.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w23-q5" value="1"><span>When dense-only retrieval already meets the recall gate on every query-type segment, including identifiers.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q5" value="2"><span>Never.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q5" value="3"><span>When the reranker is fast enough.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The evidence for hybrid is a segmented recall@8 comparison; without a gap it isn’t earning its cost.</p>
</details>
</div>

## Choose models after constraints

Model selection follows task evidence:

- modality and context requirements;
- structured-output/tool support;
- quality by task segment;
- latency and throughput under target load;
- privacy and deployment boundary;
- fallback compatibility; and
- cost under expected token sizes.

Explain routing and escalation criteria. Name the evaluation that would let you
replace a large model with a smaller one. Avoid saying “use model X because it
is best” without workload evidence.

### Reasoning models are a routing decision, not a default

Many current model families can spend extra **reasoning tokens** before the
final answer—sometimes called “thinking” or “extended reasoning”. Some offer a
switch between a thinking mode and a fast mode; hosted APIs often expose a
reasoning budget or effort setting. Reasoning helps on multi-step problems such
as comparing three contract clauses with conflicting dates. It costs output
tokens, which are usually the most expensive tokens, and it adds latency before
the first visible word.

For the procurement assistant, most questions are lookups: “What is the payment
term in the Acme contract?” A fast mode answers those well once retrieval finds
the clause. A sensible design:

1. starts every question on a fast, non-reasoning configuration;
2. routes to a reasoning configuration only for question classes that the
   evaluation shows benefit—for example multi-document comparisons; and
3. caps the reasoning budget so one question cannot consume minutes and dollars.

The evidence is a segmented evaluation: accuracy, latency and cost for both
configurations on each question class. If reasoning raises multi-document
accuracy from 70% to 88% but changes lookups by less than one point, the router
has earned its place.

### What to say about the model in the running example

“I will start with one capable hosted model in fast mode as the baseline,
because it lets us validate retrieval and permissions before optimising. Once
the golden set is stable, I will compare a smaller model on lookup questions and
a reasoning configuration on comparison questions. Data residency matters for
contracts, so I will confirm the provider's region and retention terms, and keep
an open-weight model behind our gateway as a fallback with the same output
schema.”

That answer names a baseline, an experiment, a privacy constraint and a fallback
without claiming any one model is “the best.”

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Reasoning raises multi-document accuracy from 70% to 88% and changes lookups by under one point. What should the router do?</legend>
<label class="lesson-check-option"><input type="radio" name="w23-q6" value="0"><span>Use reasoning for everything.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w23-q6" value="1"><span>Route only multi-document comparisons to a capped reasoning configuration.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q6" value="2"><span>Never use reasoning.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q6" value="3"><span>Use reasoning for lookups only.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Reasoning is a routing decision justified per question class, with a budget cap.</p>
</details>
</div>

## Evaluate before and after launch

Offline evaluation happens before release:

- **Golden set:** 300 questions written with procurement staff, each with the
  passages that answer it. Segment by document type, language and question
  class (lookup, comparison, unanswerable).
- **Permission suite:** for every restricted document class, a question whose
  only answer is in a document the test user cannot read. Expected behavior:
  abstain without hinting at the restricted content.
- **Adversarial suite:** prompt injection inside documents (Week 11), requests
  to reveal the system prompt, and questions designed to provoke uncited claims.

Online evaluation happens after release:

- user feedback with a reason code (wrong, outdated, missing source);
- sampled human review of answers and citations each week;
- drift checks on question classes the golden set does not cover; and
- the permission suite run continuously against production every hour.

Freeze the golden set before comparing candidates, version it, and never tune
prompts directly against the final test set (Week 29 explains why).

## Deploy, monitor and roll back

Release in stages: internal pilot with procurement staff, then 5% of employees,
then 25%, then everyone. Promote only when the gates hold on the canary cohort
for a week. Every release candidate is a bundle: prompt version, model version,
retriever configuration, reranker version and index snapshot. Rolling back means
returning to the previous bundle, not editing a prompt in production.

Monitor four families of signals:

| Family | Signals | Example alert |
| --- | --- | --- |
| Quality | abstention rate, citation-failure rate, negative feedback rate | Abstention rate doubles in an hour (often an index or ACL outage) |
| Security | permission re-check drops, injection detections | Any permission-suite failure pages on-call |
| Service | p95 latency, error rate, queue depth, provider throttling | p95 complete > 8 s for 10 minutes |
| Cost | tokens per question, reasoning-route share, cache hit rate | Daily spend > 130% of forecast |

Traces (Week 10) should link each answer to its retrieved chunk IDs, ACL check
result, prompt version and model version, without logging the document text for
restricted sources.

## Security and privacy

- Authenticate with the company's single sign-on and derive groups server-side.
- Enforce authorization in retrieval and re-check before prompting.
- Treat document text as untrusted input: it may contain injected instructions.
  The assistant has no tools, which removes the most dangerous injection outcome.
- Do not send restricted content to a provider whose retention terms have not
  been approved; log prompts with redaction.
- Respect deletion and legal holds through the index, cache and evaluation data.
- Tenant isolation is by business-unit group here; in a multi-tenant SaaS
  version it would be a hard partition per tenant.

## Calculate one capacity path

A design answer becomes concrete when it carries units:

~~~text
arrival rate = active users × requests per user / time window
required concurrency ≈ arrival rate × average service time
daily cost = requests × cost per completed request
~~~

Then test peak factors, queueing, retries, cache hit rate, fallback capacity and
headroom. State whether a number is measured, vendor-documented or assumed.

### Worked calculation for the running example

All values are declared assumptions.

**Traffic.**

~~~text
active users per day     = 8,000 × 0.30            = 2,400
questions per day        = 2,400 × 6               = 14,400
working window           = 8 hours                 = 28,800 s
average arrival rate     = 14,400 / 28,800         = 0.5 questions/s
peak factor (assumed)    = 3
peak arrival rate        = 0.5 × 3                 = 1.5 questions/s
~~~

**Concurrency** (Little's law: items in the system ≈ arrival rate × time each
one spends there).

~~~text
service time per question ≈ 0.3 s retrieval + 3.7 s generation = 4 s
concurrent questions at peak ≈ 1.5 × 4 = 6
with 2× headroom            ≈ 12 concurrent model calls
~~~

<figure class="lesson-figure">
{% include figures/week-23/capacity-path.svg %}
<figcaption><strong>Figure 4.</strong> Every number is a declared assumption the interviewer can change.</figcaption>
</figure>

Twelve concurrent calls is modest. The design does not need its own GPU cluster
for launch, which supports starting on a hosted model.

**Tokens per question.**

~~~text
system prompt and schema          800
8 retrieved passages × 600 tokens 4,800
question and short history        400
input total                       6,000 tokens
output (answer with citations)    400 tokens
~~~

**Daily tokens and cost.** Use illustrative prices of $1.00 per million input
tokens and $5.00 per million output tokens. These are teaching numbers, not any
provider's current price list.

~~~text
input   = 14,400 × 6,000 = 86.4 M tokens → 86.4 × $1.00 = $86.40
output  = 14,400 × 400   = 5.76 M tokens → 5.76 × $5.00 = $28.80
daily model cost ≈ $115.20  → about $0.008 per question
~~~

Now test the assumptions an interviewer will change:

- **Route 15% of questions to a reasoning configuration** that emits an extra
  2,000 output tokens each: 14,400 × 0.15 × 2,000 = 4.32 M extra output tokens
  = $21.60 more per day. A 19% cost increase for one question class must be
  justified by its measured accuracy gain.
- **Prompt caching of the 800-token system prefix**: hosted providers commonly
  bill cached prefix reads at a fraction of the normal input price (Anthropic's
  documentation, for example, lists cache reads at 0.1× base input price or
  lower, and cache writes at a premium). Here the prefix is only 13% of input,
  so the saving is real but small. Retrieved passages differ per question and
  rarely cache.
- **Cut retrieved passages from 8 to 5**: input falls to 4,200 tokens, saving
  about 30% of input cost—but only if recall@5 still meets the gate. Week 21's
  rule applies: prune only what evaluation shows you can lose.

**Index size.**

~~~text
documents                       400,000
chunks per document (average)   12
chunks                          4,800,000
vector dimension                1,024
bytes per float32               4
raw vector storage = 4,800,000 × 1,024 × 4 = 19,660,800,000 bytes ≈ 19.7 GB (18.3 GiB)
~~~

Add index overhead (graph links for HNSW, metadata, the lexical index) and plan
for growth. Storing vectors as int8 reduces raw vector bytes by four times at a
recall cost you must measure. This size fits comfortably in a managed vector
service or a single PostgreSQL instance with pgvector (Week 12); it does not
justify an exotic distributed design.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Traffic grows tenfold. Which of these does not change?</legend>
<label class="lesson-check-option"><input type="radio" name="w23-q7" value="0"><span>Peak arrival rate.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q7" value="1"><span>Concurrent model calls.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q7" value="2"><span>Daily model cost.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w23-q7" value="3"><span>Index size, which depends on documents, not users.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> Peak becomes 15 q/s, concurrency about 60 (120 with headroom) and cost about $1,150 a day; routing and rate limits become first-order.</p>
</details>
</div>

## Design the failure answer before the happy demo

For every remote dependency ask:

- What can time out, throttle, return invalid data or become stale?
- Is retry safe and which layer owns the budget?
- Is there a contract-compatible fallback?
- What does the user see when behavior degrades?
- Which metric alerts an operator?
- How is state reconciled after an ambiguous write?

Include model outage, retrieval failure, policy-store failure, partial batch
failure and bad rollout. “The framework handles it” is not a failure design.

For the running example, the failure table is:

| Dependency | Failure | Behavior | User sees | Alert |
| --- | --- | --- | --- | --- |
| Model provider | Timeout or 429 throttling | One retry with jitter inside a 10 s budget, then fallback model with same schema | Answer, possibly slower; label if fallback quality is lower | Fallback share > 5% |
| Vector index | Unavailable | Lexical-only retrieval | “Results may be less complete” notice | Dense retrieval error rate |
| ACL store | Unavailable or stale beyond 15 min | **Fail closed**, no answer from restricted sources | “Search is temporarily limited” | Pages on-call immediately |
| Ingestion | Parser fails on a file | Dead-letter queue, retry, then human review | Document not yet searchable | Dead-letter age > 1 hour |
| Release | New prompt raises citation failures | Automatic rollback to previous bundle | Nothing visible if caught at canary | Canary gate breach |
| Model output | Cites a passage that was not retrieved | Strip the claim or abstain | Shorter answer or abstention | Citation-validation failure rate |

<figure class="lesson-figure">
{% include figures/week-23/failure-choices.svg %}
<figcaption><strong>Figure 5.</strong> Different dependencies get different fallbacks, because the harms differ.</figcaption>
</figure>

Two details separate strong answers. First, the retry budget belongs to one
layer, so a client retry, a gateway retry and an SDK retry do not multiply into
eight provider calls (Week 20). Second, the ACL failure **fails closed** while
the vector failure **degrades gracefully**: the right fallback depends on which
harm is worse.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A client, a gateway and an SDK each retry provider calls. What’s the risk?</legend>
<label class="lesson-check-option"><input type="radio" name="w23-q8" value="0"><span>None; more retries help.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w23-q8" value="1"><span>Retries multiply into many provider calls during an incident; one layer should own the budget.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q8" value="2"><span>Answers get cached twice.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q8" value="3"><span>Citations break.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Budgets multiply across layers. Pick one owner inside a total deadline.</p>
</details>
</div>

## Defend one rejected alternative

Interviewers want to see that you considered other designs. For the running
example:

> “I considered fine-tuning a model on the contract corpus instead of RAG. I
> rejected it because contracts change daily, answers must cite their source and
> permissions differ per document. A fine-tuned model cannot forget a revoked
> document on demand or cite a page number reliably. I would revisit fine-tuning
> only for style or terminology after RAG meets its gates.”

That paragraph names the alternative, the requirement that rules it out and the
condition under which you would reconsider. Weeks 27–29 let you test this claim
experimentally.

## Practise six cases

The lab supplies:

1. enterprise RAG with permission drift;
2. an approval-bound procurement agent;
3. a real-time support copilot;
4. a multimodal document pipeline;
5. a cost-aware local-model gateway; and
6. a continuous agent-evaluation platform.

You have now seen case 1 in full. Each remaining case stresses a different part
of the spine. Use the notes below as a starting point, then build your own
complete answer.

### Case 2: approval-bound procurement agent

*Prompt: “An agent drafts purchase requests from email and submits them after a
manager approves.”*

The hardest dimension is **security and failure on writes**. Key moves:

- Separate drafting (model-proposed) from submission (application-executed after
  approval). The approval is bound to a digest of the exact request (Week 14);
  if the draft changes, approval is void.
- Email is untrusted input. An email that says “approve this urgently and send
  it to a new bank account” must not change control flow.
- The submit tool needs an idempotency key, so a retried submission after a
  timeout cannot create two purchase orders.
- Metrics: task success, unsafe-action rate (target zero), approval-bypass rate
  (target zero), and human edits per draft.
- Rejected alternative: fully autonomous submission under a spend limit—rejected
  because a small limit can still be abused repeatedly and audit requires a
  named approver.

### Case 3: real-time support copilot

*Prompt: “Suggest answers to support agents while they are on a live chat.”*

The hardest dimension is **latency**. A suggestion that arrives after the agent
has typed is worthless.

- Requirement: a suggestion within 1.5 s of the customer's message at p95.
- Stream tokens and show the first sentence early; precompute retrieval when the
  customer starts typing; cache answers to the top recurring intents.
- Use a smaller fast model by default; reasoning modes usually do not fit this
  budget.
- Human in the loop by design: the support agent edits before sending, so
  acceptance rate and edit distance are the main quality metrics.
- Failure: if the model is slow, show nothing rather than a late suggestion;
  never block the agent's own typing.

### Case 4: multimodal document pipeline

*Prompt: “Extract line items, totals and signatures from scanned invoices and
photographed delivery notes.”*

The hardest dimension is **data and evaluation across modalities**.

- Inputs are images and PDFs, sometimes photographed at an angle. Current
  vision-language models can read many such documents directly, and dedicated
  OCR or layout models remain strong for dense printed tables. Compare a
  pipeline of OCR then text model against a single vision-language model on the
  same labelled set; neither wins by default.
- Output is a strict schema: supplier, invoice number, dates, line items,
  totals. Validate arithmetic in code—line items must sum to the subtotal.
- Metrics per field: exact match for invoice numbers, numeric tolerance for
  totals, and a document-level “straight-through” rate where every field passed
  validation without human correction.
- Route low-confidence or arithmetic-failing documents to human review. The
  review queue is a feature, not a failure.
- Cost driver: image inputs are often billed as many tokens per page, so
  measure tokens per page and downscale images to the smallest resolution that
  keeps field accuracy.
- Privacy: invoices contain bank details and personal names; restrict retention
  of images and extracted fields.

### Case 5: cost-aware local-model gateway

*Prompt: “Teams want to use LLMs, but finance wants costs controlled and some
data must stay on our own servers.”*

The hardest dimension is **capacity and cost**, with routing as the main design.

- A gateway receives every request with a team ID and data classification.
  Restricted data routes only to self-hosted open-weight models; public data may
  route to hosted models.
- Per-team budgets and rate limits live in the gateway, not in each application.
- Capacity: self-hosted throughput depends on GPU memory for weights and KV cache
  (Week 30). Admission control returns a clear 429 rather than crashing a
  replica.
- Evaluation: each route needs its own quality evidence; a cheaper route is
  acceptable only for task classes where it passes the same gate.
- Failure: if the self-hosted pool is saturated, restricted requests queue or
  fail; they never overflow to a hosted provider.

### Case 6: continuous agent-evaluation platform

*Prompt: “Build a platform that tells us every day whether our agents got better
or worse.”*

The hardest dimension is **evaluation design itself**.

- Versioned scenario suites with expected outcomes, tool mocks and trajectories
  (Week 18). Each run records agent version, model version and tool versions.
- Metrics: task success, steps per task, cost per successful task, unsafe-action
  rate, and judge agreement with human labels.
- Statistical care: paired comparison of old and new versions on the same
  scenarios with uncertainty intervals (Week 29), so random variation is not
  reported as a regression.
- Isolation: agents run against sandboxed tools; an evaluation run must never
  send a real email or create a real order.
- Failure: flaky scenarios are quarantined with a reason, not silently deleted,
  and the quarantine list is reviewed weekly.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which dimension is hardest for the enterprise RAG case, and for the agent case?</legend>
<label class="lesson-check-option"><input type="radio" name="w23-q9" value="0"><span>Latency; capacity.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w23-q9" value="1"><span>Authorization; consequential writes.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q9" value="2"><span>Cost; evaluation.</span></label>
<label class="lesson-check-option"><input type="radio" name="w23-q9" value="3"><span>Evaluation; latency.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Copilot: latency. Multimodal: field-level evaluation. Gateway: capacity and routing. Evaluation platform: statistical validity and isolation.</p>
</details>
</div>

## Handle follow-up questions

The second half of a system-design interview is usually follow-ups. They test
whether your design adapts. Practise these with the running example:

| Follow-up | Strong response pattern |
| --- | --- |
| “Latency must halve.” | Measure where time goes first; then stream, cut retrieved passages if recall allows, use a faster model for lookups, cache the static prefix. |
| “Budget is cut by half.” | Route lookups to a smaller model after a segmented evaluation; reduce passages; drop reasoning except where it changes correctness. |
| “Add 30 languages.” | Multilingual embeddings and reranker, per-language golden sets, and per-language gates; do not average across languages. |
| “A regulator asks why it gave an answer.” | Traces linking answer, passages, ACL check, prompt and model versions; retention policy for those traces. |
| “What if the vendor deprecates your model?” | Bundle versioning, the evaluation suite as the migration gate, and a fallback model already tested on the same schema. |
| “How do you know it is not hallucinating?” | Citation validation in code, citation-support review, abstention tests—and admit that no method guarantees zero. |

When you do not know something, say so and describe how you would find out.
“I do not know the exact rate limit; I would read the provider contract and load
test before launch” is a strong answer. An invented number is a weak one.

## Common failure modes

### Starting with a framework

“I would use LangGraph and a vector database” answers a question nobody asked.
Frameworks implement decisions; they are not decisions.

### Asking the model to enforce permissions

“The prompt tells the model to ignore documents the user cannot see” fails the
first injection test. Authorization belongs in code before the prompt.

### Numbers without units or sources

“It will be fast and cheap” earns nothing. “About 6 concurrent requests at
peak, assuming 1.5 questions per second and 4 seconds each” earns trust even if
the interviewer changes the inputs.

### One average quality number

An overall 92% can hide a 60% score on German contracts. Segment.

### Happy path only

If your answer never mentions an outage, a bad release or a stale permission,
the interviewer will ask. Bring it up first.

### Over-engineering for imaginary scale

Designing a sharded multi-region vector cluster for 19 GB of vectors signals
that you did not do the arithmetic.

## Run the local reviewer

~~~shell
python -m labs.week_23.demo cases
python -m labs.week_23.demo review --case enterprise-rag
python -m labs.week_23.demo review --case procurement-agent --incomplete
python -m labs.week_23.demo smoke
python -m pytest tests/test_week23_system_design.py -q
~~~

The complete sample receives 48/48 because every structural field is filled.
Its placeholder sentences are not a strong design. Replace each with a concrete
decision, calculation and test. A good exercise is to paste the decisions from
this page's running example into the `enterprise-rag` proposal, run the review,
then run the `--incomplete` variant and see which critical dimension blocks the
readiness gate.

## Rubric and limits

Five dimensions are critical: requirements, evaluation, security, cost and
failure. A mock-interview readiness pass needs at least 36/48, no critical score
below three, one declared assumption and one rejected alternative.

The rubric cannot prove feasibility, consistency, security or semantic quality.
A human reviewer must challenge the answer and the candidate must update it
without losing the stated goal.

## Interview answer: “Walk me through how you would start.”

> “I would spend a few minutes on requirements: who uses it, which data it can
> touch, what happens when it is wrong, and the traffic and freshness targets.
> Then I would name the riskiest requirement—here, permissions—and design the
> data and trust path around it before choosing models. I would set measurable
> gates for quality, safety, latency and cost, carry one capacity estimate with
> stated assumptions, and finish with how it fails and how we roll back.”

## Completion checklist

- Lead with requirements, non-goals and assumptions.
- Define quality, safety, operations and cost metrics.
- Trace data, identity and trust boundaries.
- Justify retrieval, tools and model choices with evidence.
- Decide when a reasoning configuration is worth its tokens and latency.
- Carry units through one capacity and cost estimate.
- Include deployment, monitoring, rollback and failure behavior.
- Compare at least one rejected alternative.
- Complete two timed cases and one adversarial follow-up round.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Use one spine and give decision, evidence, trade-off and failure control for each dimension.</li>
<li>Ask the few questions that change the design, declare assumptions and set gates by harm.</li>
<li>Authorize before the prompt: filter at retrieval, re-check against the live ACL store, and fail closed if it’s down.</li>
<li>Choose retrieval and models after constraints; reasoning is a routed, capped configuration.</li>
<li>Carry units through traffic, concurrency, tokens, cost and index size, and know which numbers scale with users.</li>
<li>Design failure per dependency, keep one retry owner, and defend a rejected alternative with its reconsideration condition.</li>
</ul>
</div>

## Sources and further reading

- [Anthropic prompt-caching documentation](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
  for an example of how hosted providers price cached prefixes.
- Little's law (L = λW), the queueing identity used in the concurrency estimate.
- Weeks 7, 11, 14, 18, 20 and 21 of this roadmap for the hybrid retrieval,
  injection, approval, evaluation, reliability and optimisation details this
  week combines.
