---
layout: week
week: 39
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-20
estimated_hours: 10
permalink: /weeks/week-39/
title: "Advanced RAG: Self-RAG, corrective RAG and adaptive retrieval"
description: Learn how corrective RAG grades what was retrieved and fixes it, how Self-RAG critiques its own answers and abstains, and how adaptive RAG decides how much retrieval a question needs. Build all three over the same help-desk questions, calibrate the graders, and measure what each correction buys in accuracy and costs in calls and latency.
summary: Plain RAG trusts whatever it retrieves and always answers. Advanced RAG adds checks at three points. Before retrieval, decide whether and how much to retrieve. After retrieval, grade the passages and correct the search. After generation, check that the answer is supported and abstain when it is not. Each check costs model calls and latency, so add the ones your failures need and prove they work on questions you did not tune on.
kicker_primary: Advanced RAG
kicker_secondary: Self-RAG, corrective RAG and adaptive retrieval
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-39/beginner/
---

## Plain RAG trusts everything it retrieves

Larkspur Ferries, a fictional island ferry operator, gives its front-desk
staff an assistant called AskLarkspur. It searches a 22-passage staff
handbook and answers from the top four results. On most questions it is
fine. Then a member of staff asks:

- "Can I take my bicycle on the Orla ferry?" The handbook says *bike*, so
  keyword search never finds the bikes passage. The assistant answers from
  the vehicles passage and gets it wrong.
- "Is there Wi-Fi on the Orla ferry?" The handbook does not say. The answer
  is in a notice published last week, which is not in the index.
- "What does a season pass cost for the route that serves Hallow Bay?" The
  handbook has the answer, but in two places: one passage says which route
  serves Hallow Bay, another gives each route's pass price. One search
  cannot find both.
- "Do students get a discount?" Nothing anywhere says so. The assistant
  answers "20 percent off" anyway, from the model's memory, and puts a
  citation to the fares passage next to it.

<figure class="lesson-figure">
{% include figures/week-39/naive-failures.svg %}
<figcaption><strong>Figure 1.</strong> A naive pipeline retrieves for every question and always answers. None of its steps can notice that the passages are wrong, that one search is not enough, or that the answer is not in the passage it cites.</figcaption>
</figure>

None of these is a retriever bug you can fix by tuning `k` or swapping the
embedding model. They are control problems. The pipeline never asks
whether it should retrieve, whether what came back is any good, or whether
its answer is backed by what it cites. This week adds those three
questions, using three published designs:

- **Adaptive RAG** decides, before retrieval, how much retrieval a
  question needs: none, one step, or several.
- **Corrective RAG (CRAG)** grades the retrieved passages and corrects the
  search when they are poor, by refining them, searching elsewhere, or
  both.
- **Self-RAG** critiques its own candidate answers for relevance, support
  and usefulness, keeps the best and abstains when none is good enough.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>name the failure each technique targets, and where in the pipeline it acts;</li>
<li>explain CRAG's evaluator, its three actions, knowledge refinement and web fallback;</li>
<li>explain Self-RAG's reflection tokens and how the trained and prompted versions differ;</li>
<li>route questions by complexity and resolve a two-hop question through its bridge fact;</li>
<li>calibrate a grader on labelled pairs and choose thresholds from the cost of each error;</li>
<li>explain why a support check cannot catch a bad source, and what can; and</li>
<li>compare pipelines on correct, abstained and wrong answers, calls, latency and cost, on held-out questions.</li>
</ul>
</div>

## Before you start

This week builds on the RAG phase. You should know BM25, hybrid search and
reranking ([Weeks 7]({{ '/weeks/week-07/' | relative_url }}) and
[8]({{ '/weeks/week-08/' | relative_url }})), how to evaluate retrieval and
faithfulness separately ([Week 9]({{ '/weeks/week-09/' | relative_url }})),
tracing ([Week 10]({{ '/weeks/week-10/' | relative_url }})) and why
retrieved text is untrusted input
([Week 11]({{ '/weeks/week-11/' | relative_url }})). The control flow here
is a small graph with bounded loops, the same shape as
[Week 14]({{ '/weeks/week-14/' | relative_url }}) and
[Week 15]({{ '/weeks/week-15/' | relative_url }}). Latency and cost
budgets come from [Week 33]({{ '/weeks/week-33/' | relative_url }}).

If *retrieval*, *grader* or *abstain* are new words, read the
[beginner version]({{ '/weeks/week-39/beginner/' | relative_url }}) first.

