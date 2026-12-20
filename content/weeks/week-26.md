---
layout: week
week: 26
phase: 7
status: approved
version: 1.2.0
last_reviewed: 2026-12-20
estimated_hours: 8
permalink: /weeks/week-26/
title: "Build a reproducible and lawful training-data pipeline"
description: Gate rights, language, quality, duplicates, contamination, source balance and personal information before producing versioned sequences, with worked examples for each stage and a real family-split dataset.
summary: Model quality and risk inherit the data pipeline's provenance, exclusions, split discipline and reproducibility.
kicker_primary: Training-data engineering
kicker_secondary: Rights, quality, contamination and manifests
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-26/beginner/
---

## The data decides more than the model

Week 25 ended with a surprising result: a tiny transformer reached a validation
perplexity of 1.09, yet became steadily worse on clauses written in a style it
had never seen. Nothing was wrong with the optimiser. The data was wrong for the
question being asked: six repetitive templates, and a validation split that
shared those templates.

That is the normal situation in applied work. Most fine-tuning failures trace
back to data: unlicensed sources, duplicated examples, evaluation questions
leaking into training, personal information nobody meant to include, or one
source drowning out the rest. This week builds the pipeline that prevents those
failures and makes the dataset reproducible.

Start with rights. Record source owner, licence or contractual permission,
consent basis, permitted purpose, attribution, retention and deletion behavior.
Quarantine unknown rights. Automated filtering cannot make an unlicensed source
lawful.

The [beginner route]({{ '/weeks/week-26/beginner/' | relative_url }}) introduces
the pipeline in one pass. The [Week 26 assessment]({{ '/assessments/week-26/' | relative_url }})
checks decision order and limitations.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>order a data pipeline from snapshot and rights gate to grouped split, and explain why the order matters;</li>
<li>normalise text without changing its meaning and audit quality filters by their rejections;</li>
<li>deduplicate exactly and approximately before splitting, choosing thresholds per source;</li>
<li>check evaluation contamination and handle personal information with placeholders and deletion lineage;</li>
<li>declare source mixing and split by the strongest leakage group; and</li>
<li>write a reproducible manifest and a dataset card.</li>
</ul>
</div>

## Before you start

You should be comfortable with Python data handling, hashing and the Week 25
idea of document-level splits. There are two labs:

- `labs/week_26`: a deterministic CI pipeline over nine tiny records that shows
  every gate and rejection reason.
- `labs/real_training/make_dataset.py`: generates the synthetic procurement
  extraction dataset used by Weeks 27–30, split by phrasing family, with SFT,
  preference and gold files and a manifest.

| Hour | Focus | Evidence to retain |
| --- | --- | --- |
| 1 | Rights and source register | A table of sources with licence, purpose and retention |
| 2 | Parsing and normalisation | Before/after samples for three document types |
| 3 | Language and quality gates | Rejection counts with two examples per reason |
| 4 | Deduplication at three levels | Exact and near-duplicate counts |
| 5 | Contamination and PII | A contamination report and redaction counts |
| 6 | Mixing and grouped splits | Token share per source and the split rule |
| 7 | Run both labs | The CI manifest and the family-split dataset manifest |
| 8 | Dataset card | One page another engineer could audit |

## Treat the pipeline as a versioned product

An auditable flow is:

**snapshot → rights gate → parse → normalise → language/quality gates → deduplicate → contamination check → PII handling → source mixing → grouped split → tokenise/pack → manifest**

<figure class="lesson-figure">
{% include figures/week-26/pipeline-order.svg %}
<figcaption><strong>Figure 1.</strong> The order is part of the design: each gate protects the ones after it.</figcaption>
</figure>

Never silently discard records. Emit reason counts and representative samples
that reviewers can inspect without exposing sensitive content.

The order matters. Three examples:

- **Rights before everything.** Parsing an unlicensed source still copies it
  into your systems.
