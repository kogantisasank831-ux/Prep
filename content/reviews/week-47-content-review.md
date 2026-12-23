# Week 47 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 47. It is the second of two weeks for data
scientist interviews; the Week 46 review records the owner's request. Copperline, its
payments and results are original and fictional.

Both lessons use the Week 14 lesson style: objectives, five original SVG diagrams in
`_includes/figures/week-47/`, quick checks (six in the production page, four in the
beginner page) and a recap.

## Coverage

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Trees | Gini and one split by hand | agreement with scikit-learn's split |
| Forests | averaging and disagreement | `averaging` test |
| Boosting | a hand-written version, rounds, big steps | comparison with the library, `rounds` test |
| Comparison | five models, intervals | locked scores |
| Tuning | earlier weeks, both models | test that `TUNED` is the winner |
| Imbalance | weights, copies, early copies | `imbalance` test |
| Importance | a noise column | `importance` test |
| Trend | forecasts beyond the data | `beyond` test |
| Change | delayed labels, a new scam | `weeks` test |

## Verification

- `tests/test_week47_fraud.py`, `tests/test_week47_assessment.py` and
  `python -m labs.week_47.demo smoke` pass.
- Every code reference passes 5/5 checks, every starter scores 0 and every plausible
  wrong solution loses marks.
- Claims about SMOTE, class imbalance, TabArena and scikit-learn 1.10 were checked
  against their sources on 2026-12-23, some through stored copies of the pages.

## Independent review

Not yet run. One can be run on request.

## Known limits

- Fraud was written as combinations of conditions, which suits trees. The size of the
  gap between models says nothing about real data.
- Timings come from one 4-core machine.
- XGBoost, LightGBM and CatBoost are described and were not run.
