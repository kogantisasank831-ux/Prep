---
layout: week
week: 29
phase: 7
status: approved
version: 1.2.0
last_reviewed: 2026-12-20
estimated_hours: 8
permalink: /weeks/week-29/
title: "Compare base, prompted, fine-tuned and RAG systems fairly"
description: Freeze tasks and baselines, use task metrics and paired uncertainty, evaluate reasoning modes honestly, and keep human or LLM-judge evidence within its limits.
summary: A defensible model comparison uses the same uncontaminated cases, multiple metrics, segmented errors and explicit uncertainty.
kicker_primary: Model evaluation
kicker_secondary: Comparable baselines, contamination and human judgment
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-29/beginner/
---

## Three claims that are not yet evidence

At the end of Week 28, three teammates report:

- “The fine-tuned model is great—training loss is 0.02.”
- “Validation accuracy went from 71% to 94%.”
- “I tried it on ten clauses and it got them all right.”

None of these decides anything. The first is a training statistic. The second
does not say against which baseline, on which data, with what uncertainty. The
third is an anecdote with a sample of ten. This week turns claims like these
into a comparison that someone could act on—or reject—with confidence.

The running example compares candidates for the procurement extraction task on
the 150-clause unseen-family test set, and separately asks the question Phase 7
was designed to answer: for **factual** questions about contracts, does
fine-tuning beat retrieval?

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>write the decision, frozen test set, metric and gate before seeing results;</li>
<li>compare base, prompted, fine-tuned and RAG candidates under constant, fair conditions;</li>
<li>separate perplexity from task metrics and interpret precision, recall and F1 by business cost;</li>
<li>segment results, handle contamination and report paired bootstrap intervals;</li>
<li>evaluate reasoning modes with tokens, latency and seed variance; and</li>
<li>bound human and LLM-judge evidence with randomisation and agreement measures like kappa.</li>
</ul>
</div>

## Before you start

You need the Week 26 dataset and, for the real experiment, the Week 27–28
models. The [beginner route]({{ '/weeks/week-29/beginner/' | relative_url }}) introduces
the metric families. The [Week 29 assessment]({{ '/assessments/week-29/' | relative_url }})
checks fair comparison and limitations.

| Hour | Focus | Evidence to retain |
| --- | --- | --- |
| 1 | Write the decision and freeze the test | A one-paragraph evaluation plan |
| 2 | Choose metrics | Metric definitions and normalisation rules |
| 3 | Run the four candidates | Four prediction files and summaries |
| 4 | Segment and inspect errors | A segment table and ten annotated failures |
| 5 | Paired uncertainty | Bootstrap interval for each comparison |
| 6 | Reasoning mode and sampling variance | Accuracy, tokens and latency per mode |
| 7 | Human and judge evaluation | Agreement statistics |
| 8 | Write the conclusion | A decision memo with limitations |

## Start with a decision, not a leaderboard

Write the decision the evaluation supports: whether adaptation adds enough
domain behavior to justify its cost, whether RAG is better for changing facts,
or whether the prompted base already meets the release gate. Freeze the test
cases, metric definitions and thresholds before looking at final candidate
results.

For the running example the plan reads:

> **Decision:** whether to replace the hosted model with a self-hosted
> fine-tuned 0.6 B model for clause extraction.
> **Test set:** `gold_test.jsonl`, 150 clauses in the `summary` family, frozen
> on 2026-12-04, never used for tuning.
> **Primary metric:** all-fields exact match. **Gate:** ≥ 0.95 and JSON validity
> 1.00. **Secondary:** per-field accuracy, segment scores, latency and cost per
> 1,000 clauses.
> **Comparison:** paired against the prompted base; adopt only if the 95%
> interval for the difference excludes zero and the gate passes.

<figure class="lesson-figure">
{% include figures/week-29/evaluation-plan.svg %}
<figcaption><strong>Figure 1.</strong> Four decisions to make before any candidate is scored.</figcaption>
</figure>

Writing it first prevents the most common evaluation failure: choosing the
metric after seeing which one makes your favourite candidate win.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>After seeing the results, you notice per-field accuracy makes your fine-tune look better than exact match. What should you do?</legend>
<label class="lesson-check-option"><input type="radio" name="w29-q1" value="0"><span>Switch the primary metric.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w29-q1" value="1"><span>Keep the frozen primary metric and report per-field accuracy as secondary.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q1" value="2"><span>Report whichever is higher.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q1" value="3"><span>Drop both.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Choosing the metric after the results is the most common evaluation failure.</p>
</details>
</div>

