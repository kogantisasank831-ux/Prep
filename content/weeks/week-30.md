---
layout: week
week: 30
phase: 7
status: approved
version: 1.2.0
last_reviewed: 2026-12-20
estimated_hours: 8
permalink: /weeks/week-30/
title: "Package, benchmark and document the training experiment"
description: Estimate weight and KV-cache memory with real numbers, serve and load-test a merged model with vLLM, bind artefacts to versions and write the final evidence report.
summary: Serving readiness needs measured quality, memory, throughput, latency, packaging and rollback evidence—not a model file alone.
kicker_primary: Serving and documentation
kicker_secondary: Quantisation, capacity, load evidence and experiment report
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-30/beginner/
---

## The last mile is where experiments die

You have a fine-tuned extractor that beat the prompted base by a measured margin
(Week 29). A product manager asks three questions:

1. “How many clauses per second can one GPU handle, and how long will users
   wait?”
2. “If something goes wrong, can we go back to yesterday's version in five
   minutes?”
3. “Can someone else reproduce this next quarter?”

A model directory answers none of them. This week you calculate what fits on a
GPU, measure what it actually does under load, package the artefact so it can
be verified and rolled back, and write the report that lets another engineer
reproduce—or reject—your conclusion.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>tell a saved artefact from a deployable package and from serving readiness;</li>
<li>estimate weight memory under quantisation and treat each format as an evaluated candidate;</li>
<li>compute KV cache per token and per request, and turn a GPU budget into full-context concurrency;</li>
<li>benchmark the real serving stack and define the serving envelope by SLOs;</li>
<li>apply admission control and verify a checksummed package with a rollback drill; and</li>
<li>write a reproducible final experiment report, including failures and cost.</li>
</ul>
</div>

## Before you start

You need the Week 27–29 outputs, or you can follow the arithmetic with the CI
lab alone. The [beginner route]({{ '/weeks/week-30/beginner/' | relative_url }}) introduces
the capacity terms. The [Week 30 assessment]({{ '/assessments/week-30/' | relative_url }})
checks formulas, measurement boundaries and report completeness.

| Hour | Focus | Evidence to retain |
| --- | --- | --- |
| 1 | Weight memory and quantisation | Weight estimates for two formats |
| 2 | KV-cache arithmetic | Bytes per token and per request from the model config |
| 3 | Capacity plan | Maximum full-context concurrency on a target GPU |
| 4 | Package and checksum | `package.json` from the merge step |
| 5 | Serve with vLLM | A running endpoint and a passing golden smoke test |
| 6 | Load test | TTFT, inter-token latency and throughput at three loads |
| 7 | Run the CI capacity/report lab | Warnings resolved or explained |
| 8 | Write the experiment report | All ten sections plus serving evidence |

## Separate packaging from serving readiness

<figure class="lesson-figure">
{% include figures/week-30/package-layers.svg %}
<figcaption><strong>Figure 1.</strong> A file on disk is the start of deployment, not the end.</figcaption>
</figure>


A saved model or adapter is an artefact. A deployable package also binds model
revision, tokenizer, chat template, adapter, quantisation format, generation
defaults, runtime compatibility, licences, checksums and evaluation report.
Serving readiness additionally needs target-hardware load evidence, security,
observability, rollback and an owner.

## Treat quantisation as a candidate, not a free compression

Weight-only quantisation reduces theoretical weight storage:

\[
\text{weight GiB}=\frac{\text{parameters}\times\text{bits per weight}}{8\times2^{30}}.
\]

Actual allocation also includes scales/metadata, possibly unquantised layers,
dequantisation buffers, activations, KV cache, runtime workspaces and memory
fragmentation. Quantisation can change quality and kernel support. Compare each
format on the same evaluation and load suite, and record library, method,
calibration data, compute dtype and hardware.

Worked numbers for two model sizes:

~~~text
                      bits    0.6 B model          8 B model
bf16                  16      1.12 GiB             14.90 GiB
8-bit                 8       0.56 GiB             7.45 GiB
4-bit (≈4.5 effective) 4.5    0.31 GiB             4.19 GiB
~~~

