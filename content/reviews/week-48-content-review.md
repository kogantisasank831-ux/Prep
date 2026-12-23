# Week 48 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 48. On 2026-12-23 the owner, who is
applying for data scientist, agentic engineer and forward deployed engineer (FDE)
roles, asked for an FDE week with tips for solving the questions. Puzzles and data
science case studies are left to a separate week.

Week 48 builds on Week 24 (project stories) and Week 37 (design rounds) and does not
repeat them. The scope is two lessons, five figures, `labs/week_48/`, two test
modules, a 100-item assessment and its page. All customers and numbers are fictional.

## Evidence for the interview format (checked 2026-12-23)

| Claim | Basis | Strength |
| --- | --- | --- |
| A vague customer case is common | Palantir's published advice; one candidate report (deployment strategist, a related role); guides for Palantir and ElevenLabs | good |
| Customer role-play | Candidate reports from Cognition (mock customer call) and Stripe (stuck client); one general guide | real, form varies |
| OpenAI has a role-play round | Not listed in a guide to its rounds; its behavioural round covers customers | not supported |
| Choosing between requests | One Stripe candidate | single report |
| Rules on AI use | OpenAI and Anthropic pages | first-party |

The widely shared "definitive 2026 guide" is one article by a preparation company,
republished on university sites. It was counted once. Palantir's "Getting hired" page
returned no text, so nothing is attributed to it.

## Verification

- `tests/test_week48_fde_interview.py` and `tests/test_week48_assessment.py` pass.
- `python -m labs.week_48.demo smoke` passes.
- Every number in the lift case comes from the lab, and tests hold it in place.
- Every code reference passes 5 of 5 checks, starters score 0, and each plausible
  wrong solution loses marks.

## Independent review

Not run for this week.

## Known limits

- The lab interviewer matches words, not meaning. The rubric and the reply checker
  look at structure and wording, not at judgement or tone. The lesson says so.
- Points and thresholds are this course's practice bar, not a hiring standard.
- Interview formats change. The table in the lesson carries its date.
