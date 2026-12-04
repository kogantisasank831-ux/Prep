---
layout: week
week: 24
phase: 6
status: approved
version: 1.1.0
last_reviewed: 2026-12-04
estimated_hours: 8
permalink: /weeks/week-24/beginner/
title: "Tell a clear project story using facts you can defend"
description: Collect evidence, separate your work from team work, rewrite a weak answer into a strong one and practise short, medium and deep versions of one project.
summary: Start with what happened, what you owned, what changed, how it was measured and what you learned.
kicker_primary: Beginner path
kicker_secondary: One evidence sheet and three ways to explain it
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-24/
---

## Why project stories matter

Almost every interview includes “Tell me about a project.” Interviewers use it
to learn what **you** did, how you made decisions and whether your claims hold
up when they ask more questions. A good story is not about sounding impressive;
it is about being clear and believable.

## Before you start

Choose one real project you worked on—at work, in study, or a personal project
from earlier weeks of this course. The
[production route]({{ '/weeks/week-24/' | relative_url }}) adds
causal attribution, adversarial follow-ups and lead-level decision defence.

The [Week 24 assessment]({{ '/assessments/week-24/' | relative_url }}) draws ten
balanced practice questions.

## See the difference

Here are two answers about the same (made-up) project.

**Weak:**
> “I built an AI chatbot for procurement. It improved efficiency by 40% and
> everyone loved it. I did basically everything.”

**Strong:**
> “Analysts spent about two hours collecting documents for each supplier
> review. I built the search and testing parts of an assistant; two teammates
> built the data loading and the screens. The hardest rule was that people must
> not see other departments' contracts, so I checked permissions before
> anything reached the AI model. On our 300-question test set, correct,
> well-supported answers went from 71% to 89%. A small pilot of eight analysts
> reported preparation time falling to about 50 minutes, though that is an
> early, self-reported number. If I did it again, I would build the test set
> at the start, not two months in.”

Why the strong one works:

- It says what **you** did and what **teammates** did.
- Every number says how it was measured.
- It admits a limit (small pilot) and a lesson.

**Check yourself:** In the weak answer, what would an interviewer ask first?
Probably “40% of what, and how was it measured?”—and the answer has nothing to
offer.

## Fill an evidence sheet

Write short factual answers:

1. What problem existed?
2. What was the team asked to deliver?
3. What did you personally own?
4. Which two actions did you take?
5. Which decision did you make, and why?
6. Which alternative did you reject?
7. What changed, and how was it measured?
8. What failed or surprised the team?
9. What limitation remains?
10. What would you do differently?

For every number, add its source. Mark it `individual`, `team` or
`organization`. If you cannot defend the source, do not make the number sound
more exact.

Example lines from a filled sheet:

| Question | Answer | Source / label |
| --- | --- | --- |
| What did you own? | Search and testing; not data loading or screens | Project plan — individual |
| What changed? | Good answers 71% → 89% on the same 300 questions | Test results — team |
| What failed? | Early version showed a restricted document's title to a tester | Incident note — team |

## Use STAR, then add evidence

- **Situation:** enough context to understand the problem.
- **Task:** the outcome and constraints.
- **Action:** what you personally did and decided.
- **Result:** measured change with honest attribution.
- **Learning:** failure, limitation and next step.

Avoid spending most of the answer on situation. Interviewers need your decisions
and evidence.

## Say “I” and “we” correctly

| Who did it | How to say it |
| --- | --- |
| You did it yourself | “I wrote the permission check.” |
| The team did it | “Our team launched to eight analysts.” |
| The company reported it | “Management reported…; I don't know their method.” |
| It is an estimate | “We estimated about … assuming …” |

Saying “we” for everything hides your work. Saying “I” for everything claims
other people's work. Interviewers notice both.

## Practise three versions

| Version | Include |
| --- | --- |
| two minutes | problem, role, one action, one result, limitation |
| ten minutes | constraints, decisions, evaluation, failure, leadership, learning |
| deep dive | remaining actions, metrics, alternatives, architecture and operations |

All three must use the same facts. A longer version adds detail; it must not add
new achievements.

A simple two-minute timing: about 20 seconds for the problem, 15 for your role,
45 for what you did and decided, 25 for the result and how it was measured, and
15 for the lesson.

## Prepare for follow-up questions

Practise answering these without notes:

- “Which part did you personally do?”
- “How did you measure that?”
- “What went wrong?”
- “Why did you choose that approach instead of another?”
- “How did you check the AI was not making things up?”

If you do not know, say so and explain how you would find out. That is a strong
answer. Making something up is a weak one.

## Have a few non-technical stories ready

Interviews also ask about people and judgment. Prepare short STAR stories for:

- a disagreement you handled;
- a time you helped someone learn;
- a time the goal was unclear;
- a time something broke in production; and
- a time you had to cut scope.

A good disagreement story shows that you used evidence, respected the other
person's goal and reached a better process, not just that you “won”.

## Run the fictional example

~~~shell
python -m labs.week_24.demo story --depth two-minute
python -m labs.week_24.demo story --depth ten-minute
python -m labs.week_24.demo story --depth deep-dive
python -m labs.week_24.demo review
~~~

The sample project is invented. Replace it completely. Record yourself, check
every claim against your evidence sheet and ask a friend: “Which part was yours?”

## Completion checklist

- Separate your action from the team's result.
- Give a source for each important number.
- Name one decision, alternative and consequence.
- Include one failure and one limitation.
- Tell the same facts at three depths.
- Prepare five people-focused stories.
- Remove confidential details before sharing or recording.
