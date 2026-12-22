---
layout: week
week: 28
phase: 7
status: approved
version: 1.2.0
last_reviewed: 2026-12-20
estimated_hours: 8
permalink: /weeks/week-28/
title: "Prepare and evaluate instruction-tuning data"
description: Build diverse instruction-response examples, apply the exact chat template, mask prompt loss, detect memorisation, and extend supervised tuning with preference optimisation (DPO) on chosen/rejected pairs.
summary: Supervised fine-tuning teaches response behavior only when examples, templates, masks and held-out evaluation match the intended contract; preference tuning then sharpens choices between good and bad answers.
kicker_primary: Supervised instruction tuning
kicker_secondary: Chat templates, response loss, diversity and preferences
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-28/beginner/
---

## From a pile of conversations to a behavior contract

Week 27 fine-tuned a model and focused on *how* the weights change. This week
focuses on *what* the model is taught. Two teams with identical LoRA settings
can get opposite results because one trained on a carefully specified,
correctly templated, correctly masked dataset, and the other trained on
whatever conversations were lying around.

The running task is still clause extraction. Each training example is a short
conversation:

~~~text
system:    You extract contract terms. Reply with only a JSON object ...
user:      Supplier: Delta Office Systems. Payment: net 15. Termination notice: 120 days. No auto-renewal.
assistant: {"supplier": "Delta Office Systems", "payment_days": 15, "notice_days": 120, "auto_renews": false}
~~~

By the end of the week you will be able to show which tokens of that example
the model learns from, why, and how to prove it; you will know how to detect
memorisation; and you will have run a second training stage—Direct Preference
Optimization—that teaches the model to prefer the right answer over a
plausible wrong one.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>write a one-page behavior specification and use it to find coverage gaps;</li>
<li>store every example with a traceable schema and provenance;</li>
<li>render data with the model’s own chat template and keep inference parity;</li>
<li>mask loss to the assistant response and end token, and check it after truncation;</li>
<li>build diverse, leak-free splits and detect memorisation; and</li>
<li>explain and run DPO on chosen/rejected pairs after SFT.</li>
</ul>
</div>

## Before you start

You need Weeks 26–27 and the generated dataset in `data/procurement`. The
[beginner route]({{ '/weeks/week-28/beginner/' | relative_url }}) explains the
format and mask visually. The [Week 28 assessment]({{ '/assessments/week-28/' | relative_url }})
checks data and evaluation decisions.

| Hour | Focus | Evidence to retain |
| --- | --- | --- |
| 1 | Write the behavior specification | Categories, schema and refusal rules |
| 2 | Example schema and provenance | One fully annotated record |
| 3 | Chat templates | One rendered example checked against the tokenizer |
| 4 | Loss masks | Printed loss-bearing text for three examples |
| 5 | Diversity, splits and truncation | Category counts and length percentiles |
| 6 | Run the CI lab and a real SFT run | Lab output and `run.json` |
| 7 | Preference tuning with DPO | DPO metrics and a before/after evaluation |
| 8 | Diagnose memorisation | Train-family versus unseen-family scores |

## Specify behavior before generating examples

Define task categories, inputs, required output schema, refusal/escalation
behavior, languages, difficulty and evaluation gates. A large collection of
loosely related conversations can blur the behavior you wanted to teach.

For the extraction task, a specification fits on one page:

| Item | Decision |
| --- | --- |
| Input | One contract clause, up to 400 tokens, English |
| Output | JSON with exactly four keys; integers for days; boolean for renewal |
| Missing field | Planned extension: `null` for that field, never a guess |
| Not a clause (for example an email about lunch) | Planned extension: `{"error": "not_a_contract_clause"}` |
| Categories | Eight phrasing families, both renewal values, all payment and notice values |
| Gate | ≥ 95% all-fields exact match on the unseen family; 100% valid JSON |

The generated dataset covers the first rows only. Writing the specification
reveals that gap: the model has never seen a clause with a missing field, so it
will invent one. That is the kind of finding that should drive what you add
next.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The generated data has no clause with a missing field. What will the trained model likely do when one appears?</legend>
<label class="lesson-check-option"><input type="radio" name="w28-q1" value="0"><span>Return <code>null</code> for that field.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w28-q1" value="1"><span>Invent a plausible value, because it has never seen the case.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q1" value="2"><span>Refuse.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q1" value="3"><span>Return an error object.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Writing the specification first exposes such gaps before training, not after.</p>
</details>
</div>

