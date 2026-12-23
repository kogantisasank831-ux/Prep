---
layout: week
week: 47
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-23
estimated_hours: 12
permalink: /weeks/week-47/
title: "Machine learning interviews, part 2: random forest against gradient boosting"
description: Compare a decision tree, a random forest and gradient boosting on card fraud. Work out a split by hand, see why averaging helps, write boosting in thirty lines, tune it without fooling yourself, handle rare fraud, read feature importance safely and watch a new scam get through.
summary: '"When would you use a random forest instead of gradient boosting?" is a standard interview question with a standard weak answer. This week you run both on the same fraud data, along with a single tree and logistic regression, and earn an answer you can defend with numbers.'
kicker_primary: Machine learning interviews, part 2
kicker_secondary: Trees, forests and boosting on fraud
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-47/beginner/
---

## Forty reviews a day

Copperline is a fictional company that processes card payments. Just under 1%
of payments are fraud. A team can open 40 payments a day and decide whether to
block the card. The model's job is to choose the 40.

The team starts with logistic regression. In the lab, it puts 69% of the fraud in
front of the reviewers. A random forest raises that to 84%, and tuned boosting to
87%.

Interviewers rarely ask for that ranking. They ask *why*. Why do trees win here,
when logistic regression was the right choice in
[Week 46]({{ '/weeks/week-46/' | relative_url }})? Why does a forest of poor trees beat one good tree?
When would you choose the forest even if boosting scores higher? And what do you
do on the day that the fraudsters change their method?

<figure class="lesson-figure">
{% include figures/week-47/results.svg %}
<figcaption><strong>Figure 1.</strong> Five models, trained on the same 70 days and scored on the same three later weeks. The single tree is the worst of all. An average of 300 trees is nearly the best.</figcaption>
</figure>

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>work out the best split of a small table by hand;</li>
<li>explain bagging and boosting in one minute each, without a formula;</li>
<li>say why trees that disagree make a better forest;</li>
<li>name the settings of boosting that matter, and what goes wrong with each;</li>
<li>compare two models with an interval, and admit when it's a tie;</li>
<li>explain why copying rare rows can produce a perfect and worthless score;</li>
<li>read feature importance without being fooled by noise; and</li>
<li>describe what happens to a fraud model when the fraud changes.</li>
</ul>
</div>

## Before you start

You need [Week 46]({{ '/weeks/week-46/' | relative_url }}): splitting by time, average precision,
calibration and leakage. This week reuses all four. If you have never met a
decision tree, begin with the [beginner version]({{ '/weeks/week-47/beginner/' | relative_url }}).

The [Week 47 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_47)
runs offline on 106,034 invented payments. The
[Week 47 assessment]({{ '/assessments/week-47/' | relative_url }}) has 100 questions. For a wider list of
algorithms, use the
[machine learning cheat sheet]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}).

```shell
python -m pip install -r labs/week_46/requirements.txt
python -m labs.week_47.demo data
python -m labs.week_47.demo compare
```

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | The data and the split | why there is a gap of a week |
| Hours 2–3 | One tree | a split worked out on paper |
| Hour 4 | Forests | the "trees that disagree" table |
| Hours 5–6 | Boosting | your own version of the 30 lines |
| Hours 7–8 | Tuning | the rounds chart, explained |
| Hour 9 | Rare fraud | why the 0.999 is worthless |
| Hour 10 | Importance | the noise column |
| Hour 11 | Change | the three test weeks |
| Hour 12 | The answer | a two-minute recording |

## The setup

Each row is one payment, scored at the moment it is made. The features use
earlier payments only: the amount, how it compares with the card's usual spend,
hours since the last payment, the age of the device, whether it is online, abroad,
or at a new shop, and so on.

Nobody knows straight away that a payment was fraud. The owner notices a week or
so later. So the lab trains on days 0 to 69, **leaves a week empty**, and
validates on days 77 to 97. Without the gap, you would be training on labels
that you wouldn't have yet. The last three weeks are the test.

