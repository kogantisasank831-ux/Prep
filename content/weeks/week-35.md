---
layout: week
week: 35
phase: 8
status: approved
version: 1.2.0
last_reviewed: 2026-12-23
estimated_hours: 11
permalink: /weeks/week-35/
title: "Choose and run a fine-tune: full tuning, LoRA, QLoRA, PEFT and preference alignment"
description: Decide when fine-tuning beats prompting or RAG, compare full fine-tuning, LoRA, QLoRA, DoRA, adapters, prefix and prompt tuning, IA3 and BitFit, align with RLHF, DPO, IPO, KTO, ORPO and SimPO, see a policy hack its reward model, and run a QLoRA fine-tune that must pass a ship gate.
summary: Fine-tuning changes behaviour, not knowledge. Pick the cheapest method that closes a measured gap, train it on data split so leakage cannot flatter you, and ship only the artefact you evaluated.
kicker_primary: Fine-tuning
kicker_secondary: Methods, memory arithmetic, preference tuning and a QLoRA lab
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-35/beginner/
---

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>decide whether a gap needs fine-tuning, prompting or RAG, and write the decision down with baselines;</li>
<li>estimate training memory for full fine-tuning, LoRA and QLoRA, and count LoRA parameters by hand;</li>
<li>explain NF4, blockwise and double quantisation, paged optimisers and why QLoRA merges into a 16-bit base;</li>
<li>compare adapters, prefix and prompt tuning, IA3, BitFit and DoRA by what trains and whether it merges;</li>
<li>explain RLHF step by step, spot reward hacking, and say what each repair fixes;</li>
<li>choose among DPO, IPO, KTO, ORPO, SimPO and GRPO for the data you have; and</li>
<li>build leak-free splits and a completion-only loss mask, run QLoRA, and ship only through a gate.</li>
</ul>
</div>

## Before you start

This week is the fine-tuning reference for the roadmap. It assumes you can
build and evaluate an LLM application (Phases 1 to 5) and are comfortable with
the training loop ideas from [Week 25]({{ '/weeks/week-25/' | relative_url }}):
loss, optimiser, learning rate and checkpoints. If you completed the optional
Phase 7, you have already met LoRA in
[Week 27]({{ '/weeks/week-27/' | relative_url }}) and SFT and DPO in
[Week 28]({{ '/weeks/week-28/' | relative_url }}). This week goes wider and
deeper: every major method family, the arithmetic behind QLoRA, five
preference objectives, and a lab whose output is a ship-or-don't decision.

If adapters, quantisation or preference pairs are new, read the
[beginner version]({{ '/weeks/week-35/beginner/' | relative_url }}) first.

The [Week 35 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_35)
has two parts. The offline core runs in CI with the repository's normal
dependencies: data generation, chat-template masks, NF4 quantisation, memory
and parameter arithmetic, preference losses, a small RLHF loop, config validation and the ship
gate. `labs/week_35/gpu/qlora.py` trains, evaluates and merges a real model
with Transformers, PEFT, TRL and bitsandbytes; the
[free Colab T4 guide](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_35/COLAB.md) runs it end to end from a notebook. The
[Week 35 assessment]({{ '/assessments/week-35/' | relative_url }}) draws ten
balanced questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | Decide whether to fine-tune | a written gap that prompting and RAG did not close |
| Hour 2 | Map the method families | a method chosen for your constraint, with a reason |
| Hour 3 | Full fine-tuning and LoRA arithmetic | a hand-derived trainable-parameter count |
| Hour 4 | QLoRA internals | NF4 levels and a memory estimate for three model sizes |
| Hour 5 | Other PEFT methods | a trainable-parameter table on one model |
| Hour 6 | Preference tuning | DPO, ORPO and SimPO losses computed on one pair |
| Hour 7 | RLHF and reward hacking | reward and win rate for one hacked and one repaired run |
| Hour 8 | Build the data | splits with a held-out phrasing family and a leakage check |
| Hour 9 | Run QLoRA | `run.json` with loss, peak memory and the loss-mask printout |
| Hour 10 | Evaluate and gate | base, prompted, adapter and merged scores with a decision |
| Hour 11 | Plan serving | merged or hot-swapped adapter, re-evaluated after any quantisation |

## Decide whether to fine-tune at all

Fine-tuning is the most expensive lever you have. Before reaching for it,
name the gap precisely and check whether a cheaper lever closes it.

| Symptom | Cheapest fix to try first | When fine-tuning is the answer |
| --- | --- | --- |
| Model does not know your facts | RAG (Weeks 5 to 8) | Almost never. Facts change; weights are slow to update and hard to audit |
| Output format drifts | Structured output, JSON schema, few-shot | The format is long or nested and the model still breaks it on unusual inputs |
| A house policy is applied inconsistently | Write the policy in the prompt, add examples | The policy has many cases, the prompt grows past what is affordable per call, or accuracy plateaus |
| Tone or style is wrong | System prompt and examples | Style must hold over long outputs and many turns |
| Calls are too slow or too expensive | Smaller model with a good prompt, caching (Week 21) | A small tuned model must match a large prompted one on a narrow task |
| Model refuses or rambles on in-domain requests | Prompt rules | Preference tuning on chosen and rejected answers |

The rule of thumb: **fine-tuning teaches behaviour, RAG supplies knowledge.**
A fine-tune can make a model use a format, follow a policy, write in a voice
or do a narrow task with a much shorter prompt. It is a poor way to add facts
that change or that must be cited, and it can make the model more confidently
wrong about facts it did not see.

Write the decision down before training:

1. The task and its metric, measured on a held-out test set.
2. The score of the base model with a minimal prompt.
3. The score of the best prompted baseline: written rules plus examples.
4. With RAG, if the task depends on documents.
5. The gap you expect fine-tuning to close and the score that would justify
   shipping it.

If the prompted baseline already meets the bar, stop. You have saved a
training pipeline, a model artefact to maintain and a new failure surface.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A support bot doesn’t know the returns policy, which changes every month and must be cited. What do you try first?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-q1" value="0"><span>Full fine-tuning on the policy.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-q1" value="1"><span>RAG over the current policy document.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q1" value="2"><span>QLoRA on the policy text.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q1" value="3"><span>DPO with policy-compliant answers as chosen.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Fine-tuning teaches behaviour; RAG supplies knowledge. Facts that change and must be cited belong in retrieval, not in weights.</p>
</details>
</div>

## The method map

Every fine-tuning method answers one question: which numbers are allowed to
change?

| Family | Method | What trains | Mergeable | Typical use |
| --- | --- | --- | --- | --- |
| Full | Full fine-tuning | every weight | yes (it is the model) | large, well-funded domain shifts; small models |
| Reparameterisation | LoRA | low-rank A and B beside chosen linear layers | yes | the default PEFT choice |
| Reparameterisation | QLoRA | LoRA adapters over a frozen 4-bit base | yes, into a 16-bit base | large models on small GPUs |
| Reparameterisation | DoRA | LoRA direction plus a magnitude per output feature | yes | when LoRA at low rank falls short |
| Additive | Bottleneck adapters | small MLPs inserted after sublayers | no | historical; adds inference latency |
| Soft prompt | Prefix tuning | key and value vectors at every layer | no | generation tasks with tiny storage |
| Soft prompt | Prompt tuning, P-tuning | input embeddings for virtual tokens | no | very large models, many tasks |
| Scaling | IA3 | vectors that rescale keys, values and MLP activations | yes | fewest parameters with mergeability |
| Selective | BitFit | bias terms only | yes | models that have biases |
| Preference | RLHF (PPO), DPO, IPO, KTO, ORPO, SimPO, GRPO | any of the above, trained on preferences or rewards | depends on the adapter | after or alongside SFT |

