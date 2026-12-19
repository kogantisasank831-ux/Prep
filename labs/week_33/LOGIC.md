# Week 33 logic

The lab puts a gateway (budgets, caches, router) in front of a supplier-policy
assistant, replays the same seeded traffic through several configurations,
and gates changes on cost, latency and quality in CI.

- Traces are materialised tuples. Arrivals are Poisson; intents follow a
  Zipf-like popularity curve; each request is verbatim, a surface variant
  (case, punctuation, greeting, hyphen) or unique (an added supplier or
  invoice number). Near-miss intents (standard versus small-business terms;
  receipts under versus over 25 euros) are closer in embedding space than true
  paraphrases.
- Cache scope is tenant, knowledge-base version and prompt version. Exact
  keys hash the scope plus the normalised text. Semantic hits need the same
  scope, cosine distance at or below the threshold and, with the entity guard,
  identical numbers and qualifier words. Entries become visible only when the
  response that filled them finished. Truncated answers are never cached.
- Requests larger than `max_input_tokens` are rejected before anything else.
  Cache lookups come next and do not spend tenant budget. A model call
  reserves input plus `max_output_tokens` from a per-tenant token bucket, or is
  rejected with `tenant_budget`.
- The router scores complexity from length and reasoning words. At or above
  `strong_above` the call goes to `strong`, otherwise to `cheap`. With the
  cascade on, a cheap answer whose confidence is below `escalate_below` is
  re-asked on `strong`; the user waits for both calls and both are billed.
- Each tier has a fixed number of slots. A call waits FIFO for a free slot
  (rejected as `queue_full` after `max_queue_ms`), then
  TTFT = wait + base + uncached input / prefill speed and
  latency = TTFT + output tokens × per-token time × (1 + slowdown × busy share).
  Service times carry seeded log-normal jitter (sigma 0.15).
- Prefix caching applies only when `stable_prefix_first` is on and the tier saw
  the same prefix within its TTL. Cached prefix tokens skip prefill and are
  billed at `cached_input_multiplier`. Cache writes carry no premium here;
  some providers charge one.
- Correctness is a seeded draw against the tier's accuracy for the request's
  difficulty. Truncated answers are wrong. A cache hit is correct only if the
  cached answer was correct and belongs to the same intent; a hit for another
  intent is a false hit.
- Summaries use nearest-rank percentiles over served requests, cache hits
  included. `miss_p95_ms` covers model-served requests only. Cost per request
  divides all spend by all requests.
- The gate compares candidate and committed baseline seed by seed. Allowed
  worsening is `max(k × SE of the mean paired difference, relative slack ×
  |baseline|, absolute slack)`; hard limits apply to the candidate mean alone.
  Different seeds fall back to an unpaired SE. Improvements never fail.
- `baseline.json` changes only through `demo update-baseline`, reviewed in a
  pull request. The smoke test fails if it is stale.
- All prices, speeds and accuracies are synthetic. Nothing calls a provider.
  The service's backend is scripted; `loadtest.py` can target any
  OpenAI-compatible endpoint. RedisVL, vLLM and llama.cpp are optional and
  never imported by tests or CI.
