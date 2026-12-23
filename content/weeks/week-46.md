---
layout: week
week: 46
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-23
estimated_hours: 12
permalink: /weeks/week-46/
title: "Machine learning interviews, part 1: a churn model from start to finish"
description: Build the churn model that data scientist interviews ask about. Turn event logs into point-in-time features, catch four kinds of data leakage, choose metrics for a rare outcome, check probabilities, set a threshold from money, and explain every decision.
summary: Most weak machine learning answers fail before the algorithm. The label is vague, a feature knows the future, or the metric has nothing to do with the decision. This week you build one churn model properly, make each classic mistake on purpose, and measure what it costs.
kicker_primary: Machine learning interviews, part 1
kicker_secondary: Framing, leakage, metrics and decisions
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-46/beginner/
---

## The model that was too good

Kettleby is a fictional company that posts a box of tea to subscribers every
week. It loses about 3% of them a month. The retention team can phone 200
people a month, and wants to know which 200.

A data scientist builds a model in a week. Its score is more than twice as good
as anything the company has had. It goes live, and the team's calls get *worse*
than the honest model they could have built.

Nothing was wrong with the algorithm. One column, `email_opt_in`, was the
problem. When an account closes, Kettleby's system switches off marketing
email, and writes the change over the old value. In the training data, almost
everyone who left had email turned off. On the day the model has to predict,
nobody has left yet, so the clue isn't there.

This is **data leakage**: training on something you won't have when you predict.
It is a regular topic in data scientist interviews, and a common way for a good
notebook to become a bad product. A 2023 review
found published papers with leakage in 17 scientific fields, affecting at
least 294 papers.

<figure class="lesson-figure">
{% include figures/week-46/leaks.svg %}
<figcaption><strong>Figure 1.</strong> Four mistakes from this week's lab. The red dot is the score you would report. The green dot is what the same model achieves once it is live. Three of the mistakes end up below the honest model.</figcaption>
</figure>

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>turn "predict churn" into a unit, a snapshot, a label and an action;</li>
<li>build features from event logs that use only what was known on the day, in pandas and in SQL;</li>
<li>find and explain four kinds of leakage, and say which ones matter most;</li>
<li>split data by time, and leave room for labels to arrive;</li>
<li>choose metrics for a rare outcome, and explain them without formulas;</li>
<li>check whether a probability means what it says;</li>
<li>set a threshold from costs, not from habit; and</li>
<li>tell the whole story in two minutes.</li>
</ul>
</div>

## Where this fits in your interviews

Data scientist loops differ, but guides from 2026 describe similar rounds: SQL,
statistics and experiments, a machine learning round, a product case, and
sometimes a take-home task. The machine learning round is less about deriving
formulas than it used to be. It asks whether you can be trusted with a model:
how you framed it, how you know it works, and what you did when it didn't.

This week covers the parts that are the same for every algorithm. The model is
plain logistic regression, on purpose.
[Week 47]({{ '/weeks/week-47/' | relative_url }}) keeps the same discipline and compares trees, random
forests and gradient boosting on fraud. If you are preparing for agent or
forward deployed roles as well, this is still useful: evaluation sets, leakage
and thresholds work the same way for an LLM classifier.

You need basic Python. If "precision" and "recall" are new, start with the
[beginner version]({{ '/weeks/week-46/beginner/' | relative_url }}). The
[Week 46 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_46)
runs offline on invented customers. Keep the
[machine learning cheat sheet]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})
open for revision, and use the
[Week 46 assessment]({{ '/assessments/week-46/' | relative_url }}) to test yourself.

```shell
python -m pip install -r labs/week_46/requirements.txt
python -m labs.week_46.demo tables
```

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hours 1–2 | Framing | a one-paragraph definition of churn, with dates |
| Hours 3–4 | Point-in-time features | the ticket feature in pandas and in SQL |
| Hours 5–6 | Leakage | the four results, in your own words |
| Hour 7 | Splits and baselines | a drawing of your split |
| Hours 8–9 | Metrics and calibration | each metric in one plain sentence |
| Hour 10 | Threshold and money | a break-even calculation |
| Hour 11 | Errors | the segment where the model is wrong, and why |
| Hour 12 | The story | a two-minute recording of your answer |

