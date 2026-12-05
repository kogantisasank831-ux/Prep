---
layout: week
week: 21
phase: 5
status: approved
version: 1.1.0
last_reviewed: 2026-12-04
estimated_hours: 8
permalink: /weeks/week-21/
title: "Optimise the whole inference path without trading away quality"
description: Measure routing, token budgets, optional-context pruning, exact and prompt caching, reasoning budgets, parallel work, streaming latency and synthetic cost under one explicit quality gate.
summary: Cost and latency improvements are safe only when identical work, quality evidence and failure behavior remain visible.
kicker_primary: Cost and latency optimisation
kicker_secondary: Routing, tokens, caching, concurrency and evidence
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-21/beginner/
---

## The bill arrives before the complaint

The procurement assistant from earlier weeks is live. It does four kinds of
work: route an incoming request to the right team, extract fields from a
document, extract fields from a shorter email, and write a supplier
recommendation. Every request goes to the largest available model. Users are
happy. Then finance forwards the monthly invoice, and an operations dashboard
shows p95 latency of eleven seconds for a task that feels like it should take
two.

The obvious fixes—“use a smaller model”, “cache everything”, “cut the
prompt”—each sometimes work and sometimes quietly break quality. This week
teaches a discipline instead of a trick: fix a workload, measure a baseline,
change one thing, and keep quality and failure behavior visible while cost and
latency move.

## Before you start

This route assumes you can read service metrics, reason about model calls and
write basic Python tests. Start with the [beginner route]({{ '/weeks/week-21/beginner/' | relative_url }})
if tokens, time-to-first-token or cache scope are unfamiliar.

The goal is not “use the smallest model.” It is to compare the same workload
under two explicit strategies while retaining a quality floor, request budget
and visible rejection state. All prices, speeds and quality values in the lab
are synthetic fixtures—not vendor prices or benchmarks.

The [Week 21 assessment]({{ '/assessments/week-21/' | relative_url }}) draws ten
balanced questions from a 100-item practice bank.

| Hour | Focus | Evidence to retain |
| --- | --- | --- |
| 1 | Define workload and baselines | task mix, token sizes and all-large report |
| 2 | Add model routing | route reason, escalation and quality delta |
| 3 | Budget context and reasoning | required versus optional tokens; reasoning cap |
| 4 | Measure latency | TTFT, completion and critical path |
| 5 | Scope caching | tenant, model, prompt and data version; prefix-cache layout |
| 6 | Batch and parallelise | dependency graph and backpressure limits |
| 7 | Stream honestly | TTFT gain without hiding total duration |
| 8 | Validate the strategy | cost, latency, quality and rejection tests |

## Start with a workload, not a trick

Optimisation has no meaning without a fixed workload and acceptance criteria.
Capture at least:

- task class, such as routing, extraction or recommendation;
- input, output and optional-context tokens;
- concurrency and arrival shape;
- time-to-first-token (TTFT) and end-to-end latency;
- quality metric and acceptable floor;
- estimated cost under a declared unit; and
- error, rejection and fallback rates.

The lab compares `all-large` with `routed` over the same materialised tuple of
four requests. Materialising the input matters: consuming a generator for the
first strategy would give the second strategy an empty workload and fabricate a
large saving.

### Where the money and time go

Before optimising, decompose one request. Cost is roughly:

~~~text
cost = input tokens × input price + output tokens × output price (+ reasoning tokens, billed as output)
~~~

Latency is roughly:

~~~text
latency ≈ queue time + prefill (reading the input) + decode (writing each output token one by one)
~~~

Two consequences drive most decisions:

- **Output tokens are usually the expensive and slow part.** Many providers
  price output several times higher than input, and decode is sequential: 500
  output tokens take far longer than 500 input tokens.
- **Input tokens dominate when context is large.** Retrieval-heavy requests
  can send thousands of input tokens to produce a short answer.

So the first question for each task class is: which side dominates? The lab's
`recommend-1` request is output-heavy (500 tokens out); `extract-1` is
input-heavy (5,000 tokens in, 180 out). They need different fixes.

## Route by task and evidence

A router should map observable request features to a model class. Keep the rule
small enough to inspect:

1. simple routing and extraction begin on the small model;
2. complex recommendations begin on the large model;
3. an estimated result below the quality floor escalates once; and
4. work above the per-request cost budget is rejected explicitly.

In production, replace the lab's synthetic quality function with an evaluation
set segmented by task, language, risk and difficulty. Measure routing mistakes:
a false downgrade harms quality, while an unnecessary escalation harms latency
and cost. Shadow routing can compare decisions before traffic is switched.

Do not allow a model to assign itself a higher budget. Budget and routing policy
belong to trusted application code.

### Read the lab's routing result

Running `python -m labs.week_21.demo compare` prints both strategies over the
same four requests. The verified output summarises as:

| Strategy | Total cost (synthetic units) | Mean quality (basis points) | Parallel latency (ms) |
| --- | --- | --- | --- |
| all-large | 12,280 | 9,481 | 11,650 |
| routed | 6,051 | 8,906 | 8,636 |