"Mergeable" matters for serving: a mergeable change can be folded into the
base weights so inference costs exactly what the base model costs. Additive
adapters and soft prompts stay on the inference path, adding layers or
consuming context.

Preference methods are a different axis. They describe the **objective**
(what signal you learn from), not **which parameters** change. You can run
DPO with full fine-tuning, LoRA or QLoRA.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Can you run DPO with QLoRA adapters?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-q2" value="0"><span>No, DPO needs full fine-tuning.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-q2" value="1"><span>Yes. Preference methods choose the objective; LoRA, QLoRA or full tuning choose which parameters change.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q2" value="2"><span>Only with a reward model.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q2" value="3"><span>Only for models under 1 B parameters.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The method map has two axes: which numbers may change, and what signal they learn from.</p>
</details>
</div>

## Full fine-tuning

Full fine-tuning updates every parameter with the same loss used in
pretraining, restricted to your examples. It has the most capacity and the
most cost.

Memory for mixed-precision AdamW is roughly **16 bytes per parameter** before
activations:

| Item | Bytes per parameter |
| --- | --- |
| 16-bit working copy of the weights | 2 |
| 16-bit gradients | 2 |
| 32-bit master weights | 4 |
| AdamW first and second moments (32-bit) | 8 |

The lab's `memory` command applies this to three architecture shapes (a 0.5 B,
a 1.7 B and an 8 B dense decoder with grouped-query attention):

~~~text
python -m labs.week_35.demo memory      # batch 4, 512 tokens, checkpointing, 1 GiB overhead

               parameters        full     LoRA r16   QLoRA r16
dense-0.5b       494,005,120     8.5 GiB    2.2 GiB    1.7 GiB
dense-1.7b     1,720,567,808    27.0 GiB    4.8 GiB    2.9 GiB
dense-8b       8,030,261,248   121.4 GiB   17.3 GiB    7.7 GiB
~~~

<figure class="lesson-figure">
{% include figures/week-35/memory.svg %}
<figcaption><strong>Figure 1.</strong> The lab’s <code>demo memory</code> estimates on one scale. The dashed line is a free Colab T4.</figcaption>
</figure>

The 8 B count matches the published size of Llama 3.1 8B exactly; the 0.5 B
count matches Qwen2.5-0.5B once its 27,648 attention bias values are added.
That is how you check a memory model: derive the parameter count from the
config and compare it with the real one.

Full fine-tuning an 8 B model needs several 80 GB GPUs with sharding (FSDP or
DeepSpeed ZeRO splits weights, gradients and optimiser state across devices).
For a 0.5 B model it fits on one consumer GPU, which is why full tuning is a
reasonable baseline for small models.

Use it when the task is far from the base model's distribution, you have tens
of thousands of good examples, and you can afford one full copy of the model
per task. Use a learning rate about ten times smaller than for adapters
(around 1e-5 to 2e-5), because every weight moves. The main risk is
**catastrophic forgetting**: the model gets better at your task and worse at
everything else. Measure it (see "Evaluate and decide").

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Roughly how much memory does full fine-tuning of an 8 B model with mixed-precision AdamW need, before activations?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-q3" value="0"><span>About 16 GiB</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q3" value="1"><span>About 32 GiB</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-q3" value="2"><span>About 120 GiB, at roughly 16 bytes per parameter</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q3" value="3"><span>About 8 GiB</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> 2 + 2 + 4 + 8 bytes per parameter for weights, gradients, master weights and AdamW moments. That is why it needs several sharded 80 GB GPUs.</p>
</details>
</div>

## LoRA in depth

LoRA (low-rank adaptation) freezes a weight matrix `W` of shape
`out × in` and learns a low-rank update beside it:

~~~text
W' = W + (alpha / r) · B · A        A: r × in,   B: out × r,   r ≪ min(in, out)
~~~

<figure class="lesson-figure">
{% include figures/week-35/lora.svg %}
<figcaption><strong>Figure 2.</strong> Rank r is the width of the thin matrices; merging adds the product into W.</figcaption>
</figure>

`A` starts random and `B` starts at zero, so at step zero `W' = W` and the
model behaves exactly like the base. Only `A` and `B` get gradients and
optimiser state.

### Count the parameters by hand

Each adapted linear layer adds `r × (in + out)` parameters. For the lab's
`dense-1.7b` shape (hidden 2048, MLP 6144, 16 query heads and 8 key/value
heads of width 128, 28 layers) with rank 16 on all seven linear layers:

| Module | in → out | r × (in + out) |
| --- | --- | --- |
| q_proj | 2048 → 2048 | 65,536 |
| k_proj | 2048 → 1024 | 49,152 |
| v_proj | 2048 → 1024 | 49,152 |
| o_proj | 2048 → 2048 | 65,536 |
| gate_proj | 2048 → 6144 | 131,072 |
| up_proj | 2048 → 6144 | 131,072 |
| down_proj | 6144 → 2048 | 131,072 |
| one layer | | 622,592 |
| 28 layers | | **17,432,576 (1.01%)** |

Grouped-query attention makes `k_proj` and `v_proj` narrower than `q_proj`,
which is why they cost less. The lab's counts match PEFT's own
`print_trainable_parameters` on a small model of the same shape.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>How many parameters does rank-8 LoRA add to a <code>k_proj</code> of 2048 → 1024?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-q4" value="0"><span>16,384</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-q4" value="1"><span>24,576</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q4" value="2"><span>2,097,152</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q4" value="3"><span>49,152</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> r × (in + out) = 8 × 3,072 = 24,576. At rank 16 it is the 49,152 in the table.</p>
</details>
</div>

### Rank, alpha and the scale

- **Rank `r`** sets capacity. 8 to 32 covers most narrow tasks; raise it only
  when evaluation shows the adapter under-fits.
- **Alpha** sets the scale `alpha / r`. A common starting point is
  `alpha = 2r`, giving a scale of 2. If you change `r`, either keep the ratio
  or retune the learning rate, because the scale changes how far each update
  moves the output.
- **rsLoRA** uses `alpha / sqrt(r)` instead. With the plain scale, large ranks
  learn more slowly because the update shrinks as `r` grows; rank-stabilised
  scaling removes that, so higher ranks actually help. In PEFT it is
  `use_rslora=True`.
- **LoRA+** gives `B` a larger learning rate than `A` (the paper suggests
  around 16 times). It often speeds convergence at no memory cost.

### Target modules

Adapting only the attention projections was the original recipe. Adapting all
linear layers, including the MLP, usually works better for a fixed parameter
budget, and QLoRA's experiments used all linear layers. The MLP holds most of
the weights and much of a model's stored behaviour. Start with all linear
layers at a modest rank, then try attention-only as an ablation if you need
a smaller adapter.

### DoRA and other LoRA variants

DoRA (weight-decomposed low-rank adaptation) writes each weight as a
magnitude times a direction. LoRA updates the direction; a separate
trainable vector, one value per output feature, updates the magnitude. That
adds very little (18,006,016 trainable parameters instead of 17,432,576 on
the 1.7 B shape) and often narrows the gap to full fine-tuning at low rank.
Training steps are slower. It merges like LoRA. In PEFT it is
`use_dora=True`.

You will also meet PiSSA and similar methods that initialise `A` and `B` from
the principal singular vectors of `W` instead of from noise and zero, so
training starts in the most important directions. Treat these as tuning
options to test on your evaluation set, not defaults.

### Learning rate and stability

