---
layout: week
week: 43
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-22
estimated_hours: 10
permalink: /weeks/week-43/beginner/
title: "Did the new version really help? A/B tests for AI features, step by step"
description: Learn how to find out whether a new prompt or model helped the people who use it. Split users into two groups by chance, count what happens to them, check that nobody is missing, and decide with a rule you wrote down first. Try it on a made-up help assistant.
summary: To find out if a new version of an AI assistant is better, give it to half your users, chosen by chance, and compare what happens. This page explains how to split people fairly, what to count, how many people you need, and three mistakes that make a bad change look good.
kicker_primary: Beginner path
kicker_secondary: Finding out if a change helped
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-43/
---

## Before you start

You need to know what a prompt and a model are, and what an average and a
percentage are. You don't need any statistics. You should be able to run a
Python command, and you don't need an API key.

When this page feels comfortable, the
[production version]({{ '/weeks/week-43/' | relative_url }}) goes deeper. The
[Week 43 assessment]({{ '/assessments/week-43/' | relative_url }}) lets you test
yourself.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this page you will be able to</p>
<ul>
<li>explain what an A/B test is, and why the split must be left to chance;</li>
<li>choose something to count that shows people were helped;</li>
<li>say why a small test can't be trusted;</li>
<li>recognise three ways a bad change can look good; and</li>
<li>read a result such as "+2 points, between +1 and +4".</li>
</ul>
</div>

## The example: a help assistant

Pennyfield is a made-up app that small businesses use for bookkeeping. It has
an AI assistant called AskPennyfield. A person might ask it, "Why doesn't my
bank balance match?"

The team writes a new prompt that makes the assistant sound warmer. They show
the old and new answers to another AI model, which acts as a judge. The judge
prefers the new answers in 67 out of 100 cases. People give more thumbs-up too.

It sounds like good news. But the team wants to know something else: **did
people solve their problem?** An answer can be pleasant to read and leave you
stuck.

## What an A/B test is

An **A/B test** works like this:

1. Take the people who use the assistant.
2. Split them into two groups **by chance**.
3. Give one group the old version, and the other the new version, during the
   same days.
4. Count how many people in each group got the help they needed.
5. Compare.

The group with the old version is called the **control** group. The group with
the new version is called the **treatment** group.

### Why chance matters

Suppose you let people choose, and the keen users try the new version. Keen
users solve more problems anyway. The new version would look better even if it
did nothing.

When chance makes the choice, both groups get a similar mix of keen and
confused people, big and small businesses. Then, if one group does better, the
version is the likely reason.

For the same reason, don't compare this week with last week. Something else may
have changed, such as a holiday or a tax deadline.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why should chance decide who gets the new version?</legend>
<label class="lesson-check-option"><input type="radio" name="w43b-q1" value="0"><span>It makes the test finish sooner.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w43b-q1" value="1"><span>It makes the two groups similar, so a difference points to the version.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43b-q1" value="2"><span>It makes sure the new version wins.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43b-q1" value="3"><span>It means you need fewer people.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> If people choose for themselves, or you choose for them, the groups differ before the test starts. With a random split, the version is the main thing that differs.</p>
</details>
</div>

## Split people, not messages

One person may send several messages. If you split *messages* by chance, one
person sees the old version, then the new, then the old again.

<figure class="lesson-figure">
{% include figures/week-43/unit.svg %}
<figcaption><strong>Figure 1.</strong> On the left, Ada gets a different version each time. On the right, each person keeps one version for the whole test.</figcaption>
</figure>

That is confusing for Ada. It also spoils the comparison, because a bad first
answer affects how the rest of the conversation goes.

So split **people**, and make sure each person gets the same version every time
they come back. In the lab, the computer does this with a small piece of
arithmetic on the user's id. The same id always gives the same answer:

```shell
python -m labs.week_43.demo assign warm-tone u000007
```

## Choose what to count

What you count is called a **metric**. Here are three, for the warm prompt:

