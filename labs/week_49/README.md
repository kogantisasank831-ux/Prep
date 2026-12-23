# Week 49 lab: case studies, estimates and puzzles

Practise the parts of a data science interview that have no dataset attached. Four
invented weeks at Tokrigo, a fictional grocery delivery app, each open with an alarming
sentence and hide one cause. Beside them are solvers for estimates and classic puzzles,
in which you can change the numbers.

[`LOGIC.md`](LOGIC.md) states every rule. Nothing needs installing beyond Python 3.13.

## Work a case

```shell
python -m labs.week_49.demo case case-1            # the prompt and the headline
python -m labs.week_49.demo parts case-1           # visits or conversion? mix or behaviour?
python -m labs.week_49.demo look case-1 platform   # by city, platform or customer
python -m labs.week_49.demo funnel case-1 --platform android
python -m labs.week_49.demo clues case-1           # what else happened that week
python -m labs.week_49.demo reveal case-1          # only after you have an answer
```

Say your guess aloud before each command. `case-2`, `case-3` and `case-4` work the same way.
In `look`, each list is an ordinary week, then last week, then this week.

## Everything else

```shell
python -m labs.week_49.demo evidence
python -m labs.week_49.demo coupon
python -m labs.week_49.demo ship 0.03 -0.05
python -m labs.week_49.demo estimate flights
python -m labs.week_49.demo estimate riders
python -m labs.week_49.demo chance
python -m labs.week_49.demo logic
python -m labs.week_49.demo drill --seed 1
python -m labs.week_49.demo drill --seed 1 --answers
python -m labs.week_49.demo smoke
python -m pytest tests/test_week49_cases.py tests/test_week49_assessment.py -q
```

## Files

| File | What it holds |
| --- | --- |
| `cases.py` | four weeks with one planted cause each |
| `breakdown.py` | splits a change into parts that add up |
| `money.py` | the coupon, and changes that multiply |
| `estimate.py` | ranges, and two routes to one number |
| `chance.py` | probability puzzles, exact and played |
| `logic.py` | eggs, balls, jugs, camel, horses and stones |
| `drill.py`, `data/prompts.toml` | the mock round and 22 prompts |
| `data/evidence.toml` | topic shares from nine interview guides |

## Limits

- Each case has exactly one cause. Real weeks have several, and some never get explained.
- The interview guides are secondary sources, and their method is not published.