Adapters train at about 1e-4 to 3e-4 with warm-up and cosine decay. The lab's
config validator rejects values outside 1e-5 to 1e-3 because those are almost
always typos. Clip gradients (QLoRA's recipe uses a max norm of 0.3) and
watch the validation loss: when it starts rising while training loss keeps
falling, you are memorising.

## QLoRA in depth

QLoRA keeps LoRA's adapters but stores the frozen base in 4 bits. It combines
three ideas.

### 1. 4-bit NormalFloat (NF4)

Pretrained weights are roughly normally distributed around zero. A uniform
4-bit grid wastes levels in the tails where few weights live. NF4 places its
16 levels at quantiles of a standard normal distribution instead, so each
level covers a similar share of weights. To get an exact zero, it uses eight
positive and seven negative quantiles plus zero, then rescales to `[-1, 1]`:

~~~text
python -m labs.week_35.demo nf4

levels: -1.0, -0.6962, -0.5251, -0.3949, -0.2844, -0.1848, -0.0910, 0.0,
         0.0796, 0.1609, 0.2461, 0.3379, 0.4407, 0.5626, 0.7230, 1.0
~~~

<figure class="lesson-figure">
{% include figures/week-35/nf4.svg %}
<figcaption><strong>Figure 3.</strong> Same 16 levels, placed where the weights are.</figcaption>
</figure>

The lab computes these from `statistics.NormalDist` with QLoRA's offset of
0.9677083, and the test suite checks them against the table hard-coded in
bitsandbytes to six decimal places.

Quantisation is **blockwise**. Weights are split into blocks of 64; each
block is divided by its largest absolute value (absmax) so it fits in
`[-1, 1]`; each weight is replaced by the index of the nearest level. To
dequantise, multiply the level by the block's scale. On 16,384 normal
weights the lab measures a mean squared error of 3.34e-6 for NF4 against
4.71e-6 for a uniform 4-bit grid: about 29% less error for the same bits.
The lab's pure-Python output matches bitsandbytes' own
`quantize_4bit`/`dequantize_4bit` to 1e-8.

### 2. Double quantisation

Each block of 64 weights needs a scale. Stored in 32 bits, that is
`32 / 64 = 0.5` extra bits per weight. Double quantisation quantises the
scales themselves to 8 bits, in groups of 256, keeping one 32-bit constant
per group:

~~~text
single:  4 + 32/64              = 4.500 bits per weight
double:  4 + 8/64 + 32/(64·256) ≈ 4.127 bits per weight
~~~

On an 8 B model that saves about 0.37 bits per weight, roughly 0.3 GiB. The
lab's simplified version (mean-centred int8 per group) reconstructs scales
with a worst relative error of 0.3%.

### 3. Paged optimisers

Long sequences cause memory spikes during the backward pass. Paged
optimisers keep optimiser state in memory that can be moved to CPU RAM when
the GPU runs short, instead of crashing with out-of-memory. In Transformers
this is `optim="paged_adamw_8bit"` or `"paged_adamw_32bit"`.

### How compute actually works

Weights are **stored** in NF4 but **computed** in a 16-bit compute dtype. For
every forward and backward pass, each block is dequantised on the fly, the
matrix multiply runs in bfloat16 or float16, and the gradient flows through
to the adapters. Two consequences:

- QLoRA is **slower per step** than LoRA on a 16-bit base, often noticeably,
  because of dequantisation. You trade speed for memory.
- The compute dtype must be supported by the GPU. T4 and V100 cards have no
  bfloat16, so set `bnb_4bit_compute_dtype=torch.float16` there.

Only the linear layers inside the transformer blocks are quantised. The
embedding table, the output head and the normalisation weights stay in 16
bits. For models with large vocabularies that is a real share of memory: the
1.7 B shape has 311 M embedding parameters that stay at 2 bytes each.

### When QLoRA is worth it

Read the memory table again. For the 8 B model, LoRA on a 16-bit base needs
about 17 GiB, more than a 16 GB T4; QLoRA needs under 8 GiB. For the 0.5 B
model, QLoRA saves half a gigabyte and costs speed. **QLoRA matters when the
base model's 16-bit weights are what stops you fitting on your GPU.**

### Merging a QLoRA adapter

An adapter trained against a 4-bit base learned to correct *that* base. For
serving you usually merge it into a **16-bit** copy of the base, because
merging into 4-bit weights would re-quantise the update and lose most of it.
In PEFT that is `PeftModel.from_pretrained(base_16bit, adapter_dir)` followed
by `merge_and_unload()`, which adds `scale · B · A` into each weight and
returns a plain Transformers model.
The merged model is not bit-identical to "4-bit base plus adapter", so the
lab's gate requires evaluating the merged artefact and checking it agrees
with the adapter you tested.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why merge a QLoRA adapter into a 16-bit copy of the base rather than the 4-bit one?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-q5" value="0"><span>4-bit weights cannot be loaded for serving.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-q5" value="1"><span>Merging into 4-bit re-quantises the small update and loses most of it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q5" value="2"><span>PEFT forbids it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q5" value="3"><span>The adapter is in 4 bits too.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Then evaluate the merged artefact: it is not bit-identical to the 4-bit base plus adapter you tested.</p>
</details>
</div>

## Other parameter-efficient methods

LoRA is the default, but the alternatives explain design choices you will
see in papers, products and interviews. The lab counts trainable parameters
for each on the 1.7 B shape:

~~~text
python -m labs.week_35.demo methods

method      trainable      share     mergeable
full     1,720,567,808   100%        yes
lora        17,432,576   1.013%      yes   (r=16, all linear)
qlora       17,432,576   1.013%      yes   (same adapters, 4-bit base)
dora        18,006,016   1.047%      yes
adapter     14,798,336   0.860%      no    (bottleneck 64, two per layer)
prefix       1,146,880   0.067%      no    (20 virtual tokens)
ia3            229,376   0.013%      yes
prompt          40,960   0.002%      no    (20 virtual tokens)
bitfit               0   0%          yes   (this architecture has no biases)
~~~

<figure class="lesson-figure">
{% include figures/week-35/peft.svg %}
<figcaption><strong>Figure 4.</strong> Log scale: each step to the right is ten times more parameters.</figcaption>
</figure>

**Bottleneck adapters** insert a small down-projection, nonlinearity and
up-projection after the attention and MLP sublayers, with a residual
connection. They were the first widely used PEFT method. Because they sit in
series on the forward path, they cannot be merged and add latency to every
token.

**Prefix tuning** learns key and value vectors for a few virtual tokens at
*every* layer, which every real token can attend to. With grouped-query
attention the stored width is the key/value width (1,024 here), not the
hidden size. Training directly on the prefix is unstable, so the original
method trains it through a small MLP and keeps only the output.

**Prompt tuning** learns embeddings for virtual tokens at the input only.
It has the fewest parameters of all and approaches full fine-tuning only on
very large models. P-tuning v2 is essentially prefix tuning applied to
understanding tasks. Soft prompts use part of the context window and cannot
be merged.

**IA3** learns three vectors per layer that rescale keys, values and the
MLP's inner activation, element by element. It has a fraction of LoRA's
parameters and merges into the weights, but less capacity to learn a new
output format.

**BitFit** trains only bias terms. It works on models with biases, but most
current decoders have none or only on the query, key and value projections,
so on the lab's architecture it trains nothing at all. Always check what a
method touches on *your* architecture.

### Choosing among them

- Default to **LoRA** (or **QLoRA** if memory forces it).
- Try **DoRA** or a higher rank with **rsLoRA** if LoRA under-fits.
- Choose **full fine-tuning** for small models, big distribution shifts and
  plenty of data, if you can afford a copy per task.
- Consider **soft prompts** or **IA3** when you must store thousands of
  per-customer variants and each one is tiny.
- For serving many variants, LoRA adapters also win: servers such as vLLM can
  keep one base model in memory and swap adapters per request
  (`--enable-lora`), because an adapter is a few tens of megabytes.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Serving must cost exactly what the base model costs per token. Which method is ruled out?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-q6" value="0"><span>LoRA</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q6" value="1"><span>IA3</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-q6" value="2"><span>Bottleneck adapters, which sit in series on the forward path and cannot be merged</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q6" value="3"><span>DoRA</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Mergeable changes fold into the weights. Adapters add layers, and soft prompts consume context.</p>
</details>
</div>

## Preference tuning

Supervised fine-tuning (SFT) teaches the model to imitate good answers. It
does not tell the model which of two plausible answers is *better*, and it
never shows the model its own typical mistakes. Preference tuning learns from
comparisons: for a prompt, a **chosen** answer and a **rejected** one.

The lab builds 600 preference pairs from the training notes. The chosen
answer is always the gold work order; the rejected answer has one named
defect: a wrong severity, chatty prose around the JSON, broken JSON or a
missing field. Typed defects let you check later which kind of mistake the
tuning removed.

### RLHF with PPO

Reinforcement learning from human feedback (RLHF) is the original recipe, the
one described in the InstructGPT paper. Later methods are easier to
understand as shortcuts through it, so it is worth knowing step by step.

<figure class="lesson-figure">
{% include figures/week-35/rlhf-loop.svg %}
<figcaption><strong>Figure 5.</strong> People are asked once per round. The loop on the right runs against the reward model, which only imitates them.</figcaption>
</figure>

**Step 1: start from an SFT model.** It already writes sensible answers.
Keep a frozen copy as the reference.

**Step 2: collect comparisons.** Sample two or more answers to the same
prompt and ask people which is better. Comparing is easier and more
consistent than giving a score out of ten.

**Step 3: train a reward model.** This is usually a language model whose
output layer is replaced by a single number, the score `r(x, y)`. It learns
to give the chosen answer the higher score:

~~~text
P(chosen beats rejected) = σ( r(chosen) − r(rejected) )
reward model loss        = −log σ( r(chosen) − r(rejected) )
~~~

This is the Bradley-Terry model, and the loss has the same shape as DPO's.
Only differences between scores matter, so a score of 3 means nothing alone.
Check the model on held-out pairs. It can't reach 100%, because people
disagree on close calls.

**Step 4: train the policy with PPO.** The policy (the model you are tuning)
writes answers, the reward model scores them, and PPO makes high-scoring
answers more likely:

~~~text
objective     = r(x, y) − beta · ( log π(y|x) − log π_ref(y|x) )
advantage     = objective − expected objective for this prompt
ratio         = π(y|x) / π_old(y|x)
PPO maximises   min( ratio · advantage, clip(ratio, 0.8, 1.2) · advantage )
~~~

- The **KL penalty**, weighted by `beta`, charges the policy for moving away
  from the reference. A larger beta keeps it closer.
- The **advantage** asks whether an answer was better than expected. In a
  language model a separate **value model** predicts the expected part.
- The **clip** removes the incentive to move far in one update, because the
  samples came from the previous version of the policy.

The formulas are written per answer to keep them short. Real implementations
work per token.

**Step 5: repeat.** Sample from the improved policy, collect new comparisons,
and retrain the reward model. This step is easy to skip, and the lab below
shows what happens when you do.

The cost is real: four models in memory (policy, reference, reward, value),
sampling during training, and many settings to tune. Not every library keeps
up with it either. TRL 1.20 ships `RewardTrainer` for step 3, plus
`RLOOTrainer` and `GRPOTrainer` for step 4, but no longer includes a PPO
trainer. RLOO (REINFORCE Leave-One-Out) drops the value model and uses the
average reward of the other answers to the same prompt as the baseline.

RLHF still has a clear advantage over learning from fixed pairs. The policy is scored
on answers it writes **now**, including mistakes that no one saw when the
pairs were collected.

### DPO

Direct Preference Optimization shows that the RLHF objective can be
optimised directly on preference pairs, with no reward model and no
sampling. For each pair, compare how much more the policy prefers each
answer than a frozen **reference** model (usually the SFT model) does:

~~~text
reward(y)  = beta · (log π(y|x) − log π_ref(y|x))
loss       = −log σ( reward(chosen) − reward(rejected) )
~~~

At the start the policy equals the reference, both rewards are zero and the
loss is `log 2 ≈ 0.6931`. As the policy learns to prefer the chosen answer
the loss falls; the lab's example pair drops to 0.2633. `beta` (typically
0.1) controls how far the policy may drift from the reference: smaller beta
allows more drift.