## Frame the problem before the model

"Predict churn" isn't a task yet. Ask these questions, out loud, in the first
five minutes of any case interview:

| Question | Kettleby's answer |
| --- | --- |
| Who acts on the prediction? | the retention team, with one phone call |
| How often? | on one day a month, which we call the **snapshot** |
| What is one row? | one active customer on one snapshot day |
| What are we predicting? | whether the account closes in the next 30 days |
| What may we use? | anything recorded up to and including the snapshot day |
| What limits the action? | 200 calls a month, at £6 each |
| What happens today? | they call whoever has gone longest without opening the app |

The last row is your **baseline**. A model has to beat what people already do.
Beating a coin toss is not enough.

Pay attention to the label. "Closed the account" is clear. If Kettleby let
people skip boxes forever, you would have to decide how many skipped weeks
count as leaving, and someone would disagree. Agree on it early, because every
number depends on it.

<figure class="lesson-figure">
{% include figures/week-46/timeline.svg %}
<figcaption><strong>Figure 2.</strong> One row of the table. Everything to the left of the snapshot may become a feature. Everything to the right may only become the label.</figcaption>
</figure>

One customer appears once for each month that they are active. The lab has 12
snapshots and about 64,000 rows from 9,000 customers.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your row is one customer on 1 March, and the label is "closed the account in March". Which feature is safe?</legend>
<label class="lesson-check-option"><input type="radio" name="w46-q1" value="0"><span>Number of support tickets in March</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q1" value="1"><span>Whether the customer's status is "closed" in today's customer table</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w46-q1" value="2"><span>Number of boxes skipped in February</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q1" value="3"><span>Refund issued when the account closed</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> February is over by 1 March, so the count is known. The other three are created during or after the period that you are trying to predict.</p>
</details>
</div>

## Build features as they were on the day

Event logs are safe to work with, because every row has a date. Compare the two
versions of this query. This is a common SQL question for data scientists, and
one line decides whether it leaks:

```sql
SELECT s.customer_id,
       s.snapshot,
       COUNT(t.day) AS tickets_28d
FROM snapshots AS s
LEFT JOIN tickets AS t
       ON t.customer_id = s.customer_id
      AND t.day >  s.snapshot - 28
      AND t.day <= s.snapshot          -- the line that prevents leakage
GROUP BY s.customer_id, s.snapshot
```

Two details earn marks. It is a `LEFT JOIN`, so that customers with no tickets
stay in the table with a count of 0. And the date conditions are in the `ON`
clause. In a `WHERE` clause they would remove those customers again.

The lab builds the same feature in pandas, and a test checks that both agree.

Tables that hold only the *current* value are more dangerous: plan, address,
status, email preference. The old value is gone. Ask for a history table, or
take a copy on each snapshot day from now on. If neither exists, leave the
column out.

### Missing values carry information

`days_since_visit` is empty for people who have never opened the app. That
isn't an error, so the pipeline fills in the median *and* adds a column that says
"this was missing". The model can then treat those people differently.

### Keep learned steps inside the pipeline

Filling in a median, scaling and encoding all *learn* from data. Put them in
a scikit-learn `Pipeline`, and they will be fitted on training rows only:

```python
numeric = Pipeline([
    ("fill", SimpleImputer(strategy="median", add_indicator=True)),
    ("scale", StandardScaler()),
])
model = Pipeline([
    ("columns", ColumnTransformer([
        ("numeric", numeric, NUMERIC),
        ("category", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])),
    ("model", LogisticRegression(max_iter=1000)),
])
```

The whole object is what you save and deploy, so the live system prepares data
in exactly the way training did.

## Four leaks, measured

Interviewers often ask "How would you detect leakage?" You will answer better
if you have seen it happen. The lab makes each mistake, records the score, and
then runs *the same fitted model* on honest later data.

