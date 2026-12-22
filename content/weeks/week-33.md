---
layout: week
week: 33
phase: 8
status: approved
version: 1.1.0
last_reviewed: 2026-12-20
estimated_hours: 10
permalink: /weeks/week-33/
title: "Serve LLMs at scale: caching, routing and cost-latency gates"
description: Put a gateway with budgets, scoped caches and a cheap-first router in front of an LLM app, understand how vLLM batches and quantised builds change capacity, benchmark p50/p95 latency and cost per request, and fail CI when either regresses.
summary: Serving at scale is a measured trade between latency, cost and quality. Every lever, from prefix caching to routing, earns its place only when a before-and-after benchmark on the same traffic shows the gain and a gate proves quality held.
kicker_primary: Serving at scale
kicker_secondary: vLLM, quantisation, caching, routing, streaming, budgets and CI gates
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-33/beginner/
---

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>name SLOs (TTFT, inter-token, end-to-end, queue, goodput) and read percentiles correctly;</li>
<li>use Little’s law and utilisation to size replicas with headroom;</li>
<li>explain prefill, decode, continuous batching, paged KV, chunked prefill, prefix caching and speculative decoding;</li>
<li>decide between self-hosting and per-token APIs with blended prices and utilisation;</li>
<li>lay out prompts for prefix caching and build exact and semantic caches that stay correct; and</li>
<li>route and cascade by calibrated thresholds, stream with cancellation, and gate cost and latency in CI.</li>
</ul>
</div>

## Before you start

This week builds on three earlier ones and does not repeat them.
[Week 21]({{ '/weeks/week-21/' | relative_url }}) introduced routing, token
budgets, exact caching and prefix caching on a four-request workload, and
listed what it left out: queueing under load, continuous batching,
semantic-cache correctness and real streaming.
[Week 30]({{ '/weeks/week-30/' | relative_url }}) derived weight and KV-cache
memory and served one fine-tuned model with vLLM; if you skipped the optional
training phase, read its quantisation and KV-cache sections first.
[Week 32]({{ '/weeks/week-32/' | relative_url }}) gated quality changes in CI
with thresholds based on measured noise. If percentiles, caches or routers are
new, start with the [beginner version]({{ '/weeks/week-33/beginner/' | relative_url }}).

This week fills the gaps. You put a **gateway** in front of the Week 32
supplier-policy assistant, replay realistic traffic through it, and learn which
lever moves which number and what it can break.

The [Week 33 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_33)
runs offline with the repository's normal dependencies. A discrete-event
simulator replays seeded traffic; a small FastAPI gateway streams over real
HTTP; an open-loop load tester works against the gateway, `vllm serve` or any
OpenAI-compatible endpoint. All prices, speeds and accuracies in the lab are
synthetic fixtures, shaped like real systems but not vendor numbers. The
[Week 33 assessment]({{ '/assessments/week-33/' | relative_url }}) draws ten
balanced questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | Define SLOs and read percentiles | TTFT, inter-token and end-to-end targets at p95 |
| Hour 2 | Queueing and capacity | a replica count from Little's law |
| Hour 3 | How vLLM batches and caches | the launch flags you chose and why |
| Hour 4 | Quantised builds and self-host economics | a format choice and a break-even volume |
| Hour 5 | Prompt layout and prefix caching | cached-token share before and after |
| Hour 6 | Exact and semantic response caches | a false-hit rate next to the hit rate |
| Hour 7 | Routing and cascades | a threshold chosen from labelled data |
| Hour 8 | Streaming, budgets and admission control | a 429 with Retry-After and a `length` finish |
| Hour 9 | Benchmark before and after | one table, same traffic, several seeds |
| Hour 10 | Gate regressions in CI | one blocked and one passing change |

## What changes when traffic grows

A prototype answers one person at a time. At a few requests per second, new
problems appear that a single request never shows:

- requests **queue** for the GPU or the provider's rate limit, and queueing,
  not model speed, dominates the tail;
- the same questions arrive again and again, so paying the model for each one
  wastes money;
- most questions are easy, so sending all of them to the strongest model
  wastes money and slots;
- a few tenants or one runaway agent can use up everyone's capacity;
- and every optimisation can quietly cost quality: a cache serves the wrong
  answer, a router sends a hard question to a weak model, a cap cuts an answer
  short.

The common answer is a **gateway** between the application and the models:

<figure class="lesson-figure">
{% include figures/week-33/gateway.svg %}
<figcaption><strong>Figure 1.</strong> Products package these steps; the decisions and measurements stay yours.</figcaption>
</figure>

Products such as LiteLLM, Portkey, Kong or a cloud provider's gateway package
these pieces. Whatever you use, the decisions and the measurements are yours,
so this week builds them by hand.

## Name the numbers before you optimise

Agree the service-level objectives (SLOs) first. For a streaming chat
endpoint, four latency numbers matter:

| Metric | Meaning | What moves it |
| --- | --- | --- |
| TTFT, time to first token | request sent to first content token | queue wait, prefill of uncached input |
| ITL or TPOT, inter-token latency | average gap between streamed tokens | decode speed, batch size |
| End-to-end latency | request sent to last token | TTFT plus output tokens × ITL |
| Queue time | waiting for a slot or rate-limit window | load relative to capacity |