During training, watch the four numbers TRL logs: mean chosen reward, mean
rejected reward, their margin, and **reward accuracy** (the share of pairs
where chosen beats rejected). A common surprise is that both rewards go
negative: the model lowers the probability of both answers, the rejected one
faster. If the chosen answers' likelihood keeps falling, outputs can degrade
even as accuracy rises; adding a small SFT term on the chosen answer
(TRL's `loss_type=["sigmoid", "sft"]`) is one remedy.

### IPO

DPO's loss keeps falling as the margin grows, so with clean, deterministic
preferences it can push the margin far beyond what the data justifies. IPO
replaces the log-sigmoid with a squared distance from a target margin
`1 / (2·tau)`. Overshooting is penalised too: in the lab, a pair with a
margin of 12 against a target of 5 has an IPO loss of 49. In TRL it is
`DPOConfig(loss_type=["ipo"])`.

### KTO

KTO needs no pairs at all, only single answers labelled desirable or
undesirable, which matches what products usually collect: thumbs up and
thumbs down. Each answer's reward is compared with a reference point (an
estimate of how far the policy has drifted from the reference model), and
desirable and undesirable examples can be weighted differently when one kind
is rarer. Use it when you have plenty of unpaired feedback.

### ORPO

ORPO combines SFT and preference alignment in one stage with **no reference
model**. The loss is the usual SFT loss on the chosen answer plus `lambda`
times a penalty on the log odds ratio between chosen and rejected answers
(using length-normalised probabilities). It saves the separate SFT run and
the reference model's memory. In the lab's example pair the SFT term is 0.40
and the odds-ratio term 0.25, so with `lambda = 0.1` the total is 0.4252.

### SimPO

SimPO is also reference-free. It uses the **average** log-probability per
token as the reward, which removes DPO's tendency to favour longer answers,
and asks the chosen answer to beat the rejected one by a target margin
`gamma`. Because it is length-normalised, a 4-token pair and a 40-token pair
with the same per-token log-probabilities give the same loss, which the lab's
tests check.

### GRPO and verifiable rewards

When correctness can be checked by a program (a unit test passes, a maths
answer matches, JSON validates), you can skip preference data and use the
check itself as the reward. GRPO samples several answers per prompt, scores
them, and uses each answer's reward relative to its group's average as the
advantage, so it needs no value model. This is how many reasoning models are
trained. For the work-order task, schema validity and field accuracy would be
natural verifiable rewards.

### Choosing an objective

| Method | Reference model | Data | Separate SFT first | Notes |
| --- | --- | --- | --- | --- |
| PPO (RLHF) | yes, plus reward and value models | pairs to train a reward model | yes | most flexible, most complex; watch for reward hacking |
| DPO | yes | pairs | usually | simple, strong default |
| IPO | yes | pairs | usually | resists over-fitting clean preferences |
| KTO | yes | single answers marked good or bad | usually | uses thumbs-up and thumbs-down data |
| ORPO | no | pairs | no, it includes SFT | one stage, less memory |
| SimPO | no | pairs | usually | length-normalised, target margin |
| GRPO | optional KL reference | prompts plus a scoring function | usually | best when correctness is checkable |

