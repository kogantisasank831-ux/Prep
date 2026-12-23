# Week 45 lab: code graphs and token budgets

Build a small code graph for a fictional library's Python package, then see what
it finds and misses compared with plain search. No model or network is used, and
nothing needs installing beyond the repository's requirements.
[`LOGIC.md`](LOGIC.md) states every rule.

## Run it

```shell
python -m labs.week_45.demo graph                              # size of the index
python -m labs.week_45.demo callers shelfmark.models.Loan.close
python -m labs.week_45.demo impact shelfmark.dates.next_open_day
python -m labs.week_45.demo jobs                               # the twelve jobs
python -m labs.week_45.demo ask t03 --with graph               # a call it cannot see
python -m labs.week_45.demo ask t03 --with routed --show       # and the text that shows it
python -m labs.week_45.demo compare
python -m labs.week_45.demo session                            # what habits cost
python -m labs.week_45.demo how usage                          # one command, three tools
python -m labs.week_45.demo smoke
python -m pytest tests/test_week45_code_graph.py tests/test_week45_assessment.py -q
```

## What you should see

| Strategy | Jobs complete | Tokens | Tool calls | Misses |
| --- | ---: | ---: | ---: | --- |
| files | 11 of 12 | 16,567 | 93 | t11 |
| windows | 10 of 12 | 10,930 | 128 | t01 t11 |
| lines | 6 of 12 | 1,080 | 12 | t01 t06 t07 t08 t11 t12 |
| map | 2 of 12 | 14,832 | 21 | all but t08 and t12 |
| graph | 6 of 12 | 3,308 | 12 | t03 t04 t05 t09 t10 t11 |
| routed | 11 of 12 | 3,915 | 21 | t11 |

## Try a real index

Optional. This installs a third-party tool, so read its README first. Work on a
copy of the example:

```shell
cp -r labs/week_45/fixture /tmp/shelfmark && cd /tmp/shelfmark && git init
npm install -g @colbymchenry/codegraph@1.6.7
codegraph telemetry off
codegraph init
codegraph callers calculate_fine
codegraph callers send_ready
codegraph query max_renewals
codegraph impact next_open_day --depth 5
```

On 2026-12-23 it found all six calls to `calculate_fine`, no callers of
`send_ready` and nothing for `max_renewals`. Those are the same blind spots as the
lab's own graph. `codegraph uninit` removes the index.

## Exercises

1. Set `AROUND = 12` in `context.py`. Does `windows` now complete t01? What
   does it cost?
2. Teach `graph.py` to read strings of the form `module:function` and link them.
   Which jobs does that fix? Should those links be sure or unsure?
3. Annotate nothing, but make `self.store.close()` resolve by learning types
   from `__init__`.
4. Put your own tool's sizes from `/context` in `session.toml`.
5. Add a thirteenth job from your own work, with the lines it needs.

## Limits

- The jobs were written to show each failure, by the author of the strategies.
- The example is about 4,400 tokens, so sending all of it would work here.
- The search strategies never make a mistake. A real model does.
- "Complete" means that the lines were found, and not that a change was right.
