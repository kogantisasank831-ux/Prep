# Week 33 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 33 — Serving at scale: caching,
routing, cost and latency. The owner approved the week on 2026-12-19 after
the coordinator proposed it as the gap left in Phase 8 (security was Week 31,
LLMOps Week 32). Content is original.

Week 33 links to, rather than repeats, routing, token budgets, exact and
prefix caching on a small workload (Week 21), weight and KV-cache arithmetic
and a first vLLM launch (Week 30), and noise-aware gates (Week 32). It fills
the gaps Week 21 listed as out of scope: queueing under load, continuous
batching, semantic-cache correctness and real streaming.

The reviewed scope is two lessons, `labs/week_33/`, two test modules, a
100-item assessment and its page. All pages are `status: approved`.

## Coverage of the requested topics

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Self-hosting with vLLM | prefill/decode, continuous batching, PagedAttention, preemption, chunked prefill, prefix caching, speculative decoding, flags, tensor parallel, multi-LoRA | `deploy/vllm.sh` template (not run: no GPU); slot and batch-slowdown model in the simulator |
| Quantisation (AWQ/GGUF) | FP8, AWQ, GPTQ, GGUF k-quants, bitsandbytes, KV-cache FP8; selection procedure | `choose_quantisation` tests; `deploy/llama-cpp.sh` template |
| Self-host versus API | blended price, utilisation, break-even, equal-quality comparison | capacity tests and `demo capacity` |
| Prompt caching | layout rule, OpenAI, Anthropic and vLLM behaviour | prefix-cache simulator tests; `prefix-first` benchmark |
| Semantic caching | scope filters, thresholds from labelled pairs, entity guard, allow-lists, false-hit monitoring, RedisVL | cache tests; loose-cache benchmark and gate failure; RedisVL adapter tested with a fake store |
| Routing between cheap and strong | rules, learned routers, calibration, cascades, drift | router and calibration tests; no-cascade gate failure |
| Batching and streaming | batching in the engine; SSE, finish reasons, cancellation, guarded streaming | streaming service tests; live uvicorn load test |
| Token budgets | per-request caps, token buckets, 429 with Retry-After, queue limits, priorities | simulator and service budget tests |
| Lab: cache + router, p50/p95 and cost before and after, CI gate | `demo compare`, paired noise-aware `gate.py`, committed `baseline.json`, repo workflow smoke step, `deploy/perf-gate.yml` template | gate tests, CLI exit codes, smoke checks baseline freshness |

## Worked numbers (verified by running the lab)

- `demo compare` (means over seeds 1–5, 600 requests at 6 rps): direct p95
  14.04 s, TTFT p95 3.80 s, $0.01065 per request, quality 0.975;
  prefix-first 12.87 s, 2.26 s, $0.00526, 75.6% of input tokens cached;
  gateway 7.52 s (misses only 9.93 s), 1.60 s, $0.00134, quality 0.975,
  exact hits 33.5%, semantic hits 15.7%, no false hits, 19% escalations,
  15% of requests reach the strong tier.
- Gate verdicts against the committed gateway baseline: gateway passes;
  gateway-loose-cache fails quality (0.82), false-hit rate (0.156) and
  misses-only p95; gateway-no-cascade fails quality (0.937 against a limit of
  0.955); prefix-first fails cost (×3.9) and three latency rules.
- `demo calibrate`: threshold 0.425 meets the 0.95 floor with 12.75% strong
  share (all-strong 0.9775, all-cheap 0.9125).
- `demo capacity`: 3 and 15 replicas; strong blended $4.2414 per million;
  break-even 430.3 (1,137.6 with ops time) million tokens a month; cheap
  break-even 5,163.4 against 3,679.2 million capacity at 40%; self-host
  $0.496 per million at 40%; AWQ chosen for vLLM, Q4_K_M for llama.cpp.
- Embedding distances quoted in the lesson (0.14, 0.18, 0.30, 0.47) come from
  the lab's `HashingEmbedder`.

## Verification

- Ruff, formatting and strict mypy pass over `labs/week_33` and both test
  modules, and over the workflow's full file list.
- `tests/test_week33_serving.py` (31) and `tests/test_week33_assessment.py`
  (65) pass.
- `python -m labs.week_33.demo smoke` passes and is wired into CI.
- `scripts/verify_assessment.mjs` passes for `assessments/week-33.json`.
- Every code reference passes 5/5 checks; every starter scores 0; every
  plausible wrong solution loses marks.
- The streaming service was load-tested over real HTTP with uvicorn and the
  open-loop tester (120 requests at 10 rps, exact and semantic hits visible).

## Provider and library facts

Checked on 2026-12-19 against current documentation: vLLM prefix caching
behaviour and flag, `--speculative-config` methods and the lossless claim,
vLLM quantisation support, OpenAI prompt-caching minimum, usage field and
retention options, RedisVL `SemanticCache` signature and filters. Anthropic
caching facts come from Week 21 (checked 2026-12-04). The lesson tells readers
to re-check provider details, which change often.

## Review

Self-reviewed against the lab output: every number in the lessons and bank
was re-derived from the commands above. No independent model review was run
for this week; one can be added before merge if the owner wants it.

## Known limits

- The simulator models an engine as slots with a batch slowdown. Real
  engines batch per step and preempt; use it to learn which metrics move,
  not to predict a real system.
- The hashing embedder is much weaker than a real embedding model.
- The confidence signal behind the cascade is synthetic.
- The vLLM and llama.cpp scripts and the perf-gate workflow are templates and
  were not run here.