The honest payments are not easy. People buy sofas, travel, and get new phones.
A large amount alone means little. *A large amount, online, from a device first seen
last week* means a lot. That "and" is the reason this week is about trees.

## One tree

A decision tree asks one question at a time. To choose the question, it tries
every feature and every cut point, and keeps the one that leaves the purest
groups.

**Gini impurity** measures how mixed a group is. For two classes it is
`2 × p × (1 − p)`, where `p` is the share of fraud. A pure group scores 0. A
half-and-half group scores 0.5.

<figure class="lesson-figure">
{% include figures/week-47/split.svg %}
<figcaption><strong>Figure 2.</strong> Ten payments, four of them fraud. The best cut is at £22.</figcaption>
</figure>

Work it through once by hand, because you may be asked to:

- Before: 4 of 10 are fraud. Gini = 2 × 0.4 × 0.6 = **0.48**.
- Left of £22: 0 of 4. Gini = **0**.
- Right of £22: 4 of 6. Gini = 2 × 0.667 × 0.333 = **0.444**.
- After, weighted by size: (4 × 0 + 6 × 0.444) / 10 = **0.267**.
- Gain: 0.48 − 0.267 = **0.213**. No other cut does better.

```shell
python -m labs.week_47.demo split
```

Then each side is split again, and so on. The search is **greedy**: it takes the
best question now, and never goes back.

Trees have real strengths:

- they find "and" conditions without being told to look;
- they don't need scaling, because only the order of the values matters; and
- outliers do little harm.

They have one large weakness. A tree that grows until every group is pure
remembers its training data. Change a few rows, and you get a different tree. In
the lab, one full tree scores **0.227**, below logistic regression.

Logistic regression has the opposite problem. It gives "online" one weight that
applies everywhere. It can't say "online matters only when the device is new"
unless you build that feature. It scores **0.282**.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A group has 20 payments and 5 are fraud. What is its Gini impurity?</legend>
<label class="lesson-check-option"><input type="radio" name="w47-q1" value="0"><span>0.25</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w47-q1" value="1"><span>0.375</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q1" value="2"><span>0.5</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q1" value="3"><span>0.75</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> p is 5/20 = 0.25, and 2 × 0.25 × 0.75 = 0.375. A quarter is the share of fraud, not the impurity.</p>
</details>
</div>

## Random forest: many trees, one vote

If one tree is unstable, grow many and average them. Their mistakes differ, so
many of them cancel out.

But if every tree sees the same data, you get the same tree 300 times. A random
forest makes them differ in two ways:

1. each tree trains on a random sample of the rows, drawn with replacement
   (**bagging**); and
2. each split may only choose from a random few of the features.

The second one is surprising. Why would you hide useful features from a tree? The
lab measures it:

```shell
python -m labs.week_47.demo averaging
```

| Each split can choose from | One tree | Agreement between trees | 100 trees |
| --- | ---: | ---: | ---: |
| all 9 number features | **0.246** | 0.50 | 0.606 |
| 3 random features | 0.224 | **0.44** | **0.638** |

Hiding features makes each tree *worse* and the forest *better*. Agreement here
is the average correlation between two trees' predictions. When trees disagree
more, averaging removes more of their error.

This is what "a random forest reduces variance" means. **Variance** is how
much a model changes when its training data changes. The average of many trees is
much more stable than any one.

More trees don't cause overfitting. They only cost time and memory. In the table
of tree counts, the score climbs steeply to about 20 trees, and then flattens.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You raise a random forest from 300 trees to 3,000. What do you expect?</legend>
<label class="lesson-check-option"><input type="radio" name="w47-q2" value="0"><span>It overfits badly</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w47-q2" value="1"><span>Almost the same score, with about ten times the time and memory</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q2" value="2"><span>A much better score</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q2" value="3"><span>Better calibration only</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Averaging more trees approaches a limit. It doesn't fit the training data more closely with each tree, as boosting does. Past a few hundred you mostly pay for stability that you already have.</p>
</details>
</div>

