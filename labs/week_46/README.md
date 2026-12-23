# Week 46 lab: a churn model from start to finish

Kettleby is a fictional tea subscription. Its retention team can phone 200
customers a month, and wants to know which 200. The lab turns dated events into
features, fits a model, makes four classic mistakes on purpose, and works out what
each way of choosing customers earns.

[`LOGIC.md`](LOGIC.md) states every rule.

## Run it

```shell
python -m pip install -r labs/week_46/requirements.txt
python -m labs.week_46.demo tables          # the logs, and churn by month
python -m labs.week_46.demo compare         # today's rule against the models
python -m labs.week_46.demo leaks           # four mistakes, reported and live
python -m labs.week_46.demo audit           # each feature on its own
python -m labs.week_46.demo splits          # random split against split by time
python -m labs.week_46.demo calibration     # what class weights do to a probability
python -m labs.week_46.demo policies        # who to call, and the profit
python -m labs.week_46.demo policies --call-cost 3
python -m labs.week_46.demo explain         # coefficients as odds
python -m labs.week_46.demo segments        # where the model is wrong
python -m labs.week_46.demo final           # the test months
python -m labs.week_46.demo smoke
python -m pytest tests/test_week46_churn.py tests/test_week46_assessment.py -q
```

The requirements are NumPy, pandas and scikit-learn. Week 47 uses the same file.
Each command takes a few seconds, on a CPU, with no network.

## What you should see

| Mistake | Score reported | Score live |
| --- | ---: | ---: |
| none | 0.106 | 0.106 |
| future tickets | 0.210 | 0.091 |
| overwritten column | 0.238 | 0.064 |
| encoding before the split | 0.124 | 0.086 |
| scaling before the split | 0.106 | 0.106 |

The score is average precision, and a random order gets 0.031.

## Files

| File | What it holds |
| --- | --- |
| `simulate.py` | invented customers and their event logs |
| `features.py` | point-in-time features, labels, and the SQL version |
| `metrics.py` | ROC AUC, average precision, Brier and calibration, written out |
| `model.py` | splits, the pipeline, the baseline and the leaks |
| `decide.py` | break-even, monthly capacity, profit and intervals |

## Limits

- The causes of churn were chosen to teach. They say nothing about real customers.
- The causes add up, which suits logistic regression.
- "One in five leavers stays after a call" is an input. Only a randomised test could
  measure it.
