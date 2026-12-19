# Week 33 serving lab

A gateway in front of the supplier-policy assistant: token budgets, a scoped
exact cache, a guarded semantic cache, a cheap-first router with a cascade
and prompt-prefix ordering. A discrete-event simulator replays the same
seeded traffic through each configuration, reports p50/p95/p99 latency, time
to first token, cost per request and quality, and a CI gate fails changes
that regress beyond measured noise.

Everything runs offline with the repository's normal dependencies.

## Run it

```shell
python -m labs.week_33.demo compare                 # direct vs prefix-first vs gateway
python -m labs.week_33.demo gate --candidate gateway               # exits 0
python -m labs.week_33.demo gate --candidate gateway-loose-cache   # exits 1: false hits
python -m labs.week_33.demo gate --candidate gateway-no-cascade    # exits 1: quality
python -m labs.week_33.demo calibrate               # router cut-off from labelled data
python -m labs.week_33.demo capacity                # replicas, break-even, quantisation
python -m labs.week_33.demo smoke                   # everything, as CI runs it
python -m pytest tests/test_week33_serving.py -q
```

Serve the gateway and load-test it over real HTTP with streaming:

```shell
uvicorn labs.week_33.service:app --port 8033
python -m labs.week_33.loadtest --base-url http://localhost:8033/v1 --rate 10 --requests 120
```

The load tester works against any OpenAI-compatible endpoint, including
`vllm serve` (`deploy/vllm.sh`) and `llama-server` (`deploy/llama-cpp.sh`).

## Files

| File | What it shows |
| --- | --- |
| `workload.py` | Seeded trace: Poisson arrivals, Zipf intents, paraphrases, near-misses, unique details |
| `tiers.py` | Synthetic `strong` and `cheap` model profiles |
| `cache.py` | Scope, exact cache, hashing embedder, semantic cache with entity guard |
| `router.py` | Complexity score, routing, cascade rule, threshold calibration |
| `simulate.py` | Budgets, slots, queueing, prefix caching, batching slowdown, cost and correctness |
| `bench.py` | Percentiles, run summaries, repeated-seed reports |
| `gate.py` | Paired, noise-aware regression gate with hard limits; `baseline.json` |
| `capacity.py` | Little's law, replicas, self-host break-even, quantisation choice |
| `service.py`, `loadtest.py` | OpenAI-compatible streaming gateway and an open-loop load tester |
| `redis_cache.py` | Optional RedisVL adapter keeping scope filters and the entity guard |
| `gateway.toml`, `config.py` | Every configuration in one validated file |
| `deploy/` | vLLM and llama.cpp launch templates, a perf-gate workflow template |

## Limits

The simulator is a teaching model. Real engines batch per step, preempt
sequences, and slow down in ways a slot count cannot capture. Use it to learn
which metrics move and why, then measure your own stack with `loadtest.py` or
`vllm bench serve`. The vLLM and llama.cpp scripts are templates and were not
run here: the lab environment has no GPU.
