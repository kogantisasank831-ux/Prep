---
layout: week
week: 27
phase: 7
status: approved
version: 1.2.0
last_reviewed: 2026-12-20
estimated_hours: 8
permalink: /weeks/week-27/
title: "Choose and evaluate full fine-tuning, LoRA and QLoRA"
description: Understand adapter mathematics, rank, alpha, target modules, quantised bases, stability and catastrophic forgetting, with real parameter and memory arithmetic and a runnable small-model fine-tune.
summary: Parameter-efficient tuning reduces trainable state, but data quality and evaluation still decide whether adaptation helps.
kicker_primary: Domain adaptation
kicker_secondary: Frozen bases, low-rank updates and retained capability
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-27/beginner/
---

## The question behind every fine-tune

Your team's procurement assistant must turn contract clauses into JSON:

~~~json
{"supplier": "Harbor Chemicals", "payment_days": 45, "notice_days": 90, "auto_renews": true}
~~~

A capable hosted model does this well with a good prompt. But the volume is
large, the documents are confidential and finance asks whether a small model on
your own hardware could do it. You try `Qwen/Qwen3-0.6B` with a few examples in
the prompt. It gets the supplier right most of the time and mixes up payment and
notice periods on unusual phrasing.

Should you fine-tune it? If so, should you update all 600 million parameters, or
train a small adapter? This week answers those questions with arithmetic you
can check and an experiment you can run.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>decide whether a measured gap justifies fine-tuning over prompting or RAG;</li>
<li>compare full fine-tuning, LoRA and QLoRA by what they update and what they risk;</li>
<li>compute LoRA parameter counts from rank, shapes and target modules, and reason about α/r;</li>
<li>estimate training memory per parameter and see when QLoRA matters;</li>
<li>control stability with versioned runs, held-out selection and several seeds; and</li>
<li>gate release on domain gain without forgetting or safety regression.</li>
</ul>
</div>

## Before you start

You should know the Week 25 training loop and have the Week 26 dataset:

~~~shell
python labs/real_training/make_dataset.py --out data/procurement
~~~

The [beginner route]({{ '/weeks/week-27/beginner/' | relative_url }}) gives an
adapter-first explanation. The [assessment]({{ '/assessments/week-27/' | relative_url }})
checks the trade-offs and experiment design.

| Hour | Focus | Evidence to retain |
| --- | --- | --- |
| 1 | Decide whether adaptation is needed | Baseline scores for base and prompted model |
| 2 | LoRA mathematics | A hand-derived parameter count |
| 3 | Rank, alpha and target modules | A table of trainable parameters per configuration |
| 4 | Memory: full, LoRA, QLoRA | A memory estimate for two model sizes |
| 5 | Run the CI adapter lab | Unchanged base, falling loss, QLoRA simulation |
| 6 | Run a real LoRA fine-tune | Training log and `run.json` |
| 7 | Evaluate gain and forgetting | Domain, general and safety comparison |
| 8 | Decide | A one-paragraph recommendation with evidence |

## Choose adaptation only for a measured gap

Start with a versioned baseline and held-out tasks. Prompting may solve format or
instruction gaps; RAG may solve changing factual knowledge. Fine-tuning is a
candidate when repeatable behavior, terminology, style or task mapping remains
weak after simpler controls.

<figure class="lesson-figure">
{% include figures/week-27/adaptation-gap.svg %}
<figcaption><strong>Figure 1.</strong> Without a baseline, any gain is uninterpretable.</figcaption>
</figure>

A useful decision table:

| Symptom | Try first | Fine-tuning helps when… |
| --- | --- | --- |
| Wrong output format | Clear instructions, schema-constrained decoding, few-shot examples | Format still breaks on long or unusual inputs |
| Missing or changing facts | RAG (Weeks 5–9) | Almost never the right tool for facts that change |
| Domain terminology misunderstood | Glossary in the prompt, examples | Terms are numerous and the glossary blows the context budget |
| Task mapping is subtle | Better examples, a larger model | A small model must reach large-model quality at lower cost or on-premises |
| Style or tone | Instructions | Thousands of consistent examples exist and the style is hard to describe |