## Give every example a traceable schema

Store stable ID, source/group, category, instruction, optional context,
response, licence/consent, author or generator version, reviewer status and
quality flags. For structured tasks, validate the response against the same
schema used at inference. Remove secrets and personal data before training.

Human-written, transformed and synthetic examples each need review. A strong
model can generate fluent but incorrect labels; generating more copies does not
repair the error. Sample across categories and inspect both accepted and
rejected records.

The generated records carry `id` and `family`; a production record would add
`source`, `licence`, `generator` and `reviewed_by`. The TRL trainer ignores
extra columns, so provenance can travel with the data at no cost.

## Use the model's exact chat template

A chat template converts roles into the token sequence expected by the base
model. System, user, assistant, tool and end markers differ across model
families. Applying the wrong template can waste training or create doubled
special tokens at inference.

Qwen-family models use ChatML-style markers. The example above renders roughly
as:

~~~text
<|im_start|>system
You extract contract terms. Reply with only a JSON object ...<|im_end|>
<|im_start|>user
Supplier: Delta Office Systems. Payment: net 15. ...<|im_end|>
<|im_start|>assistant
{"supplier": "Delta Office Systems", "payment_days": 15, ...}<|im_end|>
~~~

A Llama- or Gemma-family model uses entirely different markers. Some templates
also insert content automatically: Qwen3's template, for example, can add an
empty `<think></think>` block to assistant turns depending on the thinking
setting. Never hand-write the markers; call `tokenizer.apply_chat_template` and
print the result.

Unit-test one rendered training sample against the model/tokenizer pair. Pin
tokenizer revision and template. Verify beginning/end tokens, role order,
truncation side and inference parity.

**Inference parity** means the prompt at serving time is rendered by the same
template, with the same system message, as during training. The
`evaluate_extraction.py --prompt trained` option exists for exactly this reason.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What does inference parity mean?</legend>
<label class="lesson-check-option"><input type="radio" name="w28-q2" value="0"><span>Serving on the same GPU as training.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w28-q2" value="1"><span>Rendering serving prompts with the same template and system message used in training.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q2" value="2"><span>Using the same batch size.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q2" value="3"><span>Matching training loss in production.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Mismatched templates waste training or create doubled special tokens at inference.</p>
</details>
</div>

## Mask the intended loss

In response-only supervised fine-tuning, system and user prompt tokens provide
context but receive loss weight zero. Assistant response tokens—including the
chosen end token—receive weight one. Padding also receives zero. Otherwise the
model spends capacity reproducing prompts and metrics include tokens it is not
asked to generate.

Count it for the example above. In the verified smoke run (which used a small
local test tokenizer, so a Qwen tokenizer gives different counts), the rendered
example had 156 tokens, of which 37 carried loss: the JSON and the end marker. If the prompt had
not been masked, 119 of 156 positions—76% of the training signal—would have
taught the model to reproduce the system instruction and the clause. The
extraction behavior would get only a quarter of the gradient.

<figure class="lesson-figure">
{% include figures/week-28/loss-mask.svg %}
<figcaption><strong>Figure 1.</strong> Response-only loss: the prompt is context, the answer is the lesson.</figcaption>
</figure>

The end token deserves special attention. If it is masked out, the model never
learns when to stop and keeps generating after the JSON.

In TRL the mechanism depends on the data format:

| Data format | Masking option | What it does |
| --- | --- | --- |
| Prompt-completion (`prompt`, `completion` columns) | `completion_only_loss=True` (default for this format) | Loss only on the completion |
| Conversational `messages` | `assistant_only_loss=True` | Loss only on assistant turns; needs a template that marks them |
| Plain `text` | none | Loss on everything |

`sft_lora.py` uses the prompt-completion format and prints the loss-bearing text
of the first example before training so you can check it.

Full-conversation loss can be intentional for some objectives, but it must be a
declared choice. Inspect masks after tokenisation and truncation; a malformed
mask can train on nothing or on the wrong role without a runtime error.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A teammate’s training loss falls very fast to near zero. What do you check first?</legend>
<label class="lesson-check-option"><input type="radio" name="w28-q3" value="0"><span>The learning rate.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w28-q3" value="1"><span>Whether loss is computed on the prompt: the identical system message is trivially predictable.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q3" value="2"><span>The GPU type.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q3" value="3"><span>The rank.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Easy prompt tokens drag the average down without teaching the task.</p>
</details>
</div>

