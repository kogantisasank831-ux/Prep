# Week 49 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 49. On 2026-12-23 the owner asked for puzzle solving
and case studies "if they are asked", with tips for solving them. Tokrigo, its data and
its results are original and fictional.

The request made frequency the first question, so interview guides were read before the
lesson was planned. Case studies got the most space, probability and estimation less,
and logic puzzles one hour. Customer cases and role-play belong to Week 48.

Both lessons use the Week 14 lesson style: objectives, six original SVG diagrams in
`_includes/figures/week-49/` (five reused in the beginner page), quick checks and a recap.

## Coverage

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Frequency | nine guides, India, and agentic and FDE roles | table tested against `evidence.toml` |
| Metric drops | six questions, four worked cases | one test per case |
| Mix effects | split into who came and how they behaved | case-2 and split tests |
| Success metrics | membership, support bot | reasoning only |
| Launch and discount | multiplying factors, doing nothing | coupon and combined-change test |
| Estimates | two routes, ranges, Little's law | compared with a published figure |
| Probability | five methods | exact answers against 20,000 games |
| Logic | six ways in, with new numbers | solver tests |

## Verification

- `tests/test_week49_cases.py`, `tests/test_week49_assessment.py` and
  `python -m labs.week_49.demo smoke` pass. Every command in the production lesson is
  run by a test.
- Every code reference passes 5/5 checks, every starter scores 0 and every plausible
  wrong solution loses marks.
- Interview sources and the airport figures were read on 2026-12-23, through a tool that
  summarises pages. Some were stored copies.

## Independent review

Not yet run. One can be run on request.

## Known limits

- The topic shares come from one website, which doesn't publish its method. "Not listed"
  doesn't mean "never asked".
- Reports about Indian employers come from candidates, and mostly from freshers for the
  analytics consultancies.
- Each lab case has exactly one planted cause.