```shell
python -m labs.week_46.demo leaks
```

| Mistake | Score reported | Score live | Honest model |
| --- | ---: | ---: | ---: |
| Tickets counted from the label period too | 0.210 | 0.091 | 0.106 |
| A column overwritten when accounts close | 0.238 | 0.064 | 0.106 |
| Postcode churn rates that include validation labels | 0.124 | 0.086 | 0.106 |
| Scaling and filling before the split | 0.106 | 0.106 | 0.106 |

The score is average precision, explained below. A random order scores 0.031.

**A feature from the future.** People who are about to leave write in to
cancel. Count tickets up to the end of the label period, and you count those
messages. The same thing happens with refunds, exit surveys and "reason for
leaving".

**A column that changed later.** This one is harder to see, because the name
sounds harmless and nothing in the table has a date.

**Labels inside a feature.** The lab has 400 postcode areas, some with bad
couriers. Replacing each area with its churn rate is called **target
encoding**, and it is a useful method. But if you compute the rates from all
rows, the validation rows' own answers are in their features. Compute them from
training rows, and for the training rows themselves, from *other folds*.
scikit-learn's `TargetEncoder` does the second part for you. In this lab,
even the careful version doesn't improve the model, so it is left out.

**Scaling before the split.** Every course warns about this one, and it should
go inside the pipeline. But look at the last row: here it changes nothing that
you can measure. Medians and averages hardly move when you add a few rows. If
an interviewer asks what matters most, say that leaks involving the *label* or
the *future* cause far more damage than a scaler.

Why are leaky models worse than honest ones after launch? The model leaned on
the leak, and paid less attention to the real signals. When the leak goes, so
does most of what it learned.

### How to find a leak

1. **Be suspicious of good news.** A sudden jump in score is a reason to look
   for a bug first.
2. **Score each feature alone.** `demo audit` does this. `email_opt_in` has a
   ROC AUC of 0.504 when taken from the snapshot day, which is no better than
   chance, and 0.827 when taken from today's table. No single honest feature
   should be your best model.
3. **Ask of every column: when was this written, and can it change?** Ask the
   person who owns the table.
4. **Delete the future and rebuild.** Remove all events after the snapshot, and
   build the features again. If anything changes, it leaked. The lab has this as
   a test, and it is the best one to describe in an interview.
5. **Compare with live.** Log the features at prediction time, and check
   them later against the training table.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which finding is the strongest sign of leakage?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w46-q2" value="0"><span>One feature alone separates leavers from stayers better than your whole previous model did</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q2" value="1"><span>The model scores a little lower on validation data than on training data</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q2" value="2"><span>Two features are strongly correlated with each other</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q2" value="3"><span>10% of a column is missing</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> A single feature that good usually contains the answer. A small drop on new data is normal, correlated features are common, and missing values need care but aren't evidence of leakage.</p>
</details>
</div>

## Split by time, and wait for the labels

The model will be trained on the past and used on the future, so test it that
way.

<figure class="lesson-figure">
{% include figures/week-46/split.svg %}
<figcaption><strong>Figure 3.</strong> Training, validation and test periods. A label takes 30 days to become known, so training snapshots must end at least 30 days before validation starts.</figcaption>
</figure>

- **Training** (days 60 to 240): the model learns here.
- **Validation** (days 270 to 330): you compare features, settings and
  thresholds here.
- **Test** (days 360 and 390): you look once, at the end. If you go back and
  change something after looking, it has become another validation set.

The gap matters. On day 270 you don't yet know who left after day 250. Train on
that label and you have used information that nobody had.

### What about a random split?

With a random split, 95% of the validation customers also have rows in
training. That *could* let a model memorise people. In this lab the harm is
small: ROC AUC is 0.770 with a random split and 0.756 with a split by time.
Logistic regression on a few counts can't memorise a customer, and churn
changes slowly.

Say that in an interview, then add the other half. With a flexible model, with
customer-level features, or when the world is changing, the gap can be large,
and you can't know how large until you try both. So the split that matches real
use is the default.