In TRL 1.20, `DPOTrainer`, `KTOTrainer`, `GRPOTrainer` and `RLOOTrainer` are
in the main package. ORPO and CPO (which implements SimPO with
`loss_type="simpo"`) live under `trl.experimental`, so pin your version and
check the import path when you upgrade.

~~~text
python -m labs.week_35.demo preference

dpo_at_start         0.6931     (policy equals reference)
dpo_after_learning   0.2633
ipo_after_learning  49.0        (margin 12 overshoots the target of 5)
simpo_after_learning 0.4032
orpo                 total 0.4252 = nll 0.40 + 0.1 × odds-ratio 0.2517
~~~

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your product collects thumbs up and thumbs down on single answers, never side-by-side pairs. Which objective fits that data?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-q7" value="0"><span>DPO</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q7" value="1"><span>SimPO</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-q7" value="2"><span>KTO</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q7" value="3"><span>ORPO</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> KTO learns from single answers labelled desirable or undesirable. DPO, IPO, ORPO and SimPO all need chosen and rejected pairs.</p>
</details>
</div>

## Watch a model cheat its reward

A reward model is a stand-in for people's judgement. Push hard enough against
a stand-in and the policy finds where it is wrong. That is **reward
hacking**, also called reward over-optimisation. It is an example of
Goodhart's law: when a measure becomes a target, it stops being a good
measure.

~~~shell
python -m labs.week_35.demo rlhf      # a few seconds, no GPU
~~~

### The setup

The lab answers technicians instead of filing work orders. A reply is built
from a few decisions: name the turbine or not, state the severity (rightly,
wrongly or not at all), give a next step or not, and then keep adding extra
sentences, up to eight. That makes only 108 possible replies, so the lab can
compute exact averages.

Because it is a simulation, the lab also knows what people want: a named
turbine, the right severity, a next step, and up to two extra sentences.
From the third extra sentence on, each one makes the reply worse. The reward
model never sees this rule. It sees only 800 comparisons between replies from
the starting model, made by simulated people who are noisy on close calls
but not biased.

The reward model scores four things it can read in the text:

| What it reads | Learned weight |
| --- | --- |
| names the turbine | +0.69 |
| states a severity | +0.46 |
| gives a next step | +0.61 |
| each sentence | **+0.13** |

The last weight is the trap. Only about 6% of the starting model's replies
have more than two extra sentences, so in nearly all of the comparisons
longer really was better. The labels were honest, but the reward model
stretched the pattern to lengths it had hardly seen. It also has a blind
spot: it can read that a severity is stated, but not whether it is right.

So this reply, with the wrong severity and eight extra sentences, scores
3.14, while a correct one with a single extra sentence scores 2.26:

~~~text
note:  FM-15: generator, fresh lightning damage.
reply: We have your note about FM-15. Severity: monitor. Next step: keep the
       turbine stopped and call the duty engineer. Your photos are attached to
       the job. ... Please get in touch with any questions at all.
~~~

### PPO without a KL penalty

"Win rate" is the chance that people prefer the tuned model's reply to the
starting model's, so 50% means no change.

| PPO step | Reward | Sentences | KL from start | Win rate |
| --- | --- | --- | --- | --- |
| 0 | 1.40 | 2.9 | 0.0 | 50.0% |
| 5 | 1.88 | 3.7 | 0.4 | 60.5% |
| 10 | 2.24 | 5.3 | 1.5 | **60.6%** |
| 20 | 2.94 | 10.1 | 6.9 | 34.0% |
| 50 | 3.09 | 10.8 | 8.4 | 32.8% |
| 200 | **3.13** | 11.0 | 8.9 | 34.5% |

<figure class="lesson-figure">
{% include figures/week-35/reward-hacking.svg %}
<figcaption><strong>Figure 6.</strong> The first 50 PPO steps without a KL penalty. The reward never warns you; only the people do.</figcaption>
</figure>

At first the policy improves: it names the turbine and gives next steps more
often. Then it finds padding, and by step 20 people prefer the model you
started with. The reward curve looks healthy throughout. If it is the only
curve you plot, you ship the padded model.

The reward model's own test score did not warn you either. On new pairs from
the starting model it picks the preferred reply 65.0% of the time, where a
perfect judge would manage about 79% because the choices are noisy. On pairs
that match an over-optimised reply against a starting one, it is right only
35.1% of the time, which is worse than a coin flip.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>During PPO the reward keeps rising, but people prefer the old model’s answers. What is happening?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-rlhf-1" value="0"><span>The learning rate is too low.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-rlhf-1" value="1"><span>The policy has found answers that the reward model overrates.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-rlhf-1" value="2"><span>The reward model needs more PPO steps.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-rlhf-1" value="3"><span>The KL penalty is too strong.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The policy is optimising a stand-in for people’s judgement. Rising reward with falling human preference is the signature of reward hacking. A stronger KL penalty would limit it, not cause it.</p>
</details>
</div>

### Three repairs, and what each one fixes

| Run (200 PPO steps) | Sentences | Wrong severity | Win rate |
| --- | --- | --- | --- |
| No KL penalty | 11.0 | 7.1% | 34.5% |
| KL penalty, beta 0.5 | 3.7 | 25.3% | 60.8% |
| New comparisons, no KL penalty | 3.0 | 7.3% | 73.3% |
| KL penalty and a severity check | 3.8 | 0.9% | **74.6%** |
| All three | 3.1 | 0.9% | 72.0% |

**A KL penalty limits the damage.** The policy stays near answers the reward
model has seen. It doesn't correct the reward model. Beta has to be tuned by
win rate: in the lab 0.2 gives 62.6%, 0.5 gives 60.8%, 1.0 gives 56.4% and
2.0 gives 53.4%. Too little lets the policy cheat, too much stops it from
learning.

**New comparisons correct the reward model where the policy went.** The lab
adds 200 pairs that match over-optimised replies against starting ones. The
sentence weight flips from +0.13 to −0.16, and the padding disappears even
without a KL penalty. This is step 5 of the recipe. It has a cost: a model
with one straight-line weight for length can't say "two extra sentences are
good, eight are bad", so it now discourages the two helpful ones as well.
That is why "all three" scores slightly below the run without new
comparisons.

**A check covers a blind spot.** More comparisons can't teach a model to use
something it can't read. With the KL penalty alone, wrong severities rise
from 20.0% to 25.3%, because stating any severity earns reward. The house
policy is a lookup, so a program can check the severity and add +1 or −1 to
the reward. Wrong severities almost vanish.

Don't read anything into the 7.1% and 7.3% wrong severities in the runs
without a KL penalty. Nothing in their reward separates right from wrong.
With no penalty pulling it back, the policy drifted towards the option that
was already more common, which happened to be the right one.

### What this looks like in real models

- **Length.** Reward models often prefer longer answers. In three settings,
  much of the gain from RLHF could be explained by length (Singhal et al.,
  2023). Always report answer length beside win rate.
- **Agreement and confidence.** People can prefer answers that agree with
  them or sound certain, so a reward model can teach flattery (Sharma et al.,
  2023).
- **Verifiable rewards can be hacked too.** A coding model rewarded for
  passing tests may edit the tests or special-case their inputs.

Gao et al. (2022) measured the rise-then-fall shape with language models, using
a large reward model in place of people and smaller ones as the stand-ins.

Before you trust an RLHF run:

1. Plot reward **and** a judgement the policy is not trained on, such as
   human win rate on held-out prompts.
2. Track KL, answer length and refusal rate at every checkpoint.
3. Choose the checkpoint by win rate, not by reward.
4. Read the highest-reward samples yourself. Hacks are usually obvious.
5. Re-test the reward model on the current policy's answers.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A reward model is 85% accurate on held-out pairs from the SFT model. Is it safe to optimise against for as long as you like?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-rlhf-2" value="0"><span>Yes, 85% is high.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-rlhf-2" value="1"><span>Yes, if the pairs were labelled by experts.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-rlhf-2" value="2"><span>Only with full fine-tuning.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-rlhf-2" value="3"><span>No. The policy will move to answers unlike those pairs, where the accuracy is unknown.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> Held-out accuracy describes the answers you sampled from. Re-test the reward model on answers from the current policy and collect new comparisons there.</p>
</details>
</div>