Our extraction task matches the last two rows of the “task mapping” line: the
behavior is stable, examples are plentiful, and the reason to tune is cost and
data boundary. Record the baseline first:

~~~shell
python labs/real_training/evaluate_extraction.py --model Qwen/Qwen3-0.6B --prompt minimal --out runs/eval/base.jsonl
python labs/real_training/evaluate_extraction.py --model Qwen/Qwen3-0.6B --prompt fewshot --out runs/eval/prompted.jsonl
~~~

The few-shot score is the number fine-tuning must beat. Without it, any gain is
uninterpretable.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Supplier payment terms change every month. What should you try first?</legend>
<label class="lesson-check-option"><input type="radio" name="w27-q1" value="0"><span>Full fine-tuning.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q1" value="1"><span>LoRA.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w27-q1" value="2"><span>RAG.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q1" value="3"><span>QLoRA.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Fine-tuning is almost never the right tool for facts that change.</p>
</details>
</div>

## Compare the three approaches

| Approach | Updated state | Main advantage | Main risk |
| --- | --- | --- | --- |
| full fine-tuning | all model weights | maximum adaptation freedom | high memory/compute and forgetting |
| LoRA | small adapter matrices | cheap, separable task artefacts | rank/target choices can underfit |
| QLoRA | adapters over a quantised frozen base | lower base-weight memory | quantisation/kernel complexity |

Parameter-efficient does not mean data-efficient, safe or automatically
better. Optimiser state, activations and temporary buffers still consume
memory.

## Understand the LoRA update

For a frozen weight matrix \(W\), LoRA learns

\[
h = Wx + \frac{\alpha}{r}BAx,
\]

where \(A\) and \(B\) have rank \(r\). Usually one factor starts random and the
other at zero, so the initial adapter leaves the base output unchanged. Only A
and B receive gradients.

### What “low-rank” means in practice

Take one weight matrix in Qwen3-0.6B: the query projection, which maps a
1,024-dimensional hidden state to 2,048 dimensions (16 heads × 128). Its weight
W has shape 2,048 × 1,024, which is 2,097,152 numbers.

<figure class="lesson-figure">
{% include figures/week-27/lora-update.svg %}
<figcaption><strong>Figure 2.</strong> Only A and B get gradients. At step 0, BA = 0, so training starts exactly at the base model.</figcaption>
</figure>

A full fine-tune learns a change ΔW of the same shape. LoRA instead
writes ΔW = BA with:

~~~text
A: r × 1,024     (projects the input down to r numbers)
B: 2,048 × r     (projects those r numbers back up)
~~~

With r = 16, that is 16 × 1,024 + 2,048 × 16 = 49,152 trainable numbers,
2.3% of the original matrix. The bet behind LoRA is that the *change* needed for
a narrow task lives in a small subspace, even though the full weight matrix does
not. For extraction-style tasks that bet usually holds; for teaching a model a
new language it may not.

Because B starts at zero, BA = 0 at step 0 and the adapted model starts
exactly at the base model. Training moves away from the base only as far as the
data pushes it.

### Rank and alpha

Rank controls update capacity and parameter count. Alpha controls update scale;
the important quantity is often \(\alpha/r\). Higher values are not universally
better.

With r = 16 and α = 32, the scale is 2. If you double rank to 32 and
keep alpha at 32, the scale halves to 1, so the effective learning rate of the
adapter changes too. That is why changing rank alone is not a clean experiment.
Common practice is to set α = 2r and keep that ratio while sweeping
rank. PEFT also offers rank-stabilised LoRA (`use_rslora=True`), which scales by
α/√r so that larger ranks are not automatically damped.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You double rank from 16 to 32 but keep α = 32. What else changes?</legend>
<label class="lesson-check-option"><input type="radio" name="w27-q2" value="0"><span>Nothing.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w27-q2" value="1"><span>The scale α/r halves from 2 to 1, so the adapter’s effective learning rate changes too.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q2" value="2"><span>The base weights unfreeze.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q2" value="3"><span>Memory halves.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Keep α/r fixed (often α = 2r) when sweeping rank, or use rsLoRA’s α/√r scaling.</p>
</details>
</div>

