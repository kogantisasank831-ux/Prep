---
layout: week
week: 37
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-20
estimated_hours: 10
permalink: /weeks/week-37/beginner/
title: "Your first GenAI system design interview, step by step"
description: Learn what a system design round is, how to spend 45 minutes, which questions to ask first, how to do the simple arithmetic interviewers expect, and how to practise with a checklist and a small lab.
summary: A design interview is a conversation, not a quiz. Ask what matters, write down a few numbers, draw the path of one request, go deep on the riskiest part, and finish with what happens when things break.
kicker_primary: Beginner path
kicker_secondary: The round, the questions, the numbers and a practice routine
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-37/
---

## Before you start

This is the last week of the roadmap. It brings everything together for one
kind of interview: the **system design round**. You get a vague request
such as "Design a voice assistant for a power company" and about 45 minutes
to talk through how you would build it.

You do not need to have mastered every week. You need a routine that stops
you from forgetting the important parts while you are nervous. That routine
is what this page teaches.

If you have not read the
[Week 23 beginner lesson]({{ '/weeks/week-23/beginner/' | relative_url }}),
read it first. It introduces the answer structure this week practises. The
[production version]({{ '/weeks/week-37/' | relative_url }}) has the full
worked designs, and the
[Week 37 assessment]({{ '/assessments/week-37/' | relative_url }}) checks
your understanding.

## What the interviewer wants to see

The interviewer is not waiting for one correct diagram. They are watching
how you think. In plain words they want to know:

- Do you ask about the problem before solving it?
- Can you do simple arithmetic about traffic and cost?
- Can you explain how a request flows through the system?
- Do you know what you gave up with each choice?
- Do you think about what happens when things go wrong?
- Do you keep people's data safe?
- Do you plan how to launch it safely?

If you show all of these, a simple design beats a fancy one.

## The 45 minutes

Here is a plan you can follow every time. Keep a clock where you can see it.

| Minutes | What you do |
| --- | --- |
| 0–5 | Ask questions and write down your assumptions |
| 5–9 | Do the arithmetic: how many requests, how fast, how much it costs |
| 9–17 | Draw the path of one request from user to answer |
| 17–31 | Go deep on the riskiest part |
| 31–37 | Say how you will measure quality and keep it safe |
| 37–42 | Say what happens when things break and how you will launch |
| 42–45 | Sum up and ask your own questions |

Say each step out loud when you start it, for example "Now I'll do some
quick numbers." It helps the interviewer follow you, and it helps you not
to get lost.

## Step 1: ask five questions

Ask these, in this order:

1. **Who uses it, and for what?**
2. **What happens if it gets something wrong?** This one tells you where to
   be most careful.
3. **How many people, and how fast must it answer?**
4. **What information and tools can it use, and who owns them?**
5. **What already exists that we must work with?**

Then say "I'll assume the following" and write down a few numbers. If the
interviewer says "you decide", pick a sensible number and keep going. It is
fine to guess, as long as you say it is a guess.

Finish by naming the **riskiest part**. For a power-outage phone line, it is
making sure anyone who reports a fallen power line reaches a human quickly.

## Step 2: do simple arithmetic

You only need a few formulas.

**How busy is it at the busiest moment?**

```text
requests per second = requests per day ÷ (busy hours × 3600) × peak factor
```

The peak factor says how much busier the busiest moment is than the
average. Example: 60,000 calls in a 6-hour storm with a peak factor of 3 is
60,000 ÷ 21,600 × 3 ≈ 8 calls per second.

A common mistake is dividing by a whole day (86,400 seconds) when people
only call for 6 hours. That gives 0.7 instead of 8, more than ten times too
small.

**How many at once?**

```text
at once = arrivals per second × seconds each one takes
```

8 calls per second, each lasting 3 minutes (180 seconds), means about
1,500 calls happening at the same time.

**How much does it cost?** Language models charge per token, a piece of a
word. Prices are usually quoted per million tokens, with output tokens
costing more than input tokens.

```text
cost per day = requests per day × tokens per request × price per token
```

Always finish with the cost of **one** unit, such as one call. "About a
third of a cent per call" is easier to judge than a daily total.

**Is it fast enough?** Add up the time for each step and compare it with the
target. For a voice call: noticing the caller stopped talking, turning
speech into text, the model starting to answer, and turning text back into
speech. If they add up to more than the caller will wait, change the plan.

The [Week 37 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_37)
can check your arithmetic:

```shell
python -m labs.week_37.demo estimate peak_rps daily_requests=60000 active_hours=6 peak_factor=3
```

## Step 3: draw one request

Draw boxes for the pieces and arrows for how one request travels. Then mark
two things:

- **Where untrusted input comes in.** Anything a user says or uploads, and
  any document or web page the system reads, could contain tricks.
- **What you do not control.** Outside services that can be slow or broken.

Keep it simple. Five to eight boxes is plenty.

## Step 4: go deep on the riskiest part

Spend the most time here. For each decision, say four things:

1. what you chose;
2. why, ideally with a number;
3. what you **did not** choose, and why; and
4. what could go wrong, and what happens then.

Saying what you did not choose is the easiest way to show judgement. "I'd
read restoration times straight from the outage system instead of letting
the model write them, because they must match the official estimate."

## Step 5: quality and safety

Say how you will know it works:

- **Before launch:** a test set with a target, such as "no missed reports of
  fallen lines in 400 test calls."
- **After launch:** something you watch live, such as how long callers wait.
- **A release gate:** a rule that stops a new version from going out if it
  is worse.

For safety, one rule matters more than any other: **never rely on the
model's instructions to protect private data.** Checking who may see what
belongs in normal code. A sentence in a prompt can be talked around.

## Step 6: failures and launch

Pick each outside service and say what happens when it fails, what the
user notices, and what you do about it. A small table works well.

Then say how you will launch: first try it on recorded calls, then a small
share of real users, then everyone. At each step, say what would make you
roll back.

## A worked opening

"Before I draw anything I'd like to ask a few questions. Who calls this and
what happens if it gives a wrong answer? How many calls on a normal day and
on a storm day? How long will a caller wait? ... Thanks. I'll assume 60,000
calls in a 6-hour storm with a peak factor of 3, so about 8 calls a second
and 1,500 at once. The riskiest part is making sure anyone reporting a
fallen line reaches a person quickly. I'll draw the call path, then go deep
on that."

Read it aloud once. It takes about a minute and covers questions,
assumptions, numbers and the riskiest part.

## Practise with the lab

The lab has six practice cases and a checker:

```shell
python -m labs.week_37.demo cases                      # list the cases
python -m labs.week_37.demo mock outage-voice          # the prompt, the plan and five follow-up questions
python -m labs.week_37.demo review labs/week_37/answers/outage-voice-weak.toml
python -m labs.week_37.demo review labs/week_37/answers/outage-voice-strong.toml
```

Compare the two reviews. The weak answer asked no questions, got the busy
hour arithmetic wrong, trusted the prompt to protect account data, had one
vague metric, no launch plan and ran over time. The strong answer fixes
each one.

The checker looks at the shape of your answer and recomputes your numbers.
It cannot tell whether your ideas are good, so practise with a person too.

## Practise with a friend

One person is the interviewer. They run
`python -m labs.week_37.demo case outage-voice --facts` and answer your
questions only from that list. At minute 20 they read you a twist, such as
"the outage map is slow." At minute 45 they stop you and go through the
checklist below. Then swap.

## Avoid these beginner mistakes

### Starting with tools and model names

Naming a database and a model in the first minute tells the interviewer you
skipped the problem. Ask first.

### Numbers without units

"About 8" means nothing. "About 8 calls per second" means something.

### One vague quality number

"High accuracy" is not a target. Say what you will measure, on what, and
what number is good enough.

### Forgetting what happens when things break

Every outside service will fail one day. Say what the user experiences.

### Running out of time

If you are still drawing at minute 30, say "I'll stop the sketch here and go
deep on the riskiest part," and move on.

### Being afraid to say "I don't know"

Say how you would find out: "I'd test that with real traffic before
deciding." It is a good answer.

## Practice questions

1. Why should you ask what happens when the system is wrong before choosing
   a model?
2. A tool gets 240,000 requests a day over 8 busy hours with a peak factor of
   2. How many requests per second at the peak?
3. Each request takes 2 seconds. How many are in progress at that peak?
4. Why is "the prompt tells the model not to share other users' data" a weak
   safety plan?
5. Name the three kinds of quality check from Step 5.
6. What should you say when an interviewer asks something you do not know?

## Checklist after every practice round

- I asked at least three questions before drawing.
- I wrote down at least two assumptions with numbers.
- I did at least three calculations with units, and they were right.
- I marked untrusted input and outside services on my drawing.
- I said what I did not choose, and why, at least twice.
- I named a test before launch, a live measurement and a release gate.
- I said what happens when each outside service fails.
- I kept access checks in code, not in the prompt.
- I described a staged launch with a rollback rule and a cost per unit.
- I finished on time.

## Read alongside the lab

- `labs/week_37/README.md` explains the commands and how to write your own
  answer file.
- `labs/week_37/answers/` holds a weak and a strong answer to compare.
- The [production version]({{ '/weeks/week-37/' | relative_url }}) has three
  complete worked designs and the full estimation sheet.