| Situation | Split |
| --- | --- |
| You predict the future | by time, with a gap for the labels |
| Many rows per person, and you will meet new people | by person (`GroupKFold`) |
| Independent rows, nothing changes over time | random, stratified by class |
| Little data, and time matters | several time splits, each later than the last |

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Labels take 30 days to arrive. Your validation period starts on 1 June. What is the latest training snapshot you can use?</legend>
<label class="lesson-check-option"><input type="radio" name="w46-q3" value="0"><span>31 May</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q3" value="1"><span>15 May</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w46-q3" value="2"><span>2 May</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q3" value="3"><span>1 June</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> A snapshot on 2 May has a label that is complete on 1 June, 30 days later. Any later snapshot would need outcomes that weren't known when validation starts.</p>
</details>
</div>

## Choose metrics for a rare outcome

In the validation period, 580 of 18,430 rows are leavers, or 3.1%.

A model that says "nobody will leave" is 96.9% accurate and useless. That is the
usual answer to "Your model has 99% accuracy. Are you happy?"

```shell
python -m labs.week_46.demo compare
```

| | Random order | Longest quiet first | Logistic regression |
| --- | ---: | ---: | ---: |
| Average precision | 0.031 | 0.069 | **0.106** |
| ROC AUC | 0.500 | 0.674 | **0.756** |
| Precision in the top 600 | 0.031 | 0.110 | **0.160** |
| Recall in the top 600 | 0.033 | 0.114 | **0.166** |

Learn to say each one in plain words:

- **Precision:** of the people we called, how many were really leaving?
- **Recall:** of the people who were leaving, how many did we call?
- **Precision at 600:** precision if we call the 600 highest scores. The team
  can make 200 calls a month for three months, so this is the closest number to
  their job.
- **ROC AUC:** pick one leaver and one stayer at random. How often does the
  leaver get the higher score? Here, 76% of the time.
- **Average precision:** go down the ranked list, and average the precision each
  time you find a leaver. It summarises the precision–recall curve.

Is a stronger algorithm the next step? The same command also tries boosted trees,
which are Week 47's subject. They score 0.097, slightly *below* logistic
regression. In this data each cause adds to the risk separately, and that is
exactly what logistic regression assumes. It is also easier to explain, so it
stays.

### ROC AUC or average precision?

ROC AUC compares leavers with *all* stayers, and most stayers are easy. A
model can rank well overall and still have a top 600 that is mostly wrong. Here,
0.756 sounds respectable, while 84% of the people we would call were not
about to leave. Average precision shows that.

But average precision depends on the base rate. A score of 0.106 is good at 3%
and terrible at 30%. Always give the base rate with it: "3.4 times better than
random order".

### Is the improvement real?

The gain over today's rule is 0.037, and the 95% interval is 0.023 to 0.053. The
lab gets this by redrawing *customers* many times, not rows, because one
person's months are alike.
[Week 43]({{ '/weeks/week-43/' | relative_url }}) explains why that matters.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Fraud is 0.1% of payments. A model has ROC AUC 0.95 and average precision 0.08. What does that tell you?</legend>
<label class="lesson-check-option"><input type="radio" name="w46-q4" value="0"><span>The model is broken, because the two disagree</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w46-q4" value="1"><span>It ranks well overall, and most of the payments at the top of the list are still honest</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q4" value="2"><span>It catches 95% of fraud</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q4" value="3"><span>Average precision should be ignored for rare classes</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The two answer different questions. An average precision of 0.08 is 80 times better than random at this rate, but the review team will still see many false alarms. AUC isn't a share of fraud caught.</p>
</details>
</div>

## Check what the probability means

A ranking is enough to pick the top 200. If you want to compare a risk with a
cost, "8%" has to mean 8 in 100. That is **calibration**.

Sort customers by predicted risk, cut them into five groups, and compare the
prediction with what happened:

```shell
python -m labs.week_46.demo calibration
```