Add **throughput** (requests or tokens per second), **goodput** (requests per
second that met every SLO), **cost per request**, **quality** and the
**rejection rate**. A system that sheds half its traffic has wonderful latency.

### Use percentiles, and read them carefully

Means hide tails. Ten requests at 1 second and one at 30 seconds average 3.6
seconds, which describes nobody. Report p50, p95 and p99. The lab uses the
**nearest-rank** method: sort the values, take the value at position
`ceil(p / 100 × n)`. With 600 requests, p95 is the 570th value, and only 30
requests are slower.

Two traps catch teams every week:

1. **Mixed populations.** Once a cache answers a third of traffic in a few
   milliseconds, p50 can collapse to cache-lookup time and tell you nothing
   about the model path. In the lab, the gateway's overall p50 is about half a
   second, and it swings by a similar amount between seeds, because the median
   sits right at the boundary between hits and misses. Report latency for
   cache misses separately (`miss_p95_ms` in the lab).
2. **Too few samples for the tail.** p99 of 100 requests is one request. Run
   enough traffic that the percentile you gate on has at least a few dozen
   requests beyond it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>With 600 requests, which request is p95 under the nearest-rank method?</legend>
<label class="lesson-check-option"><input type="radio" name="w33-q1" value="0"><span>The 595th</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w33-q1" value="1"><span>The 570th; only 30 are slower</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q1" value="2"><span>The 600th</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q1" value="3"><span>The 540th</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> ceil(0.95 × 600) = 570. And once a cache serves a third of traffic, report miss latency separately.</p>
</details>
</div>

## Queueing explains the tail

**Little's law** links three averages for any stable system:

```text
requests in flight (L) = arrival rate (λ) × time in system (W)
```

At 6 requests per second and 8 seconds per request, 48 requests are in flight
on average. If one replica runs 32 concurrent sequences, you need at least two
replicas just to hold them, and more for headroom.

Headroom matters because time in the system grows sharply as utilisation
approaches 100%. In the simplest queueing model it grows like
`1 / (1 − utilisation)`: compared with 50% busy, requests take about five times
longer at 90% and about fifty times longer at 99%. Real traffic is bursty, so plan for 60–75% of slots on average:

```text
replicas = ceil(λ × W / (slots per replica × target utilisation))
         = ceil(6 × 8 / (32 × 0.7)) = ceil(2.14) = 3
```

<figure class="lesson-figure">
{% include figures/week-33/queueing.svg %}
<figcaption><strong>Figure 2.</strong> Curve capped at 20× for display. Cutting W or λ reduces replicas as much as buying GPUs.</figcaption>
</figure>

`python -m labs.week_33.demo capacity` prints this and the same calculation at
40 requests per second (15 replicas). Notice what the formula rewards: cutting
`W` (shorter answers, faster decode) or cutting `λ` that reaches the model
(caching, deflecting easy work) reduces replicas exactly as much as buying
GPUs does.

The lab's simulator makes this concrete. The `direct` configuration sends
every request to the strong tier with 32 slots. Its p95 is about 14 seconds
while its p50 is about 5.5 seconds: the extra time is mostly waiting for a
slot during bursts. The gateway sends about 85% fewer requests to the strong
tier (15% of requests reach it, escalations included), and its time to first token at p95 falls from 3.8 to 1.6 seconds.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What reduces the number of replicas needed, besides buying GPUs?</legend>
<label class="lesson-check-option"><input type="radio" name="w33-q2" value="0"><span>Higher utilisation targets only.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w33-q2" value="1"><span>Cutting time per request (shorter answers, faster decode) or the arrival rate reaching the model (caching, deflection).</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q2" value="2"><span>Nothing.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q2" value="3"><span>More logging.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Little’s law rewards lower W and lower λ equally.</p>
</details>
</div>

## How a serving engine batches

If you self-host, the serving engine decides most of your latency and cost.
vLLM is the most widely used open-source engine; SGLang, TensorRT-LLM, Hugging
Face TGI and llama.cpp make similar choices. Week 30 covered vLLM's launch and
KV-cache arithmetic. This section explains what happens inside under load.

### Prefill and decode are different workloads

Generating a response has two phases:

- **Prefill** processes the whole prompt at once. It is compute-bound: the GPU
  does a lot of arithmetic per byte of weights it reads. Long prompts make TTFT
  long.
- **Decode** produces one token per step for each sequence. Each step must read
  all the weights and that sequence's KV cache from memory, but does little
  arithmetic. It is memory-bandwidth-bound.

Because a decode step reads the weights once whether it serves one sequence or
sixty-four, batching many sequences into each step is how a GPU earns its keep.
Each extra sequence makes every step a little slower (the lab's
`batch_slowdown`), but total throughput rises a lot.

### Continuous batching

**Static batching** waits for a batch to fill, runs it to completion and only
then admits new requests; short answers wait for the longest one. **Continuous
batching** (also called in-flight or iteration-level batching) admits and
retires sequences at every decode step, so a finished sequence's slot is
reused immediately. It is the main reason modern engines serve many times more
requests than a naive loop on the same GPU.

<figure class="lesson-figure">
{% include figures/week-33/batching.svg %}
<figcaption><strong>Figure 3.</strong> Each row is a slot over decode steps. Dashed red is wasted capacity.</figcaption>
</figure>

