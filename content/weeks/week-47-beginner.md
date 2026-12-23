---
layout: week
week: 47
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-23
estimated_hours: 9
permalink: /weeks/week-47/beginner/
title: "Decision trees, random forests and boosting, step by step"
description: Learn how a decision tree asks questions, why many trees are better than one, and how boosting learns from its own mistakes. Try them on made-up card fraud, and learn the plain-English answer to a very common interview question.
summary: A decision tree asks yes-or-no questions. A random forest asks many trees and takes the average. Boosting builds small trees one after another, each fixing what the last one got wrong. This page explains all three, and shows which one catches the most card fraud.
kicker_primary: Beginner path
kicker_secondary: Trees, forests and boosting
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-47/
---

## Before you start

Read the [Week 46 beginner page]({{ '/weeks/week-46/beginner/' | relative_url }}) first. You need the
words *feature*, *label*, *training*, *precision* and *recall*. There is no maths
here beyond simple fractions.

The [production version]({{ '/weeks/week-47/' | relative_url }}) goes deeper, and the
[Week 47 assessment]({{ '/assessments/week-47/' | relative_url }}) lets you test yourself.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this page you will be able to</p>
<ul>
<li>explain how a decision tree chooses a question;</li>
<li>say why one big tree is a bad idea;</li>
<li>explain a random forest and boosting in plain words;</li>
<li>say when you would choose each; and</li>
<li>spot a test score that is too good to be true.</li>
</ul>
</div>

## The example: card fraud

Copperline is a made-up company that handles card payments. Out of every 1,000
payments, about 9 are **fraud**: someone is using a stolen card.

A small team can check 40 payments a day. A model gives each payment a score, and
the team checks the 40 highest.

## A decision tree asks questions

You already know how a decision tree works. It is like the game where you guess an
animal by asking yes-or-no questions.

> Is the amount above £22?
> → yes: Is it online?
> → yes: Is the phone new?
> → yes: **probably fraud**

The computer chooses the questions. For each one, it tries many possibilities, and
keeps the question that separates fraud from honest payments best.

Here are ten payments. Four of them are fraud:

<figure class="lesson-figure">
{% include figures/week-47/split.svg %}
<figcaption><strong>Figure 1.</strong> The question "is it £22 or less?" gives a left group with no fraud at all. The right group is still mixed, so the tree will ask another question there.</figcaption>
</figure>

A group with only one kind of payment is called **pure**. The tree looks for the
question that makes the groups as pure as possible. Then it does the same inside each
group.

Try it:

```shell
python -m labs.week_47.demo split
```

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A question splits ten payments into two groups. Which result is best?</legend>
<label class="lesson-check-option"><input type="radio" name="w47b-q1" value="0"><span>2 frauds out of 5 on each side</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w47b-q1" value="1"><span>0 frauds out of 6 on one side, and 4 out of 4 on the other</span></label>
<label class="lesson-check-option"><input type="radio" name="w47b-q1" value="2"><span>1 fraud out of 5, and 3 out of 5</span></label>
<label class="lesson-check-option"><input type="radio" name="w47b-q1" value="3"><span>All ten payments on one side</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Both groups are pure, so the question separated the two kinds perfectly. In the first answer, the two sides look the same, so the question taught us nothing.</p>
</details>
</div>

## One big tree learns by heart

If you let a tree ask as many questions as it wants, it gets every training payment
right. That sounds good, and it is a problem. It has learned details that will never
happen again, such as "£31.40 at 3:12 pm is fraud".

This is called **overfitting**. A student who learns last year's answers by heart does
the same. They do perfectly on last year's exam, and badly on this one.

In the lab, one big tree is the *worst* model we try.

## A random forest asks many trees

Ask one person to guess the weight of a cow, and they may be far off. Ask 300 people,
and take the average, and you'll often be close. Some guess too high, and some too
low, and the mistakes cancel.

A **random forest** does this with trees. It grows several hundred, and averages
their answers.

It only works if the trees are *different*. If all 300 people copied from each other,
the average would be no better than one guess. So the forest gives each tree:

- a different random sample of the payments; and
- only a few features to choose from at each question.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why does a random forest give each tree a different sample of the data?</legend>
<label class="lesson-check-option"><input type="radio" name="w47b-q2" value="0"><span>To make each tree as good as possible</span></label>
<label class="lesson-check-option"><input type="radio" name="w47b-q2" value="1"><span>To save memory</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w47b-q2" value="2"><span>So that the trees make different mistakes, which cancel when averaged</span></label>
<label class="lesson-check-option"><input type="radio" name="w47b-q2" value="3"><span>So that each tree sees only fraud</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Each tree is a little worse for it, and the average is better. If all the trees were the same, averaging them would change nothing.</p>
</details>
</div>

## Boosting learns from its mistakes

**Boosting** also uses many trees, in a different way. The trees are small, and they are
built one after another:

1. The first small tree makes a rough guess.
2. The second looks only at what the first got wrong, and tries to fix it.
3. The third fixes what is still wrong. And so on, 200 times.

At the end, all the small corrections are added together.