<figure class="lesson-figure">
{% include figures/week-46/calibration.svg %}
<figcaption><strong>Figure 4.</strong> On the left, the plain model is close to the line and slightly too calm. On the right, the same model trained with balanced class weights is far too alarmed.</figcaption>
</figure>

### The class weight trap

"The data is imbalanced, so I'd use `class_weight='balanced'` or SMOTE" is a very
common interview answer. Look at what it did here:

| | Plain | Balanced |
| --- | ---: | ---: |
| Average precision | 0.106 | 0.105 |
| Riskiest fifth: predicted | 6.1% | 70.0% |
| Riskiest fifth: really left | 8.3% | 8.5% |
| Brier score (lower is better) | 0.0295 | 0.1789 |

The ranking didn't improve, and the probabilities became nonsense. The **Brier
score** is the average squared gap between the prediction and what happened.
Predicting 3.1% for everybody scores 0.0305, far better than the balanced model.

A 2022 study of logistic regression found the same: undersampling, oversampling
and SMOTE didn't improve ranking, and made the models overestimate risk. A
better answer is:

> "Imbalance isn't a problem in itself. I'd use a metric that suits rare events,
> keep the natural class balance, and move the threshold. I'd try weights if the
> model ignores the rare class, and if I used them, I'd recalibrate before
> anyone reads the output as a probability."

## Set the threshold with money

`model.predict()` uses 0.5. In this lab *nobody* has a risk above 0.5, so it
would call no one.

Work out the threshold from the decision. The retention team agreed on three
numbers:

- a call costs £6;
- one in five leavers stays after a call; and
- a customer who stays is worth £300.

A call is worth making when `risk × 0.2 × £300` is more than £6. So the
break-even risk is 6 / 60, or **10%**.

```shell
python -m labs.week_46.demo policies
```

| Policy, over three months | Calls | Leavers reached | Profit |
| --- | ---: | ---: | ---: |
| Call nobody | 0 | 0 | £0 |
| Call everybody | 18,430 | 580 | −£75,780 |
| Longest quiet, 200 a month | 600 | 66 | £360 |
| Model at 0.5 | 0 | 0 | £0 |
| Model at the 10% break-even | 346 | 60 | £1,524 |
| **Model, top 200 a month** | 600 | 95 | **£2,100** |
| Balanced model at the 10% break-even | 15,541 | 568 | −£59,166 |

Two rows deserve a second look.

The balanced model at 10% calls almost everybody, because it thinks almost
everybody is at risk. That is what a false probability costs.

And break-even should be the best policy in theory, yet calling the top 200 earns
more. The reason is in the calibration chart: the model is too calm, so some
people it scores at 7% are really above 10%. The theory is right only if the
probabilities are.

The profit is small, and that is worth reporting too. If a call cost £12, this
project would hardly be worth running. Try `--call-cost`.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A review costs £5. Stopping a fraud saves £100, and a review always stops it. Above what fraud probability is a review worth it?</legend>
<label class="lesson-check-option"><input type="radio" name="w46-q5" value="0"><span>50%</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q5" value="1"><span>20%</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w46-q5" value="2"><span>5%</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q5" value="3"><span>0.5%</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Reviewing pays when probability × £100 is more than £5, so above 5%. The usual 0.5 cut-off has nothing to do with these costs.</p>
</details>
</div>

## Find out where it is wrong

An average hides things. Compare prediction and outcome by group:

```shell
python -m labs.week_46.demo segments
```

| Plan | Predicted | Really left | ROC AUC |
| --- | ---: | ---: | ---: |
| Classic | 2.0% | **3.7%** | 0.758 |
| Family | 2.2% | 2.4% | 0.760 |
| Taster | 2.3% | 2.6% | 0.769 |

The model ranks Classic customers as well as the others, and badly
underestimates how many will leave. Something changed for that plan. In this
case the price went up on day 270, right after the training period.

No feature told the model about the price. This is **drift**: the relationship
between the features and the outcome moved. You have several options. Add price
as a feature, if prices have changed before. Retrain when newer labels arrive.
Or recalibrate on the most recent complete month. Telling the retention team is
free, and should come first.