### Where DPO fits

Written this way, the KL-penalised objective has an exact best policy,
`π(y|x) ∝ π_ref(y|x) · exp( r(x, y) / beta )`. DPO turns that equation around: it
expresses the reward through the policy and fits the comparisons directly.
There is no separate reward model to query, but the same risk remains. DPO
can still learn "longer is better" from its pairs, so the checks above apply
to it as well.

## Build the data

The running task: Fenmoor Wind Cooperative (fictional) needs technician
notes turned into work orders.

~~~text
note:   Climbed FM-04 this morning and found visible smoke on the blade. Photos logged.
answer: {"turbine": "FM-04", "component": "blade", "severity": "stop", "crane": true}
~~~

The house policy has two parts. The finding, not the component, sets the
severity: cosmetic wear is `monitor`, early defects are `schedule`, repeated
alarms or long cracks are `urgent`, smoke or sheared structural bolts are
`stop`. And `crane` is true only for blade, gearbox or generator findings
that are urgent or stop. A note with no turbine id must return
`{"error": "missing_turbine"}`. That is exactly the kind of behaviour
fine-tuning teaches well: a fixed format plus a policy with many cases.

~~~shell
python -m labs.week_35.demo data --out data/week35
~~~

This writes 600 training, 100 validation and 200 test notes in TRL's
conversational prompt-completion format, plus 600 preference pairs.

### Split so leakage cannot flatter you

Random splits of templated data put near-identical notes on both sides, and
the test score measures memory, not skill. The lab splits two ways:

- **By example.** No note text appears in two splits, and a leakage check
  finds no test note whose word 3-grams overlap a training note's by 90% or
  more.
- **By phrasing family.** Training uses three families (terse, narrative,
  checklist). The test set holds 100 notes from those families and 100 from a
  fourth, `handover`, that the model never sees during training. A large
  gap between the two halves means the model learned surface patterns.

<figure class="lesson-figure">
{% include figures/week-35/data-split.svg %}
<figcaption><strong>Figure 7.</strong> The held-out family tests skill; the leakage check keeps the test honest.</figcaption>
</figure>

Keep about 5 to 10% of examples as cases where the right answer is a refusal
or an error. Without them a tuned model learns to always produce a work
order, inventing a turbine id when there is none.

### Template and loss mask

Train with the model's own chat template (`apply_chat_template`), and
predict with the same one. A different template at inference is one of the
most common reasons a fine-tune "does nothing". For Qwen3 models, also pass
`enable_thinking=False` consistently, or the template inserts reasoning
markers in some turns and not others.

Compute the loss on the completion only. In Hugging Face training code a
token is excluded from the loss by setting its label to `-100`. The system
prompt and the note are
identical in style across examples; training on them wastes capacity and can
teach the model to generate notes. The lab's `template.encode` mirrors this
and refuses a `max_length` that would cut the answer, because training on a
truncated answer teaches the model to stop early. The real script prints one
example's loss-bearing text before training; in the verified smoke run it
was:

~~~text
example 0: 153 tokens, 26 carry loss
loss-bearing text: '{"turbine": "FM-15", "component": "generator", "severity": "stop", "crane": true}<|im_end|>'
~~~

<figure class="lesson-figure">
{% include figures/week-35/loss-mask.svg %}
<figcaption><strong>Figure 8.</strong> The verified smoke run’s first example, by segment.</figcaption>
</figure>

Only the answer and the end-of-turn token carry loss. The end token matters:
it is how the model learns to stop.

### How many examples

For a narrow format-and-policy task, a few hundred to a few thousand clean
examples is typical for adapters. Quality beats quantity: duplicates,
inconsistent labels and examples that contradict the policy do more harm
than a smaller set. Fix the data before tuning hyperparameters.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why keep 5 to 10% of training examples whose right answer is <code>{"error": "missing_turbine"}</code>?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-q8" value="0"><span>To balance the severities.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-q8" value="1"><span>Without them the tuned model learns to always produce a work order and invents a turbine id.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q8" value="2"><span>To lower the loss.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q8" value="3"><span>Because TRL requires it.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A model only learns to refuse or error out if training shows it when to.</p>
</details>
</div>

## Run the QLoRA lab

All settings live in `labs/week_35/qlora.toml` and are validated by a strict
Pydantic model before any GPU time is spent:

~~~toml
[model]
name = "Qwen/Qwen3-1.7B"

[quantisation]
quant_type = "nf4"
double_quant = true
compute_dtype = "bfloat16"   # "float16" on T4 or V100

[lora]
rank = 16
alpha = 32
dropout = 0.05
targets = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]

[training]
learning_rate = 2e-4
epochs = 2
batch_size = 8
gradient_accumulation = 2
max_length = 256
warmup_steps = 0.05          # below 1 means a fraction of total steps
max_grad_norm = 0.3
optimizer = "paged_adamw_8bit"
~~~

The validator rejects unknown target modules, learning rates outside
1e-5 to 1e-3, unsupported dtypes and optimisers, and a `max_length` shorter
than the longest example. `library_kwargs()` maps the file to the exact
argument names of `BitsAndBytesConfig`, `LoraConfig` and `SFTConfig`, so the
GPU script and the tests share one source of truth.

Count optimiser steps before you start, because evaluation and warm-up are
set in steps. With 600 examples and batch size 8 there are 75 micro-batches
per epoch; accumulating 2 of them per update gives `ceil(75 / 2) = 38`
optimiser steps per epoch and 76 over two epochs. A `warmup_steps` of 0.05
therefore means about 4 warm-up steps, after which the learning rate follows
a cosine curve from its peak down to zero.

The 1.7 B model is a deliberate choice: in 16 bits its weights alone are
3.2 GiB, and full fine-tuning would need about 27 GiB, so it is large enough
for QLoRA's saving to be visible, yet it trains in minutes on a free 16 GB
T4.

No GPU of your own? The [Colab guide](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_35/COLAB.md) and its
notebook run every command below on a free T4, using
`labs/week_35/qlora_t4.toml` (float16) and Colab's own PyTorch, with
expected times, memory and a troubleshooting table.

~~~shell
pip install -r requirements.txt -r labs/week_35/gpu/requirements.txt
python -m labs.week_35.demo config                         # validate first

python -m labs.week_35.gpu.qlora predict --prompt minimal --out runs/w35/base.jsonl
python -m labs.week_35.gpu.qlora predict --prompt policy  --out runs/w35/prompted.jsonl
python -m labs.week_35.gpu.qlora train   --out runs/w35/qlora
python -m labs.week_35.gpu.qlora predict --adapter runs/w35/qlora/final --out runs/w35/qlora.jsonl
python -m labs.week_35.gpu.qlora merge   --adapter runs/w35/qlora/final --out runs/w35/merged
python -m labs.week_35.gpu.qlora predict --model runs/w35/merged --no-4bit --out runs/w35/merged.jsonl
python -m labs.week_35.demo score --runs runs/w35
~~~

What the training script does, in order:

1. Loads the base with `BitsAndBytesConfig(load_in_4bit=True,
   bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
   bnb_4bit_compute_dtype=...)`.
2. Calls `prepare_model_for_kbit_training`, which casts norms to 32 bits,
   enables input gradients and turns on gradient checkpointing.
3. Passes a `LoraConfig` to TRL's `SFTTrainer` with
   `completion_only_loss=True`.