Routing roughly halved synthetic cost and cut critical-path latency by about 3
seconds. Mean estimated quality fell by 575 basis points (5.75 percentage
points). Is that acceptable? The lab cannot answer that; the quality floor can.
Look per request: the recommendation stayed on the large model and lost
nothing, while the two extractions dropped to 85–86%. If extraction feeds an
automated payment, that drop may be unacceptable and those requests should
escalate. If a human reviews every extraction, it may be fine.

**Checkpoint:** Why is “mean quality fell 5.75 points” a weak summary? Because
the loss is concentrated in one task class. Always report quality per segment
next to the cost saving.

### Reasoning budgets are a routing dimension

Many current models can spend **reasoning tokens** (also called thinking
tokens) before the visible answer. Providers typically bill these as output
tokens and expose a switch, a budget or an effort level. Reasoning can lift
accuracy on multi-step tasks, and it can multiply output tokens and delay the
first visible token.

Treat the reasoning setting exactly like model size:

- default to no or low reasoning for routing and extraction;
- enable it only for task classes where evaluation shows a gain;
- cap the budget per request in application code; and
- log reasoning tokens separately, because they disappear from the visible
  output but not from the bill.

A worked example: if 10% of 100,000 daily requests use 2,000 reasoning tokens
each, that is 20 million extra output tokens per day. At an illustrative $5 per
million output tokens, about $100 per day—worth it only if those requests'
measured accuracy gain justifies it.

## Count the tokens that decisions actually use

Input tokens often mix four different things:

| Context class | Example | Treatment |
| --- | --- | --- |
| required instruction | output schema and safety rule | preserve |
| required evidence | retrieved clause used by the answer | preserve |
| optional evidence | redundant low-ranked passage | candidate for pruning |
| history | earlier turns or tool traces | summarise or trim by policy |

The lab prunes only `optional_context_tokens`, never the declared required
boundary. If input exceeds the context target and optional context is too small,
the remaining request may still exceed the target. That is honest: silently
cutting required evidence would turn a cost optimisation into a quality bug.

In the lab, `extract-1` arrives with 5,000 input tokens, of which 1,000 are
optional; it is billed for 4,000 and carries the warning
`optional_context_pruned`. The warning matters: a reviewer can find every
request whose context was changed.

Prompt compression is useful only when evaluated on the downstream task. Track
compression ratio alongside answer/citation quality, instruction retention and
adversarial behavior. A shorter prompt is not automatically a better prompt.

Output tokens can be budgeted too. A strict JSON schema produces shorter output
than “explain your answer”, and a `max_tokens` cap bounds the worst case. Make
sure a hit cap is detected and treated as a failure, not parsed as a complete
answer.

## Separate TTFT from completion latency

Streaming improves perceived responsiveness because the first token arrives
before generation finishes. It does not make the generation free or guarantee a
better end-to-end result.

The lab uses two transparent estimates:

~~~text
TTFT = base latency + input tokens / prefill throughput
completion = TTFT + output tokens / decode throughput
~~~

Real measurements need percentiles, warm/cold state, queue time, batch size,
model version and hardware. Compare p50 and tail latency; an optimisation that
improves the median while making p99 unstable may be a regression.

## Parallelise only independent work

If two calls have no data or side-effect dependency, their latency contribution
is the maximum of their durations, not their sum. The lab labels independent
requests with one `parallel_group` and computes a critical path.

In the routed strategy the four requests take 8,875 ms one after another but
8,636 ms on the critical path, because only some of them are independent. The
recommendation (6,576 ms) dominates either way; making the extractions faster
barely changes the total. Optimise the critical path, not the cheapest step.

Parallelism also increases simultaneous demand. Bound it with a semaphore or
worker pool, propagate cancellation, retain per-item outcomes and respect
provider or GPU capacity. Never parallelise two writes that require ordering or
share an unsafe mutable state simply to improve a dashboard.

Batching is different: multiple compatible requests share one scheduler or
model batch. It can improve throughput but add queue delay. Measure throughput,
TTFT and tail latency together.

For work nobody waits on—nightly document classification, evaluation runs—many
hosted providers offer asynchronous batch interfaces at a discount in exchange
for completion within hours. Moving offline work there is often the largest
single saving available, with no quality change at all.

## Cache a decision, not just text

An exact response cache is safe only when its key contains every input that can
change the result. The lab scopes by:

- tenant;
- selected model;
- prompt version; and
- caller-provided data/version key.

It caches only read-like routing and extraction fixtures. Recommendations are
not cached by default. A production key may also need locale, authorization
scope, retrieval snapshot, generation parameters and policy version.

Semantic caching raises a harder question: how similar is similar enough? A
nearest cached answer can be fluent and wrong for a subtly different request.
Use task-specific thresholds, authorization filtering, expiry, provenance and a
measured false-hit rate. Never share private cached content across tenants.

### Prompt (prefix) caching is a different layer