## Hold the comparison constant

Evaluate these candidates on the same eligible examples:

1. unchanged base model;
2. prompted base model;
3. fine-tuned model with its exact template; and
4. RAG system with versioned retriever, corpus and prompt.

Keep decoding settings, output schema, time/cost measurement boundary and
failure policy explicit. Candidate-specific instructions may be necessary, but
record them: a weak base prompt makes the fine-tune comparison meaningless.
Require exactly one terminal result per candidate and example, including
timeouts, refusals and invalid outputs.

<figure class="lesson-figure">
{% include figures/week-29/candidate-matrix.svg %}
<figcaption><strong>Figure 2.</strong> Each candidate gets its best fair configuration, recorded.</figcaption>
</figure>

For extraction the commands are:

~~~shell
python labs/real_training/evaluate_extraction.py --model Qwen/Qwen3-0.6B --prompt minimal  --out runs/eval/base.jsonl
python labs/real_training/evaluate_extraction.py --model Qwen/Qwen3-0.6B --prompt fewshot  --out runs/eval/prompted.jsonl
python labs/real_training/evaluate_extraction.py --model runs/sft-lora/final --prompt trained --out runs/eval/sft.jsonl
python labs/real_training/evaluate_extraction.py --model runs/dpo/final    --prompt trained --out runs/eval/dpo.jsonl
~~~

Every candidate writes one row per test ID, including rows where the output was
not valid JSON. Invalid output scores zero; it is never silently dropped. The
script decodes greedily in fast mode so reruns are repeatable.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why does the prompted base get two worked examples but the fine-tuned model none?</legend>
<label class="lesson-check-option"><input type="radio" name="w29-q2" value="0"><span>To make the base win.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w29-q2" value="1"><span>Each candidate gets its best fair configuration; the fine-tune learned the format in training.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q2" value="2"><span>Examples are too long for the fine-tune.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q2" value="3"><span>It is a bug.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A deliberately weak base prompt would inflate the fine-tune’s gain.</p>
</details>
</div>

### Where RAG belongs in this comparison

RAG does not help extraction, because the clause is already in the prompt.
RAG matters for a different question type: “What is the notice period in our
Harbor Chemicals contract?” Here the answer lives in a document the model must
know about.

A fine-tuned model can only answer from what it memorised during training. If
the contract was amended last week, it answers with the old value, confidently,
and cannot cite where it came from. A RAG system retrieves the current contract
and cites it. That is why Path.md predicts “RAG outperforms fine-tuning for
factual knowledge”—and why that negative result for fine-tuning is still a
valuable experiment. The CI lab below constructs exactly this situation so you
can practise the comparison without a GPU.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A supplier contract was amended last week. Which candidate can answer “What is the notice period now?” and cite it?</legend>
<label class="lesson-check-option"><input type="radio" name="w29-q3" value="0"><span>The fine-tuned model.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w29-q3" value="1"><span>The RAG system, which retrieves the current contract.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q3" value="2"><span>The base model.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q3" value="3"><span>None of them.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A fine-tune answers from memorised training data, confidently and without a source.</p>
</details>
</div>

## Separate language-model loss from task success

Perplexity is exponentiated average token negative log-likelihood. It measures
how surprising held-out tokens are under a model and is only comparable when
tokenizer, token set and loss masking match. It does not directly measure
factual QA, instruction following or safety, and API-only/RAG systems may not
expose comparable token probabilities.

Use task-specific metrics for the behavior you need:

- exact match for canonical short answers or strict structured fields;
- schema-valid rate for structured output;
- precision, recall and F1 for classification;
- retrieval recall and citation support for RAG;
- task completion, unsafe action and escalation for agents; and
- latency and cost per accepted task for operations.

Publish exact normalisation rules. Exact match can reject a valid paraphrase,
while a loose substring rule can reward a wrong answer that happens to contain
the expected term.

For extraction, the rules are strict and simple: the output must parse as one
JSON object; each field must equal the gold value exactly (`45` matches `45`
but not `"45"`); a `<think>` block, if present, is stripped before parsing.
Should `"Harbor Chemicals Ltd"` match `"Harbor Chemicals"`? Decide before
looking at results and write the rule down.

