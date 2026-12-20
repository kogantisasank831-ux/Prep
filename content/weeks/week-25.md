---
layout: week
week: 25
phase: 7
status: approved
version: 1.2.0
last_reviewed: 2026-12-20
estimated_hours: 8
permalink: /weeks/week-25/
title: "Understand a causal language-model training loop"
description: Trace data splitting, tokenisation, next-token loss, optimisation, accumulation, mixed precision and recoverable checkpoints, then train a real tiny transformer and prove exact resumption.
summary: A useful training experiment starts with a leakage-safe objective and a reproducible loop, not with a large model.
kicker_primary: Optional LLM training experiment
kicker_secondary: Causal objective, optimiser state and reproducibility
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-25/beginner/
---

## Why train a model you will never deploy

Weeks 1–24 used language models as components. Phase 7 opens the box. The goal
is not to compete with a hosted model; a model you train this week on a laptop
will be useless for real questions. The goal is to be able to answer, from
direct experience, the questions interviewers ask about training:

- What exactly is the loss, and which tokens contribute to it?
- Why did validation loss go up while training loss went down?
- What does gradient accumulation change, and what does it not change?
- What must a checkpoint contain to resume a run exactly?
- Why can a run with mixed precision produce `nan` after two hours?

The running task for Weeks 25–30 is **procurement clause extraction**: read a
contract clause and produce a JSON object with the supplier, payment term,
notice period and auto-renewal flag. This week trains a tiny transformer to
*write* such clauses, one token at a time. Week 26 builds the dataset properly,
Weeks 27–28 fine-tune a real small model on the extraction task, Week 29
evaluates it fairly and Week 30 serves and documents it.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>compute token cross-entropy and perplexity by hand from a shifted sequence;</li>
<li>split by document or family before fitting a tokenizer, and know what a validation set can measure;</li>
<li>read a decoder-only transformer’s causal mask and padding mask in code;</li>
<li>track optimiser state, warm-up and decay per optimiser step, and token counts under accumulation;</li>
<li>choose precision deliberately and guard against non-finite loss; and</li>
<li>design and test a checkpoint that resumes training exactly.</li>
</ul>
</div>

## Before you start

You need Python, basic PyTorch tensors and the idea of a gradient. The
[beginner route]({{ '/weeks/week-25/beginner/' | relative_url }}) explains
tokens and checkpoints without assuming any of that. The
[Week 25 assessment]({{ '/assessments/week-25/' | relative_url }}) checks the
contracts rather than memorised framework calls.

There are two labs this week:

1. The deterministic CI lab in `labs/week_25` is deliberately a **bigram causal
   surrogate, not a transformer**. It lets you inspect every loss and update on
   CPU with no dependencies.
2. The real stretch lab in `labs/real_training/tiny_gpt.py` trains a genuine
   decoder-only transformer with PyTorch. It runs on a laptop CPU in under a
   minute and is the main exercise of this page.

| Hour | Focus | Evidence to retain |
| --- | --- | --- |
| 1 | Causal objective and label shifting | A hand-worked loss for one short sequence |
| 2 | Document-level splits and tokenisation | Split counts and an encode/decode check |
| 3 | Run the CI surrogate lab | Train loss, learning-rate trace, checkpoint digests |
| 4 | Read the tiny transformer code | Annotated forward pass and batch construction |
| 5 | Train the tiny transformer | Loss curves for train, validation and unseen style |
| 6 | Optimiser, schedule and accumulation | A table of tokens per optimiser step |
| 7 | Precision and checkpoints | A passing `--verify-resume` run |
| 8 | Write up | One page: what the curves show and do not show |

## Define the learning problem first

A causal language model predicts the next token from earlier tokens. For tokens
\(x_1,\ldots,x_T\), it models
\(p(x_t\mid x_1,\ldots,x_{t-1})\). Training minimises average negative
log-likelihood, usually called token cross-entropy:

\[
\mathcal{L}=-\frac{1}{N}\sum_{t=1}^{N}\log p(x_t\mid x_{<t}).
\]

Read the formula as: for every position, look at the probability the model gave
to the token that really came next, take its logarithm, and average the
negatives. A model that gives the right token probability 1 contributes 0 loss;
one that gives it probability 0.01 contributes −log 0.01 ≈ 4.6.

### Work one example by hand

Take the text `net 30` encoded at character level as `n e t ␣ 3 0`. The
training pairs are produced by **shifting by one**:

