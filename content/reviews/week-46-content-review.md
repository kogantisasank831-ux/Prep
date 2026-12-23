# Week 46 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 46. On 2026-12-23 the owner asked whether
machine learning is still asked about in job interviews, was told that no week
teaches it with a lab, and said that they are applying for data scientist roles, among
others. That was the stated condition for two weeks, so Weeks 46 and 47 were built.
They are appended, so earlier URLs are unchanged.

Week 46 covers what is the same for every algorithm, and Week 47 compares algorithms.
They link to, rather than repeat, A/B testing (Week 43) and the machine learning cheat
sheet, which stays the revision list. Kettleby, its customers and results are
original and fictional. No text was copied from interview guides.

Both lessons use the Week 14 lesson style: objectives, four original SVG diagrams in
`_includes/figures/week-46/`, quick checks (six in the production page, four in the
beginner page) and a recap.

## Coverage

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Framing | row, snapshot, label, action, baseline | label and active-customer test |
| Features | dated events, pandas and SQL | delete-the-future test, SQL equality test |
| Leakage | four mistakes, reported and live | locked table |
| Splits | time, gap, random comparison | `check_split`, overlap test |
| Metrics | rare outcomes, base rate, interval | agreement with scikit-learn, with ties |
| Calibration | groups, Brier, class weights | balanced-weights test |
| Decisions | break-even, capacity, profit | policy test |
| Errors | segments and a price rise | Classic plan test |

## Verification

- `tests/test_week46_churn.py`, `tests/test_week46_assessment.py` and
  `python -m labs.week_46.demo smoke` pass.
- Every code reference passes 5/5 checks, every starter scores 0 and every plausible
  wrong solution loses marks.
- Claims about leakage in published research, class imbalance corrections and
  interview content were checked against their sources on 2026-12-23, some through
  stored copies of the pages.

## Independent review

Not yet run. One can be run on request.

## Known limits

- All customers are simulated, and the causes add up, which suits logistic regression.
- The random split did little harm here. The lesson says so.
- The save rate is an assumption. The lesson explains the test that would measure it.