## Build diversity without leakage

Balance task, intent, difficulty, length, format, positive/negative outcome and
language. Include missing information, ambiguity, conflicts, safe refusals and
schema errors. Avoid thousands of surface-level rewrites of one template.

Deduplicate normalised instruction-response pairs and near duplicates. Split by
source, scenario or template family so variations cannot cross train and
validation. Fit data-dependent preprocessing on training only.

Check the generated dataset's coverage with a few lines of Python:

~~~python
import collections, json
rows = [json.loads(l) for l in open("data/procurement/gold_train.jsonl")]
print(collections.Counter(r["family"] for r in rows))
print(collections.Counter(r["answer"]["auto_renews"] for r in rows))
print(collections.Counter(r["answer"]["payment_days"] for r in rows))
~~~

Balanced counts are necessary, not sufficient: 900 examples from six templates
are still only six ways of saying things. Diversity is about phrasing,
structure and difficulty, not just label balance.

### Keep some general data

A model trained only on “reply with JSON” forgets how to do anything else
(Week 27). A common mitigation is to mix a small share—often 5–20%—of general
instruction data with permissive licences into the training set, and to keep a
general-capability suite in evaluation.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The dataset is perfectly balanced across renewal values and payment days. Is it diverse?</legend>
<label class="lesson-check-option"><input type="radio" name="w28-q4" value="0"><span>Yes, labels are balanced.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w28-q4" value="1"><span>Not necessarily: 900 examples from six templates are still six ways of saying things.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q4" value="2"><span>Yes, if it has 900 rows.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q4" value="3"><span>Only if deduplicated.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Diversity is about phrasing, structure and difficulty, not just label balance.</p>
</details>
</div>

## Prevent silent truncation and bad packing

Measure token lengths after applying the chat template. Reject, revise or
explicitly truncate over-limit examples; do not silently cut off the response
or JSON closing brace. Packing can combine short examples into one sequence for
efficiency, but preserve boundaries, labels, attention policy and loss masks.

Truncation usually removes the **end** of a sequence—which in SFT is the answer.
An example truncated at 512 tokens can lose its closing brace, teaching the model
to emit invalid JSON. Report the 50th, 95th and maximum rendered lengths and set
`max_length` above the maximum, or drop the outliers with a logged reason.

<figure class="lesson-figure">
{% include figures/week-28/truncation.svg %}
<figcaption><strong>Figure 2.</strong> Lost closing braces teach invalid JSON.</figcaption>
</figure>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The 95th-percentile rendered length is 480 tokens and the maximum is 610, with <code>max_length=512</code>. What should you do?</legend>
<label class="lesson-check-option"><input type="radio" name="w28-q5" value="0"><span>Nothing; 95% fit.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w28-q5" value="1"><span>Raise <code>max_length</code> above the maximum or drop the outliers with a logged reason.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q5" value="2"><span>Truncate from the left silently.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q5" value="3"><span>Lower the rank.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Over-limit examples would lose their answers and teach broken output.</p>
</details>
</div>

## Diagnose overfitting

Track training and held-out response loss plus task metrics such as exact match,
schema validity, class F1 or rubric scores. Memorised training answers can look
excellent while new phrasing fails. Compare base, prompted base and adapted
model on unseen source groups, and inspect category-level errors.

The dataset gives you a built-in diagnostic: score the adapter on a sample of
**training-family** clauses and on the **unseen** test family. A large gap
between the two is the extraction-task version of Week 25's rising
unseen-style loss.

<figure class="lesson-figure">
{% include figures/week-28/memorisation-gap.svg %}
<figcaption><strong>Figure 3.</strong> The dataset’s family split is a built-in memorisation test.</figcaption>
</figure>

~~~shell
python labs/real_training/evaluate_extraction.py --model runs/sft-lora/final --prompt trained \
  --gold data/procurement/gold_train.jsonl --limit 150 --out runs/eval/sft-trainfam.jsonl
python labs/real_training/evaluate_extraction.py --model runs/sft-lora/final --prompt trained \
  --out runs/eval/sft-test.jsonl
~~~

## Beyond SFT: teach preferences with DPO