Response caching skips a model call. **Prompt caching**, also called prefix
caching, still makes the call but lets the provider or serving engine reuse the
already-processed beginning of the prompt. It cuts the cost and latency of
long, repeated prefixes such as a large system prompt, tool definitions or a
shared document.

Provider details vary and change, so read the current documentation. As one
example, Anthropic's documentation (checked 2026-12-04) describes:

- cache writes billed at a premium over the base input price (1.25× for a
  5-minute lifetime, 2× for one hour);
- cache reads billed at a small fraction of the base input price (0.1× for many
  models, lower for some newer ones);
- a minimum cacheable prefix length that depends on the model; and
- matching only on an **identical prefix** up to the cache breakpoint.

The design rule follows from the last point: **put stable content first and
variable content last.** System prompt, tool definitions and long shared
documents go at the top; the user's question and retrieved passages go at the
bottom. A timestamp or request ID at the top of the prompt silently defeats
the cache for every request.

Self-hosted engines such as vLLM implement the same idea internally with
automatic prefix caching across requests that share a prefix.

Verify rather than assume: provider responses usually report cache-read and
cache-write token counts. Log them and compute the hit rate per task class.

**Checkpoint:** A 3,000-token system prompt is followed by a 400-token question.
Roughly what share of input cost can prefix caching remove on a hit, if reads
cost 0.1× base? The cached part costs 300 token-equivalents instead of 3,000,
so input cost falls from 3,400 to 700 token-equivalents—about 79% less.

## Build the quality–latency–cost decision table

Do not report one winning number. Use a trade-off table:

| Strategy | Quality | TTFT/p95 | End-to-end/p95 | Cost/request | Rejection/degradation |
| --- | --- | --- | --- | --- | --- |
| all-large baseline | measured | measured | measured | measured | measured |
| routed | measured | measured | measured | measured | measured |
| routed + pruning | measured | measured | measured | measured | measured |
| routed + scoped cache | measured | measured | measured | measured | measured |
| routed + prefix caching | measured | measured | measured | measured | measured |

Promote only a strategy whose quality and safety gates pass. Record the exact
model, prompt, dataset, code and hardware versions so the comparison can be
reproduced.

## Run the local lab

~~~shell
python -m labs.week_21.demo compare
python -m labs.week_21.demo smoke
python -m pytest tests/test_week21_optimization.py -q
~~~

Inspect `labs/week_21/LOGIC.md` before the implementation. Tests cover routing,
quality escalation, safe pruning, per-request budgets, TTFT, critical paths,
cache isolation, generator materialisation and deterministic replay.

Exercises:

1. Raise the quality floor so that the extractions escalate, rerun and record
   the new cost and quality.
2. Mark the recommendation's context as having 1,000 optional tokens and
   measure how much of its latency pruning can remove (hint: very little—it is
   output-bound).
3. Write down the cache key you would use in production for the extraction
   task, including every version that can change the answer.

## Production gaps to state aloud

The lab does not call a model, tokenizer or provider. Its microunits, throughput
and quality values are synthetic. It does not model queue contention, GPU memory,
continuous batching, network cancellation, prompt caching, reasoning tokens,
semantic-cache correctness or real streaming. Use it to learn the control
contract, then replace every fixture with measured evidence from the intended
workload.

## Common failure modes

- Reporting the cost saving without the per-segment quality change.
- A cache key without tenant or prompt version, leaking or serving stale
  answers.
- Variable content at the top of the prompt, defeating prefix caching.
- Unbounded reasoning budgets on simple tasks.
- Pruning required evidence because a token target was missed.
- Parallelising calls that share state or require ordering.

## Interview answer: “How would you cut our LLM costs in half?”

> “First I would fix a representative workload and measure where cost and
> latency come from per task class—input, output or reasoning tokens. Then I
> would try changes one at a time against a quality gate: route easy task
> classes to a smaller model with escalation, cap output and reasoning tokens,
> restructure prompts so the stable prefix is cacheable, add an exact cache
> scoped by tenant and versions for repeatable reads, and move offline work to a
> batch interface. I would promote only what keeps segment-level quality and
> safety above the floor.”

## Completion checklist

- Compare identical materialised work against an explicit baseline.
- Identify whether each task class is input-, output- or reasoning-bound.
- Keep a quality floor and visible budget rejection.
- Report quality per segment next to cost savings.
- Prune only context classified as optional.
- Cap reasoning budgets in trusted code and log reasoning tokens.
- Report TTFT and completion latency separately.
- Parallelise only independent calls and bound concurrency.
- Scope cache keys by tenant and every result-changing version.
- Order prompts stable-first so prefix caching can hit, and verify hit rates.
- Treat synthetic units as teaching data, never current vendor pricing.
- Pass the lab tests and explain what they do not prove.

## Sources and further reading

- [Anthropic prompt-caching documentation](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) for one provider's cache pricing, lifetimes and prefix rules.
- [vLLM documentation](https://docs.vllm.ai/) for automatic prefix caching in self-hosted serving.
- Week 23 of this roadmap for capacity arithmetic and reasoning-model routing in a full design.