| Position | Input seen so far | Label (next token) | Model probability for label | Loss −log p |
| --- | --- | --- | --- | --- |
| 1 | `n` | `e` | 0.50 | 0.69 |
| 2 | `n e` | `t` | 0.80 | 0.22 |
| 3 | `n e t` | `␣` | 0.90 | 0.11 |
| 4 | `n e t ␣` | `3` | 0.25 | 1.39 |
| 5 | `n e t ␣ 3` | `0` | 0.60 | 0.51 |

<figure class="lesson-figure">
{% include figures/week-25/label-shift.svg %}
<figcaption><strong>Figure 1.</strong> Each position is graded on the probability it gave the token that really came next.</figcaption>
</figure>

The mean loss is (0.69 + 0.22 + 0.11 + 1.39 + 0.51) / 5 = 0.58. Notice position 4:
after “net ” the model is unsure which payment term follows, because 15, 30, 45,
60 and 90 are all plausible. That uncertainty is correct behavior, and it puts
a floor under the achievable loss.

Shifting inputs and labels by one position is therefore part of the objective,
not a formatting convenience. Padding tokens must be excluded from loss. A
decreasing training loss shows that optimisation is fitting the training data;
it does not prove factuality, usefulness, safety or held-out generalisation.

**Perplexity** is e raised to the loss (e^L). A loss of 0.58 is a perplexity of about
1.79: on average the model is as uncertain as if it were choosing between 1.79
equally likely tokens. Perplexity is only comparable between runs with the same
tokenizer and the same evaluation tokens (Week 29).

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why must the label at position t never be visible when the model predicts position t?</legend>
<label class="lesson-check-option"><input type="radio" name="w25-q1" value="0"><span>It slows training.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w25-q1" value="1"><span>The model would learn to copy the answer instead of predicting it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q1" value="2"><span>It breaks the tokenizer.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q1" value="3"><span>Labels are too large.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The causal mask enforces it inside the transformer; the label shift enforces it in the data.</p>
</details>
</div>

## Split documents before fitting anything

Create train and validation partitions at the document or source-group level
before vocabulary fitting, sequence construction or augmentation. Sentence- or
chunk-level random splits can place near-identical text in both partitions.
Fit the tokenizer or vocabulary on training data, then map unseen validation
tokens through the declared unknown-token behavior.

Record source snapshot, licence, filtering version, split rule and seed. A seed
cannot reproduce a dataset that changed underneath it.

The stretch lab makes this concrete with **two** validation sets:

- `corpus_validation.txt`: clauses held out from the same six phrasing families
  as training—new documents, familiar style.
- `corpus_unseen_style.txt`: clauses from a seventh phrasing family (a
  pipe-separated table layout) that never appears in training.

You will see shortly why one validation set would have told you a misleading
story.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A model trained on six phrasing families is validated on new clauses from the same families. What does that validation measure?</legend>
<label class="lesson-check-option"><input type="radio" name="w25-q2" value="0"><span>Generalisation to any contract.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w25-q2" value="1"><span>Generalisation only to what differs from training: here, suppliers and numbers.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q2" value="2"><span>Factuality.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q2" value="3"><span>Tokenizer quality.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> That is why the lab adds a seventh, unseen-style family.</p>
</details>
</div>

## Tokenisation creates the model's interface

Production tokenizers commonly use subword units so uncommon words can be
represented without a huge word vocabulary. Vocabulary size changes embedding
and output-layer parameters; sequence length changes attention compute and
activation memory. Special tokens need declared semantics and stable IDs.

Inspect samples after encoding and decoding. Check languages, numbers, domain
terms, Unicode, control text and the rate of unknown or fragmented tokens. Do
not compare runs whose token counts or sequence construction silently differ.

The tiny transformer uses a **byte-level** tokenizer: each UTF-8 byte is one
token, plus one padding ID, for a vocabulary of 257. That is a deliberate
simplification:

| Choice | Benefit | Cost |
| --- | --- | --- |
| Byte-level (this lab) | No fitting, no unknown tokens, any text encodes | Sequences are 3–4× longer than subword sequences, so attention is more expensive per word |
| Learned subword (production) | Shorter sequences, common words become single tokens | Must be fitted on training data only; numbers and rare terms can fragment unpredictably |

A quick way to feel the difference: “Termination notice: 120 days.” is 29 byte
tokens, but only about 7–9 tokens under a typical subword tokenizer. The
model must learn to spell with bytes, which costs capacity.

## Read the tiny transformer

`tiny_gpt.py` is about 250 lines and has no hidden framework. The model is:

<figure class="lesson-figure">
{% include figures/week-25/tiny-transformer.svg %}
<figcaption><strong>Figure 2.</strong> About 250 lines of code with no hidden framework.</figcaption>
</figure>

That is 842,624 parameters. Two lines carry most of the meaning.