Supervised fine-tuning shows the model one good answer per prompt. It never
shows what a *bad* answer looks like, so the model cannot learn which nearby
mistakes to avoid. Preference tuning adds that signal: for the same prompt, a
**chosen** answer and a **rejected** answer.

Historically this was done with reinforcement learning from human feedback
(RLHF): train a reward model on preferences, then optimise the language model
against it with PPO. **Direct Preference Optimization (DPO)** reaches a similar
goal without a separate reward model or an RL loop. It trains directly on
pairs, using a frozen copy of the starting model as a reference:

~~~text
loss = −log σ( β × [ (log π(y_w | x) − log π_ref(y_w | x))
                   − (log π(y_l | x) − log π_ref(y_l | x)) ] )

π      the model being trained        π_ref  frozen copy of the starting (SFT) model
y_w    chosen answer                   y_l    rejected answer
σ      the sigmoid function            β      how far π may drift from π_ref
~~~

<figure class="lesson-figure">
{% include figures/week-28/dpo-pair.svg %}
<figcaption><strong>Figure 4.</strong> SFT shows one good answer; DPO also shows which nearby mistake to avoid.</figcaption>
</figure>

In words: increase how much more likely the chosen answer y_w is than under
the reference, decrease the same quantity for the rejected answer y_l, and
let β control how far the model may drift from the reference. Small
β (for example 0.1) allows more movement; large β keeps the model
close to where SFT left it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You raise DPO’s β from 0.1 to 1.0. What happens?</legend>
<label class="lesson-check-option"><input type="radio" name="w28-q6" value="0"><span>The model moves further from the SFT reference.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w28-q6" value="1"><span>The model stays closer to where SFT left it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q6" value="2"><span>Rejected answers are ignored.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q6" value="3"><span>A reward model is trained.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Small β allows more movement; large β keeps the policy near the reference.</p>
</details>
</div>

### Preference data for the running task

`make_dataset.py` writes `prefs_train.jsonl`. Each rejected answer contains one
realistic flaw, the kind a fine-tuned small model actually makes:

| Flaw | Rejected example |
| --- | --- |
| `prose` | “The supplier is Acme..., payment is due in 30 days...” |
| `swapped` | payment and notice values exchanged |
| `wrong_bool` | `auto_renews` inverted |
| `extra_text` | “Sure! Here is the extraction:” before valid JSON |

The best preference pairs come from your own model's mistakes: run the SFT model
on training prompts, keep outputs that fail validation as rejected answers, and
pair them with the gold answer. That targets exactly the errors you have.

### Run it

DPO starts from the SFT model. Merge the adapter first so the DPO adapter sits
on a plain model:

~~~shell
python labs/real_training/merge_adapter.py --adapter runs/sft-lora/final --out runs/sft-merged
python labs/real_training/dpo.py --model runs/sft-merged --data data/procurement --out runs/dpo
python labs/real_training/evaluate_extraction.py --model runs/dpo/final --prompt trained --out runs/eval/dpo.jsonl
python labs/real_training/evaluate_extraction.py --compare runs/eval/sft.jsonl runs/eval/dpo.jsonl
~~~

The trainer reports, on held-out pairs:

- `rewards/accuracies`: the share of pairs where the model now prefers the chosen
  answer more than the reference did;
- `rewards/margins`: how strongly; and
- `logps/chosen` and `logps/rejected`: the raw log-probabilities.

Those numbers describe preference pairs, not the task. The only result that
counts is the extraction evaluation on the unseen family. The pipeline was
verified end to end on CPU against a tiny local model; results on a real model
are yours to record.

### What can go wrong

- **Learning rate.** DPO uses much smaller rates than LoRA SFT (the script
  defaults to 5e-6). High rates can drive both chosen and rejected likelihoods
  down together.
- **Length and style bias.** If chosen answers are systematically longer, the
  model learns “longer is better.” Check length distributions per side.
- **Skipping SFT.** DPO refines a model that already roughly does the task; it
  is not a substitute for SFT on a base that cannot produce the format.
- **Easy pairs.** If every rejected answer is obviously wrong, the model learns
  little. Hard negatives—plausible near-misses—carry the signal.

### Where reasoning models fit

