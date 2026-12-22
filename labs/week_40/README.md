# Week 40 lab: a text-to-SQL agent with an ERD and a semantic layer

AskFernhill answers questions about the fictional Fernhill Bikes from a
nine-table SQLite database. Five pipelines answer the same questions, so you
can see which kind of context fixes which kind of mistake:

| Pipeline | What it knows |
| --- | --- |
| `names` | Table and column names. Joins columns that share a name. |
| `erd` | Keys and relationships, including one link the database never declared. |
| `notes` | The ERD plus column notes: codes, units, signs and stored values. |
| `semantic` | Agreed metrics and dimensions only, compiled to SQL. Declines the rest. |
| `agent` | The semantic layer first, then SQL from the ERD and notes with a grain check. |

A rule-based reader and writer stand in for the language model, so the lab
runs offline and in CI. [`LOGIC.md`](LOGIC.md) states every rule.

## Run it

```shell
python -m labs.week_40.demo erd                          # relationships found, and a Mermaid ERD
python -m labs.week_40.demo paths payments models        # join paths and fan-out risk
python -m labs.week_40.demo ask q05 --pipeline names     # wrong join, tidy numbers
python -m labs.week_40.demo ask q18 --pipeline notes     # doubled totals
python -m labs.week_40.demo ask q18                      # correct totals
python -m labs.week_40.demo ask "Show revenue by bike category"
python -m labs.week_40.demo compare
python -m labs.week_40.demo compare --set heldout
python -m labs.week_40.demo guard
python -m labs.week_40.demo scope
python -m labs.week_40.demo smoke
python -m pytest tests/test_week40_text_to_sql.py tests/test_week40_assessment.py -q
```

Nothing needs installing beyond the repository's requirements. The database
is generated into a temporary folder on each run, with the same rows every
time.

## Use a real model

```shell
python -m labs.week_40.demo prompt q18 --level names
python -m labs.week_40.demo prompt q18 --level notes --linked
python -m labs.week_40.demo check q18 "SELECT ..."
```

Paste the prompt into any model and pass its SQL to `check`, which runs it
through the guard and compares the result with the trusted answer. The lab
makes no model calls itself.

## What you should see

Tuning set (29 questions; the reader and writer were built against it):

| Pipeline | Correct | Abstained | Wrong |
| --- | ---: | ---: | ---: |
| names | 8 | 4 | 17 |
| erd | 14 | 1 | 14 |
| notes | 21 | 1 | 7 |
| semantic | 25 | 4 | 0 |
| agent | 28 | 1 | 0 |

Held-out set (10 questions, written before the first run, not tuned against):

| Pipeline | Correct | Abstained | Wrong |
| --- | ---: | ---: | ---: |
| names | 0 | 4 | 6 |
| erd | 2 | 1 | 7 |
| notes | 6 | 1 | 3 |
| semantic | 4 | 6 | 0 |
| agent | 4 | 6 | 0 |

The agent stops when it meets a word it doesn't know, which avoids three
wrong answers and also costs it three questions the notes pipeline gets right.

## Exercises

1. Run `ask q05` with `names` and then `erd`. Both total 600. Which join
   makes them differ?
2. Run `paths payments models`. Which path goes through the bikes on the
   booking, and why does it still repeat rows?
3. Add `average_days` to `semantic.toml`. Which question changes route?
4. Remove the `rentals.status` note from `notes.toml` and print the prompt
   for q13. What would you expect a real model to do?
5. Add "started" to the reader's `FILLER` words and re-run the held-out set.
   Why is it no longer held out?
6. Write a hostile query that gets past the guard, or explain which control
   stopped each attempt.

## Limits

- The writer's mistakes are chosen by hand because models make them. The
  counts are not accuracy figures for any real model.
- The reader knows a short list of words, so it declines far more phrasing
  than a language model would.
- The guard copies permitted data into memory. That suits a small lab; a
  real system should use a read-only role, views and row-level security.
- "Store" means the pickup store for bookings and the bike's home store for
  service jobs. The layer sets these defaults, and a report should say so.