### PagedAttention and preemption

KV cache grows one token at a time and nobody knows the final length in
advance. vLLM's **PagedAttention** stores it in fixed-size blocks, like
virtual-memory pages, so memory is allocated as tokens arrive instead of
reserved for the maximum length. Far less memory is wasted, so more sequences
fit. When memory still runs out, the engine **preempts** a sequence (pauses it
and later recomputes or swaps its cache). Preemption shows up as sudden tail
latency; watch for it in the engine's metrics.

### Chunked prefill

A single 20,000-token prompt can monopolise a step and freeze every other
user's stream. **Chunked prefill** splits long prefills into pieces that share
each step with ongoing decodes, bounded by a per-step token budget
(`--max-num-batched-tokens` in vLLM). It trades a slightly longer TTFT for the
long request against smoother inter-token latency for everyone else.

### Automatic prefix caching

Requests that start with the same tokens (system prompt, tool definitions, a
shared document) produce identical KV blocks for that prefix. vLLM's automatic
prefix caching hashes each full block together with everything before it and
reuses blocks it has already computed. One changed token invalidates that
block and every block after it, which is why prompt layout matters (next
section).

### Speculative decoding

Decode is slow because it is sequential. **Speculative decoding** lets a cheap
drafter (a small draft model, an EAGLE head, the model's own multi-token
prediction heads, or n-gram lookups in the prompt) propose several tokens; the
large model verifies them all in one step and keeps the accepted prefix. With
the standard rejection sampler the output distribution is preserved, up to
numerical precision. The speed-up depends on the **acceptance rate**: it helps
most on predictable text (code, extraction, templated answers) and at low to
moderate load, and can hurt when the GPU is already saturated. vLLM configures
it with `--speculative-config`; measure it on your own traffic.

### The flags that encode these decisions

`labs/week_33/deploy/vllm.sh` is a launch template with each flag explained:

```shell
vllm serve "$MODEL" --served-model-name strong \
  --max-model-len 8192 \              # caps context, so worst-case KV per sequence
  --max-num-seqs 32 \                 # concurrent sequences: the lab's "slots"
  --gpu-memory-utilization 0.90 \     # share of GPU memory for weights + KV cache
  --enable-prefix-caching \           # reuse KV blocks for identical prefixes
  --max-num-batched-tokens 8192       # per-step token budget for chunked prefill
```

Defaults change between releases, so pin the version and read
`vllm serve --help` for the one you deploy. Larger models also need **tensor
parallelism** (`--tensor-parallel-size`) across GPUs in one node; it lowers
per-token latency at the cost of inter-GPU communication. Several fine-tuned
variants of one base can share a server with **multi-LoRA** serving
(`--enable-lora`), which Week 30 introduced.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Raising <code>--max-num-seqs</code> from 32 to 128 lifts throughput 40% but doubles p95 inter-token latency. Is it a win?</legend>
<label class="lesson-check-option"><input type="radio" name="w33-q3" value="0"><span>Yes, throughput rose.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w33-q3" value="1"><span>Only if the inter-token SLO still holds; the goal is the highest load at which every SLO holds.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q3" value="2"><span>No, never raise it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q3" value="3"><span>Yes, if cost fell.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Throughput is not the goal; goodput within SLOs is.</p>
</details>
</div>

## Quantised builds for serving

Week 30 showed that 4-bit weights can multiply full-context concurrency on one
GPU. In practice you choose among formats, each tied to a runtime:

| Format | What it is | Typical runtime | Notes |
| --- | --- | --- | --- |
| FP8 (W8A8) | 8-bit floating-point weights and activations | vLLM, TensorRT-LLM on Hopper-class GPUs and newer | usually the smallest quality loss of the compressed options |
| AWQ | 4-bit weight-only; protects the weights that matter most for activations, found from calibration data | vLLM, TGI | strong quality for 4-bit, fast kernels |
| GPTQ | 4-bit (or 3/8-bit) weight-only; quantises layer by layer and compensates the error using second-order information | vLLM, TGI | similar size to AWQ; quality depends on calibration data |
| GGUF k-quants (Q8_0, Q4_K_M, Q2_K…) | a file format plus block-wise quant types for llama.cpp | llama.cpp, Ollama, LM Studio | CPU, Apple silicon and small GPUs; Q4_K_M is a common balance |
| bitsandbytes 4/8-bit | quantise at load time | Transformers, vLLM | convenient (and used by QLoRA for training), usually slower to serve |
| KV-cache FP8 | stores the cache, not the weights, in 8 bits | vLLM and others | doubles cache capacity; check long-context quality |

Choose with the same discipline as any other change:

1. **Runtime and hardware first.** A GGUF file is for llama.cpp, not a vLLM
   GPU fleet; FP8 needs hardware that supports it.
2. **Fit.** Weights plus KV cache plus runtime overhead must fit with headroom.
3. **Quality budget.** Re-run your evaluation on the quantised build, including
   long inputs, structured output and the languages you serve. Calibration
   data should look like your traffic.
4. **Measured throughput** at your SLO, not a vendor chart.