### Target modules

Target modules decide which projections can adapt—attention projections
and sometimes MLP layers are common candidates, but architecture names and
workload evidence must drive the selection.

Compute trainable parameters for Qwen3-0.6B (hidden size 1,024, 28 layers,
16 query heads and 8 key/value heads of size 128, MLP width 3,072), at
r = 16:

| Projection | Shape (out × in) | LoRA parameters r × (in + out) |
| --- | --- | --- |
| q_proj | 2,048 × 1,024 | 49,152 |
| k_proj | 1,024 × 1,024 | 32,768 |
| v_proj | 1,024 × 1,024 | 32,768 |
| o_proj | 1,024 × 2,048 | 49,152 |
| gate_proj | 3,072 × 1,024 | 65,536 |
| up_proj | 3,072 × 1,024 | 65,536 |
| down_proj | 1,024 × 3,072 | 65,536 |
| **per layer** | | **360,448** |

~~~text
attention only (q,k,v,o):  163,840 × 28 = 4,587,520   ≈ 0.8% of ~0.6 B
all linear layers:         360,448 × 28 = 10,092,544  ≈ 1.7% of ~0.6 B
~~~

`target_modules="all-linear"` in PEFT selects every linear layer except the
output head. It is a sensible default for small models; attention-only targets
halve the adapter and are worth comparing. Confirm module names by printing
`model.named_modules()`—they differ between architectures.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your adapter underfits: training loss plateaus high. Which change adds capacity?</legend>
<label class="lesson-check-option"><input type="radio" name="w27-q3" value="0"><span>Lower the rank.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w27-q3" value="1"><span>Raise rank with α/r fixed, or add MLP projections to the targets, after ruling out data problems.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q3" value="2"><span>Increase dropout.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q3" value="3"><span>Switch to QLoRA.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Capacity comes from rank and target coverage, but check the data first.</p>
</details>
</div>

## Count the memory, not just the weights

Fine-tuning memory has four main parts: weights, gradients, optimiser state and
activations. Rough bytes per parameter for mixed-precision AdamW training:

| Item | Full fine-tuning | LoRA (bf16 base) | QLoRA (4-bit base) |
| --- | --- | --- | --- |
| Frozen base weights | — | 2 bytes | ~0.5 bytes plus quantisation constants |
| Trainable weights | 2 (bf16) + 4 (fp32 master copy) | adapters only | adapters only |
| Gradients | 2–4 | adapters only | adapters only |
| AdamW moments | 8 (two fp32 values) | adapters only | adapters only |
| Activations | grows with batch × sequence length × layers | same | same |

Apply it to two model sizes, ignoring activations and adapter state (which are
small for LoRA):

~~~text
                       0.6 B parameters          8 B parameters
full fine-tuning       0.6 × 16 ≈ 9.6 GB         8 × 16 ≈ 128 GB
LoRA, bf16 base        0.6 × 2  ≈ 1.2 GB         8 × 2  ≈ 16 GB
QLoRA, 4-bit base      0.6 × 0.5 ≈ 0.3 GB        8 × 0.5 ≈ 4 GB (+ constants)
~~~

<figure class="lesson-figure">
{% include figures/week-27/training-memory.svg %}
<figcaption><strong>Figure 3.</strong> Bar length is proportional to estimated memory. QLoRA matters for large models on small GPUs.</figcaption>
</figure>