<figure class="lesson-figure">
{% include figures/week-47/ensembles.svg %}
<figcaption><strong>Figure 2.</strong> At the top, the trees in a forest work separately and take an average. Below, boosting's trees wait in a queue, and each one corrects those before it.</figcaption>
</figure>

Each tree is only allowed a small correction. The size is called the **learning
rate**. Small careful steps work better than big jumps.

You have to know when to stop. After too many trees, boosting begins to "fix" things
that were only luck in the old data. That is overfitting again. A forest doesn't have
this problem: more trees just make it slower.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What does the third tree in boosting learn from?</legend>
<label class="lesson-check-option"><input type="radio" name="w47b-q3" value="0"><span>A random sample of new payments</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w47b-q3" value="1"><span>The mistakes that are left after the first two trees</span></label>
<label class="lesson-check-option"><input type="radio" name="w47b-q3" value="2"><span>The answers of a random forest</span></label>
<label class="lesson-check-option"><input type="radio" name="w47b-q3" value="3"><span>The same thing as the first tree</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Each tree works on what is still wrong. In a random forest, by contrast, no tree knows about any other.</p>
</details>
</div>

## Which one catches the most fraud?

```shell
python -m pip install -r labs/week_46/requirements.txt
python -m labs.week_47.demo compare
```

All the models learned from the same ten weeks, and were tested on three later weeks. The
team checks 40 payments a day. How much of the fraud do they find?

| Model | Fraud found, out of 100 |
| --- | ---: |
| One big tree | 58 |
| Logistic regression (from Week 46) | 69 |
| Random forest | 84 |
| Boosting, with careful settings | **87** |

Logistic regression adds up clues one at a time. Fraud here is about *combinations*:
online **and** a new phone **and** a large amount. Trees are good at "and".

In Week 46, on the tea subscription, simple logistic regression did just as well as
trees. So always try the simple model first, and see if the bigger one earns its place.

### Which would you choose?

- **Random forest:** works well with almost no settings. A good first strong model.
- **Boosting:** often a bit better, if you take time to choose its settings and to
  check them on later data.

With no tuning, the two were equal in our lab.

## A score that is too good

Fraud is rare, so people often copy the fraud rows to give the model more examples.
Suppose you copy each fraud row 20 times, *then* split the table into training and test.

Now copies of the same payment are in both parts. The model is tested on rows that it
has already seen. In the lab its score is **0.999 out of 1**, almost perfect. With
honest testing, the copies made no difference at all.

Split first. Then, if you must, copy rows in the training part only.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your friend's fraud model scores 0.999. What should you ask first?</legend>
<label class="lesson-check-option"><input type="radio" name="w47b-q4" value="0"><span>"Can you make it 1.0?"</span></label>
<label class="lesson-check-option"><input type="radio" name="w47b-q4" value="1"><span>"How many trees did you use?"</span></label>
<label class="lesson-check-option"><input type="radio" name="w47b-q4" value="2"><span>"Which computer did you use?"</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w47b-q4" value="3"><span>"Could the same payments be in both training and test?"</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> Real problems are rarely that easy. A nearly perfect score usually means that the answers leaked into the test.</p>
</details>
</div>

## When the fraud changes

Near the end of the data, criminals start a new trick. They persuade people to buy gift
cards themselves. The model has never seen this, and the share of fraud that the team
finds drops from 94 in 100 to 64 in 100.

Training again straight away doesn't help. Nobody has reported the new frauds yet, so the
new data has no answers to learn from.

So a model is never finished. Someone has to keep watching it.

## Try it yourself

```shell
python -m labs.week_47.demo data
python -m labs.week_47.demo split
python -m labs.week_47.demo averaging
python -m labs.week_47.demo weeks
```

1. In `split`, work out the share of fraud in each group yourself.
2. In `averaging`, compare the score of 1 tree with 5, 20 and 100. When does it stop
   improving much?
3. In `weeks`, find the week in which the new trick starts. How many frauds of that
   kind were there?

## Words to know

| Word | Meaning |
| --- | --- |
| Decision tree | a list of yes-or-no questions that ends in an answer |
| Pure group | a group with only one kind of row |
| Overfitting | learning the old data by heart, and doing badly on new data |
| Random forest | many different trees, averaged |
| Boosting | small trees in order, each fixing what is still wrong |
| Learning rate | how big each correction may be |

## Say it in an interview

> "Both use many decision trees. In a random forest, the trees are built separately on
> different random samples, and I average them, so their mistakes cancel out. In
> boosting, the trees are small and built one after another, and each one fixes the
> mistakes that are left. A forest is easier to use and hard to break. Boosting is often
> a bit more accurate, but I have to choose its settings with care and stop before it
> overfits. I'd try a simple model first, and compare them all on later data."

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>A tree chooses the question that makes the purest groups.</li>
<li>One big tree learns by heart and does badly on new data.</li>
<li>A random forest averages many different trees.</li>
<li>Boosting builds small trees in order, and each fixes the last.</li>
<li>Trees are good at combinations, such as online and new phone and large amount.</li>
<li>Split the data first. A nearly perfect score is usually a mistake.</li>
<li>Fraud changes, so a model needs watching.</li>
</ul>
</div>

Copperline and its numbers are made up. The methods and their sources are in the
[production version]({{ '/weeks/week-47/' | relative_url }}).