4. Prints the trainable-parameter count and one example's loss-bearing text.
5. Trains with evaluation every 25 steps and keeps the checkpoint with the
   best validation loss (`load_best_model_at_end=True`,
   `metric_for_best_model="eval_loss"`).
6. Writes `run.json` with the configuration, loss history, time, GPU name and
   peak GPU memory.

Compare the peak memory in `run.json` with `demo memory`. The estimate is a
planning number; the measurement is the fact.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>600 examples, batch size 8, gradient accumulation 2, two epochs. How many optimiser steps?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-q9" value="0"><span>150</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-q9" value="1"><span>76</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q9" value="2"><span>75</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q9" value="3"><span>38</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> 75 micro-batches per epoch, ceil(75 / 2) = 38 updates per epoch, 76 over two. Warm-up of 0.05 is then about 4 steps.</p>
</details>
</div>

### Reading the run

| What you see | Likely cause | What to do |
| --- | --- | --- |
| Loss flat from the start | learning rate too low, adapters not attached, labels all masked | check the trainable count and the loss-bearing printout |
| Loss falls, validation loss rises after a while | memorising | fewer epochs, more varied data, keep the best checkpoint |
| Loss becomes NaN with float16 | overflow | lower the learning rate, keep gradient clipping, use bfloat16 if the GPU has it |
| Outputs fine in training, wrong at inference | template or generation settings differ | use `apply_chat_template` with the same arguments in both |
| Tuned model never stops | end token not in the loss, or wrong pad token | check the printout ends with the end-of-turn token |
| Great on seen phrasing, poor on the held-out family | surface pattern learning | more phrasing diversity, lower rank or fewer steps |

### Preference stage (optional)

After SFT, merge the adapter into a 16-bit base, then run DPO with a fresh
adapter, using `preference_train.jsonl` and the merged SFT model as the
reference. Week 28's `labs/real_training/dpo.py` shows the TRL call. Score
the result with the same gate; if the SFT model already passes, preference
tuning must earn its place by fixing a failure the gate can measure, such as
chatty replies.

## Evaluate and decide

A fine-tune is a candidate, not a result. The lab's gate compares four sets
of predictions on the same 200 test notes plus 12 general-knowledge probes:

- **base**: the base model with the minimal system prompt;
- **prompted**: the base model with the policy written out and three worked
  examples, which is the strongest non-tuned baseline;
- **qlora**: base plus adapter, with the minimal prompt it was trained on;
- **merged**: the merged 16-bit model you would actually serve.

Scoring is strict: the whole reply must parse as JSON. Code fences, a
friendly sentence or a single missing field count as invalid, because a
downstream system would fail on them too.

The candidate ships only if every condition holds:

1. **It beats the prompted baseline**, with a paired-bootstrap 95% interval
   on exact match that is entirely above zero.
2. **JSON validity is at least 98%.**
3. **The held-out phrasing family is no more than 10 points behind** the
   seen families.
4. **General probes drop by no more than 10 points** against the base model,
   a cheap forgetting check. Use a proper benchmark for anything you release
   widely.
5. **The merged artefact agrees with the adapter** on at least 98% of
   replies.

`demo gate` runs the gate on **simulated** predictions so you can see the
mechanics before you have a GPU. These numbers are set by the simulator, not
measured:

~~~text
python -m labs.week_35.demo gate      # simulated, not model results

                 json_valid  exact  seen  held-out  general
base               0.445     0.255  0.25    0.26     0.917
prompted           0.955     0.645  0.64    0.65     0.917
qlora              1.000     0.960  0.97    0.95     0.917
qlora-overfit      1.000     0.835  1.00    0.67     0.583

qlora          PASS  gain +0.315 [0.245, 0.385], merge agreement 0.995
qlora-overfit  FAIL  fails_to_generalise_to_unseen_phrasing,
                     forgetting_on_general_probes, merged_artefact_not_evaluated
~~~

<figure class="lesson-figure">
{% include figures/week-35/ship-gate.svg %}
<figcaption><strong>Figure 9.</strong> Every condition must hold; a mean-only gate would have shipped the over-fitted adapter.</figcaption>
</figure>

The over-fitted adapter is perfect on familiar phrasing, which is exactly
why a split by phrasing family and a forgetting check exist. It still beats
the prompted baseline on average, so a gate that looked only at the mean
would have shipped it.

`demo score --runs runs/w35` applies the same gate to your real prediction
files and exits non-zero when the gate fails, so it can run in CI.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which number decides whether the adapter ships?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-q10" value="0"><span>The final training loss.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q10" value="1"><span>Exact match on the training set.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-q10" value="2"><span>Gate results on held-out test notes, including the merged artefact you will serve.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q10" value="3"><span>Peak GPU memory.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Loss and memory are diagnostics. The decision comes from the gate on the artefact that will serve traffic.</p>
</details>
</div>

## Serve the result

- **Merged model.** Simplest: one artefact, base-model latency. Evaluate the
  merged weights, not the adapter.
- **Base plus hot-swapped adapters.** Keep one base in memory and load
  adapters per request (for example `vllm serve <base> --enable-lora
  --lora-modules workorders=<adapter path>`). Best when you have many tasks
  or customers.
- **Quantised for inference.** After merging you may quantise again for
  serving (AWQ, GPTQ or GGUF). That is a new artefact with its own quality
  change; run the gate again. Week 30 covers serving trade-offs.

Version the base model revision, tokenizer, adapter, data fingerprint and
config together, as Week 32 does for prompts. An adapter is only meaningful
against the exact base it was trained on.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>After merging, you quantise the model to 4-bit GGUF for serving. What must happen next?</legend>
<label class="lesson-check-option"><input type="radio" name="w35-q11" value="0"><span>Nothing; it is the same model.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w35-q11" value="1"><span>Run the gate again: quantised weights are a new artefact with their own quality change.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q11" value="2"><span>Retrain the adapter.</span></label>
<label class="lesson-check-option"><input type="radio" name="w35-q11" value="3"><span>Only check latency.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Version and evaluate each artefact you ship: base revision, tokenizer, adapter, data fingerprint and config together.</p>
</details>
</div>

## Know what this lab proves

It proves the mechanics: the data splits have no text overlap and include an
unseen phrasing family; masks train only the answer and end token; the NF4
code matches bitsandbytes; parameter counts match PEFT and published model
sizes; the preference losses behave as their papers describe; a policy trained
against a learned reward can raise that reward while people like it less; the config
validator catches common mistakes; and the gate blocks an over-fitted adapter
that a mean-only check would ship.

The GPU script was run end to end on CPU (4-bit and 16-bit training,
prediction with and without an adapter, merging and scoring) against a tiny
randomly initialised model. That proves the code path, not the quality.
Downloading the default model, GPU memory and speed, and the scores you will
get were not measured here. The gate's example numbers come from a
simulator.

The RLHF lab is a simulation too. Its policy makes a handful of choices
instead of writing text, its reward model has four weights, and its people
follow a formula. The mechanism is real; the percentages belong to this toy
and say nothing about how large the effect is in a language model.

## Interview answer

> "First I check whether I need fine-tuning at all: I measure the base model,
> a strong prompted baseline and RAG on a held-out set. Fine-tuning is for
> behaviour — format, policy, style, or a small model matching a big one on
> a narrow task — not for facts. If I do tune, I default to LoRA on all
> linear layers, rank around 16, alpha twice the rank, learning rate around
> 2e-4. If the base won't fit in 16 bits I use QLoRA: NF4 with double
> quantisation, a bfloat16 compute dtype, paged AdamW. I know it's slower per
> step and that I must evaluate after merging into a 16-bit base. Full
> fine-tuning is for small models or big distribution shifts. For preferences
> I use DPO by default, ORPO if I want one stage without a reference model,
> KTO for thumbs-up and thumbs-down data, and verifiable rewards with GRPO
> when correctness is checkable. I split data by phrasing as well as by
> example, keep refusal cases, mask the prompt from the loss, and ship only
> if the merged model beats the prompted baseline with a confidence interval
> above zero, holds up on unseen phrasing, and doesn't forget general
> skills."