## Interpret classification metrics with the use case

Define the positive class. Precision asks how many predicted positives were
correct; recall asks how many actual positives were found. F1 balances both but
does not encode business cost. Include confusion matrices, class support and
macro/weighted choices for multiclass tasks. Accuracy can look strong when the
important class is rare.

Work one example. Treat `auto_renews = true` as the positive class—missing an
auto-renewal can lock the company into another year. Suppose on 150 clauses:

| | Predicted renews | Predicted does not |
| --- | --- | --- |
| Actually renews (75) | 60 (true positive) | 15 (false negative) |
| Actually does not (75) | 10 (false positive) | 65 (true negative) |

~~~text
precision = 60 / (60 + 10) = 0.857
recall    = 60 / (60 + 15) = 0.800
F1        = 2 × 0.857 × 0.800 / (0.857 + 0.800) = 0.828
accuracy  = (60 + 65) / 150 = 0.833
~~~

<figure class="lesson-figure">
{% include figures/week-29/confusion-matrix.svg %}
<figcaption><strong>Figure 3.</strong> Positive class: <code>auto_renews = true</code>.</figcaption>
</figure>

Fifteen missed auto-renewals may matter far more than ten false alarms. The
business cost decides which number gates release; F1 alone cannot.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>In the confusion matrix, which metric directly counts missed auto-renewals?</legend>
<label class="lesson-check-option"><input type="radio" name="w29-q4" value="0"><span>Precision</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w29-q4" value="1"><span>Recall</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q4" value="2"><span>Accuracy</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q4" value="3"><span>Specificity</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Recall = 60 / (60 + 15) = 0.80; the 15 false negatives are the misses.</p>
</details>
</div>

## Segment before averaging

Report performance by task, source, language, difficulty, length, new versus
seen entity, answerability and safety category. A mean can improve while a
critical subgroup regresses. Keep a fixed regression suite plus a separately
versioned challenge set; do not repeatedly tune against the final test.

The script reports all-fields accuracy split by the gold renewal value. Add
your own segments: by payment term, by notice period, by clause length. A
common finding with this dataset is that errors cluster where payment and
notice values are both present and similar in size—exactly the “swapped”
mistake the DPO pairs targeted.

Read ten failures by hand for every candidate. Numbers tell you how often;
examples tell you why.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Mean accuracy improved but the long-clause segment regressed. What do you report?</legend>
<label class="lesson-check-option"><input type="radio" name="w29-q5" value="0"><span>Only the mean.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w29-q5" value="1"><span>Both, and read ten failures per candidate to see why.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q5" value="2"><span>Only the segment.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q5" value="3"><span>Neither until rerun.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A mean can improve while a critical subgroup regresses.</p>
</details>
</div>

## Exclude and investigate contamination

Compare evaluation fingerprints and near-duplicate signatures against all
training and retrieval corpora. Exclude declared contaminated cases from the
primary result and report them separately. Suspiciously high scores on known
phrasing are evidence to investigate, not a success to hide. A negative
contamination scan has bounded coverage.

The family split protects the extraction test structurally. Public benchmarks
are harder: popular benchmarks have often leaked into web-scale pretraining
data, which is one reason teams increasingly rely on private, recently written
evaluation sets.

## Add paired uncertainty

Because every candidate sees the same cases, compare paired correctness or
score differences. Bootstrap the example IDs to estimate an interval around
the mean delta. Report sample size and seed. An interval describes variation
within the supplied sample; it does not correct biased labels, missing segments
or dependence between near-duplicate examples.

Run it:

~~~shell
python labs/real_training/evaluate_extraction.py --compare runs/eval/prompted.jsonl runs/eval/sft.jsonl
~~~

Interpret an illustrative result. Suppose, on 150 paired clauses, the fine-tune
wins 18, loses 6 and ties 126:

~~~text
mean difference          = (18 − 6) / 150 = 0.08   (8 percentage points)
standard error (approx.) ≈ 0.032
95% interval (approx.)   ≈ [0.02, 0.14]
~~~

<figure class="lesson-figure">
{% include figures/week-29/paired-difference.svg %}
<figcaption><strong>Figure 4.</strong> Width proportional to count. Only the 24 disagreements move the difference.</figcaption>
</figure>