| What was counted | What happened | What it tells you |
| --- | --- | --- |
| The AI judge's choice | 67% prefer the new one | the answer reads well |
| Thumbs-up, out of all votes | up 13 points | people who vote like it |
| Problems solved without asking again | **down 2 points** | fewer people were helped |

"Points" means percentage points. Going from 61% to 59% is down 2 points.

The third is the one the team cares about, and it went the wrong way. The
judge never finds out what the person did next. And very few people press the
thumbs button, only 6 in 100 in this example.

So before you start, choose **one main metric** that is close to what people
came for. Write it down. If you look at ten numbers afterwards and pick the
best, you will always find something that went up.

You should also choose a few things that must not get much worse, such as
waiting time and cost. These are called **guardrails**.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your assistant helps people reset their passwords. Which main metric is best?</legend>
<label class="lesson-check-option"><input type="radio" name="w43b-q2" value="0"><span>How many messages people send to it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43b-q2" value="1"><span>How often an AI judge likes the answers.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43b-q2" value="2"><span>How many people press thumbs-up.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w43b-q2" value="3"><span>How many people manage to sign in within an hour of asking.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> People come to get back into their account, so count that. Sending many messages could mean they are stuck, and a judge or a thumb only tells you how the answer seemed.</p>
</details>
</div>

## Use enough people

Toss a coin 10 times and you may get 7 heads. That doesn't mean that the coin
is unfair. Toss it 10,000 times and get 7,000 heads, and something is going on.

A/B tests work the same way. With few people, luck can make either version look
better. To notice a change of 2 points, this team needs about 7,000 people **in
each group**. To notice a change of 1 point, they need about 28,000. Smaller
changes are much harder to see.

Work this out *before* you start:

```shell
python -m labs.week_43.demo size --effect 0.02
```

If you don't have that many people, you can test a bigger change, or run the
test for longer. You can also admit that you can't measure it and make the best
decision you can.

## Read the result

The team also tested a second prompt, called `cite-steps`. It gives numbered
steps with a link to the help page. The AI judge didn't prefer it. Here is what
happened to people:

> Problems solved: up **2.3 points**, and the real change is probably between
> **+1.1 and +3.6**.

The second part is called a **95% interval**. It is there because the test only
saw some people for some days. Read it like this:

- **All of it is above zero:** the new version helped.
- **All of it is below zero:** the new version did harm.
- **It includes zero:** you can't tell yet. This doesn't prove that the
  versions are the same.

`cite-steps` helped, so the team ships it. The warm prompt's interval was −3.2
to −0.7, all below zero, so the team drops it.

<figure class="lesson-figure">
{% include figures/week-43/results.svg %}
<figcaption><strong>Figure 2.</strong> Six tests from the lab. Look at where each bar sits compared with the solid line at zero. The judge's opinion is on the left, and it often disagrees.</figcaption>
</figure>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A test says "+0.5 points, probably between −0.7 and +1.7". What should you say?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w43b-q3" value="0"><span>"We can't tell whether it helped. If it did, the gain is small."</span></label>
<label class="lesson-check-option"><input type="radio" name="w43b-q3" value="1"><span>"It helped by half a point."</span></label>
<label class="lesson-check-option"><input type="radio" name="w43b-q3" value="2"><span>"It made no difference."</span></label>
<label class="lesson-check-option"><input type="radio" name="w43b-q3" value="3"><span>"It made things worse."</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> Zero is inside the range, and so are small gains and small losses. "No difference" goes too far. You can say that a big gain is unlikely, because the range stops at 1.7.</p>
</details>
</div>

## Three ways a bad change can look good

### 1. People go missing

The team tests a version that reads the customer's whole history. Problems
solved go from 62% to 70%. It is the biggest win ever.

Then someone counts the people. The groups should be about equal, and the new
one is about 600 people short.

<figure class="lesson-figure">
{% include figures/week-43/missing-users.svg %}
<figcaption><strong>Figure 3.</strong> The new version was slow. When an answer took too long, nothing was saved, so the worst cases disappeared from the results.</figcaption>
</figure>