`choose_quantisation` in the lab picks the fastest candidate that fits memory
and loses at most a set amount of quality. With an illustrative 8B model, a
10 GiB weight budget and a 2-point quality budget, it rejects bf16 (does not
fit) and GGUF Q2_K (quality drop) and picks AWQ for vLLM; restricted to
llama.cpp with 6 GiB, it picks Q4_K_M. The quality and speed numbers are
synthetic, but the shape of the decision is real.

`deploy/llama-cpp.sh` shows the GGUF route: convert a checkpoint to a 16-bit
GGUF file, quantise it with `llama-quantize` to Q4_K_M, and serve it with
`llama-server`, which exposes an OpenAI-compatible API the lab's load tester
can hit.

## Self-host or pay per token?

The question comes up in every design review. Start from arithmetic:

```text
API price per million tokens      = blended over your input/output mix
self-host price per million       = GPU $/hour × GPUs / (tokens per hour × utilisation / 1e6)
break-even million tokens / month = (GPU $/hour × GPUs × 730 + ops cost) / API price per million
```

The blend matters because output is usually several times dearer than input.
With the lab's traffic shape (about 2,600 input and 300 output tokens per call)
and the synthetic strong-tier prices ($3 in, $15 out), the blend is about
$4.24 per million tokens.

Run `python -m labs.week_33.demo capacity` and read the numbers it prints. An
always-on GPU at an illustrative $2.50 an hour costs about $1,825 a month. At
$4.24 per million tokens that equals 430 million tokens a month. Add $3,000 a
month of engineering and on-call time and break-even rises to about 1,140
million.

Then check the comparison is fair:

- **Compare equal quality.** The model that fits on one GPU is often closer to
  the cheap API tier than the strong one. The synthetic cheap tier blends to
  about $0.35 per million tokens. Its break-even is about 5,160 million tokens a
  month, but one GPU at 3,500 tokens per second and 40% average utilisation
  only produces about 3,680 million. That deployment never pays for itself.
- **Utilisation is the hidden variable.** At 40% utilisation the same GPU costs
  about $0.50 per million tokens; at 80% about $0.25. Night-time idle hours,
  headroom for bursts and redundancy for failover all lower utilisation.
- **Price is not the only reason.** Data residency, strict latency control,
  custom fine-tunes, predictable capacity and avoiding provider rate limits can
  justify self-hosting. Scaling, upgrades, monitoring and on-call can justify
  the API.

A common answer is both: a hosted strong model for hard requests and a
self-hosted or cheap hosted model for the high-volume easy ones, behind the
same gateway.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>One GPU produces about 3,680 M tokens a month at 40% utilisation, but break-even against the cheap tier needs about 5,160 M. What follows?</legend>
<label class="lesson-check-option"><input type="radio" name="w33-q4" value="0"><span>Self-hosting pays off.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w33-q4" value="1"><span>That deployment never pays for itself on price; it needs other reasons such as residency or latency control.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q4" value="2"><span>Raise the API price.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q4" value="3"><span>Use a bigger GPU.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Compare equal quality tiers and account for real utilisation.</p>
</details>
</div>

## Lay out prompts so prefixes can be reused

Prefix caching only helps if the prefix is byte-for-byte identical. Week 21
gave the rule: **stable content first, variable content last.** The system
prompt and tool definitions go at the top; the user's question and retrieved
passages go at the bottom. A timestamp, request ID or user name at the top
defeats the cache for every request.

Providers implement this in different ways, and the details change, so read
the current documentation:

- **OpenAI** caches automatically for prompts of at least 1,024 tokens and
  reports reused tokens in `usage.input_tokens_details.cached_tokens`; cached
  input is billed at a fraction of the normal rate, and retention can be
  configured on newer models. A stable `prompt_cache_key` can improve hit
  rates for related requests (documentation checked 2026-12-19).
- **Anthropic** caches up to explicit `cache_control` breakpoints, with a
  premium on cache writes and a large discount on reads (see Week 21).
- **vLLM** reuses identical KV blocks automatically when prefix caching is on.

The lab's `prefix-first` configuration changes nothing except the layout. On
the same traffic, 75.6% of input tokens become cached, cost per request falls
from about $0.0106 to $0.0053, and TTFT p95 falls from 3.8 to 2.3 seconds,
because cached tokens skip prefill. It is the cheapest, safest optimisation in
this lesson: it cannot change an answer.

Verify the hit rate from the provider's usage fields per route. A deploy that
quietly adds a variable line to the system prompt shows up there first.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why is the prefix-first layout the safest optimisation in this lesson?</legend>
<label class="lesson-check-option"><input type="radio" name="w33-q5" value="0"><span>It is free to build.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w33-q5" value="1"><span>It changes only the layout, so it cannot change an answer, yet cut cost per request in half in the lab.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q5" value="2"><span>It removes the cache.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q5" value="3"><span>Providers require it.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> 75.6% of input tokens became cached and TTFT p95 fell from 3.8 to 2.3 s.</p>
</details>
</div>

## Response caching: exact first

A response cache skips the model entirely. It is safe only when the key
contains everything that can change the correct answer. The lab's **scope**
is tenant, knowledge-base version and prompt version, and the exact key is a
hash of the scope plus normalised text (lower case, collapsed spaces, trailing
punctuation removed):

```python
raw = "\x1f".join((scope.tenant, scope.kb_version, scope.prompt_version, normalise(text)))
key = hashlib.sha256(raw.encode()).hexdigest()
```

