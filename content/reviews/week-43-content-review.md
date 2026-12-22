# Week 43 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 43 — A/B testing AI features: proving
a change helped real users. On 2026-12-22 the owner was offered this week as
item 4 on a list of course gaps, and asked for all the listed weeks to be built
and merged. It is appended, so earlier URLs are unchanged; the roadmap says it
can be taken any time after Week 32.

Week 43 links to, rather than repeats, evaluation sets and judges (Week 9),
paired offline comparison and promotion gates (Weeks 29 and 32), prompt caching
(Week 41) and the experimentation cheat sheet, which stays the reference for
causal inference beyond randomised tests. Pennyfield, its assistant, users and
results are original and fictional. No course or vendor text was copied.

Both lessons use the Week 14 lesson style: objectives, six original SVG
diagrams in `_includes/figures/week-43/`, quick checks (eight in the production
page, four in the beginner page) and a recap.

## Coverage

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Planning | one metric, guardrails, rule, fixed versions | validated plans, size tests |
| Assignment | salted hash, ramps, leaks between arms | stickiness, independence and ramp tests |
| Metrics | outcomes against judge and thumbs | `compare`, headline-number tests |
| Size | rule of thumb, affected users, CUPED | size, dilution and adjustment tests |
| Validity | sample ratio mismatch, assignment logging | `long-context` with and without missing users |
| Uncertainty | users against requests | bootstrap agreement, replayed A/A tests |
| Early stopping | fixed date, interim looks, always-valid intervals | peeking replay |
| Cheaper models | margin and non-inferiority | verdict tests at two sample sizes |
| Decision | fixed order, record, holdback | decision-order tests |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's file list.
- `tests/test_week43_ab_testing.py` and `tests/test_week43_assessment.py` pass,
  as does `python -m labs.week_43.demo smoke`.
- The true effect lies inside the reported interval for all six experiments.
- Every code reference passes 5/5 checks, every starter scores 0 and every
  plausible wrong solution loses marks.
- Claims about OpenAI, Microsoft, METR, the support-agent study, CUPED and
  AlpacaEval were checked against their sources on 2026-12-22, some through
  stored copies of the pages.

## Independent review

Not yet run for this week. One can be run on request.

## Known limits

- All users and effects are simulated. The results show how the methods behave,
  not what any prompt or model does to people.
- Judge win rates are typed in. No model was run.
- The simulation leaves out weekday patterns, users who affect each other, and
  the wait for the 72-hour outcome. The lessons say so.