The “effective” 4.5 bits accounts for per-group scales stored alongside 4-bit
values; the exact overhead depends on the format and group size.

For a 0.6 B extractor, quantisation saves less than a gigabyte and risks
accuracy on exactly the fields you tuned. For an 8 B model it can be the
difference between one GPU and two. Either way, re-run the Week 29 evaluation on
the quantised artefact: the gate applies to what you serve.

Do not conflate training-time QLoRA storage, a merged adapter and a production
quantised inference artefact.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You quantise the fine-tuned 0.6 B extractor to 4-bit. What must happen before serving it?</legend>
<label class="lesson-check-option"><input type="radio" name="w30-q1" value="0"><span>Nothing; 4-bit is lossless.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w30-q1" value="1"><span>Re-run the Week 29 evaluation on the quantised artefact, because the gate applies to what you serve.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q1" value="2"><span>Retrain the adapter.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q1" value="3"><span>Only a load test.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Quantisation can change quality on exactly the fields you tuned.</p>
</details>
</div>

## Estimate KV cache and concurrency explicitly

During generation, each layer stores a key and a value vector for every token
in the context, so the model does not recompute them for every new token. That
store is the **KV cache**, and for long contexts it can exceed the weights.

For a declared architecture/runtime, calculate KV bytes per token from layers,
key/value heads, head dimension and cache dtype, or use a verified runtime
measurement.

~~~text
KV bytes per token = 2 (K and V) × layers × KV heads × head dim × bytes per value
~~~

From Qwen3-0.6B's published configuration (28 layers, 8 key/value heads, head
dimension 128) with a bf16 cache:

~~~text
2 × 28 × 8 × 128 × 2 = 114,688 bytes ≈ 112 KiB per token
4,096-token context  → 114,688 × 4,096 = 448 MiB per request
~~~

<figure class="lesson-figure">
{% include figures/week-30/kv-per-token.svg %}
<figcaption><strong>Figure 2.</strong> For long contexts the KV cache can exceed the weights.</figcaption>
</figure>

Grouped-query attention is why this is affordable: the model has 16 query heads
but only 8 key/value heads, which halves the cache compared with giving every
query head its own keys and values.

A conservative reservation is:

\[
\text{KV GiB/request}=\frac{\text{KV bytes/token}\times\text{maximum context}}{2^{30}}.
\]

Then subtract packed weights, runtime/activation budget and headroom from device
memory before dividing by per-request KV. This is an upper-bound planning model,
not a guarantee: paged allocation, prefix sharing, variable lengths, batching,
preemption and tensor/pipeline parallelism change behavior.

### Worked capacity plan

Take an illustrative 8 B model with 36 layers, 8 KV heads and head dimension
128, an 8,192-token maximum context, and a 24 GB GPU (22.35 GiB):

~~~text
KV per token   = 2 × 36 × 8 × 128 × 2 = 147,456 bytes (144 KiB)
KV per request = 147,456 × 8,192 / 2^30 = 1.125 GiB

                             bf16 weights    4-bit weights
device memory                22.35 GiB       22.35 GiB
− weights                    14.90           4.19
− runtime and activations    2.00 (assumed)  2.00
− 10% headroom               2.24            2.24
= KV budget                  3.22 GiB        13.93 GiB
÷ 1.125 GiB per request      2 requests      12 requests
~~~

<figure class="lesson-figure">
{% include figures/week-30/gpu-budget.svg %}
<figcaption><strong>Figure 3.</strong> Bar width is proportional to GiB. The worst case tells you what to cap.</figcaption>
</figure>

Quantising the weights did not just save memory; it multiplied full-context
concurrency by six. That is often the real argument for quantisation in serving.