Read the right-hand column: full fine-tuning an 8 B model needs a multi-GPU
setup; LoRA fits on a single 24 GB card; QLoRA fits on much smaller cards. For
the 0.6 B model, QLoRA saves under a gigabyte and adds kernel complexity—it is
rarely worth it. **QLoRA matters for large models on small GPUs.**

Activations can dominate for long sequences. Gradient checkpointing (enabled
by default in the script when a GPU is present) recomputes activations during
the backward pass instead of storing them, trading roughly 20–30% more compute
for much less memory.

These are planning estimates. Measure peak memory on the target GPU; the
script records `peak_gpu_gib` in `run.json`.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What does gradient checkpointing trade?</legend>
<label class="lesson-check-option"><input type="radio" name="w27-q4" value="0"><span>Accuracy for speed.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w27-q4" value="1"><span>Roughly 20–30% more compute for much less activation memory.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q4" value="2"><span>Optimiser state for gradients.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q4" value="3"><span>Rank for alpha.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Activations are recomputed in the backward pass instead of being stored.</p>
</details>
</div>

## Distinguish QLoRA from quantised inference

QLoRA stores a frozen base in low precision and trains higher-precision
adapters through dequantised compute. It is a training technique, not simply
saving an INT4 inference file. Quantisation format, compute dtype, hardware
kernel support, adapter dtype and merge/export behavior must be compatible.
Measure peak memory and throughput instead of estimating from weight bytes
alone.

The script's `--qlora` path uses the configuration from the QLoRA paper:

~~~python
BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",        # 4-bit NormalFloat
    bnb_4bit_use_double_quant=True,   # also quantise the scaling constants
    bnb_4bit_compute_dtype=torch.bfloat16,
)
~~~

Two consequences people miss. First, an adapter trained against a 4-bit base
learned to correct *that* base; merging it into a bf16 base for serving changes
the arithmetic slightly, so evaluate the merged artefact you actually serve.
Second, 4-bit training is slower per step than bf16 LoRA because weights are
dequantised on the fly.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An adapter was trained against a 4-bit base and merged into a bf16 base for serving. What should you evaluate?</legend>
<label class="lesson-check-option"><input type="radio" name="w27-q5" value="0"><span>Only the training run.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w27-q5" value="1"><span>The merged artefact you actually serve, since the arithmetic differs slightly.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q5" value="2"><span>Nothing; merging is exact.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q5" value="3"><span>Only the 4-bit model.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Evaluate what ships, not what was trained.</p>
</details>
</div>

## Run the real fine-tune

~~~shell
pip install -r labs/real_training/requirements.txt
python labs/real_training/sft_lora.py --model Qwen/Qwen3-0.6B --data data/procurement --out runs/sft-lora
~~~

Defaults: rank 16, alpha 32, dropout 0.05, all linear targets, learning rate
2e-4 with cosine decay and 5% warm-up, effective batch 16 examples, two epochs,
completion-only loss, evaluation and checkpointing every 50 steps, and the best
checkpoint by validation loss kept at the end. On a single modern GPU this takes
minutes; on CPU use `--max-steps 30` only to check that it runs.

Before training, the script prints the trainable-parameter share and one
example's loss-bearing text. In a verified CPU smoke run against a tiny local
model it printed:

~~~text
example 0: 156 tokens, 37 carry loss
loss-bearing text: '{"supplier": "Granite Data Services", "payment_days": 90, "notice_days": 14, "auto_renews": true}<|im_end|>\n'
~~~

Only the JSON answer and the end token carry loss; the system instruction and
the clause do not. Week 28 explains why that matters.

Variations to run, one at a time:

~~~shell
python labs/real_training/sft_lora.py --targets q_proj,k_proj,v_proj,o_proj --out runs/sft-attn
python labs/real_training/sft_lora.py --rank 4 --alpha 8 --out runs/sft-r4
python labs/real_training/sft_lora.py --rank 64 --alpha 128 --out runs/sft-r64
python labs/real_training/sft_lora.py --full --out runs/sft-full      # needs ~10 GB+ GPU memory
python labs/real_training/sft_lora.py --qlora --out runs/sft-qlora    # CUDA + bitsandbytes
~~~

