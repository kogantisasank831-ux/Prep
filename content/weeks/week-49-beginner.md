---
layout: week
week: 49
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-23
estimated_hours: 8
permalink: /weeks/week-49/beginner/
title: "Case studies and puzzles, step by step"
description: Learn in plain words how to answer interview questions that have no single right answer, such as why sales fell or how many flights leave a city, and how to solve common probability questions and puzzles.
summary: Some interview questions come with no code and no data. This page shows a simple way to work through each kind, one small step at a time, and tells you which kinds deserve most of your time.
kicker_primary: Beginner path
kicker_secondary: Case studies and puzzles
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-49/
---

## Before you start

You need percentages and simple fractions. Nothing else.

The [production version]({{ '/weeks/week-49/' | relative_url }}) goes deeper. The
[Week 49 assessment]({{ '/assessments/week-49/' | relative_url }}) lets you test yourself.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this page you will be able to</p>
<ul>
<li>say what a case study, an estimate and a puzzle are;</li>
<li>look for the reason a number fell, in a sensible order;</li>
<li>see why an average can fall when nobody got worse;</li>
<li>make a rough estimate and check it;</li>
<li>solve a "what is the chance" question by counting; and</li>
<li>stay calm with a puzzle you have never seen.</li>
</ul>
</div>

## Four kinds of question

| Kind | Example | How often for data scientists |
| --- | --- | --- |
| Case study | "Orders fell this week. Why?" | often |
| Probability | "Two dice. What is the chance of…?" | sometimes |
| Estimate | "How many flights leave Bengaluru each day?" | at some companies |
| Logic puzzle | "25 horses, 5 lanes…" | rarely |

So spend most of your time on case studies. If you want to be an AI engineer or a forward
deployed engineer, you can skip the puzzles.

The interviewer isn't waiting for one correct answer. They want to hear **how you think**.
So talk while you work.

## Case study: why did orders fall?

Tokrigo is a made-up app that delivers groceries. Your interviewer says:

> "Orders fell 15% this week. What happened?"

It is tempting to guess: "Maybe a rival?" Don't. A doctor who guesses the illness as you
walk in is a bad doctor. Ask questions first, in this order:

<figure class="lesson-figure">
{% include figures/week-49/diagnose.svg %}
<figcaption><strong>Figure 1.</strong> Six questions, from the quickest to the slowest. Any of them can give you the answer.</figcaption>
</figure>

**1. Is it real?** Maybe the orders are fine, and the counter is broken. Look at a second
source, such as the money received.

**2. Compared with what?** If last week was Diwali, then this week will look bad beside
it. Compare with a normal week too.

**3. Which part changed?** Orders come from two things:

> orders = visits × share of visits that end in an order

Did fewer people come? Or did the same number come, and fewer buy?

**4. Who changed?** Look at cities, phones, and new or old customers.

**5. At which step?** People visit, fill a cart, go to checkout, and pay. Where do
they stop?

**6. What else happened?** Now ask about new versions, prices and rivals.

### Try it

```shell
python -m labs.week_49.demo case case-1
python -m labs.week_49.demo look case-1 platform
python -m labs.week_49.demo funnel case-1 --platform android
```

You will find that:

- the number of visits hardly changed;
- orders fell on Android by 25%, and didn't fall on iPhones; and
- people on Android got to the payment step as usual, and then failed to pay.

A new Android version came out on Wednesday. So a good answer is:

> "Payments on Android are probably broken since the new version. I'd check it against
> people who still have the old version, and stop the update until it is fixed."

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Orders fell on Android, and not on iPhones. A rival also opened in Mumbai this week. Is the rival a good explanation?</legend>
<label class="lesson-check-option"><input type="radio" name="w49b-q1" value="0"><span>Yes, because rivals always take orders</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w49b-q1" value="1"><span>No, because a rival would take customers with both kinds of phone</span></label>
<label class="lesson-check-option"><input type="radio" name="w49b-q1" value="2"><span>Yes, because it happened in the same week</span></label>
<label class="lesson-check-option"><input type="radio" name="w49b-q1" value="3"><span>There is no way to tell</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A good reason has to fit the facts. A rival in Mumbai can't explain a fall that is only on Android, and in every city.</p>
</details>
</div>

## An average can fall when nobody got worse

This one surprises people. Last week, 22.5% of visits ended in an order. This week, 18.6%
did. Did the shop get worse?

<figure class="lesson-figure">
{% include figures/week-49/mix.svg %}
<figcaption><strong>Figure 2.</strong> Old customers buy as often as before. So do new ones. There are just many more new ones.</figcaption>
</figure>

Think of a class. The average height is 160 cm. Then ten small children join. The average
falls, and nobody shrank.

Here, a cricket sponsorship brought many new visitors. New visitors usually just look around. So
the *average* went down, while total orders went **up**.

When an average changes, always ask: **is it the same mix of people?**

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A school's average mark fell. The marks in every class stayed the same. What could have happened?</legend>
<label class="lesson-check-option"><input type="radio" name="w49b-q2" value="0"><span>The teachers got worse</span></label>
<label class="lesson-check-option"><input type="radio" name="w49b-q2" value="1"><span>Somebody made a mistake</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w49b-q2" value="2"><span>More pupils joined the class that has lower marks</span></label>
<label class="lesson-check-option"><input type="radio" name="w49b-q2" value="3"><span>The exam was harder for everyone</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> If every class kept its average, only the number of pupils in each class can move the total. This is a change of mix.</p>
</details>
</div>