- **Deduplicate before splitting.** Otherwise one copy lands in training and its
  twin in validation.
- **Contamination before the final split.** A benchmark question found in the
  corpus must be removed before it can reach either partition.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why does the pipeline start from a snapshot rather than the live source?</legend>
<label class="lesson-check-option"><input type="radio" name="w26-q1" value="0"><span>Snapshots are smaller.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w26-q1" value="1"><span>A live folder changes; a snapshot ID plus content hashes lets someone rerun and get the same output.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q1" value="2"><span>Live sources can’t be parsed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q1" value="3"><span>It is faster.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Reproducibility needs immutable inputs, not just a seed.</p>
</details>
</div>

## Clean without erasing meaning

Parsing should preserve headings, tables, lists, code and document boundaries
when they matter. Normalisation can standardise Unicode and whitespace, but
aggressive boilerplate removal or punctuation stripping can destroy domain
meaning. Version every rule and test it on multilingual and structured cases.

A worked example from procurement text:

| Raw | Over-cleaned | Sensibly normalised |
| --- | --- | --- |
| `Net 30 – 2% discount if paid ≤10 days` | `Net 30 2 discount if paid 10 days` | `Net 30 – 2% discount if paid ≤10 days` (Unicode NFC, single spaces) |
| `Payment term \| 45 days` (table row) | `Payment term 45 days` | Keep the row structure, or render as `Payment term: 45 days` consistently |
| `Notice: 90 days` (non-breaking space) | unchanged, so exact dedup misses its twin | `Notice: 90 days` |

The over-cleaned version lost the percentage sign and the inequality: the
meaning changed. Normalisation should make equivalent text identical, not make
different text equivalent.

Language identification is probabilistic for short or mixed text. Use a
confidence policy and a review path. Quality filters can consider length,
character composition, repetition, broken markup and source-specific signals;
one score should not become an unexplained truth label.

Typical first-pass quality rules, each with a logged reason:

- fewer than N words (fragments, page headers);
- more than X% non-alphabetic characters (OCR noise, tables of numbers that
  lost structure);
- the same line repeated more than K times (boilerplate footers);
- unbalanced markup or truncated documents.

Look at 20 rejected examples per rule before trusting it. A “too many digits”
rule will happily delete price schedules—which, for a procurement model, may be
the most valuable documents you have.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend><code>Net 30 – 2% discount if paid ≤10 days</code> becomes <code>Net 30 2 discount if paid 10 days</code>. What went wrong?</legend>
<label class="lesson-check-option"><input type="radio" name="w26-q2" value="0"><span>Nothing; it is cleaner.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w26-q2" value="1"><span>Over-cleaning removed % and ≤, so the meaning changed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q2" value="2"><span>Unicode wasn’t normalised.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q2" value="3"><span>It should be lower-cased.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Normalisation should make equivalent text identical, not make different text equivalent.</p>
</details>
</div>

## Deduplicate at more than one level

- Exact hashes catch identical normalised text.
- Near-duplicate methods catch small edits or mirrored pages.
- Semantic comparison can find paraphrases but risks deleting legitimately
  distinct facts.

Run deduplication across train and held-out candidates before the final split.
Retain the chosen canonical record and its provenance. Deduplicating each split
independently leaves leakage between them.

### How near-duplicate detection works

The standard approach compares sets of overlapping word **shingles**. Take
5-word shingles of two clauses that differ by one word:

~~~text
A: "invoices shall be paid within 30 days of receipt by the buyer"
B: "invoices shall be paid within 45 days of receipt by the buyer"
~~~

Each has 8 five-word shingles. They share the 3 shingles that do not contain
the changed number, so the Jaccard similarity is 3 / (8 + 8 − 3) = 0.23. With
3-word shingles they share 7 of 10 each, giving 7 / 13 = 0.54. The shingle size
sets how sensitive the method is.