## Gradient boosting: each tree fixes the last

<figure class="lesson-figure">
{% include figures/week-47/ensembles.svg %}
<figcaption><strong>Figure 3.</strong> A forest trains deep trees separately and averages them. Boosting trains small trees in order, each on what is still wrong, and adds them up.</figcaption>
</figure>

Boosting starts from a very simple guess, such as the overall fraud rate. Then it
repeats:

1. Work out the mistake for every row: the label minus the predicted
   probability.
2. Fit a *small* tree to the mistakes.
3. Add a fraction of that tree to the running total. The fraction is the
   **learning rate**.

This is the core of it, from the lab:

```python
raw = np.full(len(y), log_odds_of_fraud)
for _ in range(rounds):
    chance = 1 / (1 + np.exp(-raw))
    mistake = y - chance
    tree = DecisionTreeRegressor(max_depth=3).fit(x, mistake)
    set_each_leaf_to_its_best_step(tree, mistake, chance)
    raw += learning_rate * tree.predict(x)
```

Why "gradient"? For log loss, `label − probability` is the direction that reduces
the loss fastest for each row. With a different loss you get a different
"mistake", and the same loop does regression, ranking or quantiles.

```shell
python -m labs.week_47.demo by-hand
```

On a sample, the hand-written version scores 0.54, as does scikit-learn's.
The library is much faster, because it groups each feature's values into up to
255 bins before it looks for splits.

Boosting mainly reduces **bias**: small trees are too simple alone, and adding them
makes the model more flexible. That also means it can go too far.

| | Random forest | Gradient boosting |
| --- | --- | --- |
| Trees are | deep, trained separately | small, trained in order |
| Combined by | averaging | adding small steps |
| Mainly reduces | variance | bias |
| More trees | safe | can overfit |
| Settings | few, forgiving | several, and they interact |
| Training | easy to run in parallel | one tree has to wait for the last |

## Which one won?

| Model | Average precision | Fraud caught in 40 a day | Brier |
| --- | ---: | ---: | ---: |
| Logistic regression | 0.282 | 69% | 0.0071 |
| One full tree | 0.227 | 58% | 0.0099 |
| Random forest | 0.682 | 84% | 0.0042 |
| Boosting, default settings | 0.674 | 85% | 0.0045 |
| **Boosting, tuned** | **0.727** | **87%** | **0.0038** |

Now add the uncertainty, by redrawing whole *cards* (one card's payments belong
together):

| Comparison | Gain | 95% interval |
| --- | ---: | --- |
| Forest over logistic regression | +0.400 | +0.319 to +0.478 |
| Default boosting over forest | −0.008 | −0.042 to +0.022 |
| Tuned boosting over forest | +0.046 | +0.019 to +0.075 |

Read the middle row carefully. Without tuning, the two are **tied**. The usual
claim that "boosting is better" was true here only after someone spent time on
its settings. The forest got there with none.

The tuned gain looks clear, and in practice it is small. With 40 reviews a day
it is about five more frauds caught in three weeks. Whether that is worth it
depends on what else you give up. In the lab, on a 4-core machine, boosting also
trained about ten times faster and predicted about six times faster than the
300-tree forest. Those ratios will be different on yours.

### So when would you choose a forest?

- You need a strong result today, with little time to tune.
- You have few rows or noisy labels, and boosting keeps chasing the noise.
- Someone inexperienced will retrain it every month without you.

Choose boosting when you can validate properly, when a few points matter, when
prediction has to be fast, or when you need features that the library offers, such
as rules that a score may only rise with the amount (monotonic constraints).

Choose **logistic regression** when it is close enough. In Week 46, it beat
boosted trees on churn, because each cause added to the risk separately. Here,
combinations matter, and it is far behind. Start with it every time. The gap tells
you how much the combinations are worth.

### What about neural networks?

