# Week 41 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 41 — Live model APIs: prompt
caching and batching. On 2026-12-22 the owner picked agents on live model
APIs from a list of gaps, and narrowed the week to caching and batching
because he already has experience with agents on live models. It is appended
after Week 40, so earlier URLs are unchanged; the roadmap says it can be
taken any time after Week 33.

Week 41 links to, rather than repeats, the first look at prefix caching
(Week 21) and response caches, routing, continuous batching and engine-side
prefix reuse (Week 33). It does not teach the agent loop. Its running example
(a fictional appliance repair company), every number in the lab and every
question is new and original.

Both lessons use the Week 14 lesson style: an objectives box, original inline
SVG diagrams in `_includes/figures/week-41/` (seven in the production page,
four of them also in the beginner page), quick checks (five and three) and a
key-takeaways recap.

The reviewed scope is two lessons, `labs/week_41/`, two test modules, a
100-item assessment and its page. All pages are `status: approved`.

## Coverage of the requested topics

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Prompt caching | exact-prefix rule, order, breakpoints on both providers, lookback, append-only history | six layouts of one agent run; prefix, minimum-size and lookback tests |
| Lifetimes | write surcharge, break-even counts, gaps, prewarming, parallel fan-out | gap table and fan-out tests for both providers |
| Usage and cost | differing field meanings, one normal form | payload conversion and bill tests |
| Cache misses | first difference between two consecutive requests, causes with no text change | five planted faults named by `doctor` |
| Batch APIs | limits, lane choice, caching inside a batch, break-even hit rate | lane table and break-even tests |
| Batch operations | ids, ledger, crash recovery, retry by failure type, output validation | 50-item run with six faults and a lost reply |
| Deadlines and limits | cut-over time, cancelled results, which cached tokens count | usual and busy night, rate-limit tests |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's file list.
- `tests/test_week41_caching_batching.py` (73) and
  `tests/test_week41_assessment.py` (65) pass.
- `python -m labs.week_41.demo smoke` passes.
- `scripts/verify_assessment.mjs` passes for `assessments/week-41.json`.
- Every code reference passes 5/5 checks; every starter scores 0; every
  plausible wrong solution loses marks. Single-choice answers are spread
  across all four positions.
- Prices, limits, parameters and usage fields were read from the providers'
  documentation on 2026-12-22, some from copies up to nine days old. The
  lesson lists the pages.

## Independent review

Not yet run for this week. One can be run on request.

## Known limits

- The cache and batch providers in the lab are simulations of documented
  rules. Real caches can miss for reasons that the documentation does not
  specify, and OpenAI entries can spill over between machines.
- `labs/week_41/live/` was run with the real SDKs against a local stand-in
  server only, never against the paid APIs. It needs the learner's own key
  and `--yes`. Tests, CI and strict mypy exclude it.
- Batch hit rates, completion curves and job sizes are assumptions, and the
  lesson says so where it uses them.
- Provider prices and limits change often and need a check at each review.