<figure class="lesson-figure">
{% include figures/week-26/shingles.svg %}
<figcaption><strong>Figure 2.</strong> Smaller shingles score one-word edits as more similar.</figcaption>
</figure>

Comparing every pair is too slow for millions of documents, so pipelines use
**MinHash** signatures plus **locality-sensitive hashing (LSH)** to find
candidate pairs whose estimated Jaccard exceeds a threshold (often around
0.7–0.8), then verify them.

Here is the important judgment: are A and B duplicates? For web text, two pages
differing by one number are probably mirrors. For contracts, “30 days” versus
“45 days” is the entire fact. Choose thresholds per source and check what the
deduplicator removed.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why deduplicate across train and held-out candidates before splitting rather than within each split?</legend>
<label class="lesson-check-option"><input type="radio" name="w26-q3" value="0"><span>It is faster.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w26-q3" value="1"><span>Deduplicating each split independently leaves twins across the split boundary.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q3" value="2"><span>Splits can’t be hashed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q3" value="3"><span>It changes token counts.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> One copy in training and its twin in validation is leakage.</p>
</details>
</div>

## Protect evaluation from contamination

Contamination occurs when training contains benchmark questions, answers or
close variants. Keep evaluation data access controlled, compare fingerprints
and near-duplicate signatures, and inspect suspiciously high scores. A failed
match does not prove absence; document method coverage and residual risk.

A practical contamination check:

1. Normalise and fingerprint every evaluation item (question and answer).
2. Search training candidates for exact fingerprints.
3. Search for long n-gram overlaps (for example any shared 13-gram), which catch
   an evaluation question embedded inside a longer training document.
4. Remove matches from training, not from evaluation, and record each removal.

The CI lab implements the exact-fingerprint step: its pipeline rejects any
record matching a declared evaluation text with reason `contamination` (the
smoke fixture contains none, so add one and watch it disappear). In the
real-training dataset the test split is protected structurally: test clauses use the `summary` phrasing family, which
is never generated for training.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A training document contains an evaluation question. What do you remove, and from where?</legend>
<label class="lesson-check-option"><input type="radio" name="w26-q4" value="0"><span>The question from the evaluation set.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w26-q4" value="1"><span>The matching content from training, recording each removal.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q4" value="2"><span>Both copies.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q4" value="3"><span>Nothing; it is rare.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Remove matches from training, not from evaluation, and note method coverage and residual risk.</p>
</details>
</div>

## Handle personal information deliberately

Minimise collection before redaction. Detect direct identifiers and review
contextual identifiers, secrets and confidential business data. Replace values
only when the token preserves useful structure. Record counts, not raw PII, and
provide deletion propagation through raw snapshots, derived datasets and model
artefact governance. Regex catches some emails and phones; it is not a complete
privacy programme.

Compare three treatments of one line:

~~~text
raw:          Contact Anna Weber at anna.weber@example.com or +49 30 1234567.
removed:      Contact at or .
placeholder:  Contact [PERSON] at [EMAIL] or [PHONE].
~~~

<figure class="lesson-figure">
{% include figures/week-26/pii-treatments.svg %}
<figcaption><strong>Figure 3.</strong> Placeholders keep the structure the model should learn.</figcaption>
</figure>

Removal leaves broken text that teaches the model odd grammar. Placeholders
keep the structure and teach the model that a contact appears there. The CI
lab's regex catches the email and phone but **not the name**; contextual
identifiers such as “the only female buyer in the Munich office” are harder
still. Treat automated redaction as a first layer with sampled human review.

Deletion is the hardest part. If a supplier asks for its data to be removed, you
must find every derived dataset and decide what happens to models already
trained on it. Store document IDs through every stage so the question can be
answered.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A supplier asks for its data to be removed. What makes that answerable?</legend>
<label class="lesson-check-option"><input type="radio" name="w26-q5" value="0"><span>A good regex.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w26-q5" value="1"><span>Document IDs carried through every stage, so derived datasets and trained models can be traced.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q5" value="2"><span>Deleting the raw folder.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q5" value="3"><span>Retraining from scratch every time.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Deletion lineage must be designed in; you can’t reconstruct it later.</p>
</details>
</div>