You may be asked. TabArena, a benchmark of table data published in 2025, reports
that boosted trees are still strong, that deep learning has caught up when given
more time and combined into ensembles, and that pretrained table models do very well
on smaller datasets. It covers up to about 250,000 training rows, and not data that
changes over time. A fair answer is: "Boosted trees are my default for tables.
I'd test a pretrained table model on a small dataset."

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Boosting beats a random forest by 0.01 average precision, with an interval from −0.02 to +0.04. What do you tell the team?</legend>
<label class="lesson-check-option"><input type="radio" name="w47-q3" value="0"><span>Boosting is better, so ship it</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q3" value="1"><span>The forest is better, because boosting is unstable</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w47-q3" value="2"><span>The data can't separate them, so choose on speed, upkeep and calibration</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q3" value="3"><span>Remove rows until the interval excludes zero</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The interval includes zero, so you can't claim a winner. That is a useful result, because it lets you decide on things that you do know.</p>
</details>
</div>

## Tune without fooling yourself

Boosting has many settings. Four do most of the work:

| Setting | What it does | If it's too high |
| --- | --- | --- |
| Learning rate | size of each step | unstable, overfits quickly |
| Number of rounds | how many trees | fits the past too closely |
| Leaves or depth | how many conditions one tree combines | memorises rare cases |
| Minimum rows per leaf, L2 | how cautious each leaf is | underfits |

Learning rate and rounds work together: half the rate needs roughly twice the
rounds. The simplest approach is to fix a low rate, and let the data choose the
number of rounds.

```shell
python -m labs.week_47.demo rounds
```

<figure class="lesson-figure">
{% include figures/week-47/rounds.svg %}
<figcaption><strong>Figure 4.</strong> Average precision after each number of rounds. The blue line is data the model has seen. The green line is later data. The dashed red line uses steps that are too big.</figcaption>
</figure>

At a rate of 0.05, the score on past data keeps rising, from 0.58 to 0.86. The
score on future data rises to 0.745 at 400 rounds, and then slips. That gap is
overfitting, and the place to stop is where the green line flattens.

The red line is more interesting. With a rate of 0.3, the score falls apart after 50
rounds, on past data as well. That isn't overfitting. When fraud is rare, some
leaves contain rows whose predicted probability is almost exactly 0. The best
step for such a leaf is a small number divided by a tiny one, which can be
enormous. An L2 penalty of 10 adds to the bottom of that fraction, and fixes it:
the same rate then reaches 0.744 at 100 rounds.

If boosting ever gives you a worse result than logistic regression, look here
first.

### Choose on earlier weeks

The lab tries six boosting settings and two forest settings on **three earlier
weeks**, each predicted from its own past:

```shell
python -m labs.week_47.demo tune
```

The best boosting settings average 0.719 (rate 0.05, 200 rounds, 4 leaves). The
second best gets 0.718 with 31 leaves. That is a tie, so the small
trees were not a discovery. The best forest gets 0.684 with its default of one
row per leaf. Both models got a search. Tuning your favourite and leaving its
rival at the defaults is a common way to fool yourself.

Look at the individual weeks too. The winner scored 0.65, 0.81 and 0.70. Weeks
differ far more than settings do.

**Early stopping** picks the rounds for you, by holding some training data back and
stopping when it no longer improves. In scikit-learn it switches on automatically
above 10,000 rows, and holds back a *random* 10%. With payments from one stolen
card on both sides, that can be too optimistic. Since version 1.7, you can pass
your own later rows as `X_val` and `y_val`.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your training score is 0.98 and your validation score is 0.70 after 2,000 boosting rounds. What is the best first step?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w47-q4" value="0"><span>Use fewer rounds, chosen on validation data</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q4" value="1"><span>Add 2,000 more rounds</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q4" value="2"><span>Raise the learning rate</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q4" value="3"><span>Report the training score</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> The large gap says that the later rounds are fitting details of the training data. More rounds or bigger steps would widen it.</p>
</details>
</div>

## Rare fraud: weights, copies and SMOTE

"Only 1% is fraud, so we must balance the data." The lab checks:

```shell
python -m labs.week_47.demo imbalance
```