The interval excludes zero, so the improvement is unlikely to be noise *for
this kind of clause*. With only 30 test clauses and the same win rate, the
interval would be about twice as wide on each side and could easily include
zero. Small test sets make confident conclusions impossible, whatever the
point estimate says.

Notice that the paired view uses the 24 disagreements, not the 126 ties. Two
models with 80% and 88% accuracy could disagree on 8 examples or on 60; the
paired analysis tells you which.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Two models score 80% and 88% on the same 150 cases. Why compute a paired interval rather than compare the two accuracies?</legend>
<label class="lesson-check-option"><input type="radio" name="w29-q6" value="0"><span>It is faster.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w29-q6" value="1"><span>They could disagree on 8 or on 60 cases; the paired view uses those disagreements directly.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q6" value="2"><span>Accuracy can’t be compared.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q6" value="3"><span>Bootstrap needs pairs.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Paired analysis on the same IDs removes case-difficulty variation from the comparison.</p>
</details>
</div>

## Evaluate reasoning modes honestly

Many current models can switch between a fast mode and a thinking mode. Qwen3
models, for example, take an `enable_thinking` flag in their chat template, and
hosted APIs expose reasoning budgets. Evaluate the mode as a candidate in its
own right:

~~~shell
python labs/real_training/evaluate_extraction.py --model Qwen/Qwen3-0.6B --prompt fewshot --thinking --out runs/eval/prompted-think.jsonl
~~~

Three things change, and you must report all three:

1. **Accuracy.** Thinking may help hard cases and do nothing for easy ones.
   Segment by difficulty.
2. **Tokens and latency.** Thinking can multiply output tokens many times; the
   script records wall time, and you should log generated tokens.
3. **Variance.** Qwen3's model card advises sampling (not greedy decoding) in
   thinking mode, so the script samples with the recommended settings and a
   fixed seed. Sampled results vary between runs: run at least three seeds and
   report the mean and spread, or the comparison mixes signal with luck.

For a short extraction task the usual outcome is that thinking adds cost and
latency for little gain. For multi-step questions the balance can flip. The
point is to measure, per task.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Thinking mode is sampled, not greedy. How should you report it?</legend>
<label class="lesson-check-option"><input type="radio" name="w29-q7" value="0"><span>One run is enough.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w29-q7" value="1"><span>At least three seeds with mean and spread, plus tokens and latency.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q7" value="2"><span>Only the best seed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q7" value="3"><span>Accuracy only.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Otherwise the comparison mixes signal with luck, and hides the cost.</p>
</details>
</div>

## Run human pairwise evaluation carefully

For qualities that automated metrics miss, show reviewers the input and two
anonymised, randomised outputs. Use a rubric with win, loss, tie and critical-
error definitions. Collect multiple reviewers on a subset and report agreement,
ties and adjudication. Never let candidate name or output position determine the
presentation.

Pairwise preference is not absolute correctness. Reviewers can prefer confident
but unsupported prose, so retain factual and safety checks separately.

## Bound LLM-as-judge evidence

An LLM judge can scale rubric application, but it may be biased toward verbosity,
position, shared model style or reference phrasing. It is prompt- and version-
sensitive and can be vulnerable to instructions inside the candidate output.
Pin judge model and prompt, randomise positions, validate against human labels,
measure agreement and route material disagreements to people. Do not use one
unvalidated judge score as a release gate.

### Measure agreement, not just accuracy

Raw agreement can mislead when one label is common. **Cohen's kappa** corrects
for agreement expected by chance. Worked example: a human and a judge each mark
100 answers pass or fail.

~~~text
observed agreement           = 85 / 100 = 0.85
human pass rate              = 0.60;   judge pass rate = 0.65
chance agreement             = 0.60 × 0.65 + 0.40 × 0.35 = 0.53
kappa = (0.85 − 0.53) / (1 − 0.53) = 0.68
~~~