Then score each on the unseen-style test set:

~~~shell
python labs/real_training/evaluate_extraction.py --model runs/sft-lora/final --prompt trained --out runs/eval/sft.jsonl
python labs/real_training/evaluate_extraction.py --compare runs/eval/prompted.jsonl runs/eval/sft.jsonl
~~~

What has been verified: the LoRA path runs end to end with the pinned library
versions against a tiny local model on CPU. The QLoRA path, the default model
download and GPU timings were not run in the course's environment; record your
own observations.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The smoke run prints that only the JSON answer and end token carry loss. Why does that matter?</legend>
<label class="lesson-check-option"><input type="radio" name="w27-q6" value="0"><span>It doesn’t.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w27-q6" value="1"><span>The model learns to produce the answer, not to reproduce the instruction and clause.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q6" value="2"><span>It speeds up tokenization.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q6" value="3"><span>It reduces rank.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Completion-only loss focuses learning on the behavior you want; Week 28 explains it further.</p>
</details>
</div>

## Control stability

Version model, tokenizer, adapter configuration, data and seed. Observe loss,
learning rate, gradient norm, tokens per second, peak memory and validation
metrics. Use bounded sequence length, gradient clipping, sensible warm-up and
checkpointing. Stop when held-out performance stops improving rather than
selecting the final epoch by habit.

Run several seeds when the dataset is small. One successful run can be random
variance. Inspect malformed outputs and category-level failures, not only mean
loss.

Typical signatures:

| Symptom | Likely cause | First action |
| --- | --- | --- |
| Loss spikes then `nan` | Learning rate too high, fp16 overflow | Lower learning rate, use bf16, check clipping |
| Training loss falls, validation rises after epoch 1 | Overfitting a small dataset | Fewer epochs, early stopping on validation |
| Loss barely moves | Learning rate too low, wrong targets, all labels masked | Print loss-bearing text; check trainable count |
| Great validation, poor test | Validation shares templates with training | Re-split by family (Week 26) |

LoRA usually tolerates higher learning rates (around 1e-4 to 3e-4) than full
fine-tuning (around 1e-5 to 5e-5), because only the adapter moves and it starts
at zero. The script divides the rate by ten for `--full`. Treat these as
starting points for a sweep, not rules.

## Measure forgetting and safety regression

Domain improvement can reduce general instruction following or safety. Keep
three suites:

1. held-out domain tasks;
2. general capabilities the base already performed; and
3. safety, privacy and formatting constraints.

Compare base, prompted base and adapted model on the same examples. A release
gate should require domain gain without unacceptable regression. Keeping a base
copy does not make a harmful adapter safe to deploy.

For this task, a practical general suite is 50 ordinary instructions the base
model handled well (summaries, short answers, refusals of clearly harmful
requests). Run them through the adapted model with the same template. A common
finding is that a model tuned only on “reply with JSON” starts replying with
JSON to everything—a vivid example of forgetting caused by a narrow dataset.
Mixing a small share of general instruction data into training is the usual
mitigation (Week 28).

LoRA has one operational advantage here: the base is untouched, so you can
serve several task adapters over one base and remove a bad one without
retraining. That is an operational benefit, not a safety guarantee.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>After tuning only on “reply with JSON”, the model answers ordinary questions in JSON. What is this, and a usual mitigation?</legend>
<label class="lesson-check-option"><input type="radio" name="w27-q7" value="0"><span>Overfitting; lower the learning rate only.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w27-q7" value="1"><span>Forgetting from a narrow dataset; mix in a small share of general instruction data and gate on a general suite.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q7" value="2"><span>A tokenizer bug; retrain the tokenizer.</span></label>
<label class="lesson-check-option"><input type="radio" name="w27-q7" value="3"><span>Normal behavior; ship it.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Keep domain, general and safety suites, and require gain without unacceptable regression.</p>
</details>
</div>