The [Week 39 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_39)
runs five pipelines (closed-book, naive, CRAG, Self-RAG and adaptive) over
the same 32 tuning questions and 10 held-out questions. The graders are
deterministic rules standing in for model calls, so the lab runs offline
and in CI and every decision can be traced. The
[Week 39 assessment]({{ '/assessments/week-39/' | relative_url }}) draws ten
balanced questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | Where naive RAG fails | your own pipeline's failures sorted into the four kinds in Figure 1 |
| Hour 2 | CRAG: evaluator and actions | a `trace` of one Correct, one Ambiguous and one Incorrect question |
| Hour 3 | CRAG: refinement and web fallback | the source allowlist you would use, with reasons |
| Hour 4 | Self-RAG: reflection tokens | the four token types and what each one gates, from memory |
| Hour 5 | Self-RAG in production | the abstentions and their causes from `compare` |
| Hour 6 | Adaptive routing and multi-hop | the router confusion matrix and one two-hop trace |
| Hour 7 | Grader calibration | a threshold chosen from the precision and recall table |
| Hour 8 | Support versus truth | the forum experiment and what blocked it |
| Hour 9 | Cost and latency | a per-question budget and the checks that fit in it |
| Hour 10 | Held-out evaluation | the held-out table and a decision for AskLarkspur |

## Three questions at three points

It helps to place each technique by *when* it acts, because that tells you
what it can and cannot fix.

| When | Question asked | Technique | Fixes | Cannot fix |
| --- | --- | --- | --- | --- |
| Before retrieval | Should I retrieve, and how much? | Adaptive RAG | wasted retrieval on small talk; multi-hop questions | bad passages; unsupported answers |
| After retrieval | Is what I found any good? | Corrective RAG | irrelevant or missing passages; facts outside the index | answers the generator invents anyway |
| After generation | Is my answer backed and useful? | Self-RAG | unsupported or off-target answers (by abstaining or retrying) | facts nowhere in the index; untrustworthy sources |

They are not rivals. The lab's best pipeline uses all three ideas: route
first, grade and correct the retrieval, then check the answer.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The handbook has no passage about student discounts, and the generator answers "20 percent off" from memory. Which check is placed to stop that answer reaching the user?</legend>
<label class="lesson-check-option"><input type="radio" name="w39-q1" value="0"><span>The adaptive router, because it runs first.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q1" value="1"><span>Increasing <code>k</code> so that more passages are retrieved.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w39-q1" value="2"><span>A support check after generation, which finds the claim is not in any cited passage and abstains.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q1" value="3"><span>Knowledge refinement, which removes the irrelevant sentences.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The router only decides whether to retrieve, and refinement only shapes what the generator sees. If the generator still answers from memory, only a check on the answer itself (Self-RAG's IsSup, or a final support check) can catch it. In the lab, CRAG alone answers this question wrongly; Self-RAG and adaptive abstain.</p>
</details>
</div>

## Corrective RAG

Corrective Retrieval Augmented Generation (Yan and others, 2024) adds a
*retrieval evaluator* between the retriever and the generator. It scores
each retrieved passage for how well it serves the question, and the
scores decide what happens next.

### The evaluator

In the paper the evaluator is a fine-tuned T5-large, about 0.77 billion
parameters, that scores each question–passage pair. It is deliberately
small: it runs once per passage on every request, so it has to be cheap.
In production you have three realistic options:

- a **cross-encoder reranker** you already run (Week 8), whose score is a
  relevance estimate you can threshold;
- a **small fine-tuned classifier** trained on your own labelled pairs,
  which is what the paper does; or