85% agreement sounds excellent; a kappa of 0.68 says the judge is useful but
imperfect. Also check *which* items disagree: a judge that fails mostly on
critical errors is unusable even with a high kappa.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Human and judge agree on 85 of 100 items; pass rates are 0.60 and 0.65. What is Cohen’s kappa?</legend>
<label class="lesson-check-option"><input type="radio" name="w29-q8" value="0"><span>0.85</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w29-q8" value="1"><span>0.68</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q8" value="2"><span>0.53</span></label>
<label class="lesson-check-option"><input type="radio" name="w29-q8" value="3"><span>0.32</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Chance agreement = 0.60×0.65 + 0.40×0.35 = 0.53; kappa = (0.85 − 0.53)/(1 − 0.53) ≈ 0.68.</p>
</details>
</div>

## Run the comparable synthetic evaluation

~~~shell
python -m labs.week_29.demo smoke
python -m pytest tests/test_week29_evaluation.py -q
~~~

The lab requires a complete candidate-by-example matrix, excludes a declared
contaminated case, calculates exact match, binary precision/recall/F1,
synthetic-token perplexity, segment scores, paired bootstrap deltas and separate
blind pairwise counts. The constructed ordering where RAG wins factual cases is
a teaching fixture, not evidence that RAG always wins.

## Write the evaluation conclusion

State which candidate meets which gate, the size and uncertainty of improvements,
regressed segments, invalid/failure rate, latency and cost, human/judge evidence,
contamination findings and limitations. A useful result can be “prompting is
sufficient” or “RAG beats tuning on current facts.” Negative results prevent
needless serving complexity.

A complete conclusion for the running example has this shape:

> On 150 unseen-family clauses the LoRA model reached X all-fields exact match
> versus Y for the prompted base (paired difference D, 95% interval [L, U],
> seed 29). JSON validity was V. The main remaining error is swapped payment
> and notice values in long clauses. DPO changed the score by E [interval].
> Thinking mode did not improve accuracy and raised latency by a factor of F.
> For factual contract questions, RAG answered amended contracts correctly where
> the fine-tune repeated superseded values. Recommendation: adopt the LoRA
> extractor behind a validation check; keep RAG for factual questions.

## Common failure modes

- Comparing a tuned model to a deliberately weak prompt.
- Dropping invalid outputs from the denominator.
- Tuning prompts or thresholds on the final test set.
- Reporting a single sampled run of a reasoning model.
- Using an unvalidated judge as the release gate.
- Treating overlapping intervals as proof of “no difference”—they mean the data
  cannot distinguish the candidates, which is a different statement.

## Interview answer: “How do you know your fine-tune is better?”

> “I freeze a held-out test set that differs from training in the way real
> inputs will, and evaluate base, best-prompted base, fine-tune and, for factual
> tasks, RAG on exactly the same items, counting invalid outputs as failures. I
> use a task metric decided in advance, segment the results, read the failures,
> and compare candidates pairwise with a bootstrap interval. If I use an LLM
> judge, I validate it against human labels first. Then I weigh the gain
> against latency and cost.”

## Completion checklist

- Freeze cases, metrics and thresholds before final comparison.
- Evaluate all four candidates on the same eligible records.
- Give the base model its best fair prompt.
- Keep perplexity separate from task and safety quality.
- Report class support, segments, invalid outputs and failures.
- Exclude and disclose contamination.
- Use paired deltas with bounded uncertainty.
- Evaluate reasoning modes on accuracy, tokens, latency and seed variance.
- Blind and randomise human pairwise review.
- Validate an LLM judge against people before using it.
- Include latency and cost per accepted task in the decision.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Freeze decision, test set, metric, gate and comparison rule before scoring candidates.</li>
<li>Give every candidate its best fair configuration and one terminal row per example; invalid output scores zero.</li>
<li>Perplexity is not task success; choose metrics and normalisation rules per behavior and business cost.</li>
<li>Segment before averaging, read failures, and exclude and report contamination.</li>
<li>Use paired intervals on the same IDs; small test sets cannot support confident conclusions.</li>
<li>Treat reasoning modes, human pairwise ratings and LLM judges as evidence with bounded, measured reliability.</li>
</ul>
</div>

## Sources and further reading

- [Efron and Tibshirani, *An Introduction to the Bootstrap*](https://doi.org/10.1201/9780429246593) for resampling intervals.
- [Zheng et al., “Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena”](https://arxiv.org/abs/2306.05685) for judge biases.
- [Qwen3-0.6B model card](https://huggingface.co/Qwen/Qwen3-0.6B) for thinking-mode switches and recommended sampling.
- Cohen, “A Coefficient of Agreement for Nominal Scales” (1960), for kappa.