Real requests rarely use the maximum context. Our extraction prompts are about
200 tokens with 60 output tokens. A runtime with paged KV allocation (such as
vLLM) allocates cache blocks as tokens arrive, so it can run many more of those
short requests than the full-context worst case suggests. The worst case tells
you what to cap; the load test tells you what actually happens.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A product team wants 32 k context “just in case.” What happens to full-context concurrency in the bf16 plan?</legend>
<label class="lesson-check-option"><input type="radio" name="w30-q2" value="0"><span>It halves.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w30-q2" value="1"><span>KV per request quadruples to 4.5 GiB, so the 3.22 GiB budget fits no requests.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q2" value="2"><span>It doubles.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q2" value="3"><span>Nothing; paged KV handles it.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Cap context to what the task needs; worst-case KV is set by the maximum.</p>
</details>
</div>

## Benchmark the actual serving stack

Use vLLM or an equivalent tool only if it supports the model, quantisation,
hardware and API contract you need. Pin its version and launch parameters. Test
the request distribution, not one prompt:

- input/output token percentiles and maximums;
- arrival pattern, concurrency and tenant mix;
- cold and warm starts;
- streaming and non-streaming;
- expected cancellation and timeout behavior; and
- representative structured outputs and tool calls.

Measure time to first token (TTFT), inter-token latency, end-to-end latency,
generated tokens per second, requests per second, queue time, errors, peak GPU
memory and quality. Report p50/p95/p99 and the exact interval. A larger batch can
increase throughput while worsening TTFT; choose from the SLO, not one maximum.

### Serve the merged extractor

vLLM is a widely used open-source serving engine with continuous batching and
paged KV-cache management. Install it in its own environment (it pins its own
PyTorch build; `labs/real_training/requirements.txt` records the version
current at review time):

~~~shell
python labs/real_training/merge_adapter.py --adapter runs/sft-lora/final --out runs/sft-merged
vllm serve runs/sft-merged --served-model-name sft \
  --max-model-len 1024 --gpu-memory-utilization 0.85 --max-num-seqs 64
~~~

Each flag is a capacity decision from the previous section: `--max-model-len`
caps context (and therefore worst-case KV), `--gpu-memory-utilization` reserves
headroom, and `--max-num-seqs` bounds concurrent sequences. vLLM can also serve
unmerged LoRA adapters over one base with `--enable-lora`, which is useful when
several task adapters share a model.

Before any load test, run the golden smoke suite through the API, using the
same evaluation script and prompt format as Week 29:

~~~shell
python labs/real_training/evaluate_extraction.py --endpoint http://localhost:8000/v1 \
  --served-name sft --prompt trained --out runs/eval/served.jsonl
~~~

The served score should match the offline score of the same artefact. If it
does not, the chat template, generation defaults or merge differ—find out why
before measuring speed.

### Load test

vLLM ships a benchmarking client; check `vllm bench serve --help` for the
options in your pinned version. Run at least three request rates shaped like
your traffic (about 200 input and 60 output tokens here), for example:

~~~shell
vllm bench serve --model sft --dataset-name random \
  --random-input-len 200 --random-output-len 60 --num-prompts 500 --request-rate 4
~~~

Record a table like this, from your own measurements:

| Request rate | Throughput (req/s) | TTFT p50 / p95 | Inter-token p95 | End-to-end p95 | Errors |
| --- | --- | --- | --- | --- | --- |
| 4 /s | measured | measured | measured | measured | measured |
| 16 /s | measured | measured | measured | measured | measured |
| 64 /s | measured | measured | measured | measured | measured |

The pattern to look for: throughput rises with load until the GPU saturates,
then flattens while TTFT p95 climbs steeply as requests queue. The **serving
envelope** is the highest rate at which every SLO still holds—not the peak
throughput number.

<figure class="lesson-figure">
{% include figures/week-30/serving-envelope.svg %}
<figcaption><strong>Figure 4.</strong> Peak throughput sits past the point where users already wait too long.</figcaption>
</figure>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The served score is lower than the offline score for the same artefact. What do you do first?</legend>
<label class="lesson-check-option"><input type="radio" name="w30-q3" value="0"><span>Start the load test.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w30-q3" value="1"><span>Find the difference in chat template, generation defaults or merge before measuring speed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q3" value="2"><span>Retrain.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q3" value="3"><span>Ignore small gaps.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Speed numbers for a server that answers differently are meaningless.</p>
</details>
</div>