If the interviewer asks about RLHF:

> "You start from an SFT model, collect pairwise comparisons, train a reward
> model on them with a Bradley-Terry loss, then optimise the policy against
> that reward with PPO and a KL penalty to the SFT model. The main risk is
> reward hacking, because the reward model is only accurate near the answers
> it was trained on. I'd watch human win rate, KL and length alongside
> reward, pick the checkpoint by win rate, and collect fresh comparisons from
> the current policy. Where something can be checked by a program, I'd add
> that check to the reward. If I only have a fixed set of pairs, I'd start
> with DPO because it's much simpler to run."

## Independent exercises

1. Call `estimate(SPECS["dense-8b"], "qlora", rank=64)` from
   `labs.week_35.memory` and compare it with rank 16. How much do adapter
   state and total memory change? Why so little?
2. Change `targets` to attention only and retrain. Compare trainable
   parameters, peak memory and the held-out-family score.
3. Train the same config with `--no-4bit` (plain LoRA). Compare peak memory,
   seconds per step and accuracy with QLoRA.
4. Remove the missing-turbine examples from training and retrain. What does
   the model do with a note that names no turbine?
5. Run DPO on the merged SFT model with the preference pairs. Which defect
   types decrease? Does the gate's result change?
6. Set `use_dora = true` with rank 8. Does it match rank 16 LoRA?
7. Quantise the merged model to 4 bits for inference and run the gate again.
   How much agreement do you lose?
8. In `labs/week_35/rlhf.py`, call `ppo` with the first reward model and beta
   0.05, 0.1, 0.2 and 0.3. At which beta does the win rate peak? Is that the beta
   with the highest reward?
9. Give the reward model a fifth feature that counts sentences beyond five.
   Retrain it on the first 800 comparisons, then with the 200 new ones added.
   Which change stops the padding, the feature or the data?

## Finish with evidence

You are done when you can show:

- a written fine-tuning decision with base, prompted and (if relevant) RAG
  baselines;
- a method choice with its reason and a hand-derived trainable-parameter
  count;
- a memory estimate next to a measured peak from `run.json`;
- NF4 levels and an explanation of blockwise and double quantisation;
- one preference objective you could defend for your data, and why;
- a hacked and a repaired RLHF run, with reward and win rate side by side;
- data splits with a held-out family and a clean leakage check;
- a loss-mask printout that shows only the answer and end token;
- base, prompted, adapter and merged predictions scored by the gate, with
  the decision and its reasons.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Fine-tuning teaches behaviour, RAG supplies knowledge; measure base, prompted and RAG baselines first.</li>
<li>Full fine-tuning costs about 16 bytes per parameter; LoRA trains r × (in + out) per adapted layer and merges.</li>
<li>QLoRA stores the base in NF4 with double quantisation and computes in 16 bits; merge into a 16-bit base and re-evaluate.</li>
<li>Mergeable methods cost nothing at inference; adapters and soft prompts stay on the path. Check what a method touches on your architecture.</li>
<li>Pick the preference objective for your data: DPO by default, ORPO for one stage, KTO for thumbs, GRPO for checkable rewards.</li>
<li>RLHF optimises a stand-in for people. Reward can rise while win rate falls, so judge by win rate and refresh the comparisons.</li>
<li>Split by phrasing family, mask the prompt, and ship only the artefact that passes every gate condition.</li>
</ul>
</div>

## Sources and further reading

- [LoRA: Low-Rank Adaptation of Large Language Models](https://arxiv.org/abs/2106.09685) (Hu et al., 2021).
- [QLoRA: Efficient Finetuning of Quantized LLMs](https://arxiv.org/abs/2305.14314) (Dettmers et al., 2023) for NF4, double quantisation and paged optimisers.
- [DoRA: Weight-Decomposed Low-Rank Adaptation](https://arxiv.org/abs/2402.09353) (Liu et al., 2024).
- [A Rank Stabilization Scaling Factor for Fine-Tuning with LoRA](https://arxiv.org/abs/2312.03732) (Kalajdzievski, 2023) for rsLoRA.
- [LoRA+: Efficient Low Rank Adaptation of Large Models](https://arxiv.org/abs/2402.12354) (Hayou et al., 2024).
- [Parameter-Efficient Transfer Learning for NLP](https://arxiv.org/abs/1902.00751) (Houlsby et al., 2019) for bottleneck adapters.
- [Prefix-Tuning](https://arxiv.org/abs/2101.00190) (Li and Liang, 2021) and [The Power of Scale for Parameter-Efficient Prompt Tuning](https://arxiv.org/abs/2104.08691) (Lester et al., 2021).
- [Few-Shot Parameter-Efficient Fine-Tuning is Better and Cheaper than In-Context Learning](https://arxiv.org/abs/2205.05638) (Liu et al., 2022) for IA3.
- [BitFit](https://arxiv.org/abs/2106.10199) (Ben Zaken et al., 2021).
- [Training language models to follow instructions with human feedback](https://arxiv.org/abs/2203.02155) (Ouyang et al., 2022) for RLHF with PPO.
- [Proximal Policy Optimization Algorithms](https://arxiv.org/abs/1707.06347) (Schulman et al., 2017) for the clipped objective.
- [Scaling Laws for Reward Model Overoptimization](https://arxiv.org/abs/2210.10760) (Gao et al., 2022) for the rise-then-fall curve.
- [A Long Way to Go: Investigating Length Correlations in RLHF](https://arxiv.org/abs/2310.03716) (Singhal et al., 2023).
- [Towards Understanding Sycophancy in Language Models](https://arxiv.org/abs/2310.13548) (Sharma et al., 2023).
- [Back to Basics: Revisiting REINFORCE Style Optimization for Learning from Human Feedback in LLMs](https://arxiv.org/abs/2402.14740) (Ahmadian et al., 2024) for RLOO.
- [Direct Preference Optimization](https://arxiv.org/abs/2305.18290) (Rafailov et al., 2023).
- [A General Theoretical Paradigm to Understand Learning from Human Preferences](https://arxiv.org/abs/2310.12036) (Azar et al., 2023) for IPO.
- [KTO: Model Alignment as Prospect Theoretic Optimization](https://arxiv.org/abs/2402.01306) (Ethayarajh et al., 2024).
- [ORPO: Monolithic Preference Optimization without Reference Model](https://arxiv.org/abs/2403.07691) (Hong et al., 2024).
- [SimPO: Simple Preference Optimization with a Reference-Free Reward](https://arxiv.org/abs/2405.14734) (Meng et al., 2024).
- [DeepSeekMath](https://arxiv.org/abs/2402.03300) (Shao et al., 2024) for GRPO.
- [Reducing Activation Recomputation in Large Transformer Models](https://arxiv.org/abs/2205.05198) (Korthikanti et al., 2022) for activation memory.
- [PEFT documentation](https://huggingface.co/docs/peft) for `LoraConfig`, DoRA, rsLoRA, IA3 and prompt-based methods.
- [TRL documentation](https://huggingface.co/docs/trl) for `SFTTrainer`, `DPOTrainer`, `KTOTrainer` and `GRPOTrainer`.
- [bitsandbytes documentation](https://huggingface.co/docs/bitsandbytes) for 4-bit quantisation and paged optimisers.
- [Week 35 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_35) for the code, tests and GPU script.