## Mix sources and split groups

Large sources can dominate training even when they add repetitive text. Declare
source weights or caps, observe accepted token counts and inspect representation
by language, domain, time and document type.

A worked mixing example:

| Source | Accepted tokens | Share without caps | Cap | Share after cap |
| --- | --- | --- | --- | --- |
| Supplier emails | 40 M | 80% | 15 M | 60% |
| Contracts | 8 M | 16% | — | 32% |
| Policies | 2 M | 4% | — | 8% |

<figure class="lesson-figure">
{% include figures/week-26/source-mix.svg %}
<figcaption><strong>Figure 4.</strong> Bar width is proportional to token share.</figcaption>
</figure>

Without a cap the model mostly learns email style. The right shares depend on
the target task; the point is that they are a **declared decision**, not an
accident of which folder was largest.

Split by the strongest leakage group: document family, customer, supplier,
thread, author or time boundary. Fit tokenizer/vocabulary state on training
only. Pack short documents efficiently only after deciding whether cross-
document attention is acceptable; preserve boundaries and masks.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Contracts from the same supplier share boilerplate. Split by document or by supplier?</legend>
<label class="lesson-check-option"><input type="radio" name="w26-q6" value="0"><span>By document; it gives more variety.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w26-q6" value="1"><span>By supplier, if the model must work for unseen suppliers; otherwise validation rewards memorised boilerplate.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q6" value="2"><span>Randomly by line.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q6" value="3"><span>It doesn’t matter.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Split by the strongest leakage group: the Week 25 failure again.</p>
</details>
</div>

## Synthetic and model-generated data

Many teams now generate training examples with a large model. That is legitimate
and often the only way to get enough examples, but it brings its own pipeline
requirements:

- **Rights.** Check the generating model's terms; some providers restrict using
  outputs to train competing models.
- **Provenance.** Record generator model, version, prompt and seed per example.
- **Correctness.** Generated labels can be fluent and wrong. Validate
  structured fields in code and sample for human review.
- **Diversity.** Generators repeat their favourite phrasings. Measure
  near-duplicate rates and phrasing variety, not just row count.
- **Evaluation separation.** Never generate test data with the same prompts and
  model that generated training data; the test then measures style matching.

The real-training dataset is synthetic in the simplest way—templates with random
values—which is why it is perfectly labelled but stylistically narrow. Its
family split makes that narrowness measurable instead of hidden.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Training data was generated by a large model. Should the test set be generated with the same model and prompts?</legend>
<label class="lesson-check-option"><input type="radio" name="w26-q7" value="0"><span>Yes, for consistency.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w26-q7" value="1"><span>No. The test would then measure style matching, not the task.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q7" value="2"><span>Only if seeds differ.</span></label>
<label class="lesson-check-option"><input type="radio" name="w26-q7" value="3"><span>Yes, if labels are validated.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Keep generation provenance per example and separate evaluation generation from training generation.</p>
</details>
</div>

## Make the output reproducible

A useful manifest includes input snapshot IDs and hashes, code/runtime version,
configuration digest, filter/rejection counts, source/token distribution,
split rule and seed, tokenizer identity, sequence policy, output hashes and
known limitations. Re-running against the same immutable inputs should produce
the same manifest.

The real-training generator writes `manifest.json`:

~~~json
{
  "seed": 2026,
  "per_family": 150,
  "split_families": {
    "train": ["formal", "short", "plain", "numbered", "email", "legal"],
    "validation": ["table"],
    "test": ["summary"]
  },
  "counts": {"train": 900, "validation": 150, "test": 150},
  "note": "Synthetic data. Suppliers and terms are invented."
}
~~~