## Apply admission control and headroom

Reject, queue or reshape requests before memory exhaustion. Bound context and
output tokens, concurrent sequences and batching. Reserve headroom for workload
variation and runtime fragmentation. Validate overload behavior: controlled 429
or queue timeout is better than a process crash. Autoscaling cannot repair a
single replica that admits infeasible requests.

Test it: send a burst well above the envelope and confirm the system returns
fast, clear errors or bounded queueing, and recovers when the burst ends.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A burst far above the envelope arrives. What is the desired behavior?</legend>
<label class="lesson-check-option"><input type="radio" name="w30-q4" value="0"><span>The process crashes and restarts.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w30-q4" value="1"><span>Fast, clear 429s or bounded queueing, then recovery when the burst ends.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q4" value="2"><span>Admit everything and let autoscaling fix it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q4" value="3"><span>Silently drop requests.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Admission control must refuse infeasible work before memory runs out.</p>
</details>
</div>

## Bind and verify the package

Create a manifest containing:

- model ID, immutable revision and licence;
- tokenizer/template revision;
- adapter revision and merge state;
- quantisation method and checksums;
- runtime/container version and launch configuration;
- generation defaults and safety controls;
- evaluation/report IDs; and
- target hardware plus compatibility tests.

`merge_adapter.py` writes a starting point, `package.json`, with the base model
ID, merge state, dtype and a SHA-256 checksum per file. In a verified smoke run
it listed every weight, configuration and tokenizer file with its hash. Extend
it with the base revision hash, the vLLM version and launch flags, the Week 29
evaluation summary ID and the licence.

Load the package in a clean environment, run a golden smoke suite and verify
checksums. Keep the previous compatible package and test rollback. Never rely on
an unpinned `latest` model or runtime tag.

A rollback drill: deploy package N+1, then switch back to package N and confirm
the golden suite passes within the time your on-call runbook promises.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why never deploy an unpinned <code>latest</code> model or runtime tag?</legend>
<label class="lesson-check-option"><input type="radio" name="w30-q5" value="0"><span>It is slower.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w30-q5" value="1"><span>The package must bind exact revisions so it can be reproduced, verified by checksum and rolled back.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q5" value="2"><span>Registries forbid it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q5" value="3"><span>Latest tags lack tokenizers.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Rollback only works if the previous package is exactly defined and tested.</p>
</details>
</div>

## Write the final experiment report

The deliverable must include objective, dataset and rights, split/contamination
controls, training configuration, compute and runtime, loss curves, Week 29
evaluation, failures, cost, RAG comparison and lessons learned. Add package and
serving evidence so another engineer can reproduce or reject the conclusion.

Cost includes external spend plus consumed accelerator/CPU hours and engineering
time context. Report zero external spend honestly without implying zero resource
cost. Include negative findings and stopped runs; hiding them makes the final
comparison less useful.

A skeleton for the running example:

| Section | What to include |
| --- | --- |
| 1. Objective | Self-hosted clause extraction at ≥ 0.95 all-fields exact match |
| 2. Dataset | Week 26 manifest and dataset card; synthetic, family-split, 900/150/150 |
| 3. Training configuration | Base model and revision; LoRA r, α, targets; learning rate, epochs, effective batch; seeds; DPO settings |
| 4. Compute | Hardware, wall time per run, peak memory, number of runs including failed ones |
| 5. Loss curves | Train and validation loss per run, with the chosen checkpoint marked |
| 6. Evaluation | Week 29 table: four candidates, paired intervals, segments, thinking-mode result |
| 7. Failures | Error categories with examples; runs that diverged or were stopped and why |
| 8. Cost | GPU-hours and any external spend; serving cost per 1,000 clauses at the envelope |
| 9. Comparison with RAG | Factual-question result and why each approach wins its task type |
| 10. Lessons learned | What you would change; what the synthetic data could not show |
| Serving appendix | Capacity calculation, load table, admission limits, package manifest, rollback drill |

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Training cost no external money because it ran on an owned GPU. How do you report cost?</legend>
<label class="lesson-check-option"><input type="radio" name="w30-q6" value="0"><span>As zero.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w30-q6" value="1"><span>Zero external spend, plus GPU-hours and engineering time, without implying zero resource cost.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q6" value="2"><span>Leave it out.</span></label>
<label class="lesson-check-option"><input type="radio" name="w30-q6" value="3"><span>Estimate a cloud price as actual spend.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Honest cost reporting includes consumed compute and failed or stopped runs.</p>
</details>
</div>