| Training data | Average precision | Average predicted risk | Flagged above 0.5 |
| --- | ---: | ---: | ---: |
| As it is | 0.727 | 0.9% | 93 |
| `class_weight='balanced'` | 0.726 | 11.7% | 1,088 |
| Fraud rows copied 20 times | 0.727 | 5.1% | 363 |
| *Really fraud* | | *0.8%* | *158* |

The ranking doesn't change. Both intervals for the difference include zero. The
probabilities are too high by a factor of 6 to 14.

This matches what others have found. A 2022 study of 73 datasets concluded
that balancing helped weak models, and did little for strong ones such as XGBoost
and CatBoost, and that moving the threshold was simpler. The case for
balancing is stronger if you can't move the threshold, or if the model is weak.

So if asked about imbalance, answer in this order: the right metric, the natural
data, a threshold from costs or capacity. Then weights, if they help on
validation. **SMOTE** invents new fraud rows between existing ones. Know what it is,
and why it isn't your first move.

### The perfect score

Now copy the fraud rows *first*, and split at random *afterwards*:

> Average precision: **0.999**

Copies of the same payment are now in both halves, so the model is tested on rows
that it has already seen. On real later data, copying didn't help at all. It
takes one line in the wrong place to do this, and it is a favourite question.
Resample **inside** the training part only.

## What does the model rely on?

You will be asked for "the most important features". Most tree libraries have a
built-in answer. The lab adds a column of random numbers, trains a forest and
asks:

```shell
python -m labs.week_47.demo importance
```

<figure class="lesson-figure">
{% include figures/week-47/importance.svg %}
<figcaption><strong>Figure 5.</strong> The built-in measure ranks pure noise above three features that really matter. Shuffling each column on later data doesn't.</figcaption>
</figure>

The built-in measure adds up how much each feature improved the splits *on the
training data*. A column with thousands of different values offers thousands of
cut points, so deep trees can always find one that seems to help. "Online" has
only two values and few chances to be picked.

**Permutation importance** asks a better question. Shuffle one column on *later*
data. How much worse does the score get? For noise, it hardly changes.

It has a weakness as well. If two features carry the same information, then
shuffling one does little harm, because the other covers for it. Here `amount`
looks nearly useless, at 0.010, mostly because `times_usual` contains it. Before
you delete a feature, retrain without it.

For a single payment, reviewers want to know *why this one*. **SHAP values**
share out one prediction among the features. They explain what the *model* did.
They don't prove what caused the fraud.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A colleague says: "Customer ID is the most important feature in our forest." What is the most likely explanation?</legend>
<label class="lesson-check-option"><input type="radio" name="w47-q5" value="0"><span>Some customers really are more important</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w47-q5" value="1"><span>The ID has many different values, so deep trees could use it to memorise training rows</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q5" value="2"><span>The forest has too few trees</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q5" value="3"><span>The ID should be scaled</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Built-in importance favours columns with many distinct values. Check it by shuffling the column on later data, and ask why an ID was a feature at all.</p>
</details>
</div>

## Trees can't continue a trend

A tree answers with an average of training rows. It can never predict a value
beyond those it has seen. The lab fits sales that grow by 10 a month for 24 months:

```shell
python -m labs.week_47.demo beyond
```

| Month | Real trend | Straight line | Random forest |
| ---: | ---: | ---: | ---: |
| 24 (last one seen) | 340 | 339 | 337 |
| 30 | 400 | 399 | 337 |
| 36 | 460 | 459 | 337 |

Boosting has the same problem. If the target grows, predict the *change* or the
ratio to last year, or remove the trend first. The question sounds like "Would you
use XGBoost to forecast revenue?"

## The day the fraud changes

On day 105 a new scam begins. Criminals persuade people to buy gift cards
themselves. It is the owner's own phone and their usual device, so the model's
best clue is gone.

```shell
python -m labs.week_47.demo weeks
```

