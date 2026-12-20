# Week 37 mock design interview kit

Practise full GenAI system design rounds against six original cases, check
the numbers you say out loud, and get follow-up questions aimed at the weakest
parts of your answer. Every company, product, price and latency in the cases
is fictional or an assumption you should replace.

Everything runs offline with the repository's normal dependencies.

```shell
python -m labs.week_37.demo cases                       # the six cases
python -m labs.week_37.demo case tenant-copilot         # the prompt only
python -m labs.week_37.demo case tenant-copilot --facts # what the interviewer reveals when asked
python -m labs.week_37.demo plan --minutes 45           # timeboxed round (45 or 60)
python -m labs.week_37.demo mock soc-triage --seed 4    # prompt, plan and five follow-ups
python -m labs.week_37.demo estimate kv_cache_gib layers=32 kv_heads=8 head_dim=128 \
    bytes_per_value=2 tokens_per_sequence=8192 sequences=16
python -m labs.week_37.demo review labs/week_37/answers/outage-voice-strong.toml
python -m labs.week_37.demo review labs/week_37/answers/outage-voice-weak.toml
python -m labs.week_37.demo smoke
python -m pytest tests/test_week37_interview_lab.py -q
```

`review` exits 0 when the answer reaches its `target_level` and 1 when it
does not, so you can keep a folder of answers and re-check them.

## Write your own answer

Copy `answers/outage-voice-strong.toml`, change `case`, and fill it in after
a timed mock. Each `[[claims]]` entry names a formula from `estimates.py`,
the inputs you used and the number you said. The reviewer recomputes it and
marks it wrong if it is more than 10% off or uses the wrong unit.

TOML puts every key after a `[[table]]` header into that table, so keep
top-level keys such as `cost_per_unit` and `evolution` above the first
`[[claims]]`.

## What the review can and cannot tell you

It checks structure and arithmetic: questions asked, numeric assumptions,
recomputable numbers, trade-offs with a rejected option, failure rows for
every external dependency, where authorisation is enforced, metrics at each
gate, staged rollout with rollback triggers, and cost per unit. It does not
judge whether your architecture is wise. A strong structure with a bad idea
still scores well, so use it after a mock with a person, not instead of one.

See [`LOGIC.md`](LOGIC.md) for the exact rules.
