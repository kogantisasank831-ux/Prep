---
layout: week
week: 46
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-23
estimated_hours: 10
permalink: /weeks/week-46/beginner/
title: "Your first churn model, step by step"
description: Learn how a machine learning model predicts which customers will leave. Build one row per customer, avoid clues from the future, split the data by time, understand precision and recall with small numbers, and decide who to call.
summary: A churn model gives each customer a score for how likely they are to leave. This page builds one slowly, explains the words interviewers use, and shows the mistake that makes a bad model look brilliant.
kicker_primary: Beginner path
kicker_secondary: Predicting which customers will leave
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-46/
---

## Before you start

You need to be able to run a Python command, and to know what an average and a
percentage are. You don't need any machine learning.

When this page feels comfortable, the [production version]({{ '/weeks/week-46/' | relative_url }}) goes
deeper. The [Week 46 assessment]({{ '/assessments/week-46/' | relative_url }}) lets you test yourself.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this page you will be able to</p>
<ul>
<li>explain what a model, a feature and a label are;</li>
<li>say why a model must not see the future;</li>
<li>explain why we test on later data;</li>
<li>work out precision and recall by hand; and</li>
<li>say why 97% accuracy can be useless.</li>
</ul>
</div>

## The example: a tea subscription

Kettleby is a made-up company that posts tea to customers every week. About 3 in
every 100 customers leave each month. When a customer leaves, this is called
**churn**.

A small team can phone 200 customers a month to ask if everything is all right.
They have thousands of customers. **Who should they call?**

Today they call the people who haven't opened the app for the longest time. That
is a simple rule. We want to see if a model can do better.

## What a model does

A **model** finds patterns in past examples, and uses them on new ones.

We give it a table. Each row is one customer on one day:

| Customer | Visits in 28 days | Boxes skipped | Late parcels | Left in the next 30 days? |
| --- | ---: | ---: | ---: | --- |
| Asha | 14 | 0 | 0 | no |
| Ben | 1 | 2 | 1 | yes |
| Chen | 3 | 0 | 0 | no |

- The columns in the middle are **features**: things we know about the customer.
- The last column is the **label**: the answer we want to predict.

The model looks at thousands of old rows, for which we know the label. It learns
that few visits, skipped boxes and late parcels often come before someone
leaves. Then we give it today's customers, without the label, and it gives each
one a **score** between 0 and 1. A higher score means a higher risk.

The model in this lab is called **logistic regression**. It gives each feature a
weight, adds everything up, and turns the total into a number between 0 and 1.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>In the table above, which column is the label?</legend>
<label class="lesson-check-option"><input type="radio" name="w46b-q1" value="0"><span>Visits in 28 days</span></label>
<label class="lesson-check-option"><input type="radio" name="w46b-q1" value="1"><span>Late parcels</span></label>
<label class="lesson-check-option"><input type="radio" name="w46b-q1" value="2"><span>Customer</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w46b-q1" value="3"><span>Left in the next 30 days?</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> The label is what we want to predict. The model learns from old rows where we already know it.</p>
</details>
</div>

## The model must not see the future

This is the most important idea on the page.

Imagine that today is day 210. We want to know who will leave between day 211 and
day 240. We may use everything up to day 210. We may not use anything after it,
because on day 210 it hasn't happened yet.

<figure class="lesson-figure">
{% include figures/week-46/timeline.svg %}
<figcaption><strong>Figure 1.</strong> Everything on the left may be used as a feature. The right side is only for the label.</figcaption>
</figure>

It sounds obvious, but it goes wrong easily, because we build the table *later*,
when we can see everything. Here is how it happened at Kettleby:

1. When someone closes their account, the computer switches off their marketing
   emails.
2. Months later, a data scientist builds the table, and adds a column "gets
   marketing emails?"
3. Almost everyone who left has "no" in that column.
4. The model learns "no emails means leaving", and gets a wonderful score.
5. On the real day, people who are about to leave *still get emails*. The clue is
   gone, and the model does badly.

This is called **data leakage**. The answer leaked into the features.

It is like practising for an exam with the answers printed at the bottom of the
page. You score 100% at home, and then you sit the real exam.

<figure class="lesson-figure">
{% include figures/week-46/leaks.svg %}
<figcaption><strong>Figure 2.</strong> Look at the second row. The model seemed to score 0.238. In real use it scored 0.064, which is worse than an honest model.</figcaption>
</figure>

So ask of every column: **did we know this on that day?**

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You want to predict today whether a parcel will arrive late. Which feature is leakage?</legend>
<label class="lesson-check-option"><input type="radio" name="w46b-q2" value="0"><span>The distance to the customer</span></label>
<label class="lesson-check-option"><input type="radio" name="w46b-q2" value="1"><span>The weather forecast for tomorrow, published today</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w46b-q2" value="2"><span>The time at which the parcel was signed for</span></label>
<label class="lesson-check-option"><input type="radio" name="w46b-q2" value="3"><span>The courier's name</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The parcel is signed for after it arrives, so you can't know it today. A forecast published today is fine, because you have it when you predict.</p>
</details>
</div>

## Practise on the past, test on the future

If you test a model on the same rows that it learned from, it can do well by
remembering them. So keep some rows back.

We split by time, because the model will be used on days that come after its
training:

<figure class="lesson-figure">
{% include figures/week-46/split.svg %}
<figcaption><strong>Figure 3.</strong> The model learns from the early days. We make our choices on the middle days. We use the last days once, as a final exam.</figcaption>
</figure>