When everyone was counted, the new version was **worse** by about 2 points.

So always count the people in each group first. If the numbers don't match
your plan, stop and find out why.

```shell
python -m labs.week_43.demo run long-context --logged
python -m labs.week_43.demo run long-context
```

### 2. You stop too soon

Another test looks great on day 2: up almost 5 points. By day 14 it is up less
than 1 point, which could easily be luck.

Results jump around at the start, when few people have been counted. If you
check every day and stop at the first good day, luck will fool you often. In
the lab, that habit announces a false win about **22 times in 100**. Looking
once at the end does so about 5 times in 100.

Choose the end date before you start, and wait for it. You should still stop
early if people are being harmed.

### 3. You look in too many places

If you break the results into 12 kinds of customer, one of them will often look
special by luck. In the lab this happens about half the time, *even when both
groups get exactly the same version*. Treat a surprise like that as an idea for
another test.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>On day 3 of a 14-day test, the new version is well ahead. What should you do?</legend>
<label class="lesson-check-option"><input type="radio" name="w43b-q4" value="0"><span>Stop and give it to everyone.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43b-q4" value="1"><span>Stop and test something else.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w43b-q4" value="2"><span>Keep going to day 14, unless people are being harmed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43b-q4" value="3"><span>Move more people into the new group.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Early results swing a lot. Stopping on a lucky day is one of the most common ways to ship something that doesn't work.</p>
</details>
</div>

## When cheaper is the goal

Sometimes you don't want a better version. You want a cheaper one that is
**good enough**. Then the question changes to "How much worse could it be?"

Decide first how much loss you would accept, for example 2 points. The team
tested a smaller model that costs less than half as much. The result was
probably between −1.8 and +0.2. Even the worst end is better than −2, so they
accept it.

"We didn't find a difference" isn't enough here. A tiny test never finds a
difference.

## Try it yourself

```shell
python -m labs.week_43.demo plans
python -m labs.week_43.demo compare
python -m labs.week_43.demo run warm-tone
python -m labs.week_43.demo run cite-steps
python -m labs.week_43.demo days new-greeting
```

1. In `compare`, find a test where the judge and the real result disagree.
2. In `run warm-tone`, find the number of people in each group. Are they close?
3. In `days new-greeting`, on which days is `p_value` below 0.05? What happened
   by day 14? A small p-value means the result would be surprising if nothing
   had changed.
4. Look at the last line of `run`. The lab made up these people, so it knows
   the true answer. In real life you never see this line.

## Words to know

| Word | Meaning |
| --- | --- |
| A/B test | giving two versions to two random groups and comparing |
| Control | the group with the old version |
| Treatment | the group with the new version |
| Metric | the thing you count |
| Guardrail | something that must not get much worse |
| 95% interval | the likely range for the real change |
| Sample ratio mismatch | the groups aren't the sizes you planned, so people are missing |
| Holdback | a small group kept on the old version after you ship |

## Say it in an interview

> "I'd give the new version to a random half of our users and keep each person on
> one version. Before starting, I'd write down one thing to count, such as
> problems solved without asking again, and work out how many people we need.
> At the end, I'd first check that nobody is missing from either group. Then I'd
> look at the difference and its likely range. If the whole range is above zero,
> and speed and cost are fine, I'd ship it. I wouldn't rely on thumbs-up or an AI
> judge, because they tell me whether the answer was liked, not whether it
> helped."

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>An A/B test gives two versions to two random groups at the same time.</li>
<li>Split people, and keep each person on one version.</li>
<li>Count something close to what people came for. Being liked isn't the same as helping.</li>
<li>Small changes need a lot of people.</li>
<li>Check that nobody is missing before you read the result.</li>
<li>Choose the end date first, and wait for it.</li>
<li>If the range includes zero, you don't know yet.</li>
</ul>
</div>

Pennyfield and all its numbers are made up. For the methods and their sources,
see the [production version]({{ '/weeks/week-43/' | relative_url }}).