Putting versions in the key gives you invalidation for free: publish a new
policy document or prompt and old entries simply stop matching, then expire.
Rules that keep an exact cache honest:

- **Scope by tenant and permission.** Never share private answers across
  tenants or across users with different access.
- **Cache only complete, successful answers.** The lab never caches a
  truncated (`finish_reason = length`) answer.
- **Make entries visible only when the answer is complete.** In the lab, a
  request arriving while the first identical one is still generating does not
  get a hit from the future. Production gateways often go further with
  **request coalescing** (single-flight): identical concurrent misses wait for
  one model call instead of each making their own.
- **Set a TTL and a size limit**, and evict least recently used entries.
- **Do not cache personalised or time-sensitive answers** ("my invoice status")
  unless the key includes the person and the data version.

In the lab, the exact cache answers about a third of the gateway's traffic.

## Semantic caching: the cheapest wrong answer

A semantic cache embeds each question and serves a cached answer when a new
question is close enough in embedding space. It catches paraphrases and
surface variants that an exact key misses: "Hello! How fast are small-business
suppliers paid?" or "small business" without the hyphen.

The risk is that embeddings measure topic, not meaning. Two questions can be
nearly identical in wording and need opposite answers:

| Question pair | Cosine distance in the lab | Same answer? |
| --- | --- | --- |
| "When do suppliers get paid after sending an invoice?" / "When do small-business suppliers get paid after sending an invoice?" | 0.14 | no |
| "Is a receipt needed for expenses under 25 euros?" / "…over 25 euros?" | 0.18 | no |
| "Is a receipt needed for expenses over 25 euros?" / "Do expense claims over 25 euros need a receipt?" | 0.30 | yes |
| "How fast are small-business suppliers paid?" / "What are the payment terms for small-business supplier invoices?" | 0.47 | yes |

<figure class="lesson-figure">
{% include figures/week-33/semantic-near-miss.svg %}
<figcaption><strong>Figure 4.</strong> Embeddings measure topic, not meaning.</figcaption>
</figure>

The near-misses are *closer* than the true paraphrases. No threshold separates
them. Real embedding models are much better than the lab's hashing embedder,
but the same failure appears with them, especially for numbers, negations and
qualifiers. Defend in layers:

1. **Filter by scope before the vector search.** Tenant, knowledge-base and
   prompt versions are filters, not part of the similarity.
2. **Set a strict threshold from labelled pairs.** Collect pairs from real
   traffic, label whether each pair should share an answer, and choose the
   threshold for the false-hit rate you can accept, not for the hit rate you
   want.
3. **Add an entity guard.** The lab refuses a hit unless both questions contain
   the same numbers and the same qualifier words (under, over, small, standard,
   not…). It is crude and cheap and it catches exactly the near-misses above.
   Production versions extract entities, dates and amounts.
4. **Allow-list intents.** Cache stable FAQ-style answers. Do not cache
   anything that depends on the person, live data or a tool call.
5. **Measure false hits continuously.** Sample semantic hits, have a judge or
   a person check whether the cached answer fits the new question, and alert on
   the rate.

The lab's `gateway-loose-cache` configuration shows why these rules exist. It
raises the threshold from 0.12 to 0.45 and removes the guard. The semantic hit
rate jumps from 16% to 69%, cost per request falls by another 60% and overall
p95 falls by two thirds. Every cost and latency dashboard would celebrate.
Quality falls from 0.975 to 0.82, and 15.6% of all requests get an answer to a
different question.

For a shared cache across gateway replicas, `labs/week_33/redis_cache.py` keeps
the same rules on RedisVL's `SemanticCache`: scope fields are tag filters on
the vector query, and the entity guard runs on the returned candidates.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The loose semantic cache cut cost 60% and p95 by two thirds. Why not ship it?</legend>
<label class="lesson-check-option"><input type="radio" name="w33-q6" value="0"><span>It needs Redis.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w33-q6" value="1"><span>Quality fell from 0.975 to 0.82 and 15.6% of requests got an answer to a different question.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q6" value="2"><span>Cache hits are slow.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q6" value="3"><span>It breaks streaming.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Set the threshold for the false-hit rate you can accept, from labelled pairs.</p>
</details>
</div>

## Route easy work to a cheaper model

Most traffic is easy. A router sends each request to the cheapest model
likely to answer it well. Common signals, from simplest to most capable:

- **Rules** on task type, length and keywords (the lab's `complexity_score`).
- **A small classifier** trained on requests labelled with which model was good
  enough, as in the RouteLLM work, which learns from preference data.
- **Embedding similarity** to labelled examples.

Whatever the scorer, choose the cut-off from data, never by feel. Label a
development set with whether each model answered correctly, then pick the
highest threshold whose expected quality still meets the floor (higher
thresholds send less to the strong model). `python -m labs.week_33.demo
calibrate` does this on a labelled trace: all-strong quality is 0.978,
all-cheap 0.913, and a threshold of 0.425 keeps quality at the 0.95 floor
while sending only 13% of requests to the strong model.

### Cascades catch what the router misses

A short hard question ("Rejected invoice, no PO, goods delivered. What now?")
fools any length-based router. A **cascade** asks the cheap model first and
escalates to the strong model when the answer looks unsure. The confidence
signal can be token log-probabilities, a verifier model, a self-check, or a
failed schema or citation check.

<figure class="lesson-figure">
{% include figures/week-33/router-cascade.svg %}
<figcaption><strong>Figure 5.</strong> Escalations pay for both calls and land in the latency tail, but protect quality.</figcaption>
</figure>

Cascades have a price. An escalated request pays for both calls and the user
waits for both, so escalations land in the latency tail. In the lab, about 19%
of model-served gateway requests escalate. That sounds wasteful until you
remove the cascade: `gateway-no-cascade` is 35% cheaper per request than the
gateway, and quality drops from 0.975 to 0.937, below the floor. The lab's
confidence signal is deliberately imperfect (it escalates some correct answers
and misses some wrong ones), but real signals can be worse. Measure yours.

Monitor a router after launch like any model: the strong-model share, the
escalation rate and quality by route. A product change that brings longer
questions can shift traffic to the strong tier overnight.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>How should the router’s cut-off be chosen?</legend>
<label class="lesson-check-option"><input type="radio" name="w33-q7" value="0"><span>By feel.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w33-q7" value="1"><span>From a labelled development set: the highest threshold whose expected quality still meets the floor.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q7" value="2"><span>Always 0.5.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q7" value="3"><span>By the cheapest option.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Higher thresholds send less to the strong model; calibrate on data.</p>
</details>
</div>

## Stream, and stop when nobody is listening

Streaming sends tokens as they are generated, usually as **server-sent
events** (SSE): lines of `data: {json}` separated by blank lines and ending
with `data: [DONE]`. It cuts perceived latency to TTFT. It does not make the
response cheaper or shorter.

Operational details that matter:

- **Measure TTFT at the client** from when the request was scheduled, and
  inter-token gaps from the stream itself.
- **Detect truncation.** The last chunk carries `finish_reason`. `length`
  means the output cap cut the answer; treat it as a failure, not a short
  answer. The lab service returns `length` when `max_tokens` is below what the
  answer needed, and never caches that answer.
- **Cancel on disconnect.** When the client closes the connection, stop
  generating. The lab service checks `request.is_disconnected()` before each
  chunk. Tokens nobody will read still cost money and still occupy a slot.
- **Guard streamed output.** An output guard that only runs on the finished
  answer is too late for text already on screen. Hold back a small window of
  tokens, run guards on sentence boundaries, or stream only after a check for
  high-risk routes.
- **Report usage at the end.** Many APIs put token usage in a final chunk; the
  lab's service does too, so the gateway can reconcile budgets.

```shell
uvicorn labs.week_33.service:app --port 8033
curl -N localhost:8033/v1/chat/completions -H 'content-type: application/json' \
  -d '{"messages":[{"role":"user","content":"Which currencies can suppliers invoice in?"}],"stream":true}'
```

The response headers `x-cache` and `x-routed-model` show which path served the
request.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The last stream chunk has <code>finish_reason = length</code>. What is it?</legend>
<label class="lesson-check-option"><input type="radio" name="w33-q8" value="0"><span>A normal short answer.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w33-q8" value="1"><span>A truncated answer: treat it as a failure and never cache it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q8" value="2"><span>A cache hit.</span></label>
<label class="lesson-check-option"><input type="radio" name="w33-q8" value="3"><span>A cancelled request.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Also cancel generation when the client disconnects; unread tokens still cost money.</p>
</details>
</div>

## Budgets and admission control

Capacity is shared, so the gateway enforces limits before spending it:

- **Per-request caps.** Reject inputs above `max_input_tokens` with a clear
  error. Cap output with `max_output_tokens`, and size the cap from the
  distribution of good answers, not a guess. The lab caps at 900 tokens, above
  the longest complete answer in the trace.
- **Per-tenant token budgets.** A **token bucket** refills at the tenant's
  tokens-per-minute rate and each call takes its input plus maximum output
  from it. An empty bucket returns HTTP 429 with a `Retry-After` header. Cache
  hits do not spend budget, which is one more reason to cache. Production
  gateways reconcile the reservation with actual usage when the call finishes.
- **Concurrency and queue limits.** Waiting forever is worse than a fast,
  clear refusal. The lab rejects a call as `queue_full` when its wait would
  exceed `max_queue_ms`; this is **load shedding**. Add priority classes so
  interactive traffic is shed last and batch work first.
- **Move offline work off the interactive path.** Evaluation runs and nightly
  enrichment belong on provider batch APIs or a separate queue.

Test overload on purpose: send a burst far above capacity and confirm the
system returns fast 429s or bounded queueing and recovers when the burst ends.

## Benchmark before and after on the same traffic

A benchmark is only as good as its workload. The lab's trace generator
(`workload.py`) produces what real support traffic looks like:

- **Poisson arrivals** at a set rate, so bursts happen;
- **Zipf-like popularity**, so a few questions dominate;
- **verbatim repeats, surface variants and unique requests** (an added
  supplier or invoice number), so caches meet a realistic mix;
- **near-miss intents**, so semantic-cache mistakes are possible;
- **easy and hard intents** with different input and output sizes.

The trace is a materialised tuple: every configuration replays exactly the
same requests. Each configuration runs on five seeds, which vary arrivals,
choices and service-time jitter.

When you benchmark a live system, use an **open-loop** load generator: request
*i* is scheduled at a fixed time whatever happened to earlier requests, and
latency is measured from that scheduled time. A closed-loop tester that waits
for each response before sending the next one sends less traffic when the
server slows down, and hides the very queueing you are trying to measure. This
is called **coordinated omission**. `labs/week_33/loadtest.py` is open-loop and
works against the lab service, `vllm serve` or `llama-server`. Warm the system
up first, and record versions, hardware and launch flags with every result.

`python -m labs.week_33.demo compare` prints the before-and-after table, means
over five seeds:

| Configuration | p95 | p95, misses only | TTFT p95 | Cost per request | Quality |
| --- | --- | --- | --- | --- | --- |
| `direct` (before) | 14.0 s | 14.0 s | 3.80 s | $0.01065 | 0.975 |
| `prefix-first` | 12.9 s | 12.9 s | 2.26 s | $0.00526 | 0.975 |
| `gateway` (after) | 7.5 s | 9.9 s | 1.60 s | $0.00134 | 0.975 |

The gateway cuts cost per request by 87%, p95 by 46% and TTFT p95 by 58% with
quality unchanged. Three details are worth stating in a review:

- The misses-only p95 (9.9 s) is higher than the overall p95 (7.5 s): the
  caches absorb many easy questions, so the remaining model traffic is harder
  and longer on average. Report both.
- Quality is equal on average, but the gateway's quality varies more from seed
  to seed (a wrong cached answer is served many times). That spread sets how
  much a gate can tolerate.
- These are simulator numbers. Replace each fixture with measurements from your
  own stack before quoting savings.

## Gate cost and latency in CI

Week 32 gated quality against noise. Serving changes need the same treatment
for cost and latency, because a harmless-looking diff (a longer system prompt,
a new field at the top of the prompt, a looser cache threshold, a removed
cascade) can double the bill or the tail.

The lab's gate (`gate.py`) compares a candidate report with a committed
`baseline.json`:

1. **Run the same seeds.** Candidate and baseline replay identical traces, so
   the gate compares them seed by seed. The standard error of the mean *paired*
   difference is much smaller than comparing two unrelated averages.
2. **Allow worsening only up to the noise.** For a lower-is-better metric, the
   allowed increase is `max(k × SE, relative slack × baseline, absolute
   slack)`, with `k = 2`. Higher-is-better metrics mirror it. Improvements
   never fail.
3. **Apply hard limits regardless of noise.** Quality must stay at or above
   0.95 and the semantic false-hit rate at or below 0.5%, however noisy the
   baseline.
4. **Gate several metrics at once:** p95, misses-only p95, TTFT p95, cost per
   request, quality, false-hit rate and rejection rate. A change that improves
   cost by breaking quality must fail.
5. **Change the baseline only on purpose.** `demo update-baseline` rewrites
   it, and the change is reviewed like code. The smoke test fails if the
   committed baseline no longer matches what the code produces.

What the gate decides for the lab's configurations:

| Candidate | Verdict | Failing rules |
| --- | --- | --- |
| `gateway` | pass | none |
| `gateway-loose-cache` | fail | quality 0.82 (floor 0.95); false-hit rate 0.156 (limit 0.002); misses-only p95 |
| `gateway-no-cascade` | fail | quality 0.937 below the noise-based limit of 0.955 and the 0.95 floor |
| `prefix-first` (caches and router removed) | fail | cost per request ×3.9; p95, misses-only p95 and TTFT p95 |

Notice that the two quality failures *improve* cost and latency. A gate that
watched only the bill would have merged both.

A simulated gate is deterministic and cheap enough for every pull request.
A live gate against a staging endpoint measures the real stack but is noisier:
run it nightly or before release, with more requests and seeds and wider
slack. `deploy/perf-gate.yml` is a workflow template with both.

## Run the lab

```shell
python -m labs.week_33.demo compare                 # direct vs prefix-first vs gateway
python -m labs.week_33.demo gate --candidate gateway               # pass, exit 0
python -m labs.week_33.demo gate --candidate gateway-loose-cache   # fail, exit 1
python -m labs.week_33.demo gate --candidate gateway-no-cascade    # fail, exit 1
python -m labs.week_33.demo calibrate               # router threshold from labelled data
python -m labs.week_33.demo capacity                # replicas, break-even, quantisation
python -m labs.week_33.demo smoke                   # everything, as CI runs it
python -m pytest tests/test_week33_serving.py -q
```

Over real HTTP with streaming:

```shell
uvicorn labs.week_33.service:app --port 8033
python -m labs.week_33.loadtest --base-url http://localhost:8033/v1 --rate 10 --requests 120
```

With a GPU, launch a quantised model with `deploy/vllm.sh` and point the same
load tester at it; on a laptop, use `deploy/llama-cpp.sh`. Every configuration
lives in `labs/week_33/gateway.toml`, validated so that a misspelt key fails
loudly. Read `labs/week_33/LOGIC.md` for the exact rules.

## Know what this lab proves

It proves the mechanics: scoped caches isolate tenants and versions, the
entity guard blocks the near-misses that a loose threshold lets through,
prefix caching only works with a stable prefix, truncated answers are detected
and never cached, budgets and queue limits reject cleanly, the cascade bills
both calls, percentiles are computed correctly, and the gate passes noise,
blocks real regressions and enforces hard limits. The streaming service and
load tester work over real HTTP.

It does not prove anything about your system's numbers. The simulator models a
serving engine as a slot count with a slowdown factor; real engines batch per
step, preempt, and depend on prompt lengths in ways it ignores. The hashing
embedder is far weaker than a real embedding model. The vLLM and llama.cpp
scripts are templates and were not run, because the lab environment has no
GPU.

## Interview answer

> "I start from SLOs: TTFT and end-to-end latency at p95, cost per request and
> a quality floor, with the rejection rate next to them. Then I replay a
> realistic, open-loop trace and change one thing at a time. The first change
> is free: reorder prompts so the stable prefix comes first and check the
> cached-token share. Then a gateway: an exact cache scoped by tenant and
> knowledge-base and prompt versions, a semantic cache only for allow-listed
> intents with a strict threshold, an entity guard and a measured false-hit
> rate, and a cheap-first router calibrated on labelled data with a cascade on
> low confidence. Budgets and queue limits return fast 429s instead of melting
> down. On self-hosting I compare equal quality at realistic utilisation,
> because idle GPUs are the hidden cost. Every change runs through a gate in
> CI that compares paired seeds against a committed baseline and fails on cost,
> p95 or quality regressions beyond noise, with hard floors for quality and
> false hits."

## Independent exercises

1. Set `semantic_max_distance` to 0.2 with the entity guard on. Predict the hit
   rate and false-hit rate, then run the gate and check.
2. Add a third tier, `mid`, between `cheap` and `strong`, and a router rule
   that uses it. Does any configuration beat the gateway on cost without
   failing quality?
3. Raise the trace rate from 6 to 9 requests per second for every
   configuration. Which configuration's p95 grows fastest, and why does
   Little's law predict it?
4. Turn on prefix caching but add a per-request header line before the system
   prompt in `simulate.py`. Confirm the cached share drops to zero.
5. Lower `max_output_tokens` to 400. Which intents truncate, and which gate rule
   catches it?
6. Write a request-coalescing step for the exact cache: identical concurrent
   misses wait for the first call. Measure how many model calls it saves.
7. Start the lab service with `TOKEN_DELAY_S=0.05`, run the load tester at
   three rates and plot TTFT p95 against rate. Then do the same against a real
   endpoint if you have one.

## Finish with evidence

You are done when you can show:

- SLOs for TTFT, end-to-end latency, cost per request and quality, with
  percentiles computed by a stated method;
- a replica estimate from Little's law with a utilisation target;
- the serving-engine flags you would set and what each one bounds;
- a quantised-build choice backed by your own evaluation and load numbers;
- a self-host versus API comparison at equal quality and realistic
  utilisation;
- a cached-token share before and after reordering the prompt;
- an exact and a semantic cache with scope, TTL and a measured false-hit rate;
- a router threshold chosen from labelled data and the cascade's cost;
- streaming with truncation detection and cancellation, and budgets that
  return 429 with `Retry-After`;
- one before-and-after table on the same traffic over several seeds;
- a CI gate that blocks a regression and passes a real improvement.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Name SLOs first; report p50/p95/p99 with enough samples and separate cache misses from hits.</li>
<li>Queueing drives the tail: size replicas with Little’s law and 60–75% utilisation.</li>
<li>Continuous batching, paged KV, chunked prefill, prefix caching and speculative decoding shape engine latency and cost.</li>
<li>Self-hosting pays only at real utilisation and equal quality; often a mix wins.</li>
<li>Put stable content first; exact caches need full scope keys, semantic caches need scope filters, entity guards and measured false hits.</li>
<li>Calibrate routers and cascades, stream with truncation checks and cancellation, and gate cost and latency in CI.</li>
</ul>
</div>

## Sources and further reading

- [vLLM documentation](https://docs.vllm.ai/en/latest/) for serving flags,
  [automatic prefix caching](https://docs.vllm.ai/en/latest/features/automatic_prefix_caching/),
  [speculative decoding](https://docs.vllm.ai/en/latest/features/speculative_decoding/)
  and [quantisation support](https://docs.vllm.ai/en/latest/features/quantization/).
- Kwon et al., [Efficient Memory Management for Large Language Model Serving
  with PagedAttention](https://arxiv.org/abs/2309.06180) (2023).
- [llama.cpp](https://github.com/ggml-org/llama.cpp) for GGUF conversion,
  `llama-quantize` and `llama-server`.
- [OpenAI prompt caching guide](https://developers.openai.com/api/docs/guides/prompt-caching)
  for automatic caching, retention and usage fields.
- [Anthropic prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)
  for explicit cache breakpoints and pricing.
- [RedisVL LLM cache API](https://redis.io/docs/latest/develop/ai/redisvl/api/cache/)
  for `SemanticCache`, distance thresholds and filterable fields.
- Ong et al., [RouteLLM: Learning to Route LLMs with Preference
  Data](https://arxiv.org/abs/2406.18665) (2024).
- Gil Tene, "How NOT to Measure Latency" (talk) on percentiles and coordinated
  omission.
- [Week 33 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_33)
  for the code, tests, configurations and deployment templates.