| Test week | Frauds | New scams among them | Caught, model unchanged | Caught, refitted each week |
| --- | ---: | ---: | ---: | ---: |
| Days 98–104 | 53 | 0 | 94% | 94% |
| Days 105–111 | 42 | 21 | 64% | 64% |
| Days 112–118 | 54 | 40 | 57% | 65% |

In the first bad week, retraining doesn't help **at all**. The labels for the new
scam haven't arrived, so there is nothing to learn from. A week later it helps
a little.

So "we retrain weekly" is only part of an answer. A fuller one has four parts:

- **Watch what doesn't need labels.** The number of payments above the threshold,
  the average score, and the mix of features. An unusual rise in gift card
  payments is visible on the first day.
- **Review some payments at random.** If people only open what the model flags, you
  never find what it misses, and your future labels copy its blind spots.
- **Get labels sooner.** Reviewers' decisions and customers' calls arrive before
  formal disputes.
- **Keep rules beside the model.** When a pattern is known by midday, a rule can
  stop it by the afternoon.

This is why fraud teams measure a model on *recent* weeks, one at a time. The
validation score of 0.727 was true, and it told you nothing about day 105.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A fraud model's catch rate drops sharply this week. Labels take a week to arrive. What helps fastest?</legend>
<label class="lesson-check-option"><input type="radio" name="w47-q6" value="0"><span>Retraining tonight on all the labelled data</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q6" value="1"><span>Adding more trees</span></label>
<label class="lesson-check-option"><input type="radio" name="w47-q6" value="2"><span>Lowering the learning rate</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w47-q6" value="3"><span>Finding the new pattern in reviewed cases, and adding a temporary rule</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> Tonight's labelled data ends before the new pattern began, so a retrained model can't have learned it. A rule based on a few confirmed cases can work today.</p>
</details>
</div>

## Run the lab

```shell
python -m labs.week_47.demo data
python -m labs.week_47.demo split
python -m labs.week_47.demo by-hand
python -m labs.week_47.demo compare
python -m labs.week_47.demo averaging
python -m labs.week_47.demo rounds
python -m labs.week_47.demo tune
python -m labs.week_47.demo imbalance
python -m labs.week_47.demo importance
python -m labs.week_47.demo beyond
python -m labs.week_47.demo weeks
python -m pytest tests/test_week47_fraud.py -q
```

Each command takes from a few seconds to about 20. The whole test file takes
about a minute.

## Know what this lab proves

It proves the mechanics: how splits are chosen, why disagreement helps, how
boosting overfits or falls apart, and how a copied row fakes a score. Each claim has a
test.

It doesn't prove that boosting beats a forest by 0.046 on *your* data. The
payments are invented, and the fraud was written as combinations of conditions,
which suits trees. Real fraud is rarer, and real reviewers make mistakes in the
labels. The lab uses scikit-learn only. XGBoost, LightGBM and CatBoost share the
same idea and have different defaults, and none of them was run here.

## Common failure modes

- **"Boosting is always better."** Here, it was a tie until it was tuned.
- **Skipping logistic regression,** and never learning what the trees added.
- **Tuning one model and not the other.**
- **Resampling before the split.**
- **Using the default 0.5** after changing the class balance.
- **Trusting built-in importance** for columns with many values.
- **Deleting a feature because shuffling it did nothing,** when a twin covers for it.
- **Retraining on labels that haven't arrived.**
- **Quoting one score without its interval,** or without the week-by-week view.

## Interview answers

> **"Random forest or gradient boosting?"**
>
> "Both combine trees. A forest trains deep trees separately, on random samples of
> rows and features, and averages them, which cuts variance. Boosting trains small
> trees in order, each on the errors that remain, which cuts bias. So a forest is
> hard to break and needs little tuning, while boosting usually has a higher
> ceiling and can overfit. I'd start with logistic regression, then a forest as a
> quick strong baseline. If a few points matter, I'd tune boosting with a low
> learning rate and early stopping on later data. In a fraud project I built for
> practice, they tied at default settings, and tuning put boosting ahead by about
> 0.05 average precision. I'd check that the interval excludes zero, then weigh
> speed and upkeep."