## Is a discount worth it?

Tokrigo sends a ₹100 coupon to 10,000 people who stopped ordering. 1,200 of them order.
Success?

Ask one question: **how many would have ordered anyway?**

<figure class="lesson-figure">
{% include figures/week-49/coupon.svg %}
<figcaption><strong>Figure 3.</strong> Most of the people who used the coupon would have ordered without it.</figcaption>
</figure>

Suppose it is 800. Then the coupon brought only 400 extra orders, and you paid ₹100 for all
1,200. In the lab, the coupon loses ₹84,000, unless the 400 extra people come back
and order again.

```shell
python -m labs.week_49.demo coupon
```

Whenever someone says "our idea brought in X", compare it with **doing nothing**.

## Estimates: rough is fine

> "How many flights take off from Bengaluru in a day?"

You aren't meant to know. Break it into things that you can guess:

1. About 40 million passengers a year.
2. Divide by 365: about 110,000 a day.
3. About 150 people on a flight: about 730 flights.
4. Half of them are landings: about **365 take-offs**.

The airport's own figures give 385. Being this close takes some luck. Being within two
times is good.

Then check it in a *different* way. Two runways, about 20 take-offs and landings an hour
on each, for 18 hours, gives 720. Half of that is 360. The two ways agree, so you can feel
fairly sure.

<figure class="lesson-figure">
{% include figures/week-49/estimate.svg %}
<figcaption><strong>Figure 4.</strong> Two different ways give nearly the same number, and the true one is close to both.</figcaption>
</figure>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What should you do first when you are asked for an estimate?</legend>
<label class="lesson-check-option"><input type="radio" name="w49b-q3" value="0"><span>Say a number quickly</span></label>
<label class="lesson-check-option"><input type="radio" name="w49b-q3" value="1"><span>Say that you don't know</span></label>
<label class="lesson-check-option"><input type="radio" name="w49b-q3" value="2"><span>Ask for a calculator</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w49b-q3" value="3"><span>Ask what exactly is being counted</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> "Flights" could mean take-offs, or take-offs and landings. Getting that wrong doubles your answer, which is worse than a poor guess for one part.</p>
</details>
</div>

## Chance questions: imagine a crowd

> There are ten coins. Nine are normal. One has heads on *both* sides. You take one
> without looking, and flip it three times. You get three heads. Is it the odd coin?

Imagine doing this 80 times:

<figure class="lesson-figure">
{% include figures/week-49/coins.svg %}
<figcaption><strong>Figure 5.</strong> Counting is easier than using a formula.</figcaption>
</figure>

- 8 times, you took the odd coin. It shows three heads every time: **8**.
- 72 times, you took a normal coin. Three heads happens one time in eight: **9**.

So three heads happened 17 times, and 8 of them were the odd coin. The chance is 8 out
of 17, a bit less than half.

You can use this trick for most "given that…" questions. Choose a handy number of tries,
and count.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>In 100 emails, 20 are spam. A filter catches 15 of the 20, and wrongly catches 5 good ones. An email was caught. What is the chance that it is spam?</legend>
<label class="lesson-check-option"><input type="radio" name="w49b-q4" value="0"><span>15 out of 100</span></label>
<label class="lesson-check-option"><input type="radio" name="w49b-q4" value="1"><span>20 out of 100</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w49b-q4" value="2"><span>15 out of 20</span></label>
<label class="lesson-check-option"><input type="radio" name="w49b-q4" value="3"><span>5 out of 20</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The filter caught 15 + 5 = 20 emails, and 15 of those are spam. That is 75%. Only the caught ones matter.</p>
</details>
</div>

## Puzzles: start small

> You have 9 balls. One is slightly heavier. You have a balance with two sides. How many
> weighings do you need?

Start with 3 balls. Put one on each side. If one side goes down, that is the heavy ball. If
they are level, it is the third. So 3 balls need **1** weighing.

Now 9 balls. Make three groups of 3, and weigh two of the groups. You now know which *group* has the heavy
ball, and you already know how to do 3. So 9 balls need **2**.

That is the whole trick: **solve a small one, then build on it.**

If you're stuck:

- say the rules again in your own words;
- try a smaller version;
- say what you've ruled out; and
- ask for a hint. It is allowed.

If you already know the answer, say so. It is honest, and the interviewer can give you
another one.

## A practice plan

1. **Days 1–3:** the four lab cases. Say your guess aloud before each command.
2. **Day 4:** three estimates, two ways each.
3. **Days 5–6:** the chance questions in the lab.
4. **Day 7:** a mock round with a timer.

```shell
python -m labs.week_49.demo drill --seed 1
python -m labs.week_49.demo drill --seed 1 --answers
```

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Case studies are common for data scientists. Logic puzzles are rare.</li>
<li>Don't guess a cause. Ask: is it real, compared with what, which part, who, which step, what else happened.</li>
<li>An average can fall because the mix of people changed.</li>
<li>Compare every discount with doing nothing.</li>
<li>For an estimate, break it into small guesses, then check it a second way.</li>
<li>For chances, imagine a crowd and count.</li>
<li>For puzzles, solve a tiny version first.</li>
<li>Think aloud, and finish with an answer.</li>
</ul>
</div>