The causal mask:

~~~python
y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
~~~

`is_causal=True` stops position t from attending to t+1, t+2, ….

The batch construction, which implements the shift and the padding mask:

~~~python
inputs[row, : len(seq) - 1] = torch.tensor(seq[:-1])
labels[row, : len(seq) - 1] = torch.tensor(seq[1:])
# labels default to -100, which cross_entropy ignores, so padding adds no loss
~~~

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Padded label positions use the pad ID instead of <code>-100</code>. What happens?</legend>
<label class="lesson-check-option"><input type="radio" name="w25-q3" value="0"><span>Nothing changes.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w25-q3" value="1"><span>The model is rewarded for predicting padding, so loss falls faster and looks better than it is.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q3" value="2"><span>Training crashes.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q3" value="3"><span>Validation loss rises.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The number then includes tokens nobody asked the model to generate.</p>
</details>
</div>

## Make the optimiser state explicit

An optimiser turns gradients into parameter updates. AdamW is common for
transformers because it combines adaptive moments with decoupled weight decay,
but its defaults are not universal evidence. Track:

- optimiser and all hyperparameters;
- global batch in tokens, not only examples;
- gradient norm and clipping;
- update count, not only epochs;
- learning-rate value at each update; and
- training and validation loss on comparable tokens.

AdamW keeps two running averages per parameter: the first moment (a smoothed
gradient, like momentum) and the second moment (a smoothed squared gradient,
used to scale each parameter's step). Those moments are **state**: they double
or triple the memory of the weights in full precision, and losing them on
restart changes the run.

The lab applies weight decay only to matrices (`p.dim() >= 2`), not to biases
and LayerNorm parameters—a common convention, because decaying normalisation
gains toward zero has no regularising benefit.

### Schedules advance on optimiser steps

A warm-up gradually raises learning rate while early moments are unreliable. A
decay schedule then reduces it. The schedule should advance on optimiser steps,
not micro-batches.

The lab's `lr_at(step)` does linear warm-up for the first 10% of steps (capped
at 50), then cosine decay to 10% of the peak:

~~~text
step 0     lr = 3e-3 × 1/30          (warm-up start, for a 300-step run)
step 29    lr = 3e-3                 (peak)
step 150   lr ≈ 1.9e-3               (mid-cosine)
step 299   lr = 3e-4                 (floor)
~~~

<figure class="lesson-figure">
{% include figures/week-25/lr-schedule.svg %}
<figcaption><strong>Figure 3.</strong> Stepping the schedule per micro-batch would decay it too fast.</figcaption>
</figure>

### Gradient accumulation

Gradient accumulation sums several micro-batch gradients before an optimiser
step. It can emulate a larger batch when scaling and loss normalisation match,
but dropout, batch-dependent operations, clipping and distributed reduction can
prevent exact equivalence. It reduces activation-memory pressure; it does not
make each token free.

Work out the token batch for the default configuration:

~~~text
micro-batch       = 16 sequences × 128 tokens = 2,048 token positions
accumulation      = 2 micro-batches
optimiser step    ≤ 4,096 token positions   (fewer real tokens, because short clauses are padded)
300 steps         ≤ 1,228,800 token positions
~~~

Report the **real** (non-padding) token count when comparing runs. Two runs with
the same “batch size 16” but different sequence lengths are not the same
experiment.

The lab divides each micro-batch loss by the number of accumulation steps
before `backward()`. Without that division the accumulated gradient is a sum,
which behaves like multiplying the learning rate by the accumulation factor.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You double gradient accumulation from 2 to 4 and keep 300 optimiser steps. What changes?</legend>
<label class="lesson-check-option"><input type="radio" name="w25-q4" value="0"><span>The learning-rate schedule runs twice as fast.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w25-q4" value="1"><span>Each update averages twice the tokens, and the run processes twice the tokens and takes about twice as long; the schedule is unchanged.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q4" value="2"><span>Nothing at all.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q4" value="3"><span>Memory use doubles.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The schedule counts optimiser steps, so it does not change.</p>
</details>
</div>

## Run the tiny transformer

~~~shell
pip install -r labs/real_training/requirements.txt   # separate virtual environment
python labs/real_training/make_dataset.py --out data/procurement
python labs/real_training/tiny_gpt.py --data data/procurement --out runs/tiny --steps 300
~~~

A verified run on a CPU (2026-12-04, PyTorch 2.15) printed:

~~~text
device=cpu parameters=842,624 tokens/optimiser-step<=4,096
step    50 lr 2.97e-03 train 2.405 val 2.371 (ppl 10.71) unseen_style 4.082
step   100 lr 2.59e-03 train 1.380 val 1.371 (ppl 3.94)  unseen_style 4.288
step   150 lr 1.90e-03 train 0.537 val 0.638 (ppl 1.89)  unseen_style 6.464
step   200 lr 1.13e-03 train 0.159 val 0.268 (ppl 1.31)  unseen_style 10.217
step   250 lr 5.31e-04 train 0.086 val 0.129 (ppl 1.14)  unseen_style 12.901
step   300 lr 3.00e-04 train 0.075 val 0.082 (ppl 1.09)  unseen_style 13.760
greedy sample: Supplier: Lumen Lighting. Payment: net 60. Termination notice: 30 days. Auto-renews yearly.
~~~

Your exact numbers will differ slightly by hardware and library version. The
shape is what matters.

<figure class="lesson-figure">
{% include figures/week-25/three-curves.svg %}
<figcaption><strong>Figure 4.</strong> Values from the verified CPU run. Two validation sets tell opposite stories.</figcaption>
</figure>

### Read the three curves

- **Train and validation fall together.** By the usual reading this is a healthy
  run with no overfitting: validation perplexity is 1.09.
- **Unseen-style loss rises from 4.1 to 13.8.** On a phrasing family it never
  saw, the model becomes *more* confidently wrong as training continues.

Both are true. The six training families are templates; validation clauses from
those families differ only in supplier and numbers, so “held-out documents” are
not really new. The model has memorised six templates extremely well, and
generalises to nothing else. The greedy sample is a perfect copy of the `short`
template.

This is the most important lesson of the week: **a validation set only measures
generalisation to whatever it differs from training by.** If your validation
split shares templates, authors, customers or time periods with training, it
measures memorisation of those. Week 26 turns this into a pipeline rule, and
Week 28 uses the same family-level split for instruction data.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>If the goal were writing clauses in new styles, which checkpoint would you keep?</legend>
<label class="lesson-check-option"><input type="radio" name="w25-q5" value="0"><span>Step 300, lowest validation loss.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w25-q5" value="1"><span>Step 50 or 100, where unseen-style loss was lowest, and conclude the corpus is too narrow for the goal.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q5" value="2"><span>Any; they are equivalent.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q5" value="3"><span>Step 200.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A validation set only measures generalisation to whatever it differs from training by.</p>
</details>
</div>

## Use precision deliberately

Mixed precision retains selected state in higher precision while using lower
precision for supported compute and storage. FP16 often needs dynamic loss
scaling to avoid underflow; BF16 has a wider exponent range but needs compatible
hardware. Validate finite loss, gradient norms and throughput. “Runs without an
exception” is not a numerical-stability result.

| Format | Bits | Exponent bits | Typical use |
| --- | --- | --- | --- |
| FP32 | 32 | 8 | Master weights, optimiser moments, reductions |
| BF16 | 16 | 8 | Activations and matmuls on recent GPUs; same range as FP32, less precision |
| FP16 | 16 | 5 | Older GPUs; small gradients underflow to zero without loss scaling |

The lab's `--bf16` flag wraps the forward pass in `torch.autocast` with
bfloat16 on GPUs that support it; parameters and AdamW moments stay in FP32.
The loop also checks `math.isfinite(step_loss)` and stops with the step number
if the loss becomes `nan` or infinite—a cheap guard that saves hours on long
runs.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why is FP16 riskier than BF16 for training without loss scaling?</legend>
<label class="lesson-check-option"><input type="radio" name="w25-q6" value="0"><span>FP16 has more bits.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w25-q6" value="1"><span>FP16 has only 5 exponent bits, so small gradients underflow to zero.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q6" value="2"><span>BF16 is always faster.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q6" value="3"><span>FP16 can’t do matmuls.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> BF16 keeps FP32’s 8-bit exponent range with less precision; FP16 needs dynamic loss scaling.</p>
</details>
</div>

## Design checkpoints for resumption

A resumable checkpoint normally needs model weights, optimiser moments,
scheduler position, gradient-scaler state, completed update, random states,
configuration, tokenizer identity and data/split version. Saving only weights
supports inference or restart-from-weights, not exact training continuation.

Test restoration: interrupt a short run, restore it and compare the next update
with an uninterrupted control within a declared tolerance. Keep a bounded
retention policy and verify files before deleting earlier checkpoints.

The lab's checkpoint stores weights, AdamW state, the completed step (from which
the learning rate is recomputed), the data-sampling generator state, PyTorch and
Python random states and the configuration. Run the exactness test:

<figure class="lesson-figure">
{% include figures/week-25/checkpoint-contents.svg %}
<figcaption><strong>Figure 5.</strong> Each missing item has a visible signature in the resumed losses.</figcaption>
</figure>

