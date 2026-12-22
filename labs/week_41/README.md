# Week 41 lab: prompt caching and batch APIs

Coppergate Appliances (fictional) has two AI workloads. BenchMate is an agent
that technicians wait for. A nightly job labels 2,400 service reports that
nobody waits for. The lab finds the cheapest correct way to run each one.

Everything runs offline, without a key. [`LOGIC.md`](LOGIC.md) states every
rule and assumption.

## Run it

```shell
python -m labs.week_41.demo agent                      # one tool loop, six prompt layouts
python -m labs.week_41.demo calls --layout clock-first # what each call read and wrote
python -m labs.week_41.demo doctor                     # why five requests missed the cache
python -m labs.week_41.demo lifetime --provider openai # which lifetime pays at which gap
python -m labs.week_41.demo fanout                     # 20 parallel workers, cold and warmed
python -m labs.week_41.demo lanes                      # sync, batch, batch plus cache
python -m labs.week_41.demo batch                      # failures, retries, a lost reply
python -m labs.week_41.demo deadline                   # wait, or cut over to sync
python -m labs.week_41.demo smoke
python -m pytest tests/test_week41_caching_batching.py -q
```

Every command takes `--provider claude` (the default) or `--provider openai`.

## What you should see

| Prompt layout, 12-call agent run | Input tokens | Read from cache | Input cost |
| --- | ---: | ---: | ---: |
| no-cache | 238,080 | 0% | $0.476 |
| clock-first | 238,320 | 0% | $0.596 |
| static-only | 238,080 | 65% | $0.191 |
| **static-and-tail** | 238,080 | 89% | **$0.085** |
| trimmed | 208,960 | 77% | $0.135 |
| tail-past-lookback | 238,080 | 65% | $0.226 |

| Lane for 2,400 reports | Cost |
| --- | ---: |
| sync, no cache | $20.40 |
| batch, 1h cache, 30% hits | $13.39 |
| batch, no cache | $10.20 |
| sync, cached | $5.82 |
| batch, 5m cache, 70% hits | $5.67 |
| batch, 5m cache, 98% hits | $3.09 |

## Files

| File | What it shows |
| --- | --- |
| `prompt.py`, `cache.py` | Prefix keys and a simulated provider cache |
| `usage.py` | One usage shape for two payloads, and the bill |
| `agent.py` | Six layouts of the same conversation |
| `doctor.py` | The first difference between two requests, with a cause |
| `lifetime.py` | Break-even counts, gaps, fan-out |
| `economics.py` | Lanes, break-even hit rate, rate limits, deadline cut-over |
| `batch.py` | Packing, ledger, recovery, retries, validation |
| `data/rubric.md` | The labelling rubric the live scripts send |
| `live/` | Optional scripts for the real APIs |

## Optional: the real APIs

You need your own key, and each run costs a few US cents or less. Nothing is
sent without `--yes`.

```shell
pip install -r labs/week_41/live/requirements.txt
python -m labs.week_41.live.claude_live cache --yes
python -m labs.week_41.live.openai_live cache --yes
python -m labs.week_41.live.claude_live batch --yes
```

`cache` sends three requests that share the rubric; the second and third
should show `read` above zero. `batch` sends five reports and waits. If you
stop it, rerun it with the `--resume` id that it printed, so that you do not
pay twice. These scripts were tested against a local stand-in server, not
against the paid APIs.

## Exercises

1. Run `calls --layout trimmed`. At which call does the cost jump, and why?
2. Change `keep_last_results` to 11. Explain why trimming now costs nothing.
3. Raise `cache_read` for Claude to 0.20 (0.1×). Do any lanes change places?
4. Set the batch hit rates to 0.15, 0.45 and 0.55. For each, which lifetimes
   beat having no cache at all?
5. Give the healthy pair in `demo.py` a different `text` for one old tool
   result. What does `doctor` say, and what would cause that in real code?
6. In `batch.py`, move `ledger.begin` after `provider.create`. Which test
   fails, and what would the failure cost at 2,400 items?
7. Set the deadline to 3 hours. When does the busy night cut over?

## Limits

- The simulator follows documented rules. It does not model routing between
  machines, eviction under load or partial outages, so real hit rates are
  lower.
- Token counts are stated in `lab.toml`; use the providers' counters for
  yours.
- The deadline curves are invented. Neither provider promises progress within
  the 24-hour window.