### Read the coefficients with care

Logistic regression can explain itself. Each number below shows how the *odds*
of leaving multiply when a feature rises by one standard deviation and **the
others stay fixed**.

| Feature | Odds multiply by |
| --- | ---: |
| Visits in the last 28 days | 0.21 |
| Change in visits | 1.39 |
| Late parcels | 1.35 |
| Skipped boxes | 1.29 |
| Time as a customer | 0.79 |

The second row looks wrong. Why would *more* visits than last month raise the
risk? Because current visits are held fixed. Among people with the same
visits now, a bigger rise means that they visited less before, so they have been
less keen for longer. This is a favourite follow-up question. Coefficients of
features that overlap can't be read one at a time.

They aren't causes, either. Making people open the app wouldn't necessarily
keep them.

## Open the test set once

You have chosen the features, the model and the threshold. Refit on training
and validation months together, then score the last two months:

```shell
python -m labs.week_46.demo final
```

Average precision is 0.100, against 0.064 for today's rule. ROC AUC is 0.762. At
the break-even point the model makes 300 calls, reaches 46 leavers and earns
£960. It is close to validation, which is what you want to see. A big drop would
mean that you had tuned too closely to the validation months.

## The question behind the question

High risk isn't the same as *worth calling*. Some people have already decided.
Some would have stayed anyway. Some leave *because* you rang and reminded them
that they were paying.

The model predicts who will leave. It doesn't predict whose mind a call will
change. To learn that, call a random half of the people the model selects, and
compare. That is an A/B test ([Week 43]({{ '/weeks/week-43/' | relative_url }})), and with enough data you
can train a model on the difference, which is called **uplift modelling**. The
"one in five" in the profit table is an assumption until you run that test. Raise
this yourself. It is often what separates a senior answer from a junior one.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The churn model works well, and customers who were called left *more* often than those who weren't. What is the best first explanation?</legend>
<label class="lesson-check-option"><input type="radio" name="w46-q6" value="0"><span>The calls caused people to leave</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q6" value="1"><span>The model is wrong</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w46-q6" value="2"><span>The team called the people most likely to leave, so the two groups were different before any call</span></label>
<label class="lesson-check-option"><input type="radio" name="w46-q6" value="3"><span>The label is wrong</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The model chose high-risk people, so more of them would leave with or without a call. Calls might cause harm too, but only a random split among selected people can show that.</p>
</details>
</div>

## Run the lab

```shell
python -m labs.week_46.demo tables
python -m labs.week_46.demo compare
python -m labs.week_46.demo leaks
python -m labs.week_46.demo audit
python -m labs.week_46.demo splits
python -m labs.week_46.demo calibration
python -m labs.week_46.demo policies --call-cost 3
python -m labs.week_46.demo explain
python -m labs.week_46.demo segments
python -m pytest tests/test_week46_churn.py -q
```

## Know what this lab proves

It proves that the methods behave as described on data where we know the truth.
The leaks, the split and the money calculations are tested.

It doesn't tell you how large these effects are at a real company. The customers
are invented, with causes chosen to teach. Real tables have duplicates, late
events and definitions that changed in March. Real leaks are found by asking
people, far more often than by running a script.

## Common failure modes

- **Starting with XGBoost.** You have nothing to compare it with.
- **Reporting accuracy on a rare outcome.**
- **Trusting a column because its name sounds harmless.**
- **Oversampling before the split,** so that copies of one person land on both
  sides. Week 47 shows how bad this is.
- **Choosing the threshold on the test set.**
- **Using 0.5 because the library does.**
- **Reading a balanced model's output as a probability.**
- **Presenting feature importance as cause and effect.**
- **Never asking what the team does today.**

## Interview answer