- an **LLM grader** with a narrow prompt ("reply with a number from 0 to
  1"), which needs no training data but costs a model call per passage.

Whichever you choose, the output must be a number or a fixed label you can
threshold, log and evaluate. An evaluator that writes a paragraph cannot be
put behind an `if`.

### Three actions

CRAG turns the scores into one of three actions with two thresholds:

- **Correct**: at least one passage scores at or above the *upper*
  threshold. Use the retrieved passages, refined.
- **Incorrect**: every passage scores below the *lower* threshold. Discard
  them and search elsewhere.
- **Ambiguous**: anything in between. Do both, and give the generator the
  refined passages and the external results together.

<figure class="lesson-figure">
{% include figures/week-39/crag-flow.svg %}
<figcaption><strong>Figure 2.</strong> CRAG's evaluator turns passage scores into one of three actions. Correct refines what was found, Incorrect replaces it with a web search, and Ambiguous does both.</figcaption>
</figure>

<figure class="lesson-figure">
{% include figures/week-39/bands.svg %}
<figcaption><strong>Figure 3.</strong> Two thresholds on the best passage score make three bands. The lab uses 0.3 and 0.6. Widening the middle band trades latency for fewer missed facts.</figcaption>
</figure>

Note the asymmetry: Correct needs only *one* good passage, but Incorrect
needs *every* passage to be poor. A single strong passage is enough to
answer from; giving up on the index needs stronger evidence.

### Knowledge refinement

Even a Correct passage carries sentences the question does not need. CRAG
*decomposes* each kept passage into short strips (in the paper, a sentence
or a few sentences each), scores every strip with the same evaluator,
drops those below a strip threshold and *recomposes* the rest in their
original order.

<figure class="lesson-figure">
{% include figures/week-39/strips.svg %}
<figcaption><strong>Figure 4.</strong> Decompose, filter, recompose. The generator sees two relevant sentences instead of seven, so there is less for it to misread or quote by mistake.</figcaption>
</figure>

Refinement is context compression (Week 8) driven by the same grader. Its
cost is one grader call per strip: in the lab, refinement is the largest
share of CRAG's model calls. That is why the paper's evaluator is small.

### Web search as a fallback

For Incorrect and Ambiguous, CRAG rewrites the question into a few search
keywords (the paper uses at most three) and runs a web search, preferring
authoritative pages. The results go through the same grading and
refinement.

In a company, "the web" usually means a second, wider source: public
notices, a ticketing system, a partner's API, a search engine restricted to
your own sites. Whatever it is, treat it as untrusted input (Week 11).
Search results can be wrong, out of date, or written to manipulate you. The
lab's simulated web contains a forum post that contradicts an official
notice and another that carries a prompt injection. Both are dropped by a
**site allowlist** before grading. Without the allowlist, the forum's
answer wins, as you will see later.

Two more production concerns come with a web fallback:

- **Data leaving your boundary.** The rewritten query goes to an outside
  service. Rewriting to keywords helps, but check that customer data
  cannot end up in a search query.
- **Freshness versus authority.** The web is where fresh facts are, which
  is why CRAG fixes the Wi-Fi question. It is also where unvetted facts
  are. Prefer fresh *and* authoritative: your own notices before anyone
  else's.

### What CRAG does not fix

CRAG improves what the generator reads. It does not change what the
generator does with it. When the evaluator says Incorrect and the web
search finds nothing useful either, the generator still receives a
question and an almost empty context, and a plain LLM answers anyway. In
the lab, CRAG correctly decides "Incorrect" for "What is the name of the
captain on the Orla ferry?", finds nothing, and then answers with a
confident invented name. You need a check after generation, or a rule
that empty knowledge means abstain.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The evaluator scores four retrieved passages 0.72, 0.18, 0.12 and 0.05, with lower = 0.3 and upper = 0.6. What does CRAG do?</legend>
<label class="lesson-check-option"><input type="radio" name="w39-q2" value="0"><span>Ambiguous, because three of the four passages are below the lower threshold.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w39-q2" value="1"><span>Correct: one passage is at or above the upper threshold, so it refines the retrieved passages and skips the web search.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q2" value="2"><span>Incorrect, because the average score is below 0.3.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q2" value="3"><span>Correct, and it also runs a web search to confirm the passage.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Correct needs any one passage at or above upper. The action is decided by the best score, not the average. Only Ambiguous and Incorrect search the web. Refinement then keeps the strips that matter, which will mostly come from the 0.72 passage.</p>
</details>
</div>

## Self-RAG

Self-RAG (Asai and others, 2023; ICLR 2024) trains one model to decide
when to retrieve and to critique its own output, by emitting special
*reflection tokens* as it generates.

### Reflection tokens

| Token | Values | Question it answers |
| --- | --- | --- |
| Retrieve | yes, no, continue | Would a passage help with the next segment? |
| IsRel | relevant, irrelevant | Does this passage help answer the input? |
| IsSup | fully supported, partially supported, no support | Is the generated segment backed by the passage? |
| IsUse | 1 to 5 | How useful is the response to the input, regardless of support? |

Retrieve decides *whether* to retrieve; the other three are critiques. IsRel
looks at the passage, IsSup at the link between passage and answer, and
IsUse at the answer alone. Keep the last two apart: a perfectly supported
answer can still miss the question (the bikes passage quoted for a car
question), and a useful-sounding answer can be unsupported.

### How the original model is trained

Self-RAG is trained in two stages. First, a *critic* model learns to
predict reflection tokens from examples labelled by a stronger model
(GPT-4 in the paper). Then the critic labels a large training corpus
offline, inserting retrieval decisions, passages and critique tokens, and
the *generator* is trained on that augmented text with an ordinary
next-token objective, its vocabulary extended with the reflection tokens.
At inference time the generator emits the tokens itself; the critic is not
needed. The paper released 7B and 13B models built on Llama 2.

### Inference: choosing among candidates

At inference, the model can retrieve when the probability of
Retrieve=yes passes a threshold you choose. It then processes several
passages in parallel, producing one candidate continuation per passage
with its own IsRel, IsSup and IsUse tokens. A *segment-level beam search*
ranks candidates by the generation's likelihood plus a weighted sum of
critique scores. The weights are set at inference time, so you can favour
support over fluency for a compliance assistant and the reverse for a
writing aid, without retraining. You can also apply *hard* constraints,
for example discarding any candidate whose IsSup is "no support".

<figure class="lesson-figure">
{% include figures/week-39/self-rag.svg %}
<figcaption><strong>Figure 5.</strong> The prompted Self-RAG loop used in the lab: decide, retrieve, filter, generate one candidate per passage, critique, then answer, retry once with a rewrite, or abstain.</figcaption>
</figure>

### Prompted Self-RAG in production

Most teams cannot train their own Self-RAG model, so the common production
version keeps the control flow and replaces each token with a separate
grader call: a router prompt for Retrieve, a relevance grader for IsRel, a
support grader for IsSup and a usefulness grader for IsUse. Framework
tutorials (LangGraph's, for example) popularised this pattern.

It works, but it is a different cost structure from the paper. A trained
model emits reflection tokens as part of generation, almost for free. The
prompted version pays one call per passage for IsRel and two per candidate
for IsSup and IsUse. In the lab, prompted Self-RAG averages about seven
model calls per question against one for naive RAG. Parallel calls keep
the added latency to a few grader round trips, but tokens and cost scale
with the number of passages.

### Abstention is a feature, and a cost

Self-RAG's most valuable behaviour in the lab is saying "I can't find
that". It abstains on all three unanswerable questions, where every
pipeline without an answer check invents something. It also abstains on
five answerable ones: four that need the web, which Self-RAG does not
search, and one multi-hop question it cannot resolve in a single lookup.
On the held-out set it abstains or misses on more handbook questions
because its usefulness bar rejects correct but partial quotes.

Treat abstention rate as a first-class metric next to accuracy. A wrong
answer that a passenger acts on (arriving at the wrong pier, packing a gas
cylinder) is usually far worse than "please check with the duty office",
but an assistant that abstains on a third of real questions will not be
used. The thresholds decide where you sit between the two, which is why
they must be calibrated (below), not guessed.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A candidate answer quotes the bikes passage word for word, but the question was about taking a car. Which critique should reject it?</legend>
<label class="lesson-check-option"><input type="radio" name="w39-q3" value="0"><span>IsSup, because the answer is not supported.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q3" value="1"><span>Retrieve, because retrieval was not needed.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w39-q3" value="2"><span>IsUse (and IsRel on the passage), because a fully supported quote that answers a different question is not useful.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q3" value="3"><span>None: a verbatim quote is always safe to return.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The quote is fully supported by its passage, so IsSup passes. The failure is relevance and usefulness: the passage should have been filtered by IsRel, and the answer scores low on IsUse because it does not respond to the question asked.</p>
</details>
</div>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why does the prompted version of Self-RAG cost more per question than the trained model described in the paper?</legend>
<label class="lesson-check-option"><input type="radio" name="w39-q4" value="0"><span>It retrieves more passages.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q4" value="1"><span>It cannot run calls in parallel.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q4" value="2"><span>It must fine-tune the model on every request.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w39-q4" value="3"><span>Each reflection token becomes a separate grader call, while the trained model emits the tokens as part of generation.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> The trained generator predicts IsRel, IsSup and IsUse inline, so critique adds tokens, not calls. Prompting a general model for each judgement adds one call per passage and two per candidate. Parallel calls hold latency down, but cost still grows.</p>
</details>
</div>

## Adaptive RAG

Adaptive-RAG (Jeong and others, NAACL 2024) starts from a simple
observation: questions differ in how much retrieval they need, and one
fixed pipeline is either wasteful on easy questions or inadequate on hard
ones.

### Route by complexity

A small classifier (T5-large in the paper; smaller versions did about as
well) predicts one of three labels for each question:

- **A**, no retrieval: the model can answer alone.
- **B**, single step: one retrieval, then generate.
- **C**, multi-step: interleave retrieval and reasoning over several steps
  (the paper uses IRCoT for this).

The training labels are made automatically. Run all three strategies on
each training question and label it with the simplest one that answers it
correctly; for questions none of them answers, fall back to the dataset it
came from (single-hop or multi-hop). On the paper's benchmarks the routed
system came close to always running the multi-step strategy at a fraction
of its time, and beat a binary retrieve-or-not rule.

<figure class="lesson-figure">
{% include figures/week-39/adaptive-router.svg %}
<figcaption><strong>Figure 6.</strong> The lab's adaptive pipeline. Small talk and arithmetic skip retrieval. Single-step questions get CRAG with a support check. Bridge questions resolve the bridge fact first, rewrite the question and then take the single-step path.</figcaption>
</figure>

Other adaptive designs decide *during* generation rather than before it.
FLARE (Jiang and others, 2023), for example, drafts the next sentence and
retrieves only when that draft contains low-confidence tokens, using the
draft as the query. Production systems also route between indexes (policy
documents versus a ticket database) or between RAG and a long-context call
over a single known document. The principle is the same: spend retrieval
where it changes the answer.

### Multi-hop questions and bridge facts

"What does a season pass cost for the route that serves Hallow Bay?" is a
*bridge* question. The answer depends on an intermediate fact (Hallow Bay
is served by the Cove route) that the question does not state. A single
search for the whole question finds the routes passage and the pass
passage, and the generator quotes whichever sentence overlaps most, which
in the lab is the wrong one.

The lab's multi-hop path does it in two steps:

1. **Hop 1.** Search for the bridge: "Which route goes to Hallow Bay?"
   Take the route named in a sentence that also names the place.
2. **Rewrite.** Replace the phrase in the question: "What does a season
   pass cost for the Cove route?"
3. **Hop 2.** Run the single-step path (CRAG plus support check) on the
   rewritten question, and return both claims with their sources.

The trace shows exactly this, and the answer cites both passages:

```text
classify: route = multi
retrieve: hop 1 'Which route goes to Hallow Bay?': hb-routes, hb-timetable, hb-tidepass, hb-fares
grade x1: bridge: cove route
rewrite x1: hop 2 question: 'What does a season pass cost for the Cove route?'
retrieve: top: hb-tidepass, hb-vehicles, hb-parking, hb-bikes
grade x4: evaluator: {'hb-tidepass': 1.0, 'hb-vehicles': 0.253, 'hb-parking': 0.706, 'hb-bikes': 0.253}
grade x6: refine: kept 4/6 strips
generate x1: 4 knowledge item(s)
critique x1: support check: full
answer: The Cove route links Port Ennis with Hallow Bay in 25 minutes. [hb-routes]
        A Cove route Tidepass costs £52. [hb-tidepass]
```

In production, decomposition is usually a model call ("list the facts you
need to look up, in order"), and IRCoT-style systems let each reasoning
step choose the next query. Cap the number of hops, log each hop's query
and result, and evaluate multi-hop questions as their own category: they
fail differently from single lookups.

### Router errors are silent

A router decides which checks a question gets, so its mistakes skip every
check downstream. On the lab's held-out set, "How much does it cost to
bring a surfboard?" goes to the no-retrieval path because *surfboard* is
not in the router's domain list. The model answers from memory ("free"),
and because no passage was retrieved there is nothing to check the answer
against. The correct answer, £4, was in the luggage passage all along.

Measure the router on its own, with a confusion matrix of labelled route
against predicted route, and bias it towards retrieval: sending small talk
through retrieval costs a little latency, while sending a policy question
to the closed-book path costs a wrong answer.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your router sometimes sends policy questions to the no-retrieval path. Which change most directly reduces the damage?</legend>
<label class="lesson-check-option"><input type="radio" name="w39-q5" value="0"><span>Raise CRAG's upper threshold.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w39-q5" value="1"><span>Bias the router towards retrieval when unsure, and measure its confusion matrix on labelled questions.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q5" value="2"><span>Add a support check to the no-retrieval path.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q5" value="3"><span>Retrieve more passages on the single-step path.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Misrouted questions never reach the CRAG thresholds or the retriever, so changing those does nothing. A support check on the no-retrieval path has no passage to check against. The fix is in the router: make the cheap error (unnecessary retrieval) more likely than the expensive one, and measure it.</p>
</details>
</div>

## Put it together as a bounded graph

The adaptive pipeline is a small state graph. Each node reads and writes a
typed state; conditional edges choose the next node from grader outputs;
every loop has a cap. This is the Week 15 pattern with RAG-specific nodes:

```python
@dataclass
class RagState:
    question: str
    route: Literal["none", "single", "multi"] | None = None
    passages: list[Passage] = field(default_factory=list)
    scores: dict[str, float] = field(default_factory=dict)
    action: Literal["correct", "ambiguous", "incorrect"] | None = None
    knowledge: list[Knowledge] = field(default_factory=list)
    answer: Answer | None = None
    retries: int = 0          # capped by config, never by the model


def next_step(state: RagState) -> str:
    if state.route == "none":
        return "answer_direct"
    if state.answer is None:
        return "retrieve" if not state.passages else "grade"
    if state.answer.support != "full":
        return "abstain"
    return "done"
```

Three rules keep it safe in production:

- **Code owns the loop.** A grader output selects among edges you wrote;
  it never names an arbitrary next step. Retries and hops have hard caps
  in configuration.
- **Every decision is logged.** Record route, passage scores, action,
  strips kept, rewrites, support verdicts and the final outcome on the
  trace (Week 10). When a user reports a wrong answer, you need to see
  which check let it through.
- **Every grader can fail.** Decide what a timeout or an unparseable reply
  means for each one. For the evaluator, treat it as Ambiguous; for the
  support check, abstain.

## Calibrate the graders

Thresholds like 0.3 and 0.6 are meaningless until you know what the grader
scores look like on *your* data. Calibration is cheap:

1. Collect real (question, retrieved passage) pairs from your logs or
   evaluation set.
2. Label each pair relevant or not. The lab derives labels from gold
   passages; with real traffic, label a few hundred by hand.
3. Score every pair with the grader and sweep a threshold, recording
   precision (of the pairs you keep, how many are relevant) and recall (of
   the relevant pairs, how many you keep).

The lab's grader on 80 labelled pairs (24 relevant):

| Threshold | Precision | Recall | Pairs kept |
| ---: | ---: | ---: | ---: |
| 0.1 | 0.38 | 1.00 | 63 |
| 0.2 | 0.60 | 1.00 | 40 |
| 0.3 | 0.73 | 0.92 | 30 |
| 0.4 | 0.79 | 0.79 | 24 |
| 0.5 | 0.84 | 0.67 | 19 |
| 0.6 | 0.88 | 0.63 | 17 |
| 0.7 | 0.93 | 0.54 | 14 |

Read the two thresholds against the table. The *lower* threshold decides
when a passage is thrown away, so it should keep recall high: at 0.3 the
grader keeps 92% of relevant passages. The *upper* threshold decides when
to skip the web search, so it should have high precision: at 0.6, 88% of
passages above it are relevant. Then check the end-to-end effect, because
grader precision is not answer accuracy:

| CRAG band (lower, upper) | Correct | Wrong | Web searches | Mean latency |
| --- | ---: | ---: | ---: | ---: |
| 0.3, 0.6 (lab default) | 32 | 0 | 9 | 2,295 ms |
| 0.1, 0.3 (lenient) | 28 | 3 | 8 | 2,196 ms |
| 0.5, 0.8 (strict) | 32 | 0 | 18 | 2,637 ms |
| 0.0, 0.0 (never search) | 24 | 6 | 0 | 1,871 ms |

The lenient band trusts weak passages and gets three answers wrong. The
strict band is just as accurate in-sample but doubles the web searches and
adds about 340 ms on average, a cost you would pay on every question. Pick
the band from the cost of each error in your setting, and repeat the
calibration when the corpus, the grader model or the traffic changes:
grader scores drift like any other model output.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your relevance grader has precision 0.95 and recall 0.55 at your current lower threshold. What is the likely symptom?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w39-q6" value="0"><span>Good passages are thrown away, so CRAG goes to the web or abstains on questions the index could answer.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q6" value="1"><span>Irrelevant passages reach the generator and cause wrong answers.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q6" value="2"><span>The router sends too many questions to the multi-hop path.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q6" value="3"><span>Nothing: high precision means the grader is well calibrated.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> Recall 0.55 means almost half the relevant passages score below the threshold and are discarded. The lower threshold should protect recall; lower it, or improve the grader, and watch the effect on web searches and abstentions.</p>
</details>
</div>

## Support is not truth

A support check answers one question: is this claim in the passage it
cites? It cannot tell you whether the passage is true. The lab makes the
point with one configuration change. Add the community forum to the
allowlist and ask about the Skerrin pier. CRAG finds the forum post
("South Quay again, ignore the North Pier signs"), the generator quotes
it, and the support check passes, because the answer is fully supported:
by a wrong page. Ask about student discounts and the same thing happens
with the forum post that carries a prompt injection.

<figure class="lesson-figure">
{% include figures/week-39/support-vs-truth.svg %}
<figcaption><strong>Figure 7.</strong> A support check sees the link between answer and passage. Whether the passage deserves trust is decided earlier, by which sources may enter retrieval at all.</figcaption>
</figure>

Trust is decided at the source gate: an allowlist of sites or
collections, provenance and freshness metadata on every passage, and
access control so a user only retrieves what they may see. Put
authoritative sources first, show the source and its date in the answer,
and treat any instruction-like text in retrieved content as data (Week 11).

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An answer is fully supported by its cited passage, but the passage is a forum post that is wrong. Which control should have stopped it?</legend>
<label class="lesson-check-option"><input type="radio" name="w39-q7" value="0"><span>A stricter IsSup threshold.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q7" value="1"><span>A higher IsUse threshold.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w39-q7" value="2"><span>The source gate: an allowlist or provenance rule that keeps untrusted sites out of retrieval.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39-q7" value="3"><span>A second support check by a different model.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Every support check, however strict and however many, compares the answer with the passage. The passage itself is the problem, so the fix is upstream: control which sources can be retrieved.</p>
</details>
</div>

## Cost and latency

Every check is a model call or a search. The lab's cost model is
illustrative (latencies and a token price set in `rag.toml`), but the
shape matches production:

| Pipeline | Correct | Abstained | Wrong | Model calls | Mean ms | p95 ms | $ per 1,000 questions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| closed-book | 4 | 0 | 28 | 1.0 | 1,100 | 1,100 | 4.80 |
| naive | 20 | 0 | 12 | 1.0 | 1,140 | 1,140 | 4.80 |
| crag | 24 | 0 | 8 | 8.3 | 2,245 | 2,940 | 14.15 |
| self-rag | 24 | 5 | 3 | 7.2 | 1,430 | 1,655 | 12.77 |
| adaptive | 32 | 0 | 0 | 8.7 | 2,295 | 3,595 | 14.70 |

(Tuning set, 32 questions. See the next section before believing the last
row.)

The adaptive pipeline costs about three times as much per question as
naive RAG and doubles mean latency. Its p95 is driven by multi-hop
questions and web searches, which stack a search round trip on top of
extra grading. Ways to pay less:

- **Make the evaluator small.** A cross-encoder or a fine-tuned small
  model, as in the CRAG paper, costs a fraction of an LLM call per
  passage.
- **Grade in parallel and refine less.** Grading strips is the biggest
  call count; grade passages first and refine only the top one or two.
- **Exit early.** Skip refinement when the best passage is very strong;
  skip the support check for extractive quotes.
- **Route away the easy cases.** Small talk and arithmetic should cost one
  call, as they do on the adaptive path.
- **Cache.** Web results for popular queries and grader scores for
  (question, passage) pairs can be cached with an expiry (Week 33).
- **Set a budget.** Give each request a latency and call budget; when the
  budget runs out, answer with what you have or abstain, but never loop.

## Run the lab

```shell
python -m labs.week_39.demo compare
python -m labs.week_39.demo compare --set heldout
python -m labs.week_39.demo trace q08 --pipeline self-rag
python -m labs.week_39.demo trace q26 --pipeline crag
python -m labs.week_39.demo trace q22 --pipeline adaptive
python -m labs.week_39.demo router
python -m labs.week_39.demo calibrate
python -m pytest tests/test_week39_advanced_rag.py -q
```

What to look for:

- `trace q08 --pipeline self-rag`: the first retrieval misses the bikes
  passage (BM25 does not know *bicycle* means *bike*), IsRel rejects
  everything, the rewrite maps the synonym and the retry finds it.
- `trace q26 --pipeline crag`: every handbook passage scores below 0.3, so
  the action is Incorrect. The web search returns the official notice and
  a forum post; the forum post is dropped before grading.
- `trace q22 --pipeline adaptive`: the two-hop path above.
- `compare`: CRAG fixes all four web questions, Self-RAG fixes all three
  unanswerable ones by abstaining, and only adaptive handles the multi-hop
  category.
- `router`: perfect on the tuning set, one miss on the held-out set.

## Evaluate and decide

Report three outcomes, not one accuracy number: **correct**, **abstained**
(safe, but unhelpful) and **wrong** (an answer someone may act on). Break
them down by question category, because each technique fixes a different
category and a single average hides that.

Then run the held-out set. Its ten questions were written after every rule
and threshold in the lab was set, and run once:

| Pipeline | Correct | Abstained | Wrong |
| --- | ---: | ---: | ---: |
| naive | 6 | 0 | 4 |
| crag | 7 | 0 | 3 |
| self-rag | 5 | 2 | 3 |
| adaptive | 9 | 0 | 1 |

The 32 out of 32 on the tuning set is what you get when you write rules
while looking at the questions. The held-out result is the honest one, and
its single error (the surfboard question) is a router miss that no other
check could see. A decision for AskLarkspur might read: ship the adaptive
pipeline with the official-sites allowlist; widen the router towards
retrieval; label 200 real questions before trusting any number; and alert
when the abstention rate moves by more than five points in a week.

## Know what this lab proves

It proves the control logic: how evaluator scores become CRAG actions,
what refinement keeps, how an allowlist filters web results, how Self-RAG's
critiques select or reject candidates, how a router and a bridge rewrite
handle multi-hop questions, and how each check adds calls and latency. All
of it is deterministic and under test.

It does not prove how real models behave. The graders are term-overlap
rules that understand only a short synonym list; a model grader is better
at paraphrase and worse at consistency. The generator quotes sentences
rather than writing. The "web" is seven fixed pages. The router is a
keyword list. Latencies and prices are a model, not measurements. The
tuning and held-out sets are small and written by the same author as the
rules. Swap in real graders using `prompts.py` and run the same
comparison on your own labelled questions before you draw conclusions.

## Common failure modes

- **Grading without calibrating.** Thresholds copied from a tutorial,
  never checked against labelled pairs.
- **Answering from empty knowledge.** CRAG decided Incorrect, the fallback
  found nothing, and the generator answered anyway.
- **An open web fallback.** No allowlist, so the most keyword-dense page
  wins, including forum posts and injected instructions.
- **Unbounded loops.** "Retry until the grader is happy" with no cap. Graders
  can disagree with themselves forever.
- **Reporting the tuning set.** Thresholds chosen on the evaluation set,
  then reported as accuracy.
- **Ignoring abstentions.** Wrong answers go down, abstentions go up, and
  nobody notices users have stopped asking.
- **Treating support as truth.** A supported answer from a bad source
  passes every answer-level check.
- **Hiding the router.** No route on the trace, so misrouted questions
  look like generator errors.

## Interview answer

> **"How would you make a RAG assistant more reliable once basic retrieval
> works?"**
>
> I'd start from the failures, sorted by where they happen. If questions
> that need no documents are going through retrieval, or multi-hop
> questions fail, that's routing: a small classifier that picks no
> retrieval, one step or multi-step, biased towards retrieving when
> unsure. If the passages are often wrong or missing, that's corrective
> RAG: grade each passage, refine the good ones to the relevant sentences,
> and when they're poor, rewrite the query and search a second source that
> I trust, behind an allowlist. If answers aren't backed by what they
> cite, that's a Self-RAG-style check after generation: verify support and
> abstain or retry once. Each check is a model call, so I'd calibrate the
> graders on a few hundred labelled pairs, choose thresholds from the cost
> of each error, cap every loop, log every decision, and report correct,
> abstained and wrong separately on questions I didn't tune on.

Follow-ups to prepare: the difference between CRAG's Correct, Ambiguous
and Incorrect, and why Correct needs only one good passage; the four
reflection tokens and why IsSup and IsUse are separate; why prompted
Self-RAG costs more than the trained model; how you would label data for
a router; why a support check cannot catch a bad source; and what you
would do when the abstention rate doubles after a deploy.

## Independent exercises

1. Add a sixth pipeline, `crag-checked`, that is CRAG with only the final
   support check. Which category does the check fix, and what does it
   cost?
2. Replace the keyword router with a rule that sends any question
   containing a number to retrieval. Re-run both sets and explain the
   change in the confusion matrices.
3. Make knowledge refinement grade only the top two passages. Measure the
   change in model calls and in correct answers.
4. Add a freshness rule: prefer a notice over a handbook passage when both
   answer the question and the notice is newer. Write a question that
   needs it.
5. Implement a FLARE-style variant: generate first, and retrieve only when
   the draft's support check fails. Compare its calls with adaptive.
6. Write ten held-out questions of your own, label them, and report all
   five pipelines on them, including the abstention rate.

## Finish with evidence

Keep these in your portfolio:

- your pipeline's failures sorted into the four kinds in Figure 1;
- one trace for each CRAG action, and one two-hop trace;
- the calibration table and the thresholds you chose, with reasons;
- the forum experiment, and the source rules you would ship;
- the cost and latency table and a per-request budget;
- the held-out comparison and a written decision.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Place each technique by when it acts: adaptive routing before retrieval, CRAG after retrieval, Self-RAG after generation.</li>
<li>CRAG grades passages into Correct, Ambiguous or Incorrect with two thresholds, refines kept passages to relevant strips, and searches a trusted second source when the index falls short.</li>
<li>CRAG improves what the generator reads, not what it does; without an answer check it still invents answers from empty context.</li>
<li>Self-RAG's tokens decide whether to retrieve (Retrieve) and judge the passage (IsRel), the support (IsSup) and the usefulness (IsUse). Prompted versions pay a call for each.</li>
<li>Adaptive RAG routes by complexity; multi-hop questions need their bridge fact first. Router errors skip every later check, so bias towards retrieval and measure the router.</li>
<li>Calibrate graders on labelled pairs: the lower threshold protects recall, the upper one protects precision.</li>
<li>A support check cannot catch a bad source; trust is decided at the source gate.</li>
<li>Report correct, abstained and wrong, with calls and latency, on held-out questions.</li>
</ul>
</div>

## Sources and further reading

- Yan, Gu, Zhu and Ling, [Corrective Retrieval Augmented Generation](https://arxiv.org/abs/2401.15884) (2024), and the authors' [code](https://github.com/HuskyInSalt/CRAG). The source for the evaluator, the three actions, decompose-then-recompose refinement, keyword rewriting for web search and Self-CRAG.
- Asai, Wu, Wang, Sil and Hajishirzi, [Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection](https://arxiv.org/abs/2310.11511) (ICLR 2024). The source for the reflection tokens, critic and generator training, and segment-level beam search with weighted critiques.
- Jeong, Baek, Cho, Hwang and Park, [Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity](https://arxiv.org/abs/2403.14403) (NAACL 2024), and its [code](https://github.com/starsuzi/Adaptive-RAG). The source for the three-way complexity classifier and its automatically built labels.
- Jiang and others, [Active Retrieval Augmented Generation](https://arxiv.org/abs/2305.06983) (FLARE, EMNLP 2023): retrieval triggered by low-confidence tokens during generation.
- Trivedi and others, [Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions](https://arxiv.org/abs/2212.10509) (IRCoT, ACL 2023): the multi-step strategy Adaptive-RAG routes to.
- The lab's graders, generator, router, questions and cost model are original teaching stand-ins. Larkspur Ferries, its routes and its documents are fictional.