| Part | What it is for | Like |
| --- | --- | --- |
| Training | the model learns | doing homework |
| Validation | you compare ideas | a practice exam |
| Test | one final check | the real exam |

If you look at the test part many times and keep changing things, it becomes
another practice exam.

## Why 97% accuracy can be useless

**Accuracy** is the share of answers that are right. Suppose that a "model" says
"nobody will leave" for everyone. Only 3 in 100 customers leave, so it is right 97
times in 100. It has 97% accuracy, and helps nobody.

When the thing you look for is rare, use two other numbers.

Suppose the team calls **10 people**. **4** of them really were about to leave.
In the whole company, **16** people were about to leave.

- **Precision** = 4 of the 10 people called = **40%**. *When we call, how often
  are we right?*
- **Recall** = 4 of the 16 people leaving = **25%**. *How many of the leavers did
  we find?*

If you call more people, recall goes up, because you find more leavers. Precision
usually goes down, because you also call more people who were happy.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A model flags 20 payments as fraud. 5 of them really are. There were 10 frauds in total. What are precision and recall?</legend>
<label class="lesson-check-option"><input type="radio" name="w46b-q3" value="0"><span>Precision 50%, recall 25%</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w46b-q3" value="1"><span>Precision 25%, recall 50%</span></label>
<label class="lesson-check-option"><input type="radio" name="w46b-q3" value="2"><span>Precision 25%, recall 25%</span></label>
<label class="lesson-check-option"><input type="radio" name="w46b-q3" value="3"><span>Precision 5%, recall 10%</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Precision is 5 of the 20 flagged, or 25%. Recall is 5 of the 10 frauds, or 50%. Precision starts from what you flagged, and recall starts from what was there.</p>
</details>
</div>

## How well did it do?

```shell
python -m pip install -r labs/week_46/requirements.txt
python -m labs.week_46.demo compare
```

Over three months the team can make 600 calls. Out of every 100 calls, how many
reach someone who is about to leave?

| Way of choosing | Out of 100 calls |
| --- | ---: |
| At random | 3 |
| Today's rule: longest without a visit | 11 |
| The model | **16** |

The model is better than the rule, and more than five times better than choosing
at random. It is still wrong 84 times in 100. That's normal for rare events, and
a call to a happy customer does little harm.

Always compare with **what people do today**. Without it, "16 out of 100" sounds
like a failure.

## Who should we call?

The team worked out that:

- a call costs £6;
- a call saves 1 in 5 of the people who were going to leave; and
- each saved customer is worth £300.

If someone has a 10% chance of leaving, a call is worth
10% × 1/5 × £300 = £6 on average. That is exactly what it costs. So call people
whose risk is **above 10%**. This line is called the **threshold**.

A different company with different costs would have a different line. Many
programs use 50% unless you change it. In this lab nobody has a risk above 50%, so
the team would call no one at all.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Calls become cheaper, at £3 each. What happens to the threshold?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w46b-q4" value="0"><span>It goes down, so the team calls more people</span></label>
<label class="lesson-check-option"><input type="radio" name="w46b-q4" value="1"><span>It goes up, so the team calls fewer people</span></label>
<label class="lesson-check-option"><input type="radio" name="w46b-q4" value="2"><span>It stays at 10%</span></label>
<label class="lesson-check-option"><input type="radio" name="w46b-q4" value="3"><span>It becomes 50%</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> A cheaper call is worth making for a smaller risk. At £3, the line falls to 5%.</p>
</details>
</div>

## Try it yourself

```shell
python -m labs.week_46.demo tables
python -m labs.week_46.demo leaks
python -m labs.week_46.demo policies
python -m labs.week_46.demo policies --call-cost 3
```

1. In `tables`, find the month in which most people left.
2. In `leaks`, find the mistake with the best-looking score. What happened to it
   "after launch"?
3. In `policies`, which way of choosing earns the most?
4. Change the call cost to 12. Is the project still worth doing?

## Words to know

| Word | Meaning |
| --- | --- |
| Model | finds patterns in old examples and uses them on new ones |
| Feature | something you know when you predict |
| Label | the answer you want to predict |
| Churn | customers leaving |
| Data leakage | a feature that contains the future or the answer |
| Baseline | the simple method that you must beat |
| Precision | how many of the flagged ones were right |
| Recall | how many of the real ones you found |
| Threshold | the score above which you act |

## Say it in an interview

> "I'd take each active customer on the first of the month, and predict whether
> they leave in the next 30 days. I'd use only information from before that day,
> because a feature from the future makes the model look good and then fail. I'd
> train on earlier months and test on later ones. I wouldn't use accuracy,
> because only 3% of customers leave. I'd look at precision: out of the 200
> people we call, how many were really leaving? And I'd compare it with the way
> the team chooses today."

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>A model learns from old rows with known answers, and scores new rows.</li>
<li>For every feature, ask: did we know this on that day?</li>
<li>A score that looks too good is often a leak.</li>
<li>Train on earlier days, choose on later ones, and keep the last days for one final test.</li>
<li>For rare events, use precision and recall instead of accuracy.</li>
<li>Compare with what people do today.</li>
<li>Costs decide the threshold.</li>
</ul>
</div>

Next, [Week 47]({{ '/weeks/week-47/beginner/' | relative_url }}) explains decision trees, random forests
and boosting. Kettleby and its numbers are made up. The methods and their sources
are in the [production version]({{ '/weeks/week-46/' | relative_url }}).