The reasoning models discussed in Weeks 21 and 23 are typically produced with
further post-training stages. One widely used family of methods is
reinforcement learning with **verifiable rewards**: the model generates
several answers, a program checks them (did the maths come out right, did the
code pass its tests, is the JSON valid and correct), and the model is pushed
toward the answers that scored well. GRPO (Group Relative Policy Optimization)
is a popular algorithm for this, and TRL ships stable trainers for SFT, DPO,
reward modelling, RLOO and GRPO.

Our extraction task has a perfectly verifiable reward—`evaluate_extraction.py`
already computes it—so it is a natural candidate for a GRPO experiment after
SFT. Treat that as an advanced stretch: RL runs are more sensitive to
hyperparameters and much more expensive than SFT or DPO.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Where do the most useful rejected answers come from?</legend>
<label class="lesson-check-option"><input type="radio" name="w28-q7" value="0"><span>Random strings.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w28-q7" value="1"><span>Your own SFT model’s outputs that fail validation, paired with the gold answer.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q7" value="2"><span>A different task.</span></label>
<label class="lesson-check-option"><input type="radio" name="w28-q7" value="3"><span>The chosen answer with typos.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> That targets exactly the errors your model makes.</p>
</details>
</div>

## Run the data and memorisation lab

~~~shell
python -m labs.week_28.demo smoke
python -m pytest tests/test_week28_instruction.py -q
~~~

The lab removes exact duplicate pairs, keeps sources within one partition,
applies explicit role tokens, fits vocabulary on training only, masks prompt
and padding tokens, and creates aligned batches. Its lookup baseline scores 100%
on memorised training instructions and 0% on unseen validation instructions.
That contrast teaches leakage; it is not a transformer training result.

## Real SFT experiment evidence

Record dataset card and manifest, base/tokenizer revisions, template, maximum
length, packing policy, response-mask test, adapter settings, effective token
batch, hardware, checkpoints and all evaluation suites. Review sampled model
outputs for factuality, format, privacy, refusal and domain errors before any
release claim. If you ran DPO, add the preference-data source, flaw mix,
β, learning rate and the SFT-versus-DPO comparison.

## Common failure modes

- Loss on the prompt, inflating apparent progress.
- Masked end token, producing answers that never stop.
- Template mismatch between training and serving.
- Silent truncation cutting off the answer.
- A validation split that shares templates with training.
- Preference pairs whose only difference is length.

## Interview answer: “What is the difference between SFT and DPO?”

> “SFT imitates one good answer per prompt with next-token loss on the
> response. DPO takes pairs—a preferred and a rejected answer for the same
> prompt—and increases the margin between them relative to a frozen reference
> model, with beta limiting drift. SFT teaches the format and task; DPO
> sharpens choices between near-misses, like inverted booleans. I would always
> do SFT first, build preference pairs from the SFT model's own errors, and
> judge both stages on the same held-out task metric, not on training loss or
> reward margins.”

## Completion checklist

- Define behavior and evaluation categories before writing data.
- Preserve source, rights, generation and review provenance.
- Pin and test the exact chat template.
- Verify response-only and padding masks after tokenisation, including the end token.
- Split by source/template family and remove near duplicates.
- Reject or document truncation explicitly.
- Compare held-out behavior with base and prompted baselines.
- Explain the DPO objective, beta and the role of the reference model.
- Treat memorisation as failure evidence, not model quality.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Specify the behavior on one page first; the gaps it reveals tell you what data to add.</li>
<li>Give each example an ID, group, category and provenance, and validate responses against the inference schema.</li>
<li>Render with <code>apply_chat_template</code>, test one sample and keep inference parity.</li>
<li>Put loss on the assistant answer and end token only; check masks and lengths after truncation.</li>
<li>Split by family, keep some general data and compare train-family with unseen-family scores.</li>
<li>DPO learns from chosen/rejected pairs against a frozen reference, with β controlling drift.</li>
</ul>
</div>

## Sources and further reading

- [Rafailov et al., “Direct Preference Optimization”](https://arxiv.org/abs/2305.18290).
- [Ouyang et al., “Training language models to follow instructions with human feedback”](https://arxiv.org/abs/2203.02155) for the RLHF pipeline.
- [Shao et al., “DeepSeekMath”](https://arxiv.org/abs/2402.03300), which introduced GRPO.
- [TRL v1.0 announcement](https://huggingface.co/blog/trl-v1) for the stable trainer set.
- [TRL documentation](https://huggingface.co/docs/trl/index) for SFT and DPO data formats.