## Run the capacity and report lab

~~~shell
python -m labs.week_30.demo capacity
python -m labs.week_30.demo report
python -m labs.week_30.demo smoke
python -m pytest tests/test_week30_serving.py -q
~~~

The lab separates theoretical packed-weight and worst-context KV estimates from
measured synthetic load observations. It validates a strict report schema and
emits warnings for omitted memory, infeasible concurrency, weak loss evidence,
missing failures or zero external spend. It does **not** launch vLLM, allocate a
GPU or prove production capacity.

## Final conclusion template

State whether the fine-tune met its domain gate, what regressed, whether RAG or
prompting won factual tasks, which quantisation retained quality, the measured
serving envelope, total resources, remaining risks and the recommended next
step. “Do not deploy this adapter” is a valid evidence-based conclusion.

## Common failure modes

- Capacity planned from weight size alone.
- A served model that scores differently from the evaluated one because of a
  template or merge difference.
- Reporting peak throughput without the latency at which it was achieved.
- Unpinned runtime images that change behavior on redeploy.
- A report that omits failed runs, making the successful one look inevitable.

## Interview answer: “How would you size GPUs for this model?”

> “I would start from the config: weight bytes at the serving precision, then
> KV bytes per token from layers, KV heads and head dimension, times the
> context cap. Subtracting weights, runtime memory and headroom from GPU memory
> gives a worst-case concurrency. Then I would load-test the real stack with our
> request-length distribution at several rates, find the highest rate where
> TTFT and end-to-end p95 meet the SLO, and set admission limits there. The
> calculation tells me what to cap; the load test tells me what to promise.”

## Completion checklist

- Calculate weight memory for each candidate format and re-evaluate quality.
- Derive KV bytes per token from a real model configuration.
- Separate weights, KV, activations/runtime and headroom in a capacity plan.
- Verify the served model scores the same as the evaluated artefact.
- Load-test realistic lengths, concurrency, cold/warm state and streaming.
- Report throughput with TTFT and latency tails, and name the serving envelope.
- Enforce context, output and concurrency admission limits.
- Bind model, tokenizer, template, adapter and runtime revisions with checksums.
- Verify clean-load smoke, checksums and rollback.
- Complete every report section, including failures, cost and RAG comparison.
- State a bounded recommendation without overstating the experiment.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Artefact, package and serving readiness are different levels of evidence.</li>
<li>Quantisation is a candidate: estimate weight GiB, then re-evaluate the quantised artefact you serve.</li>
<li>KV bytes per token = 2 × layers × KV heads × head dim × bytes; worst-case concurrency follows from the budget.</li>
<li>Benchmark the real stack at several rates; the envelope is where every SLO still holds.</li>
<li>Bound context, output and concurrency, refuse infeasible requests and drill rollback with a checksummed package.</li>
<li>Report everything another engineer needs, including failures, stopped runs and honest cost.</li>
</ul>
</div>

## Sources and further reading

- [Kwon et al., “Efficient Memory Management for Large Language Model Serving with PagedAttention”](https://arxiv.org/abs/2309.06180), the vLLM paper.
- [vLLM documentation](https://docs.vllm.ai/) for `vllm serve` and `vllm bench serve` options in your pinned version.
- [Ainslie et al., “GQA: Training Generalized Multi-Query Transformer Models”](https://arxiv.org/abs/2305.13245) for grouped-query attention.
- [Qwen3-0.6B configuration](https://huggingface.co/Qwen/Qwen3-0.6B) for the layer and head counts used above.
