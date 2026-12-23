# Week 48 customer case and role-play kit

Practise the two rounds that make a forward deployed engineer interview
different. It runs offline with the repository's normal dependencies. Every
company and number is made up.

```shell
python -m labs.week_48.demo cases                    # six cases, six role-plays
python -m labs.week_48.demo interview lift-visits    # ask questions; 'done' ends it
python -m labs.week_48.demo diagnose                 # the lift data, read two ways
python -m labs.week_48.demo review labs/week_48/answers/lift-visits-strong.toml
python -m labs.week_48.demo review labs/week_48/answers/lift-visits-weak.toml
python -m labs.week_48.demo roleplay late-launch     # choose a reply each turn
python -m labs.week_48.demo card late-launch         # for a friend who plays the customer
python -m labs.week_48.demo reply late-launch my-reply.txt
python -m labs.week_48.demo smoke
python -m pytest tests/test_week48_fde_interview.py -q
```

`review` exits 0 when the answer is ready, and `reply` when every check passes.

## Practise on your own

1. Run `interview` for a case that you haven't read about. Talk aloud while you
   type. `done` shows what you didn't ask.
2. Copy `answers/lift-visits-strong.toml`, change `case`, fill it in and run
   `review`. In TOML, keep `questions`, `closing` and `stop_if` above the first
   `[table]`.
3. Run `roleplay`. Say your own reply aloud before you read the three choices.
4. Write your own first reply in a text file, and check it with `reply`.

## What the kit cannot tell you

The interviewer matches words, not meaning. The rubric checks that the parts of
an answer are there and fit together. The reply checker looks for words. None of
them knows whether your idea is good or whether you sound sincere, so do at least
one round of each kind with a person. `card` gives your partner their lines.

See [`LOGIC.md`](LOGIC.md) for the exact rules.
