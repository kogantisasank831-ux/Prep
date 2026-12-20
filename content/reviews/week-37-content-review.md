# Week 37 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 37 — GenAI system design
interviews: the full loop. On 2026-12-20 the owner approved Week 36
(multimodal and voice AI) and Week 37, a design-interview week that ties the
whole roadmap together with mock design problems. Week 36 is built in a
parallel branch and merges first; Week 37 is numbered after it.

Week 37 builds on, rather than repeats, Week 23. Week 23 teaches the
twelve-part answer spine and a decision/evidence/trade-off/failure rubric on
six RAG and agent cases. Week 37 adds the round itself (timing, steering,
level signals, red flags), an estimation sheet, a trade-off catalogue mapped
to weeks, and six new cases that draw on Weeks 31 to 36. Its lab checks
arithmetic and calibration, which the Week 23 reviewer does not.

The reviewed scope is two lessons, `labs/week_37/`, two test modules, a
100-item assessment and its page. All pages are `status: approved`. Content
is original; every company, case and number is fictional or a declared
assumption.

## Coverage

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| What is scored; level signals | signal table, mid/senior/staff table, six red flags | rubric areas, red flags and `calibrate` tests |
| Round plan | 45- and 60-minute plans, opening order, steering | plans sum to the round; deep dives at least 30% |
| Estimation | ten formulas with worked numbers | every formula tested; KV cache matches a published GQA shape |
| Trade-offs | twelve decisions with default, switch and evidence | rubric requires rejected option and revisit condition |
| Worked designs | outage voice agent, claim intake, tenant copilot | `outage-voice-strong.toml` recomputes all five claims |
| Outlines | code-review agent, catalogue batch, alert triage | numbers recomputed in the assessment |
| Follow-ups and twists | three-rung ladders for eight areas, twist handling | follow-up selection tests |
| Rubric | eight areas, 0–3, level thresholds | weak answer shows all six red flags; strong reaches staff |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's file list.
- `tests/test_week37_interview_lab.py` (34) and
  `tests/test_week37_assessment.py` (65) pass.
- `python -m labs.week_37.demo smoke` passes.
- `scripts/verify_assessment.mjs` passes for `assessments/week-37.json`.
- Every code reference passes 5/5 checks; every starter scores 0; every
  plausible wrong solution loses marks.
- The arithmetic in both lessons was recomputed with `labs/week_37/estimates.py`.

## Independent review

Not yet run for this week. One can be run on request.

## Known limits

- The rubric checks structure and arithmetic, not whether a design is wise.
  The lessons say so and pair it with a partnered mock.
- Level thresholds are this course's practice bar, not any company's
  hiring standard.
- Prices, latencies and throughputs are illustrative assumptions.
- Links to Week 36 resolve once the Week 36 branch is merged.