~~~shell
python labs/real_training/tiny_gpt.py --data data/procurement --out runs/tiny-resume --steps 60 --verify-resume
~~~

It trains 60 steps uninterrupted, then trains 30 steps, saves, restores into a
fresh process state and trains 30 more. The verified output was:

~~~text
max loss difference after resume: 0.00e+00
RESUME OK
~~~

Now break it on purpose. Comment out the line that restores `data_generator`
and rerun. The losses after resumption differ, because the resumed run draws
different batches. Put that line back and skip `opt.load_state_dict` instead:
the first resumed updates differ, because AdamW restarts with empty moments. Each
missing item has a visible signature.

On GPUs, exact bitwise equality may not hold because some kernels are
non-deterministic. Then declare a tolerance and compare loss curves rather than
demanding zero difference.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A resumed run shows a bump in loss right after restart. What is a likely cause?</legend>
<label class="lesson-check-option"><input type="radio" name="w25-q7" value="0"><span>Normal instability.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w25-q7" value="1"><span>A weights-only checkpoint: AdamW restarted from zero and data sampling changed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q7" value="2"><span>The GPU is too fast.</span></label>
<label class="lesson-check-option"><input type="radio" name="w25-q7" value="3"><span>The learning rate is too low.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Test resumption against an uninterrupted control instead of guessing.</p>
</details>
</div>

## Run the inspectable CI lab

~~~shell
python -m labs.week_25.demo smoke
python -m pytest tests/test_week25_training.py -q
~~~

The lab hashes stable document IDs, fits vocabulary only on training documents,
creates beginning-to-end next-token pairs, applies scheduled SGD with gradient
accumulation and records checkpoint digests. It omits attention, embeddings,
mixed-precision kernels, distributed workers and checkpoint restoration. Use it
to check each contract on paper, then confirm it in the real stretch lab.

## Common failure modes

### Loss on padding

Training loss looks excellent because predicting padding is easy. Inspect the
label tensor for one batch and count ignored positions.

### Random line-level split

Near-identical lines land in both partitions and validation loss tracks training
loss perfectly. That is memorisation reported as generalisation.

### Schedule stepped per micro-batch

With accumulation 4, the learning rate decays four times too fast and the run
spends most of its time at the floor.

### Weights-only checkpoint

A “resumed” run restarts AdamW from zero and draws different data; the curve
shows a bump that people often misread as instability.

### Changing two things at once

Changing tokenizer and model size together makes the loss comparison
meaningless. Change one variable per run and log every configuration.

## Interview answer: “Validation loss is falling. Is the model good?”

> “It tells me optimisation is working and that the model generalises to data
> like my validation set. Whether that is meaningful depends on how the split
> was made: if validation shares templates or sources with training it measures
> memorisation. I would check a split that differs in the way real inputs
> differ, look at samples, and then measure the actual task—loss is not task
> quality.”

## Completion checklist

- Explain causal shifting and padding-loss masking.
- Hand-compute cross-entropy and perplexity for one short sequence.
- Split whole documents before fitting vocabulary or tokenizer state.
- Report global token batch and optimiser updates.
- Advance warm-up and decay on optimiser steps.
- Explain accumulation limits and mixed-precision risks.
- Save and test all state required for recovery, and pass `--verify-resume`.
- Explain why the unseen-style loss rose while validation loss fell.
- Compare train and validation loss without claiming task quality.
- Label the CI surrogate and tiny-transformer experiment honestly.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Causal LM loss is average −log p of the true next token; shift labels by one and exclude padding with <code>-100</code>.</li>
<li>Perplexity is e^loss and only comparable with the same tokenizer and evaluation tokens.</li>
<li>Split by document or family before fitting anything; a validation set measures only what differs from training.</li>
<li>Schedules and token counts follow optimiser steps; divide micro-batch loss by the accumulation factor.</li>
<li>Use BF16 or FP16 deliberately, keep master state in FP32 and stop on non-finite loss.</li>
<li>A resumable checkpoint holds weights, optimiser state, step, data and random state and config; prove it with a resume test.</li>
</ul>
</div>

## Sources and further reading

- [PyTorch `scaled_dot_product_attention`](https://pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html) for the causal attention used in the lab.
- [Loshchilov and Hutter, “Decoupled Weight Decay Regularization”](https://arxiv.org/abs/1711.05101) for AdamW.
- [Micikevicius et al., “Mixed Precision Training”](https://arxiv.org/abs/1710.03740) for loss scaling and FP16 behavior.
- `labs/real_training/README.md` for setup, pinned versions and what was verified.