> **"How do you handle imbalanced data?"**
>
> "First the metric: average precision, and how much we catch within the review
> budget. I'd train on the natural balance and set the threshold from capacity or
> costs. Weights are easy to try, but when I measured them the ranking didn't
> improve, and the probabilities came out many times too high. If I do resample, I
> do it inside the training fold only."

Say "a project I built for practice". It is true, and an interviewer will
respect it more than a vague claim about work.

Follow-ups to prepare: why a forest hides features; what the learning rate does;
why more trees are safe for one and not for the other; why trees don't need
scaling; how a tree treats missing values; what SHAP can't tell you; and how you
would notice a new kind of fraud.

## Independent exercises

1. Work out the gain for a cut at £42 in the ten-payment example. Why does it
   lose to £22?
2. Set `max_features` to 1 in `averaging`. Are the trees now *too* different?
3. Give logistic regression one new feature, `online × new device × high amount`.
   How much of the gap closes?
4. Pass days 63 to 69 to boosting as `X_val` for early stopping. How many rounds
   does it choose?
5. Reduce the reviews to 10 a day. Does the order of the models change?
6. Add an alarm to `weeks` that uses no labels and rings on day 105 or 106. How
   often does it ring falsely before that?
7. Install LightGBM or XGBoost and add it as a sixth model. Tune it as fairly as
   the others.

## Finish with evidence

Keep these for your portfolio:

- the five-model table, with intervals;
- the split worked out by hand;
- the rounds chart, with a paragraph on both ways it goes wrong;
- the 0.999 result, and the one line that caused it;
- the three test weeks, with your plan for the next scam; and
- both interview answers, recorded.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>A tree picks the question that leaves the purest groups. Alone, it memorises.</li>
<li>A forest averages trees that disagree. Hiding features makes each tree worse and the forest better.</li>
<li>Boosting adds small trees, each fitted to the remaining mistakes. Too many rounds overfit.</li>
<li>With a rare class, big steps can make boosting fall apart. Lower the rate or add an L2 penalty.</li>
<li>Untuned, the forest and boosting tied. Tune both, on earlier weeks, before you name a winner.</li>
<li>Weights and copies didn't improve the ranking, and they inflated the probabilities.</li>
<li>Resample inside the training part only. The other way scored a worthless 0.999.</li>
<li>Built-in importance favours columns with many values. Shuffle on later data instead.</li>
<li>Trees can't predict beyond what they have seen.</li>
<li>A new kind of fraud gets through until its labels arrive, so watch signals that don't need labels.</li>
</ul>
</div>

## Sources and further reading

All read on 2026-12-23, some through stored copies.

- scikit-learn 1.10 documentation, [HistGradientBoostingClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html): bins, missing values, early stopping and `X_val`. Also [permutation importance](https://scikit-learn.org/stable/modules/permutation_importance.html).
- Elor and Averbuch-Elor, [To SMOTE, or not to SMOTE?](https://arxiv.org/abs/2201.08528) (2022).
- van den Goorbergh and others, [The harm of class imbalance corrections for risk prediction models](https://pmc.ncbi.nlm.nih.gov/articles/PMC9382395) (JAMIA, 2022).
- Erickson and others, [TabArena: a living benchmark for machine learning on tabular data](https://arxiv.org/abs/2506.16791) (2025), and Grinsztajn, Oyallon and Varoquaux, [Why do tree-based models still outperform deep learning on tabular data?](https://arxiv.org/abs/2207.08815) (2022).
- [Fraud detection handbook](https://fraud-detection-handbook.github.io/fraud-detection-handbook/Chapter_5_ModelValidationAndSelection/ValidationStrategies.html): validation with delayed labels, for a longer treatment on a larger simulated dataset.
- What interviews cover: the guides listed in [Week 46]({{ '/weeks/week-46/' | relative_url }}). ClavePrep's 2026 list includes "When would you choose a random forest over gradient boosting?"
- Copperline, its payments and all results are original and fictional.
