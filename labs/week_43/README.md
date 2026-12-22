# Week 43 lab: did the change help users?

AskPennyfield is the help assistant of Pennyfield, a fictional bookkeeping app.
Six changes to it are tested on simulated users. The lab plans each test,
assigns users, checks the data, reads the result and applies the written rule.
Because the users are simulated, it can also show the true effect.

| Experiment | Change | What it teaches |
| --- | --- | --- |
| `warm-tone` | a friendlier, longer prompt | the judge and thumbs like it, and users solve less |
| `cite-steps` | numbered steps with a link | the judge shrugs, and users solve more |
| `small-model` | a cheaper model | showing that a loss is small enough |
| `long-context` | the whole account history in every prompt | missing users turn a loss into a win |
| `new-greeting` | a new opening line | a day-2 "win" that fades |
| `same-same` | nothing (an A/A test) | how often luck looks like a result |

[`LOGIC.md`](LOGIC.md) states every rule.

## Run it

```shell
python -m labs.week_43.demo plans
python -m labs.week_43.demo size --effect 0.02
python -m labs.week_43.demo assign warm-tone u000007
python -m labs.week_43.demo run warm-tone
python -m labs.week_43.demo run long-context --logged   # the broken logging
python -m labs.week_43.demo run long-context            # every assigned user
python -m labs.week_43.demo run small-model --users 16000
python -m labs.week_43.demo compare
python -m labs.week_43.demo days new-greeting
python -m labs.week_43.demo replay                      # about 5 seconds
python -m labs.week_43.demo smoke
python -m pytest tests/test_week43_ab_testing.py tests/test_week43_assessment.py -q
```

Nothing needs installing beyond the repository's requirements. The statistics
are written in plain Python so that you can read each step.

## What you should see

| Experiment | Judge prefers new | Thumbs-up | Resolved, 95% interval | Verdict | True effect |
| --- | ---: | ---: | --- | --- | ---: |
| `warm-tone` | 67% | +13.2 | −2.0 (−3.2 to −0.7) | do not ship | −2.8 |
| `cite-steps` | 48.5% | +1.4 | +2.3 (+1.1 to +3.6) | ship | +2.6 |
| `small-model` | 44% | −2.2 | −0.8 (−1.8 to +0.2) | ship | −0.3 |
| `long-context` | 59.5% | +6.5 | −2.2 (−3.4 to −1.0) | do not ship | −2.3 |
| `new-greeting` | 52% | −0.6 | +0.5 (−0.7 to +1.7) | inconclusive | +0.3 |
| `same-same` | 50% | 0.0 | 0.0 (−1.2 to +1.2) | inconclusive | 0.0 |

As first logged, `long-context` shows +7.9 points and is marked invalid.

False alarms over 600 replays in which nothing changed:

| Habit | False alarms |
| --- | ---: |
| Count users, look once | 5.0% to 5.5% |
| Count requests as if independent | 16.8% |
| Look daily, stop at the first p < 0.05 | 21.7% |
| Look daily, always-valid interval | 0.5% |
| Check 12 segments | 48.8% |

## Exercises

1. Run `assign` for one user in two experiments. Why can the arms differ?
2. Lower the timeouts in `long-context` until the arm-size check passes on the
   logged data. How biased is the result now?
3. Give `cite-steps` a `seconds_shift` of 1.2. Which rule fires?
4. Change `margin` to 0.01 for `small-model`. What happens, and how many users
   would you need?
5. Add a guardrail for complaints, which happen on 1 request in 500. How large a
   rise could this test detect?

## Limits

- The effects were chosen to teach. They say nothing about what a warm prompt or
  a longer context does to real users.
- Users act alone, nothing varies by weekday, and outcomes are complete as soon
  as a user is counted. Real tests have to wait for the 72-hour window.
- The intervals use normal approximations, which need thousands of users.
