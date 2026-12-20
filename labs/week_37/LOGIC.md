# Week 37 logic

The kit supports mock GenAI system design rounds. It has six cases, a set of
estimation formulas, a structural rubric with level calibration and a
deterministic interviewer.

- Cases (`cases.py`): each has a vague prompt, at least five facts revealed
  only when asked (always including the harm if it goes wrong), at least
  three twists, the hardest requirement and the roadmap weeks it draws on.
  All names and numbers are fictional.
- Formulas (`estimates.py`), each with a fixed unit: peak requests per
  second = daily requests / (active hours x 3600) x peak factor; tokens per
  day; cost per day with a cached-input fraction billed at a cached price;
  KV cache bytes per token = 2 x layers x KV heads x head dim x bytes;
  Little's law concurrency = rate x latency; replicas = ceil(concurrency /
  (slots x utilisation)); batch hours; storage; summed latency budgets.
- Claims: a claim recomputes from its declared inputs. It is correct when
  within 10% relative (or 0.1 absolute when the expected value is 0) and its
  unit matches the formula's unit. Unknown formulas and missing inputs are
  wrong claims with a note.
- Rubric (`rubric.py`): eight areas, 0 to 3 each, 24 in total. Scoping,
  estimation, architecture, trade-offs, quality, reliability, security and
  operations. A single wrong claim caps estimation at 1. Any threat marked
  `authorisation = true` and enforced by `model` or `prompt` caps security
  at 1. A failure row counts only with failure, user effect and control; an
  external component is covered only by a row with the same name.
- Red flags: no clarifying questions, wrong arithmetic, model-enforced
  authorisation, no rollback trigger on a partial rollout stage, one metric
  or none, and more minutes than the round.
- Levels: staff needs 21+, no red flags, every area 2+, trade-offs 3 and two
  evolution items. Senior needs 16+, no red flags, every area 1+, estimation
  2+ and trade-offs 2+. Mid needs 10+ and at most one red flag. Otherwise
  `not_yet`. These thresholds are this course's practice bar, not any
  company's hiring standard.
- Follow-ups (`followups.py`): the first is always a case twist. Then areas
  scoring under 3, weakest first, with probe depth equal to the area score;
  a complete answer gets the deepest probe in every area. Without a review,
  areas are shuffled and start shallow. Seeded with `random.Random`.
- Round plans (`plan.py`): 45 and 60 minutes, each starting with Clarify and
  ending with Wrap-up, with at least 30% of the time in deep dives.
