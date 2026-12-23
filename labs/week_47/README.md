# Week 47 lab: random forest against gradient boosting

Copperline is a fictional card processor. Just under 1% of its payments are fraud,
and a team can review 40 a day. Five models compete to fill those 40 places. Smaller
experiments then test the claims that interviewers push on.

[`LOGIC.md`](LOGIC.md) states every rule.

## Run it

```shell
python -m pip install -r labs/week_46/requirements.txt
python -m labs.week_47.demo data
python -m labs.week_47.demo split          # one tree split, by hand
python -m labs.week_47.demo by-hand        # boosting in about 30 lines
python -m labs.week_47.demo compare        # five models, with intervals
python -m labs.week_47.demo averaging      # why a forest hides features
python -m labs.week_47.demo rounds         # too many rounds, and steps too big
python -m labs.week_47.demo tune           # about 20 seconds
python -m labs.week_47.demo imbalance      # weights, copies and a false 0.999
python -m labs.week_47.demo importance     # a column of noise
python -m labs.week_47.demo beyond         # trees can't continue a trend
python -m labs.week_47.demo weeks          # a new scam arrives
python -m labs.week_47.demo smoke
python -m pytest tests/test_week47_fraud.py tests/test_week47_assessment.py -q
```

Run one command at a time. Each uses every CPU core, and several at once slow each
other down badly. If you must, set `OMP_NUM_THREADS=1` first.

## What you should see

| Model | Average precision | Fraud caught |
| --- | ---: | ---: |
| logistic regression | 0.282 | 69% |
| one tree | 0.227 | 58% |
| random forest | 0.682 | 84% |
| boosting | 0.674 | 85% |
| boosting, tuned | 0.727 | 87% |

A random order gets 0.0085. Timings depend on your computer.

## Files

| File | What it holds |
| --- | --- |
| `simulate.py` | invented payments and three patterns of fraud |
| `by_hand.py` | Gini, the best split, and a small booster |
| `models.py` | the contenders, the split by time and the review budget |
| `studies.py` | one experiment for each claim |

## Limits

- The fraud was written as combinations of conditions, which suits trees.
- Every label is right and arrives after exactly a week. Real ones do neither.
- XGBoost, LightGBM and CatBoost are not used. Adding one is an exercise.