## Run the manual adapter experiment

~~~shell
python -m labs.week_27.demo smoke
python -m labs.week_27.demo smoke --qlora
python -m pytest tests/test_week27_lora.py -q
~~~

The lab freezes a two-by-two matrix, computes `alpha / rank`, updates only LoRA
factors, clips gradients and optionally simulates signed 4-bit base weights. Its
tiny matrix does not demonstrate LLM parameter savings, target-module choice,
token loss or real GPU kernels. Use it to check the mathematics by hand, then
use the real run above for everything else.

## Plan the real small-model experiment

- Choose one open-weight model and confirm its licence. The default
  `Qwen/Qwen3-0.6B` is Apache-2.0; pin `--revision` to a commit hash.
- Freeze a base/prompted baseline and test set first.
- Train on licensed, deduplicated Week 26 data.
- Log adapter targets, rank, alpha, dtype, effective token batch and hardware.
- Compare full tuning only if compute permits a fair run.
- Evaluate domain, retained capability, safety, latency and artefact size.
- Record failures even when RAG or prompting wins.

Published small-model studies are consistent with this plan. For example, a
2026 study LoRA-tuned models from 270 M to 8 B parameters for financial
merchant-name extraction and found that compact fine-tuned models kept most of
the larger model's accuracy—on one task and one corpus, which is exactly why
you must measure your own.

## Interview answer: “LoRA or full fine-tuning?”

> “I start with LoRA unless evidence says otherwise. It trains about one to two
> percent of the parameters, fits on one GPU, and produces a small adapter I can
> version and roll back separately from the base. I would choose full
> fine-tuning only if LoRA underfits after reasonable rank and target sweeps and
> I have the compute for a fair comparison. QLoRA I reserve for large models on
> limited GPUs. In every case the decision is gated on held-out domain gain
> against a prompted baseline, plus a retained-capability and safety suite.”

## Completion checklist

- Explain full tuning, LoRA and QLoRA without conflating them.
- Derive adapter parameter count and `alpha / rank` scale for a real model.
- Justify target modules from model architecture and evidence.
- Estimate full training memory, not weight bytes alone, and measure peak memory.
- Run the baseline evaluation before the fine-tune.
- Use domain, retention and safety suites.
- Compare against prompted and RAG baselines.
- Keep adapters, configuration and base identity reproducible.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Fine-tune for a measured, stable gap; RAG handles changing facts and prompting handles many format gaps.</li>
<li>Full fine-tuning updates every weight; LoRA trains small A and B factors; QLoRA trains adapters over a 4-bit frozen base.</li>
<li>LoRA parameters are r × (in + out) per target; keep α/r fixed when sweeping rank.</li>
<li>Full fine-tuning needs about 16 bytes per parameter; QLoRA matters mainly for large models on small GPUs.</li>
<li>Select checkpoints on held-out data, run several seeds and evaluate the artefact you serve.</li>
<li>Gate release on domain gain with no unacceptable regression on general and safety suites.</li>
</ul>
</div>

## Sources and further reading

- [Hu et al., “LoRA: Low-Rank Adaptation of Large Language Models”](https://arxiv.org/abs/2106.09685).
- [Dettmers et al., “QLoRA: Efficient Finetuning of Quantized LLMs”](https://arxiv.org/abs/2305.14314).
- [PEFT LoRA developer guide](https://huggingface.co/docs/peft/main/en/developer_guides/lora) for `target_modules`, `use_rslora` and related options.
- [Qwen3-0.6B model card](https://huggingface.co/Qwen/Qwen3-0.6B) for architecture, licence and thinking-mode switch.
- [“How Small Can You Go? LoRA Fine-Tuning 270M–8B Models for Merchant Information Extraction”](https://arxiv.org/abs/2606.08051) (2026).