> **"How would you build a churn model for us?"**
>
> "I'd start with the action. Suppose a team can call 200 people a month. Then
> one row is an active customer on the first of the month, and the label is
> whether they cancel in the next 30 days. The baseline is whatever the team
> does now. I'd build features from dated events, using only what was known on
> that day, and I'd check for leakage by deleting everything after the snapshot
> and rebuilding. I'd split by time, with a 30-day gap so that training labels
> are complete. I'd begin with logistic regression in a pipeline, then try
> gradient boosting and keep it only if it's clearly better. Churn is rare, so
> I'd look at precision in the top 200 and average precision, next to the base
> rate, and I'd check calibration. The threshold comes from the cost of a call
> and the value of a saved customer. Then I'd look for segments where it's wrong.
> Finally, I'd call a random half of the selected people, because the model tells
> me who will leave, not who we can keep."

Follow-ups to prepare: how you would find leakage; why not accuracy; ROC AUC
against average precision; what you do about imbalance; how you chose 30 days;
what happens when prices change; and how you would know that the calls worked.

### If you get a take-home task

You will usually have a few hours. Reviewers read the first page closely, so
put these there: the decision, the baseline, the result with its uncertainty,
and what you would do next. Then:

1. Look at the data before you model it. Write down anything odd.
2. Build the split and the baseline first.
3. Use one simple model and one stronger one. Stop there.
4. Say which columns you dropped as possible leaks, and why.
5. Finish with limits, and with what you would do in another week.
6. Make it run from a clean start with one command.

## Independent exercises

1. Change the label to 60 days. Which training snapshots do you now lose?
2. Write `visits_change` in SQL. Test it against pandas.
3. Add a "cancel" ticket feature that uses only the past. Is it a leak? Does it
   help?
4. Recalibrate the model on days 270 and 300, and apply the 10% threshold to day
   330. Does break-even now beat the top 200?
5. Add the plan's price as a feature. Why doesn't it help here?
6. Find the call cost at which the project stops being worth running.
7. Give `leak_results` a fifth mistake of your own, and measure it.

## Finish with evidence

Keep these for your portfolio:

- the framing table, filled in for a problem from your own work;
- the four-leak table, with one sentence on each;
- the point-in-time query, and the test that deletes the future;
- the threshold calculation, with your assumptions; and
- a two-minute recording of the interview answer.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Define the row, the snapshot, the label, the action and the baseline before you choose a model.</li>
<li>A feature may use only what was known on the day. Overwritten columns are the leak that is hardest to see.</li>
<li>Leaks that involve the label or the future do far more damage than an early scaler.</li>
<li>Split by time, and leave a gap as long as the label takes to arrive.</li>
<li>For rare outcomes, report precision in the top k and average precision, next to the base rate.</li>
<li>Class weights and oversampling distort probabilities. Move the threshold first.</li>
<li>Break-even risk is the cost of acting divided by the gain from acting.</li>
<li>Check segments. An average can hide a group that the model gets wrong.</li>
<li>Predicting who will leave is not the same as knowing who can be kept.</li>
</ul>
</div>

## Sources and further reading

All read on 2026-12-23, some through stored copies.

- Kapoor and Narayanan, [Leakage and the reproducibility crisis in machine-learning-based science](https://pmc.ncbi.nlm.nih.gov/articles/PMC10499856) (Patterns, 2023): a list of leakage types, and the 17 fields.
- van den Goorbergh and others, [The harm of class imbalance corrections for risk prediction models](https://pmc.ncbi.nlm.nih.gov/articles/PMC9382395) (JAMIA, 2022). It covers logistic regression with events of 1% or more.
- scikit-learn 1.10 documentation, [HistGradientBoostingClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html) and [permutation importance](https://scikit-learn.org/stable/modules/permutation_importance.html), used more fully in Week 47.
- What interviews cover: Dataquest, [Data scientist interview questions](https://www.dataquest.io/blog/data-scientist-interview-questions/) (October 2026); ClavePrep, [Data scientist interview questions](https://claveprep.com/blog/data-scientist-interview-questions) (June 2026); and TechInterview, [ML engineer interviews after LLMs](https://www.techinterview.org/post/3233474925/ml-engineer-interview-post-llm-era/). These are guides, not records of what any one company asks.
- Kettleby, its customers and all results are original and fictional.