Running the generator twice with the same seed produced byte-identical files
when verified on 2026-12-04. Add output file hashes when you adapt it to real
data.

## Run the bounded pipeline

~~~shell
python -m labs.week_26.demo smoke
python -m pytest tests/test_week26_data_pipeline.py -q
~~~

The lab uses explicit allowlists, minimum quality, exact normalised hashes,
benchmark fingerprints, per-source caps, simple email/phone redaction, stable
document splits and a training-only vocabulary. It intentionally omits
near-duplicate search, full PII recognition, immutable object storage and legal
review.

In the smoke output, find the rejections `d-02` (duplicate), `d-03` (language),
`d-05` (licence) and `d-10` (source cap), the two redactions on `d-06`, the `config_digest` and the `dataset_digest`. Change one
configuration value and confirm the configuration digest changes.

Then generate the dataset for the rest of Phase 7:

~~~shell
python labs/real_training/make_dataset.py --out data/procurement
~~~

Open one line each of `sft_train.jsonl`, `prefs_train.jsonl` and
`gold_test.jsonl`. You will use all three in Weeks 27–29.

## Write a dataset card

Finish with one page that answers: what is in the dataset and why; where each
source came from and under which rights; what was removed and why (with
counts); how it was split; known gaps and biases; contamination method and
coverage; PII treatment and residual risk; how to request deletion; and how to
reproduce it. Week 30's report links to this card.

## Common failure modes

### Filtering away the domain

Generic quality rules delete tables, price lists and legal boilerplate that the
model needs.

### Deduplicating per split

Copies survive across train and validation and inflate every metric.

### Treating regex redaction as compliance

Names, addresses and contextual identifiers pass through.

### Unrecorded mixing

The model's behavior shifts and nobody can say which source changed.

### Generated test data

Training and test produced by the same generator measure style imitation, not
task skill.

## Interview answer: “How would you prepare data to fine-tune on internal documents?”

> “I would start with a source register—rights, purpose and retention—and
> quarantine anything unclear. Then a versioned pipeline from a snapshot:
> parse and normalise without losing tables, quality gates with logged reasons,
> exact and near-duplicate removal across all candidates, a contamination check
> against our evaluation set, PII handling with review, declared source caps,
> and a split by the group that matters—customer or document family—so
> validation measures what we need. Everything ends in a manifest and dataset
> card so it can be reproduced or deleted.”

## Completion checklist

- Record permission and retention before accepting a source.
- Version cleaning and rejection rules, and inspect rejected samples.
- Deduplicate across candidate partitions and choose thresholds per source.
- Check benchmark contamination and state coverage limits.
- Minimise and review personal or confidential information.
- Declare source mixing in accepted tokens.
- Split by leakage group before fitting tokenizer state.
- Record provenance for synthetic examples.
- Produce a deterministic manifest with visible rejection evidence.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Rights come first; filtering cannot make an unlicensed source lawful.</li>
<li>Order matters: snapshot, rights, parse, normalise, quality, dedup, contamination, PII, mixing, grouped split.</li>
<li>Normalise without changing meaning, and inspect what each filter rejects.</li>
<li>Deduplicate before splitting with per-source thresholds; remove contamination from training, not evaluation.</li>
<li>Prefer placeholders to deletion, review redaction by sampling and keep IDs for deletion lineage.</li>
<li>Declare source shares, split by the strongest leakage group and publish a reproducible manifest and dataset card.</li>
</ul>
</div>

## Sources and further reading

- [Broder, “On the resemblance and containment of documents”](https://doi.org/10.1109/SEQUEN.1997.666900) for shingling and MinHash.
- [Lee et al., “Deduplicating Training Data Makes Language Models Better”](https://arxiv.org/abs/2107.06499) for the effect of duplicates.
- [Gebru et al., “Datasheets for Datasets”](https://arxiv.org/abs/1803.09010) for dataset-card structure.
