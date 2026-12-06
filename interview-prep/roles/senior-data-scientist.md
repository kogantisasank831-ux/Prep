---
layout: "week"
status: "approved"
version: "1.10.0"
last_reviewed: "2026-12-06"
header_context: "Interview preparation"
back_label: "Interview prep"
back_url: "/interview-prep/"
toc_heading: "Interview sections"
pagination_label: "Interview prep hub"
pagination_url: "/interview-prep/"
title: "Senior Data Scientist foundation interview bank"
description: "Two hundred guided questions with model answers for Senior Data Scientist interviews."
summary: "Practise statistics, experimentation, observational causal inference, Bayesian and survival modeling, product metrics, decision optimization, mathematical derivation, unsupervised and rare-event modeling, and business impact."
permalink: "/interview-prep/roles/senior-data-scientist/"
kicker_primary: "Senior Data Scientist"
kicker_secondary: "Batches 1–10 · 200 guided questions with model answers"
current_label: "Role bank"
alternate_label: "Interview prep hub"
alternate_url: "/interview-prep/"
question_count: 200
---
## How to use this bank

These are interview-practice prompts, not a scored learning assessment. Answer aloud before opening the revision links. A strong response should state assumptions, make a decision, explain trade-offs, and identify evidence or failure modes. Use the follow-up probe to test whether the answer survives a deeper round.

### Suggested practice loop

1. Select five questions from different sections. New to the topic? Start with Batch 10 and the Foundation questions.
2. Give a 90-second answer without notes.
3. Compare your answer with the strong-answer signals, then read the model answer and its follow-up answer.
4. Open only the revision sheet needed for the gap.
5. Repeat the answer in 45 seconds, then record one concrete project example.

**Bank size:** 200 questions across Batches 1–10 · **Status:** Batches 1–10 approved

## SQL and data

### SDS-B1-01 — Explain `WHERE` versus `HAVING` and give a case where confusing them changes the result.

**Round:** SQL · **Depth:** Foundation

**Strong answer signals**

- `WHERE` filters rows before grouping; `HAVING` filters groups after aggregation.
- Push row predicates before aggregation for correctness and efficiency when semantics permit.
- Use a grouped metric example and state null behavior.

**Model answer**

`WHERE` filters individual rows before any grouping happens, while `HAVING` filters whole groups after aggregates like `COUNT` or `SUM` have been computed. So `WHERE` can't reference an aggregate, and `HAVING` is where conditions like `COUNT(*) > 5` belong.

Here's a case where confusing them changes the answer. Say I want customers who spend more than $100. `WHERE amount > 100` keeps only individual orders over $100, then groups. `HAVING SUM(amount) > 100` keeps customers whose total exceeds $100. A customer with ten $20 orders disappears entirely under the first query but qualifies with $200 under the second. Nulls matter too: `SUM` and `AVG` skip null amounts, and a group containing only nulls sums to null, which fails `> 100` and silently drops out.

As a rule, I push row-level predicates into `WHERE` when the semantics allow, because it's clearer and lets the engine discard rows before the expensive aggregation.

**Follow-up probe:** Can a `HAVING` predicate be moved safely to `WHERE`?

**Follow-up answer:** Only if it refers solely to grouping columns, not aggregates. `HAVING region = 'EU'` can move to `WHERE` with the same result and less work. A predicate on an aggregate can't move, and moving a row filter across the aggregation changes which rows feed it.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B1-02 — Return the latest event per user with deterministic behavior.

**Round:** SQL · **Depth:** Applied

**Strong answer signals**

- Use `ROW_NUMBER()` partitioned by user and ordered by event time descending.
- Add a stable tie-breaker such as event ID.
- Clarify whether invalid or late-arriving events are filtered before ranking.

**Model answer**

I'd rank each user's events with `ROW_NUMBER()`, partitioned by user and ordered by event time descending, and keep row 1. The key to determinism is a tie-breaker: if two events share the same timestamp, which is common with second-level precision or batch loads, the database can return either one and the result changes between runs. Adding a unique column like `event_id` to the `ORDER BY` fixes that.

```sql
WITH ranked AS (
  SELECT e.*,
         ROW_NUMBER() OVER (
           PARTITION BY user_id
           ORDER BY event_ts DESC, event_id DESC) AS rn
  FROM events e
  WHERE is_valid AND event_ts <= CURRENT_TIMESTAMP
)
SELECT * FROM ranked WHERE rn = 1;
```

Before ranking, I'd clarify what counts as an event: test or invalid events, future-dated timestamps from bad device clocks, and late-arriving data all need a decision, and the filters must go before ranking, because filtering afterwards can leave a user with no row at all. For late arrivals, I'd also agree whether "latest" means event time or ingestion time. To verify, I'd assert exactly one row per user and rerun the query to confirm identical output.

**Follow-up probe:** How does `RANK()` change the result?

**Follow-up answer:** `RANK()` gives tied rows the same rank, so a user with two events at the same latest timestamp returns both rows and the output is no longer one row per user. Only `ROW_NUMBER()` with a unique tie-breaker guarantees exactly one row.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B1-03 — A retention query shows more retained users than sign-ups. Find the likely bug.

**Round:** SQL · **Depth:** Applied

**Strong answer signals**

- Check denominator grain, duplicate events, one-to-many joins, and cohort assignment.
- Aggregate events to one eligible user-period before joining.
- Validate counts at each CTE and reconcile a small cohort manually.

**Model answer**

The most likely bug is a grain mismatch: the numerator is counting events or join rows rather than distinct users, usually because of a one-to-many join. If I join sign-ups to an events table and count rows, a user with five sessions in week 4 counts as five retained users.

My checklist is: confirm the denominator is exactly one row per user in the cohort; check that retained users are counted once; look for duplicate events from retries or reprocessing; and check cohort assignment, for example activity attributed to users who signed up in a different week. The fix is to aggregate events to one row per eligible user per period first, then left join that to the cohort table, so the join can never fan out.

To verify, I'd count rows at each CTE and assert the expected grain, then reconcile a small cohort, say 20 users, by hand against the raw events. Retention must sit between 0 and 1, so I'd add that as an automated check on the query.

**Follow-up probe:** How would you define retention for users with no eligible observation window?

**Follow-up answer:** I'd exclude them from that period's denominator rather than count them as churned, since someone who signed up three days ago can't have week-4 retention yet. I'd report each period only for cohorts whose full window has elapsed, and show the eligible count next to the rate.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B1-04 — When do window functions solve a problem that `GROUP BY` cannot?

**Round:** SQL · **Depth:** Applied

**Strong answer signals**

- Windows calculate across related rows while retaining row-level detail.
- Use examples such as running totals, lag, rank, and rolling metrics.
- Specify partition, order, and frame; the default frame can surprise.

**Model answer**

Window functions solve problems where I need a calculation across related rows but still want every row back. `GROUP BY` collapses rows to one per group, so it can't give me, say, each order alongside that customer's running total.

Typical cases are running totals, `LAG` and `LEAD` for comparing with the previous event ranking within a group, and rolling metrics such as a 7-day moving average. For example, `SUM(amount) OVER (PARTITION BY customer_id ORDER BY order_date)` gives each order the customer's cumulative spend, which would otherwise need a self-join.

The thing I'm careful about is spelling out partition, order, and frame. When you add `ORDER BY` without a frame, the default is `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, which treats rows with tied order values as peers, so two orders on the same date get the same running total. For a rolling seven-row average I write `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` explicitly, and for a true 7-day window I use a date-based frame or fill missing days first.

**Follow-up probe:** Why can `LAST_VALUE` return the current row rather than the partition's last row?

**Follow-up answer:** With an `ORDER BY`, the default frame ends at the current row and its peers, so the "last value" in the frame is the current row. Specify `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`, or use `FIRST_VALUE` with the order reversed.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B1-05 — Explain SQL `NULL` and three-valued logic.

**Round:** SQL · **Depth:** Foundation

**Strong answer signals**

- `NULL` represents unknown or missing, so comparisons yield unknown rather than true/false.
- Use `IS NULL`, a null-safe comparison such as `IS DISTINCT FROM` (dialect-specific; MySQL uses `<=>`), and deliberate `COALESCE` semantics.
- `NOT IN` with a null can eliminate all rows; prefer a null-safe anti-join.

**Model answer**

In SQL, `NULL` means unknown or missing, not zero or empty, so any comparison with it, even `NULL = NULL`, evaluates to unknown rather than true or false. `WHERE` keeps only rows that are true, so unknown rows silently drop out.

That's why I use `IS NULL` instead of `= NULL`, and `IS DISTINCT FROM` when I need null-safe equality, for example detecting changed values between two snapshots. I use `COALESCE` deliberately, only when the default genuinely means the same thing as missing.

The classic trap is `NOT IN`. If I write `WHERE user_id NOT IN (SELECT user_id FROM blocked)` and that subquery contains even one null, every comparison becomes unknown and the query returns zero rows. A `NOT EXISTS` or a `LEFT JOIN ... WHERE b.user_id IS NULL` anti-join handles it correctly.

**Follow-up probe:** When does replacing null with zero corrupt meaning?

**Follow-up answer:** When null means "not measured" rather than "none." Filling a missing sensor reading or income with zero drags averages down and invents a real value. Zero is only correct when absence truly means zero, like no purchases in a complete transaction log.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

## Probability and inference

### SDS-B1-06 — A test is 95% sensitive and 95% specific for a 1% condition. Is a positive result 95% likely to be true?

**Round:** Statistics · **Depth:** Foundation

**Strong answer signals**

- No; use Bayes and the low base rate.
- Out of 10,000, expect about 95 true positives and 495 false positives.
- Positive predictive value is about 16%, subject to the stated assumptions.

**Model answer**

No. With a 1% base rate, most positives are false positives, so the chance a positive is real is only about 16%.

The easiest way to see it is with counts. Take 10,000 people: 100 have the condition and 9,900 don't. With 95% sensitivity, about 95 of the 100 test positive. With 95% specificity, 5% of the 9,900, about 495 healthy people, also test positive. That's about 590 positives, and only 95 are true, so 95 / 590 is roughly 16%. That's Bayes' rule with a low prior doing the work.

The caveat is that this assumes the 1% prevalence applies to the person being tested and that sensitivity and specificity hold in this population. If the test is only given to people with symptoms, the effective prior is higher and the positive predictive value rises sharply.

**Follow-up probe:** How does prevalence shift affect the answer?

**Follow-up answer:** Positive predictive value rises with prevalence and falls as it drops. At 10% prevalence the same test gives about 68%: per 1,000 people, 95 true positives versus 45 false positives. So targeting higher-risk groups or confirming with a second test matters more than headline accuracy.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B1-07 — What does a p-value of 0.03 mean?

**Round:** Statistics · **Depth:** Foundation

**Strong answer signals**

- Assuming the null and analysis assumptions, data this extreme or more would occur with probability 0.03.
- It is not the probability the null is true or the probability results replicate.
- Interpret with effect size, interval, design, multiplicity, and practical value.

**Model answer**

A p-value of 0.03 means that if the null hypothesis were true, and the analysis assumptions hold, we'd see a result at least this extreme about 3% of the time. It's a statement about the data given the null, not about the null given the data.

So it is not a 3% chance the null is true, and not a 97% chance the result will replicate. A small p-value can come from a tiny effect in a huge sample, and it means much less if we tested twenty metrics and reported the one that crossed 0.05.

I always read it alongside the effect size and a confidence interval. For example, a conversion lift of 0.1 percentage points with p = 0.03 might be real but not worth the engineering cost. I'd also check the test was pre-registered, and that peeking or multiplicity didn't manufacture the result.

**Follow-up probe:** Would you ship a feature solely because p is below 0.05?

**Follow-up answer:** No. I'd want the effect size and interval to clear a practical threshold, guardrails like latency and retention to be healthy, and the result to be on the pre-registered primary metric without peeking. A significant but tiny, costly, or guardrail-breaking effect isn't worth shipping.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B1-08 — Explain a 95% confidence interval to a product manager.

**Round:** Statistics · **Depth:** Applied

**Strong answer signals**

- It comes from a method that covers the fixed parameter in 95% of repeated samples under assumptions.
- Use it to communicate plausible magnitude and precision, not only significance.
- State sampling, independence, and model assumptions.

**Model answer**

I'd say: the interval is our range of plausible values for the true effect, given the data. If we repeated this experiment many times and built an interval the same way each time, about 95% of those intervals would contain the true value. Strictly, it's the method that has 95% coverage, not this one interval having a 95% probability, but for a product manager the practical message is the range and its width.

For example, if a checkout change shows a 2% lift with a 95% interval from 0.5% to 3.5%, I'd say: we're fairly confident it helps, the effect could be as small as half a percent or as large as three and a half, and that range is what you should plan around. That's more useful than "it's significant," because it shows magnitude and precision together.

I'd also be clear about what it rests on: random assignment or sampling, independent units, and a correct model, for example not ignoring repeated visits by the same user. If those break, the interval is too narrow and we're overconfident.

**Follow-up probe:** What does an interval crossing zero imply and not imply?

**Follow-up answer:** The data are consistent with no effect and with effects in either direction within the range; it doesn't prove the effect is zero. A narrow interval around zero rules out meaningful effects, while a wide one means the test was underpowered and is inconclusive.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B1-09 — Why does testing 100 metrics create false discoveries?

**Round:** Statistics · **Depth:** Applied

**Strong answer signals**

- Each test has a false-positive chance, so family-wise risk grows with many tests.
- Predefine primary metrics and use Bonferroni/Holm or FDR methods when appropriate.
- Treat exploratory findings as hypotheses requiring confirmation.

**Model answer**

Each test at a 5% significance level has a 5% chance of a false positive when there's no real effect, so with 100 independent metrics and no true effects we'd expect about five "significant" results by chance alone. The probability of at least one false positive is 1 − 0.95¹⁰⁰, which is over 99%.

So the first fix is design, not maths: pre-define one or two primary metrics that decide the launch, and treat the rest as guardrails or diagnostics. When I do need to test many hypotheses formally, I'd use Holm, which controls the family-wise error rate and is uniformly more powerful than plain Bonferroni, or Benjamini-Hochberg to control the false discovery rate when I can tolerate some false leads in exchange for power.

Anything that surfaces from exploring the other metrics is a hypothesis, not a finding. If, say, time on the settings page moved unexpectedly, I'd write it down and confirm it in a follow-up experiment before anyone acts on it. The trade-off is power: stricter corrections make real but small effects harder to detect.

**Follow-up probe:** When is FDR preferable to strict family-wise error control?

**Follow-up answer:** When I'm screening many hypotheses and some false leads are acceptable because they'll be confirmed later, such as exploring segments or candidate features. Family-wise control is better when any single false positive is costly, like a launch decision or a safety claim.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B1-10 — How do MCAR, MAR, and MNAR change missing-data decisions?

**Round:** Statistics · **Depth:** Applied

**Strong answer signals**

- MCAR is independent of observed/unobserved values; MAR depends on observed data; MNAR depends on missing values or unobserved causes.
- Imputation assumptions and uncertainty must match the mechanism.
- Add missingness indicators or sensitivity analysis where informative; avoid blanket deletion.

**Model answer**

The mechanism decides whether a simple fix is unbiased. MCAR means missingness is unrelated to anything, observed or unobserved, so complete-case analysis loses power but doesn't bias results. MAR means it depends only on observed variables, for example older users skipping an income field, so conditioning on those variables through multiple imputation or weighting can recover unbiased estimates. MNAR means it depends on the missing value itself or something unobserved, like high earners hiding their income, and no imputation from observed data fully fixes that.

So I match the method to the assumption. Multiple imputation reflects uncertainty properly, whereas a single mean fill shrinks variance and makes intervals too narrow. I avoid blanket row deletion, because under MAR or MNAR it biases the sample.

For prediction, a missingness indicator is often valuable because missingness itself can be informative. For inference under possible MNAR, I'd run a sensitivity analysis, for example shifting imputed incomes up by 10% to 20%, and check whether the conclusion survives. If it flips, I report that the result depends on that assumption.

**Follow-up probe:** How would you test an operational cause of missingness?

**Follow-up answer:** I'd compare missingness rates by source system, app version, form path, region, and time, looking for step changes that line up with deployments or outages. Then I'd confirm with the owning team and logs, or reproduce it in a controlled test.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }}) · [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

## Machine learning

### SDS-B1-11 — Compare bagging and boosting.

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- Bagging trains resampled models largely in parallel and mainly reduces variance.
- Boosting adds sequential corrections and can reduce bias while building complexity.
- Compare robustness, tuning, parallelism, overfitting risk, and baseline evidence.

**Model answer**

Bagging trains many models independently on bootstrap samples and averages them, which mainly reduces variance; random forests are the standard example. Boosting trains models sequentially, each one fitting the errors of the ensemble so far, which mainly reduces bias and builds a complex model from weak learners, as in gradient-boosted trees.

That leads to practical differences. Bagging parallelises easily, is fairly robust to noisy data, and doesn't overfit just from adding more trees. Boosting is often more accurate on tabular data, but its hyperparameters, learning rate, depth, and number of rounds, are more sensitive, and it can overfit noisy labels, so I use early stopping on a validation set.

In practice I'd start with a simple baseline, then compare a random forest and a gradient-boosted model under the same validation, ideally a held-out later time period, and only accept boosting's extra tuning cost if it wins clearly.

**Follow-up probe:** Why does diversity among ensemble members matter?

**Follow-up answer:** Averaging only cancels errors that differ; if members are highly correlated, the ensemble behaves like one model. That's why random forests sample features at each split, decorrelating trees beyond what bootstrapping alone achieves.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### SDS-B1-12 — How do you handle a 0.5% positive class?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Use realistic validation prevalence and precision/recall, PR-AUC, or capacity metrics.
- Consider class weights or within-fold resampling; do not rebalance the test set.
- Tune threshold and calibration against operational cost and review capacity.

**Model answer**

First, I evaluate at the real prevalence. Accuracy is useless here, since predicting all negatives scores 99.5%, so I use precision and recall, PR-AUC, and above all a capacity metric like precision at the number of cases the team can actually review.

For training, I'd try class weights first, or resampling such as undersampling negatives, but only inside the training folds. Validation and test sets keep the true 0.5% rate, otherwise every metric is distorted. Often a gradient-boosted model with no rebalancing and a well-chosen threshold does just as well.

Then I tune the threshold against costs. For example, if the fraud team can review 500 cases a day out of 100,000 transactions, I pick the threshold that fills that queue and measure precision and recall there. If I weighted or resampled during training, the scores are no longer calibrated, so I recalibrate on untouched validation data before anyone treats them as probabilities. The main risk is drift: at such low prevalence, a small shift in the base rate moves precision a lot, so I'd monitor it.

**Follow-up probe:** When is anomaly detection a better framing?

**Follow-up answer:** When positives are too rare, unlabeled, or constantly changing for supervised learning to find consistent patterns, like novel fraud schemes or never-seen equipment failures. Modelling normal behaviour and flagging deviations works better there, ideally combined with a supervised model once labels accumulate.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B1-13 — Why must preprocessing be inside the cross-validation pipeline?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Fitting imputation, scaling, encoding, selection, or sampling on all rows leaks validation information.
- Each fold must learn transformations only from its training partition.
- Use a pipeline and the correct group/time splitter.

**Model answer**

Because any step that learns from data is part of the model, and if it sees the validation rows, the validation score becomes optimistic. Fitting a scaler, an imputer's means, a target encoder, feature selection, or oversampling on the full dataset leaks information about the held-out fold into training.

Feature selection is the worst case. Say I have 10,000 random features and 100 rows: if I pick the 20 most correlated with the label using all rows and then cross-validate, I can get high accuracy on pure noise. Done correctly inside each fold, the score drops to chance, as it should.

So each fold must fit transformations only on its training partition and apply them to the validation partition. In practice I wrap everything in a scikit-learn `Pipeline` or equivalent, so cross-validation refits the whole chain per fold, and I pair it with the right splitter: `GroupKFold` when the same customer appears in many rows, or `TimeSeriesSplit` for temporal data. A quick check is comparing the leaky and pipelined scores; a big gap tells me the earlier number wasn't trustworthy.

**Follow-up probe:** Which apparently unsupervised transformations can still leak?

**Follow-up answer:** PCA, scaling, clustering, and fitting a vocabulary or TF-IDF weights are all unsupervised but still learn statistics from validation rows. With time series, normalising with future data leaks level and trend. Target-free doesn't mean leak-free.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### SDS-B1-14 — A model has near-perfect validation performance. What is your debugging sequence?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Check label timing, direct target proxies, duplicates, and entity/time overlap.
- Compare with simple baselines, remove suspicious features, and inspect train/validation construction.
- Reproduce on a protected temporal or external holdout before celebrating.

**Model answer**

My first assumption is leakage, not genius. I start with data construction: are labels defined after the prediction time, are there features that are direct proxies for the target, like a "cancellation reason" field in a churn model, and do the same entities or near-duplicate rows appear in both train and validation?

Next I compare against simple baselines and look at feature importance. If one feature drives most of the performance, I remove it and see what happens. Say AUC drops from 0.99 to 0.74: that tells me the feature was leaking, and 0.74 is the honest number. I also re-read the split code, because random splits on time-ordered or grouped data are a common culprit.

Finally, before celebrating, I reproduce the result on a protected temporal holdout, a later period never touched during development, or on an external dataset. If the score holds there and the feature timing is confirmed with the data owners, I'll believe it. The risk of skipping this is shipping a model that collapses in production because the leaky feature isn't available at prediction time.

**Follow-up probe:** What if performance remains high after suspect features are removed?

**Follow-up answer:** Then the task may genuinely be easy, or the leak is subtler, like entity overlap or a processing artefact that encodes the label. I'd confirm with a strict temporal and group holdout, compare with a domain expert's baseline, and run a shadow deployment on live data before trusting it.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B1-15 — How do you create aggregate customer features without future leakage?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Define a snapshot time and compute only from events available before it.
- Use bounded lookback windows and point-in-time joins.
- Fit encoders/statistics within training folds and test boundary timestamps.

**Model answer**

I anchor every training example to a snapshot time, the moment the prediction would have been made, and compute features only from events that were available before it. For example, if the label is churn in the 30 days after 1 March, "orders in the last 90 days" must use events from early December to 28 February, nothing later.

In practice that means bounded lookback windows and point-in-time joins: each feature row is joined as of the snapshot, not from the latest state of a customer table, which silently includes future updates. Feature stores with as-of joins make this easier. I also track when data actually landed, not just its event time, because some sources arrive days late.

Anything learned from the data, like target encodings or normalisation statistics, is fitted inside the training folds. To verify, I write tests on boundary timestamps, an event exactly at the snapshot and one a second after, and check only the right one is counted. The trade-off is extra pipeline complexity, but the alternative is offline gains that never show up in production.

**Follow-up probe:** How do late-arriving events affect offline and online parity?

**Follow-up answer:** Offline backfills can include late events that the live system wouldn't have seen at prediction time, so training features look richer than serving features. I'd build training features by availability time, or apply the same lag in both paths, and monitor offline-online feature parity.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

## Cases and production

### SDS-B1-16 — Design a churn model when the team can contact only 100,000 of 10 million customers.

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Define eligibility, weekly snapshot, horizon, intervention, and current baseline.
- Evaluate precision/recall and expected value at 100,000, calibration, time slices, and subgroup stability.
- Run randomized outreach to estimate incremental lift; high risk is not the same as persuadability.

**Model answer**

I'd frame this as a targeting decision with a fixed budget of 100,000 contacts, so the question is who to contact, not just who will churn. First I'd define eligibility, for example active customers not already in a retention offer, a weekly scoring snapshot, a churn horizon such as 60 days, the intervention, and the current baseline rule the team uses.

For evaluation, what matters is the top 1%: precision and recall at 100,000, and expected value, meaning retained revenue minus contact cost. I'd also check calibration, stability across time slices on a temporal holdout, and that subgroups aren't systematically missed.

The biggest point is that high churn risk isn't the same as persuadability. Some high-risk customers will leave whatever we do, and some contacts annoy people who'd have stayed. So I'd run randomized outreach: hold out a random control, say 10% of the targeted group, to measure incremental retention. Over time that data supports an uplift model that ranks by expected treatment effect. Otherwise we risk a model that scores well offline but adds no incremental lift.

**Follow-up probe:** How would you allocate contacts across channels and costs?

**Follow-up answer:** I'd estimate incremental value per customer per channel, uplift times customer value minus channel cost, then allocate contacts greedily or with a simple optimisation under each channel's capacity. Per-channel randomized tests supply those uplift estimates, instead of assuming the expensive channel works better.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }}) · [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B1-17 — How would you evaluate an anomaly detector with very few labels?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Use synthetic/known incidents carefully, expert review, temporal backtests, and alert-yield metrics.
- Measure precision at review capacity, coverage of known failure modes, detection delay, and false-alert burden.
- Build a feedback loop without treating reviewer decisions as perfect ground truth.

**Model answer**

With few labels, I'd combine several imperfect sources of evidence rather than wait for a clean test set. First, temporal backtests on historical periods with known incidents: does the detector flag them, and how early? Second, carefully injected synthetic anomalies, which test coverage of known failure modes but can overstate performance, because real anomalies are messier. Third, expert review of a sample of alerts.

The metrics I care about are operational: precision at review capacity, for example if analysts can check 50 alerts a day, what fraction of those 50 are real; coverage of known failure modes; detection delay; and false alerts per day, because alert fatigue kills adoption.

Then I'd build a feedback loop where reviewers label alerts, without treating those labels as perfect ground truth. Reviewers only see what was flagged, so we learn nothing about missed anomalies, and their judgements are noisy. I'd randomly sample some unflagged cases for review to estimate recall, and check agreement between reviewers. The main risk is a detector tuned only on its own alerts, which quietly misses new failure types.

**Follow-up probe:** How would you choose a threshold during a label-scarce launch?

**Follow-up answer:** I'd set it from review capacity: pick the threshold so expected daily alerts fit what analysts can handle, starting conservative, then adjust weekly as reviewed precision comes in. Backtests on known incidents give a sensitivity floor, and I'd log below-threshold scores to revisit later.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B1-18 — What can and cannot be concluded from feature importance?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- It describes model reliance under a method and dataset, not causal effect.
- Correlated features, scale/cardinality, and distribution affect interpretations.
- Use stability checks, permutation/SHAP with caveats, and domain validation.

**Model answer**

Feature importance tells me how much a specific model relies on a feature, under a specific method and dataset. It doesn't tell me the causal effect of changing that feature in the real world. If "number of support tickets" is the top churn feature, that doesn't mean reducing tickets will reduce churn.

The interpretation is fragile in a few ways. With correlated features, importance gets split or shifted arbitrarily between them, so two near-duplicate features can each look unimportant. Impurity-based importance in trees is biased toward high-cardinality and continuous features, and permutation importance can create unrealistic rows when features are correlated. SHAP gives local, additive explanations, but it still describes the model, not the world.

So I check stability: do rankings hold across bootstrap samples, folds, and time periods? I prefer permutation importance on held-out data or SHAP, with grouped importance for correlated features. Then I ask domain experts whether the top features make sense; a surprising top feature is often leakage. If someone wants a causal claim, that needs an experiment or a causal design, not an importance plot.

**Follow-up probe:** How can removing a highly important feature improve production performance?

**Follow-up answer:** If the feature leaks the label, is delayed or unavailable at serving time, or is unstable under drift, the model leans on it offline and breaks in production. Removing it forces reliance on more robust signals, so offline metrics drop but live performance improves.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### SDS-B1-19 — What should be monitored after deploying a classifier?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Service latency/errors/throughput; data schema, freshness, missingness, and distribution.
- Scores, thresholds, calibration, delayed performance, subgroup results, and business outcomes.
- Ownership, alert thresholds, investigation paths, rollback, and retraining gates.

**Model answer**

I monitor three layers. First, the service: latency, error rates, throughput, and timeouts. Second, the inputs: schema changes, data freshness, missingness rates, and distribution shift on key features, using something like a population stability index or quantile comparisons against the training window.

Third, the model and outcomes: score distribution, the share of cases above the threshold, calibration once labels arrive, delayed precision and recall, results by subgroup, and the business outcome the model was meant to move. A sudden jump in positive rate, say from 3% to 9%, usually points to an upstream data problem rather than a real change in the world.

None of that helps without process. Each alert needs an owner, a threshold based on historical variation so it isn't noisy, a documented investigation path, and a rollback to the previous model or a rule-based fallback. Retraining goes through gates: a new model has to beat the current one on a recent holdout and pass subgroup checks before promotion. The risk is monitoring everything and acting on nothing, so I keep the alert list short.

**Follow-up probe:** Which signals are actionable before ground-truth labels arrive?

**Follow-up answer:** Input drift, missingness and freshness, score distribution and positive-rate shifts, prediction volume, and proxy outcomes like early user actions or reviewer overturn rates. They don't prove accuracy fell, but they tell me when to investigate before labels confirm it.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B1-20 — Defend the business impact of one Data Science project.

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- State baseline, decision changed, eligible population, measurement design, and realized or estimated impact.
- Separate model contribution from product, operations, and external factors.
- Give uncertainty, limitations, adoption, costs, and what evidence is independently reproducible.

**Model answer**

The project I'd defend is a fraud-review prioritisation model; the numbers here are illustrative. In a previous role, analysts reviewed flagged orders in arrival order, recovering about 40% of fraud losses with a fixed team. My decision was to reorder the queue by model risk, not to auto-block anyone, for orders above a value threshold that covered roughly 70% of fraud losses.

We measured it with a randomized rollout: for six weeks, half of analyst shifts used the ranked queue and half used the old order, so seasonality and fraud campaigns hit both arms equally. The ranked queue caught an extra 12 percentage points of fraud losses, with a 95% interval of about 7 to 17. That's the realized impact; the annualized dollar figure finance quoted was an extrapolation, and I say so.

I separate contributions carefully. That quarter, operations added two analysts and product tightened checkout rules; randomization controls for both within the test, but the overall drop in fraud isn't all ours. Limitations: the effect may decay as fraudsters adapt, and costs, including maintenance and half an engineer's time, offset part of the gain. Adoption was tracked weekly, and an independent analyst reproduced the estimate from the archived data and notebook.

**Follow-up probe:** What counterfactual supports your impact claim?

**Follow-up answer:** The control arm: shifts working the old queue order during the same weeks, facing the same order mix and fraud attacks. Because assignment was random, the difference in caught losses estimates what would have happened without the model, which a before-and-after comparison couldn't.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }}) · [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

## Batch 2 · Deep learning

### SDS-B2-01 — What does a neuron compute, and why is a nonlinear activation necessary?

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- A neuron applies an affine transformation `wᵀx+b` followed by an activation.
- Without nonlinearity, stacked linear layers collapse to one linear transformation.
- Activation choice affects gradient flow, output range, sparsity, and task compatibility.

**Model answer**

A neuron computes a weighted sum of its inputs plus a bias, `wᵀx + b`, then passes the result through an activation function such as ReLU. A layer is just many of these in parallel.

The nonlinearity is essential because without it depth buys nothing. Two linear layers, W₂(W₁x + b₁) + b₂, simplify to a single linear map Wx + b, so a hundred stacked layers could still only learn a linear function. With a nonlinearity in between, the network can represent curved decision boundaries and approximate complex functions.

The choice of activation matters in practice. Sigmoid and tanh saturate, so gradients vanish in deep stacks; ReLU keeps gradients flowing and gives sparse activations but can leave dead units; GELU is smoother and standard in transformers. At the output, the activation must match the task, like sigmoid for a probability or none for regression.

**Follow-up probe:** Where would sigmoid, softmax, ReLU, and GELU typically appear?

**Follow-up answer:** Sigmoid at the output for binary or multilabel probabilities and in LSTM gates; softmax in the final layer for multiclass classification and inside attention weights; ReLU in hidden layers of CNNs and MLPs; GELU in transformer feed-forward blocks.

**Revision links:** [Deep learning]({{ '/interview-prep/cheat-sheets/deep-learning-neural-networks/' | relative_url }})

### SDS-B2-02 — Choose among binary cross-entropy, categorical cross-entropy, and MSE.

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- Binary cross-entropy fits independent binary labels with logits/sigmoid; categorical cross-entropy fits one mutually exclusive class with softmax logits.
- MSE is common for continuous regression and is sensitive to large errors.
- Match output shape, target encoding, likelihood assumptions, and numerical-stability APIs.

**Model answer**

I choose based on the target. For a binary label, or several independent yes/no labels, I use binary cross-entropy with a sigmoid per output. For exactly one correct class out of several, I use categorical cross-entropy with a softmax over the classes. For a continuous target, MSE is the usual starting point.

Each loss encodes a likelihood. Cross-entropy is the negative log-likelihood of a Bernoulli or categorical model; MSE corresponds to Gaussian noise, and because it squares errors it's sensitive to outliers, so if a few large errors dominate I might switch to MAE or Huber loss.

Practically, shapes and encodings have to match: one logit per label for multilabel, one logit per class with integer or one-hot targets for multiclass. And I use the numerically stable APIs, such as PyTorch's `BCEWithLogitsLoss` or `CrossEntropyLoss`, which take raw logits. MSE on sigmoid outputs trains poorly because saturated sigmoids kill the gradient.

**Follow-up probe:** Why should loss functions often consume logits rather than probabilities?

**Follow-up answer:** Fusing the activation and the log inside the loss uses the log-sum-exp trick, avoiding overflow and log(0) when probabilities round to 0 or 1. It also gives clean gradients, like p − y for sigmoid with binary cross-entropy, and prevents accidentally applying softmax twice.

**Revision links:** [Deep learning]({{ '/interview-prep/cheat-sheets/deep-learning-neural-networks/' | relative_url }})

### SDS-B2-03 — Explain backpropagation to a mathematically comfortable interviewer.

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- It applies the chain rule through the computation graph from loss to parameters.
- Local derivatives are multiplied/accumulated along paths; autodiff records operations and propagates vector-Jacobian products.
- Gradient computation is separate from the optimizer update and can fail through saturation, detachment, or numerical instability.

**Model answer**

Backpropagation is reverse-mode automatic differentiation: the chain rule applied efficiently through the network's computation graph, from the scalar loss back to every parameter.

In the forward pass, the framework records each operation. In the backward pass, it starts from the loss and walks the graph in reverse. Each operation receives the gradient of the loss with respect to its output and multiplies it by its local Jacobian to get the gradient with respect to its inputs; in practice that's a vector-Jacobian product, computed without forming the full Jacobian. Where a value feeds several later operations, the gradients from each path are summed. For a linear layer y = Wx with upstream gradient g, for example, ∂L/∂W = g xᵀ and ∂L/∂x = Wᵀg. A backward pass costs only a small multiple of the forward pass.

Importantly, this only computes gradients; the optimizer decides the update separately. And it can fail quietly: saturating activations give near-zero gradients, a detached tensor stops gradient flow, and low precision can overflow or underflow, so I monitor gradient norms during training.

**Follow-up probe:** What is the difference between a gradient and a parameter update?

**Follow-up answer:** The gradient is the local direction and rate of steepest increase of the loss for each parameter. The update is what the optimizer does with it: SGD subtracts learning rate times gradient, while Adam rescales it with running moment estimates, and weight decay or clipping can modify it further.

**Revision links:** [Deep learning]({{ '/interview-prep/cheat-sheets/deep-learning-neural-networks/' | relative_url }})

### SDS-B2-04 — Compare weight decay, dropout, early stopping, and data augmentation.

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Weight decay penalizes/shrinks parameters; dropout stochastically removes activations during training.
- Early stopping limits fitting time using validation evidence; augmentation encodes label-preserving transformations.
- They address different failure modes and must be validated for the data and architecture.

**Model answer**

They all fight overfitting, but they act on different things, so I pick based on the failure mode. Weight decay shrinks weights toward zero, keeping the function simpler; with Adam I use decoupled weight decay, AdamW, because an L2 penalty inside Adam doesn't behave the same way. Dropout randomly zeroes activations during training, so the network can't rely on any single unit, which acts like a cheap ensemble.

Early stopping limits training time: I monitor a validation metric and keep the best checkpoint, so it uses validation evidence directly. Data augmentation is different in kind: it encodes domain knowledge through label-preserving transformations, like crops and flips for natural photos, often the biggest win when data are scarce.

None of them is universally right. In large transformers, dropout is often small or zero, and weight decay plus lots of data does most of the work. So I tune them on validation data for the specific dataset and architecture, and I make sure early stopping isn't just selecting on a noisy validation set.

**Follow-up probe:** Why can inappropriate augmentation reduce generalization?

**Follow-up answer:** Augmentation only helps if the label truly stays the same. Rotating a 6 by 180 degrees makes it a 9, flipping text or chest X-rays breaks meaningful orientation, and heavy colour shifts can erase the diagnostic signal, so the model learns invariances that are false for the task.

**Revision links:** [Deep learning]({{ '/interview-prep/cheat-sheets/deep-learning-neural-networks/' | relative_url }})

### SDS-B2-05 — Why do training and evaluation modes matter?

**Round:** Behavioral · **Depth:** Applied

**Strong answer signals**

- Dropout is active only during training; BatchNorm updates/uses statistics differently.
- Evaluation should disable gradient tracking where appropriate and use deterministic preprocessing.
- A mode mismatch causes unstable or biased validation and production predictions.

**Model answer**

Some layers behave differently in training and inference, and if the mode is wrong, the predictions are wrong. Dropout randomly zeroes activations in training but must be off at evaluation, otherwise outputs are noisy and change between runs. BatchNorm normalises with per-batch statistics and updates running averages in training mode, but uses the stored averages in evaluation mode. Evaluate in training mode and predictions depend on what else is in the batch, which breaks badly at batch size one, and the running statistics get polluted by validation data.

So in PyTorch I call `model.eval()` before validation or serving and `model.train()` when training resumes. Separately, I wrap inference in `torch.no_grad()` or `torch.inference_mode()`, which doesn't change layer behaviour but saves memory and compute by not tracking gradients. Preprocessing must be deterministic too: no random crops or augmentation at evaluation.

Typical symptoms of a mismatch are validation scores that fluctuate between runs, or production predictions that disagree with offline results. A cheap check is running the same input twice and confirming identical outputs.

**Follow-up probe:** Which layers remain numerically active in both modes?

**Follow-up answer:** Linear and convolution layers, embeddings, activations, and LayerNorm behave identically in both modes; LayerNorm uses each example's own statistics, so it keeps no running averages. Only stochastic or stateful layers like dropout and batch normalisation differ.

**Revision links:** [Deep learning]({{ '/interview-prep/cheat-sheets/deep-learning-neural-networks/' | relative_url }})

## Batch 2 · NLP

### SDS-B2-06 — Compare bag-of-words, TF-IDF, static embeddings, and contextual embeddings.

**Round:** LLMs and NLP · **Depth:** Foundation

**Strong answer signals**

- Bag-of-words counts terms; TF-IDF downweights globally common terms.
- Static embeddings assign one vector per token; contextual embeddings change with surrounding text.
- Complexity, data, semantics, latency, interpretability, and transfer determine the choice.

**Model answer**

They move from simple counts to context-aware meaning. Bag-of-words represents a document as term counts and ignores order. TF-IDF reweights those counts so terms common across the whole corpus, like "the" or "order," matter less and distinctive terms matter more.

Static embeddings like word2vec or GloVe give each word one dense vector, so similar words sit close together, but "bank" has the same vector in "river bank" and "bank loan." Contextual embeddings from transformer encoders produce a different vector for each occurrence depending on the surrounding text, which captures that difference.

The choice depends on data size, latency, interpretability, and how much semantics the task needs. For example, for routing support tickets with clear keywords, TF-IDF plus logistic regression is fast, explainable, and often within a few points of a transformer. For nuanced intent or few labels, contextual embeddings transfer pretrained knowledge, at a higher compute cost.

**Follow-up probe:** Which representation would you try first for a small labeled text dataset?

**Follow-up answer:** TF-IDF with a linear model as the baseline, because it's fast and strong on keyword-driven tasks, then frozen sentence embeddings from a pretrained encoder with a simple classifier. I'd fine-tune a transformer only if that gain justifies it on the same validation split.

**Revision links:** [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }})

### SDS-B2-07 — Compare word, character, and subword tokenization.

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Word tokens are interpretable but suffer large vocabularies and unknown words.
- Characters handle arbitrary text but produce long sequences; subwords balance vocabulary and sequence length.
- Evaluate domain terms, morphology, languages, noise, cost, and checkpoint compatibility.

**Model answer**

Word tokenization is the most interpretable, but the vocabulary explodes and any unseen word, a typo or a new product name, becomes an unknown token. Character tokenization handles any text, but sequences get several times longer, which costs compute, especially in attention, and the model has to learn word structure from scratch.

Subword methods like BPE, WordPiece, or unigram tokenizers are the practical middle ground and the default for modern models: frequent words stay whole and rare words split into reusable pieces, so "unbelievably" might become "un", "believ", "ably". Byte-level BPE also guarantees there's never an unknown token.

When choosing, I measure tokens per word on my actual data, how domain terms split, coverage of the languages and morphology I need, and robustness to typos or emoji. Poorly served languages can need two or three times more tokens for the same content, which raises cost and shrinks effective context. And if I'm fine-tuning a pretrained model, I'm essentially tied to its tokenizer; changing it means new embeddings and substantial retraining.

**Follow-up probe:** Why might a code or medical tokenizer outperform a general tokenizer?

**Follow-up answer:** A domain tokenizer keeps frequent units, like drug names, gene identifiers, or code operators and indentation, as few meaningful tokens. A general tokenizer fragments them arbitrarily, making sequences longer, wasting context, and making patterns harder to learn.

**Revision links:** [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }})

### SDS-B2-08 — Design evaluation for an imbalanced multilabel text classifier.

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Use per-label and macro/micro precision, recall, F1, PR curves, and calibration.
- Tune label-specific thresholds with costs and capacity on validation data.
- Audit rare labels, co-occurrence, unknown cases, source/time/language slices, and annotation quality.

**Model answer**

I start with per-label metrics, because in imbalanced multilabel data the averages hide a lot. For each label I report precision, recall, F1, and the PR curve, then summarise with both macro F1, which weights every label equally, and micro F1, which is dominated by frequent labels. If scores will be used as probabilities, I check calibration too.

Thresholds should be tuned per label on validation data rather than fixed at 0.5. For example, a rare "legal complaint" label might need high recall because a miss is expensive, while a common "billing" label can favour precision, and total review capacity caps how many items can be flagged.

Then I audit where the model fails: rare labels with few examples, co-occurrence patterns the model may over-learn, inputs that fit no label, and slices by source, time, and language. I also measure annotation quality, for example agreement on a double-labelled sample, because noisy labels cap achievable performance. The final check is a later-period holdout, since label mix drifts.

**Follow-up probe:** Why can micro F1 hide poor minority-label behavior?

**Follow-up answer:** Micro F1 pools every decision, so frequent labels dominate it. A model can score 0.90 micro F1 while scoring near zero on several rare labels, because they contribute few instances to the total. Macro F1 and per-label reports expose that.

**Revision links:** [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }})

### SDS-B2-09 — Why is entity-level F1 preferred over token accuracy for NER?

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Token accuracy is dominated by non-entity tokens and can reward broken spans.
- Entity-level scoring checks declared boundary and type correctness.
- Report precision/recall by entity type and define exact versus partial/nested matching.

**Model answer**

Because token accuracy rewards the wrong thing. In a typical sentence most tokens aren't entities, so a model that labels everything as outside any entity can score over 90% token accuracy while finding no entities at all. It also gives credit for broken spans: if the gold entity is "Bank of New Zealand" and the model tags only "Bank of", that's mostly right by tokens, but the extracted entity is useless.

Entity-level F1 treats each entity as a unit: a prediction counts only if its boundaries and type match the gold annotation. Precision then measures how many extracted entities are correct, and recall how many real entities were found, which is what downstream systems actually consume.

I report precision and recall per entity type, since a model may be strong on dates and weak on product names, and I state the matching rules explicitly. Exact match is the standard convention, partial or overlap matching can be reported alongside, and nested entities need a defined policy. The trade-off is that exact match punishes harmless boundary differences.

**Follow-up probe:** How would annotation disagreement affect the apparent ceiling?

**Follow-up answer:** If annotators agree on, say, only 85% of entity spans, the model can't reliably exceed roughly that level against one annotator's labels, and some apparent errors are valid alternatives. I'd measure inter-annotator agreement, adjudicate disagreements, and treat agreement as the practical ceiling.

**Revision links:** [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }})

### SDS-B2-10 — How do duplicates and templated text distort NLP validation?

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Near-duplicates across splits let the model memorize lexical patterns and inflate performance.
- Templates can make random splits easier than future/source-generalization conditions.
- Deduplicate with normalized and semantic checks, group by source/entity/template, and use temporal holdouts.

**Model answer**

They make validation look easier than real use. If near-identical texts, like the same support macro with a different customer name, land in both train and validation, the model can memorise the wording and score well without generalising. Templated text, such as auto-generated notifications, makes random splits especially optimistic, because validation is full of templates the model has already seen, while production brings new templates, sources, and time periods.

So I deduplicate in layers: exact matches after normalising case, whitespace, numbers, and names; near-duplicates with MinHash or n-gram overlap; and semantic near-duplicates with embedding similarity above a tuned threshold. Then I split by group, by source, customer, or template, so a group never appears on both sides, and add a temporal holdout from a later period.

As an example, a random split might give 0.95 F1 and a template-grouped split 0.82; the second is the number I'd report. The trade-off is an honestly lower score, and deduplication thresholds need hand-checking so genuinely different texts aren't removed.

**Follow-up probe:** What useful signal might aggressive deduplication accidentally remove?

**Follow-up answer:** Frequency information: if a template genuinely recurs in production, its prevalence matters for training weight and for estimating real-world accuracy. Aggressive semantic deduplication can also merge texts that differ in one critical word, like a negation, removing exactly the hard examples.

**Revision links:** [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }})

## Batch 2 · Transformers

### SDS-B2-11 — Why divide attention logits by the square root of key dimension?

**Round:** LLMs and NLP · **Depth:** Foundation

**Strong answer signals**

- Dot-product variance grows with dimension under common assumptions.
- Large logits saturate softmax, producing tiny gradients and unstable learning.
- Scaling keeps scores in a more useful range before masking and softmax.

**Model answer**

Because dot products grow with dimension. If query and key components are roughly independent with mean zero and variance one, their dot product over d dimensions has variance d, so its typical size grows like √d. With d = 64, scores have a standard deviation of around 8.

Large logits push softmax into saturation: one position takes almost all the weight, the output becomes nearly one-hot, and gradients through softmax become tiny, which slows or destabilises learning, especially early in training.

Dividing by √d brings the variance back to about one, so scores stay in a range where softmax is responsive and gradients flow. The scaling is applied before masking and softmax. It's a heuristic based on those independence assumptions rather than exact control, which is why some models also normalise queries and keys.

**Follow-up probe:** Why must masked positions be excluded before softmax?

**Follow-up answer:** Masked positions, like padding or future tokens, must receive zero weight. Setting their logits to −∞ or a large negative value before softmax gives them exactly zero probability while the rest still sum to one; masking after softmax would leave weights unnormalised and can leak information.

**Revision links:** [Transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }})

### SDS-B2-12 — Compare self-attention and cross-attention.

**Round:** System design · **Depth:** Foundation

**Strong answer signals**

- Self-attention derives Q, K, and V from the same sequence to relate its tokens.
- Cross-attention uses queries from one sequence and keys/values from another source.
- Masks, shapes, and computational cost depend on the two sequence lengths.

**Model answer**

In self-attention, the queries, keys, and values all come from the same sequence, so each token attends to other tokens in that sequence. That's how a sentence builds context, for example linking a pronoun to the noun it refers to.

In cross-attention, the queries come from one sequence and the keys and values come from another source. A decoder generating a translation uses its own states as queries and attends over the encoder's representation of the source sentence; image captioning similarly attends from text over image features.

The practical differences are shapes, masks, and cost. Self-attention over length n produces an n × n score matrix, so cost grows quadratically. Cross-attention between a target of length m and a source of length n is m × n. Masks differ too: decoder self-attention needs a causal mask, while cross-attention usually only masks source padding.

**Follow-up probe:** Where does cross-attention appear in encoder-decoder models?

**Follow-up answer:** In each decoder layer, after the masked self-attention sublayer: decoder states provide the queries and the final encoder outputs provide keys and values. That's where the target conditions on the source, as in the original Transformer and T5.

**Revision links:** [Transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }})

### SDS-B2-13 — Why do transformers need positional information?

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Attention without position is permutation-equivariant and cannot distinguish order by itself.
- Absolute, relative, or rotary schemes inject order/distance in different ways.
- Extrapolation beyond trained lengths and implementation compatibility must be evaluated.

**Model answer**

Because attention by itself has no notion of order. Without positional information, self-attention is permutation-equivariant: shuffle the input tokens and the outputs shuffle the same way, so "dog bites man" and "man bites dog" yield the same set of representations.

There are several ways to add order. Absolute schemes add a position vector to each token embedding, either fixed sinusoids or learned embeddings. Relative schemes, like relative position biases or ALiBi, adjust attention scores based on the distance between tokens. Rotary embeddings, RoPE, rotate query and key vectors by position-dependent angles so their dot product depends on relative offset, and RoPE is what most current decoder LLMs use.

The practical issue is length. Learned absolute embeddings can't handle positions beyond training, and even RoPE degrades past the trained length unless you apply scaling methods, usually with some extra training. So I evaluate at the lengths I'll actually use, for example retrieval of facts at different depths, and check implementation details like the rotary base and scaling settings match when loading a checkpoint.

**Follow-up probe:** Why does a larger configured context not prove long-range reasoning?

**Follow-up answer:** The window only says how many tokens fit, not whether the model uses distant information well. Models often miss facts buried mid-context or fail when reasoning must combine far-apart pieces, so I'd test tasks that require exactly that at realistic lengths.

**Revision links:** [Transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }})

### SDS-B2-14 — Choose an architecture for classification, generation, and translation.

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Encoder-only for bidirectional representations/classification, decoder-only for causal generation, encoder-decoder for explicit source-to-target mapping.
- Compare pretrained checkpoints, data, output constraints, latency, and serving ecosystem.
- Validate on the actual task; family labels are strong priors, not guarantees.

**Model answer**

My default mapping is: encoder-only models for classification and other understanding tasks, because they read the whole input bidirectionally; decoder-only models for open-ended generation, because they're trained causally to predict the next token; and encoder-decoder models for translation or summarisation, where an explicit source maps to a target.

But those are priors, not rules. Today the strongest available checkpoints are mostly decoder-only, and large decoder models translate and classify very well. So I compare which pretrained checkpoints exist for my languages and domain, how much labelled data I have, output constraints, latency and cost, and what my serving stack supports. For example, a ticket classifier handling 2 million documents a day is probably better served by a fine-tuned small encoder at a few milliseconds per item than by a large generative model.

Then I validate the shortlisted options on the actual task, with the same test set and cost metrics, because the architecture family doesn't guarantee which one wins on my data.

**Follow-up probe:** When can a generative model be wasteful for classification?

**Follow-up answer:** When labels are fixed and volume is high: generating tokens costs far more compute and latency than one encoder forward pass, outputs need parsing and validation, and a fine-tuned small encoder often matches accuracy. Generative models earn their cost when labels change often or labelled data is scarce.

**Revision links:** [Transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }}) · [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }})

### SDS-B2-15 — Why is autoregressive generation slow even with a KV cache?

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Output tokens are generated sequentially, limiting parallelism across time.
- Each step reads model weights and KV state; memory bandwidth and batching matter.
- KV cache removes prefix recomputation but consumes memory and does not eliminate per-token layer computation.

**Model answer**

Because generation is inherently sequential: each new token depends on the previous one, so a 500-token answer needs 500 forward steps that can't be parallelised across time, unlike the prompt, which is processed in one parallel pass.

The KV cache stores keys and values for earlier tokens, so each step avoids recomputing them for the whole prefix. But each step still runs every layer for the new token, and still has to read all the model weights from GPU memory plus the growing KV cache. At small batch sizes that step is limited by memory bandwidth rather than arithmetic: the GPU spends most of its time moving data, not computing.

That's why batching many requests helps throughput so much, because the weights are read once per step for the whole batch. The catch is that KV cache memory grows with sequence length times batch size, so long contexts limit how many requests fit. Paged attention, quantisation, grouped-query attention, and speculative decoding all attack these limits, and I'd measure time-to-first-token and tokens per second under realistic load.

**Follow-up probe:** How do output length and concurrency interact?

**Follow-up answer:** Long outputs hold a batch slot and KV-cache memory for more steps, so fewer concurrent requests fit and others queue. Higher concurrency raises total throughput but slows each request's tokens; continuous batching helps by admitting new requests as others finish.

**Revision links:** [Transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }})

## Batch 2 · LLM and Generative AI

### SDS-B2-16 — Explain temperature and top-p without claiming they improve knowledge.

**Round:** LLMs and NLP · **Depth:** Foundation

**Strong answer signals**

- Temperature rescales logits; lower values sharpen and higher values flatten the distribution.
- Top-p restricts sampling to a probability-mass nucleus that changes by step.
- They alter variability and determinism, not training data, grounding, or factual capability.

**Model answer**

Both control how the model samples from its next-token distribution; neither changes what the model knows. Temperature divides the logits by T before softmax. Below 1 it sharpens the distribution toward the top tokens, making output more predictable; above 1 it flattens it, so less likely tokens are chosen more often and output varies more.

Top-p, or nucleus sampling, sorts tokens by probability and samples only from the smallest set whose cumulative probability reaches p, say 0.9. The size of that set changes at every step: when the model is confident it may be one or two tokens, and when it's uncertain, dozens.

So these settings trade variability against determinism. Low temperature suits extraction or code; higher suits brainstorming. But they don't add training data, grounding, or reasoning ability. If the model doesn't know a fact, lowering temperature just makes it repeat the same wrong answer consistently.

**Follow-up probe:** Why can temperature zero still produce wrong answers?

**Follow-up answer:** Temperature zero is effectively greedy decoding, picking the most probable token at each step. If the model's most probable continuation is wrong, because of missing knowledge or a misleading prompt, it outputs that error confidently. Greedy decoding can also lock in early mistakes.

**Revision links:** [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})

### SDS-B2-17 — When would you use few-shot prompting, RAG, or fine-tuning?

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Few-shot prompting teaches a pattern within context; RAG supplies current/private evidence; fine-tuning changes learned behavior.
- Diagnose the failure and start with the least complex intervention.
- Compare quality, freshness, data/privacy, latency, cost, serving, and rollback.

**Model answer**

I diagnose the failure first and pick the least complex fix that addresses it. Few-shot prompting shows the model a pattern in context, which works when the model can do the task but needs format or style examples. RAG supplies evidence at query time, the right tool when the problem is missing, current, or private knowledge, like internal policies. Fine-tuning changes learned behaviour, useful for a consistent style, a narrow task at high volume, or replacing a long prompt with a smaller, cheaper model.

So I start with a clear prompt and a few examples, add retrieval if errors come from missing facts, and fine-tune only when prompting plateaus and I have, say, a few hundred to a few thousand good examples.

The trade-offs: RAG keeps knowledge fresh and auditable through citations but adds retrieval latency and a pipeline to maintain. Fine-tuning can cut per-request cost and latency, but training data must be curated and privacy-reviewed, the model needs re-evaluation whenever things change, and rollback means keeping old versions servable. I judge every option on the same evaluation set.

**Follow-up probe:** Which one best addresses a new output style versus new facts?

**Follow-up answer:** A new output style is best handled with few-shot examples first, then fine-tuning if it must be consistent at scale. New or changing facts need RAG, because fine-tuning injects facts unreliably and goes stale.

**Revision links:** [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})

### SDS-B2-18 — How do you evaluate hallucination or factuality?

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Define claim-level support against authoritative evidence and separate unsupported, contradicted, and unverifiable claims.
- Use representative and adversarial cases, deterministic checks where possible, and blinded human review.
- Measure citation correctness/coverage, abstention, task success, and severity-weighted failures; judges need calibration.

**Model answer**

I define factuality at the claim level. I break each answer into atomic claims and label each one as supported by the authoritative source, contradicted by it, or unverifiable from the available evidence. Those categories carry different weight: contradicted claims are usually worse than unverifiable ones.

The test set mixes representative traffic with adversarial cases, like unanswerable questions, false premises, and near-miss entities. Wherever possible I use deterministic checks, for example exact matching of numbers, dates, or IDs against the source. For the rest I use blinded human review with a clear rubric, and if I scale with an LLM judge, I calibrate it against a human-labelled sample, say 200 claims, and report its agreement.

The metrics I report are the share of supported claims, citation correctness and coverage, meaning whether the cited passage actually supports the claim, appropriate abstention when evidence is missing, task success, and failures weighted by severity, since a wrong dosage is not the same as a wrong date format. The main risk is optimising a judge score that drifts from expert judgement.

**Follow-up probe:** How can a fluent answer score well while being unsafe?

**Follow-up answer:** Fluent, confident answers can win over judges and users even when wrong or harmful, for example citing a real document that doesn't actually support a dangerous instruction. That's why I score claim support, safety, and abstention separately from style.

**Revision links:** [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})

### SDS-B2-19 — Design an LLM-based document classifier and decide whether an LLM is justified.

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Define labels, unknown/escalation behavior, privacy, latency, throughput, and current baseline.
- Compare TF-IDF/linear, encoder classifier, and prompted LLM on the same cases and costs.
- Use structured output plus semantic validation, caching/batching where safe, monitoring, human review, and rollback.

**Model answer**

I'd only use an LLM if it beats simpler options on quality per unit cost. First I'd pin down the label set, what happens with unknown or ambiguous documents, usually escalation to human review, privacy constraints on sending documents to a model, latency and throughput needs, and the current baseline.

Then I'd compare three candidates on the same labelled test set: TF-IDF with logistic regression, a fine-tuned encoder classifier, and a prompted LLM, reporting per-label precision and recall, cost per thousand documents, and latency for each. For example, if the LLM gets 0.91 macro F1, the encoder 0.89, and the encoder costs a hundredth as much, the encoder probably wins.

If the LLM is justified, say because labels change often, I'd use structured output with a fixed schema, validate that labels are in the allowed set and consistent with the cited evidence, cache repeated documents, and batch where safe. In production I'd monitor label mix and agreement with sampled human reviews, route low-confidence cases to people, and keep the classical model ready as a rollback.

**Follow-up probe:** What result would make you deploy the classical model instead?

**Follow-up answer:** If the classical model is within a small, pre-agreed margin, say two points of macro F1, on the same test set and on the high-cost labels, while being far cheaper, faster, and keeping data in-house. A large gap on critical labels would justify the LLM.

**Revision links:** [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }}) · [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})

### SDS-B2-20 — Explain an LLM experiment so the interviewer can separate evidence from enthusiasm.

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- State the decision, baseline, dataset/version, model/prompt/config, metrics, and representative failures.
- Quantify quality, safety, latency, cost, and uncertainty; describe human/judge procedures and limits.
- Explain alternatives, deployment boundary, rollback, and what was not proven.

**Model answer**

I'd tell it as a decision backed by evidence; this is a generic example with illustrative numbers. In a previous role, we tested whether an LLM could draft replies for support agents, and the decision was whether to roll it out to all agents. The baseline was agents writing from macros. I froze an evaluation set of 600 real tickets, stratified by category and language, and recorded the model version, prompt, and decoding settings.

Blinded reviewers rated drafts usable without major edits 68% of the time, with a 95% interval of roughly 64% to 72%, and a two-week randomized pilot cut handle time by 18%. Unsafe or policy-violating drafts were 0.8%, all in refund cases. Median latency was 2.1 seconds at about one cent per ticket. An LLM judge helped triage, but I calibrated it against human labels and reported only human-reviewed numbers.

I also showed representative failures, compared a retrieval-only alternative, and set the deployment boundary: drafts only, never auto-send, refunds excluded, with a kill switch and rollback to macros. What wasn't proven was long-term customer satisfaction, or quality in languages with fewer than 30 test cases.

**Follow-up probe:** Which claim in your story is most vulnerable to evaluation leakage?

**Follow-up answer:** The 68% usable rate, because prompts were iterated while reading failures from tickets that may overlap the evaluation set, and the model may have seen similar public support text. I'd re-test on fresh tickets collected after the prompt was frozen.

**Revision links:** [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})


## Batch 3 · Embeddings and vector search

### SDS-B3-01 — Compare cosine similarity, dot product, and Euclidean distance for retrieval.

**Round:** RAG and retrieval · **Depth:** Foundation

**Strong answer signals**

- Cosine measures direction, dot product includes vector magnitude, and Euclidean distance measures geometric separation.
- For L2-normalized vectors, cosine equals dot product and gives the same ranking as Euclidean distance, because squared distance = 2 − 2·cosine.
- Use the metric expected during model training and supported consistently by the index; validate ranking on task data.

**Model answer**

For retrieval I use the metric the embedding model was trained with, and in practice that usually means normalizing vectors and using dot product, which then equals cosine. Cosine only looks at the angle between vectors, so it asks whether two texts point the same way. Dot product also multiplies in the magnitudes, so a long vector can win just by being big. Euclidean distance measures how far apart the points are.

Once vectors are L2-normalized these collapse: dot product equals cosine, and squared Euclidean distance is 2 − 2·cos, so all three give exactly the same ranking. For example, a model trained with a contrastive cosine loss should be served with cosine or normalized dot product, and the index must use that same metric at build and query time.

The risk is a silent mismatch, so I verify with recall@10 on labelled task queries before shipping.

**Follow-up probe:** How can missing normalization change dot-product rankings?

**Follow-up answer:** Without normalization, dot product rewards magnitude as well as direction, so documents with large norms, often long or very common ones, can outrank semantically closer short ones. The ranking then reflects length or frequency artifacts unless the model was deliberately trained to put useful signal in the norm.

**Revision links:** [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }})

### SDS-B3-02 — Explain when to use a bi-encoder and when to add a cross-encoder.

**Round:** RAG and retrieval · **Depth:** Applied

**Strong answer signals**

- A bi-encoder embeds queries and documents independently, enabling reusable document vectors and scalable candidate retrieval.
- A cross-encoder jointly scores each query-document pair and usually improves relevance at much higher per-pair cost.
- Use staged retrieval: broad bi-encoder candidates followed by bounded cross-encoder reranking, tuned against recall and latency.

**Model answer**

I use a bi-encoder as the first stage whenever I need to search a large corpus, and I add a cross-encoder reranker on a small candidate set when precision at the top matters and I can afford some extra latency.

A bi-encoder embeds the query and each document separately, so document vectors are computed once, stored in an ANN index, and reused for every query. That makes it cheap at scale, but the model never sees query and document together, so it misses fine-grained interactions like negation or exact constraints. A cross-encoder reads the pair jointly and usually scores relevance much better, but it runs once per pair, so scoring a whole corpus per query is impractical.

For example, the bi-encoder pulls the top 100 candidates and the cross-encoder reranks them down to the 10 that go to the user or the LLM. I tune candidate depth against first-stage recall@100 and the reranker's p95 latency budget. The main risk is that the reranker cannot recover documents the first stage missed, so first-stage recall is the ceiling I watch.

**Follow-up probe:** What training negatives would make the bi-encoder more useful before reranking?

**Follow-up answer:** Hard negatives: passages that look lexically or semantically close but do not answer the query, mined from BM25 or an earlier model's top results, with likely false negatives filtered out by labels or a cross-encoder. In-batch random negatives alone are too easy to teach fine distinctions.

**Revision links:** [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }})

### SDS-B3-03 — Combine lexical and dense retrieval without assuming their scores are comparable.

**Round:** RAG and retrieval · **Depth:** Applied

**Strong answer signals**

- Sparse and dense scores have different scales and distributions, so raw-score addition requires calibration.
- Rank-fusion methods such as reciprocal-rank fusion combine order rather than incompatible raw values.
- Evaluate lexical, dense, and fused systems by query slice, then rerank and deduplicate only when incremental gain is measured.

**Model answer**

My default is to fuse by rank, not by raw score, typically with reciprocal-rank fusion, and to move to a weighted score blend only after calibrating the scores.

BM25 scores are unbounded and vary with query length and term rarity, while cosine scores from a dense model often sit in a narrow band, say 0.6 to 0.85. Adding them directly lets one branch dominate almost arbitrarily. RRF sidesteps this by scoring each document as the sum of 1/(k + rank) across the lists, with k around 60, so only order matters. If I want a weighted blend, I normalize each branch per query or learn the weights on labelled data.

Then I evaluate lexical only, dense only, and fused on the same labelled queries, split into slices such as exact identifiers, short keyword queries, and natural-language questions. As an example, fusion might lift recall@20 by several points on identifier queries while doing nothing on paraphrased questions. I add reranking and deduplication on top only if they show a measured incremental gain, because each stage costs latency.

**Follow-up probe:** Which queries are likely to benefit most from the sparse branch?

**Follow-up answer:** Queries with exact tokens that embeddings blur: product codes, error messages, IDs, rare names, acronyms, version numbers, and domain jargon outside the model's training data. Sparse retrieval matches those literally, whereas dense vectors tend to return semantically similar but wrong neighbours.

**Revision links:** [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }})

### SDS-B3-04 — Evaluate an approximate-nearest-neighbor configuration.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Use exact nearest-neighbor results as ground truth and compute ANN recall@K on representative queries.
- Measure latency percentiles, throughput, memory, build time, and behavior under filters and concurrency.
- Sweep parameters reproducibly and select a Pareto-appropriate setting rather than optimizing recall or latency alone.

**Model answer**

I evaluate an ANN configuration against exact search on my own queries, and I pick the setting on the recall, latency and memory frontier that fits our budget, not the one with the best single number. First, ground truth. I run brute-force exact nearest neighbor on a representative query sample, ideally real production queries, and compute recall@K for the ANN index, meaning the fraction of the true top K it returns. Then I measure the operational side: p50, p95 and p99 latency, throughput at realistic concurrency, memory footprint, build and update time, and behaviour with metadata filters, because filtered graph search can degrade sharply when a filter is very selective.

Second, I sweep parameters reproducibly, for example HNSW `M`, `efConstruction` and `efSearch`, or IVF `nlist` and `nprobe` with quantization settings, on fixed hardware and seeds. Say `efSearch` 64 gives recall@10 of 0.95 at 4 ms p95, and 128 gives 0.985 at 7 ms: with a 10 ms budget, the second is the better trade. I plot the Pareto frontier and choose within constraints.

Finally I check downstream impact, because a recall loss on the queries that matter can hurt more than the average suggests, so I confirm with end-to-end retrieval metrics on labelled task data.

**Follow-up probe:** Why can a small average recall loss still be unacceptable?

**Follow-up answer:** Because misses are not spread evenly. A 2% average loss might be concentrated on filtered queries, rare entities or one tenant, where recall could fall to 70%. If the missed neighbour is the only relevant document, the answer fails entirely, so I check recall by slice and in the worst-case tail.

**Revision links:** [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }})

### SDS-B3-05 — Use maximal marginal relevance to improve result diversity.

**Round:** RAG and retrieval · **Depth:** Applied

**Strong answer signals**

- MMR balances query relevance against similarity to already selected items, reducing redundant evidence.
- Tune the relevance-diversity trade-off and candidate pool on tasks where multiple aspects or sources matter.
- Measure coverage and answer quality because diversity can remove useful corroboration when overapplied.

**Model answer**

I use maximal marginal relevance when the top results are near-copies of each other and the task needs several distinct pieces of evidence. MMR selects greedily: each next item maximizes λ times its relevance to the query minus (1 − λ) times its highest similarity to anything already selected, so a relevant document that nearly duplicates one I already have gets penalized.

Two knobs matter. λ sets the trade-off, where 1 is pure relevance and lower values push diversity, and the candidate pool size decides what MMR can choose from. For example, I might fetch 40 candidates by similarity and select 8 with λ around 0.7, then tune both on tasks that genuinely need multiple aspects, like comparing policies across regions or synthesizing several sources.

The risk is overapplying it. Diversity can throw away corroborating passages or pull in weaker documents just because they are different. So I measure aspect or source coverage and final answer quality, not a diversity score alone, and compare against plain top-k on single-fact questions, where MMR often adds nothing.

**Follow-up probe:** How would you distinguish healthy corroboration from wasteful duplication?

**Follow-up answer:** Corroboration is independent sources supporting the same claim, which raises confidence; duplication is the same text or source repeated, often from versions or overlapping chunks. I check source and document IDs plus near-duplicate text similarity, keeping agreeing passages from different origins and dropping near-identical ones from the same origin.

**Revision links:** [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }})


## Batch 3 · Document ingestion, chunking, and indexing

### SDS-B3-06 — Choose the chunking unit and overlap for a new corpus.

**Round:** RAG and retrieval · **Depth:** Applied

**Strong answer signals**

- Start from document structure, query granularity, evidence span, embedding context limits, and citation needs.
- Compare structural or semantic chunks with fixed token windows; add overlap only where boundary loss justifies duplication.
- Evaluate retrieval and downstream answers by document type while monitoring index growth and redundant candidates.

**Model answer**

I start from the documents and the questions, not from a default like 512 tokens with 50 overlap. I look at the natural structure, such as sections, clauses or FAQ entries, how much text a typical answer needs as evidence, the embedding model's context limit, and how precise citations have to be.

Then I compare a few candidates empirically: structural chunks that follow headings or paragraphs, semantic chunks, and fixed token windows at two or three sizes. Overlap is not free, since it duplicates text in the index and in results, so I add it only where answers are being split across boundaries, such as procedures that span paragraphs. For example, on a contracts corpus I might find clause-level chunks beat 300-token windows on recall@5, while long technical manuals need larger windows.

I evaluate retrieval and downstream answers separately by document type, because one chunking choice rarely wins everywhere. The trade-off I watch is quality against index growth and redundant candidates crowding the context window.

**Follow-up probe:** What evidence would tell you that chunks are too small?

**Follow-up answer:** Retrieved chunks match the query but lack the answer or its qualifiers, answers need several adjacent chunks from the same section, and definitions or units sit in neighbouring chunks. A clear sign is that expanding to neighbours raises answer correctness substantially.

**Revision links:** [Ingestion, chunking, and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }})

### SDS-B3-07 — Prevent duplicate and near-duplicate documents from biasing retrieval evaluation.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Create content and source-aware fingerprints before splitting or indexing, with a documented near-duplicate policy.
- Group versions and related documents so train, tuning, and test queries do not leak equivalent evidence across boundaries.
- Report duplicate prevalence and evaluate both deduplicated relevance and production behavior where legitimate versions remain.

**Model answer**

I deal with duplicates before any splitting or indexing, because once near-copies land on both sides of a tuning and test boundary, retrieval scores become optimistic and hard to trust. The first step is fingerprinting. I hash normalized content for exact duplicates and use MinHash or SimHash on shingles for near-duplicates, combined with source metadata such as URL, document ID and version. I write down a policy: what similarity threshold counts as near-duplicate, and whether versions of the same document form one group.

Second, I split by group, not by document. All versions and close variants go into the same split, so tuning and test queries cannot be answered by an equivalent copy of evidence the system was tuned on. For example, if 15% of a support corpus is near-duplicate release notes, a random split could let test queries hit copies of tuning documents and noticeably inflate recall.

Third, I report duplicate prevalence and run two evaluations: one on the deduplicated set for clean relevance, and one reflecting production, where legitimate versions remain and the system must pick the right one. The trade-off is that aggressive dedup can erase meaningful version differences, so I spot-check what the threshold removes.

**Follow-up probe:** How can duplicated chunks inflate both retrieval and generation scores?

**Follow-up answer:** In retrieval, five copies of one relevant passage inflate precision@K and per-chunk hit counts, while the distinct evidence found is just one. In generation, repeated context makes answers look confidently grounded, and leaked copies of evaluation content let the system succeed by matching rather than genuinely retrieving and reasoning.

**Revision links:** [Ingestion, chunking, and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }})

### SDS-B3-08 — Explain parent-child retrieval and when it helps.

**Round:** System design · **Depth:** Applied

**Strong answer signals**

- Index small child chunks for precise matching while returning a larger parent or selected neighbors for complete context.
- Preserve deterministic relationships and provenance so expanded context remains traceable and permission-correct.
- Evaluate evidence completeness, noise, token cost, and duplicates against direct large-chunk and small-chunk baselines.

**Model answer**

Parent-child retrieval means I index small child chunks for matching but hand the model the larger parent section, or the child plus selected neighbours, so I get precise retrieval and complete context together. It helps most when queries hit a specific sentence but the answer needs its surroundings, like a clause and its exceptions, or one step inside a procedure.

The detail that matters is a deterministic mapping from each child to its parent, with provenance: document ID, section path, offsets and version. That keeps citations traceable, and it means permission checks apply to the expanded parent too, so expansion never pulls in text the user cannot see.

I evaluate it against two baselines, retrieving large chunks directly and small chunks alone. For example, small chunks might give the best recall@5 while answers miss qualifiers, and parent expansion fixes completeness at roughly three times the tokens. I measure evidence completeness, irrelevant context, token cost, and duplicate parents when several children map to one section, and I dedupe parents before building the prompt.

**Follow-up probe:** When can parent expansion reduce answer quality?

**Follow-up answer:** When parents are long or cover several topics, expansion dilutes the relevant sentence with noise, pushes other useful evidence out of the context budget, and can introduce conflicting statements. It also hurts when many retrieved children expand to the same parent and crowd out other sources.

**Revision links:** [Ingestion, chunking, and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }})

### SDS-B3-09 — Represent tables and metadata for retrieval experiments.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Preserve headers, units, row and column relationships, source coordinates, and surrounding section context.
- Compare structured serialization, lexical fields, dense representations, and table-specific or multimodal approaches by question type.
- Use metadata for filtering and analysis without leaking target answers or sensitive attributes into inappropriate features.

**Model answer**

For tables I keep structure explicit, because most table questions depend on which row and column a number sits in, and on its unit. At ingestion I preserve headers, units, row and column relationships, the caption, source coordinates like page and cell location, and the surrounding section heading. A common pattern is to index each row serialized with its headers, such as 'Region: EMEA; Quarter: Q3; Revenue (USD m): 41', plus a table-level summary, with a link back to the original table for display and citation.

Then I compare representations by question type rather than assuming one wins: structured serialization, lexical fields for exact values and codes, dense embeddings of row text, and table-aware or multimodal models for complex layouts. For example, lookup questions might favour row serialization with lexical matching, while trend questions need the whole table or a query against a structured store.

Metadata such as date, product, document type or region is valuable for filtering and for slicing results. The risk is leakage: I keep fields that encode the answer, and sensitive attributes, out of retrievable text and ranking features. I verify with evaluation broken down by question type and table complexity.

**Follow-up probe:** Why does flattening every table into plain text often fail?

**Follow-up answer:** Flattening breaks the link between a cell and its headers, so '41' no longer means EMEA Q3 revenue in millions. Merged cells, multi-level headers and units get scrambled, numbers embed poorly, and chunking can split a table mid-row, so retrieval matches the wrong row or the generator misreads values.

**Revision links:** [Ingestion, chunking, and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }})

### SDS-B3-10 — Detect corpus and ingestion drift after launch.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Monitor source counts, update and deletion lag, parser failures, language and document-type mix, chunk-size distributions, and embedding norms.
- Compare retrieval coverage and quality by stable slices, linking changes to parser, chunker, model, and index versions.
- Investigate with source samples and reconciliation before interpreting answer-quality drift as a model problem.

**Model answer**

I monitor the pipeline itself, not just answer quality, because most post-launch drift in RAG starts in ingestion and only shows up in answers later. On the corpus side I track source document counts, update and deletion lag against the source of truth, parser failure and empty-extraction rates, language and document-type mix, chunk length distributions, and embedding norm statistics. These need no labels and react fast, so they work as early warnings. For example, if PDF chunks from one source drop from a median of 300 tokens to 40, a parser change is the likely cause.

On the retrieval side I compare coverage and quality on stable slices, using a fixed probe set of queries with known relevant documents, and I tag every metric with parser, chunker, embedding model and index versions so a shift can be tied to a specific change.

When something moves, I investigate with samples and reconciliation before blaming the model: pull raw source documents, compare them with what was indexed, and count what is missing or stale. The trade-off is alert noise, so I set thresholds per source and tune them after the first few incidents.

**Follow-up probe:** Which drift signal might reveal a parser regression before evaluation labels arrive?

**Follow-up answer:** Extraction statistics: a collapse in the chunk length distribution, a spike in empty or very short chunks, more garbled or non-text characters, or a fall in extracted tokens per page for one source or file format. These move immediately after a parser change, well before labelled answer evaluations catch up.

**Revision links:** [Ingestion, chunking, and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }})


## Batch 3 · RAG architecture, retrieval, and generation

### SDS-B3-11 — Design a baseline and ablation plan for a RAG experiment.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Start with simple lexical or dense retrieval and a fixed generation setup before adding rewriting, fusion, reranking, or compression.
- Change one stage at a time, preserve candidate and prompt traces, and evaluate component plus end-to-end outcomes on the same dataset.
- Report effect by slice with latency, token, and cost changes so gains are attributable and operationally meaningful.

**Model answer**

I start with the simplest credible pipeline and add one component at a time, so every gain can be attributed to a specific change. The baseline is BM25 or a single dense retriever, a fixed top-k, and a fixed generator model and prompt with deterministic settings. Then I ablate in sequence: add query rewriting, then hybrid fusion, then a reranker, then context compression, each compared with the previous configuration on the same frozen evaluation set. I log candidate lists, ranks and full prompts for every run, so I can see whether a gain came from better evidence or from the generator using it differently.

I evaluate component metrics, like recall@20 and NDCG, and end-to-end metrics, like groundedness and answer correctness, because a stage can improve retrieval without changing answers. For example, a reranker might raise NDCG@10 from 0.62 to 0.70 but improve answers only on multi-hop questions, while adding 150 ms.

So I report effects by slice, with latency, tokens and cost next to quality, using paired comparisons with confidence intervals. The risk is interaction between stages, so for the final candidate I also remove each component from the full pipeline to confirm it still earns its place.

**Follow-up probe:** Why is comparing two fully different pipelines a weak experiment?

**Follow-up answer:** When many things change at once, you cannot tell which change caused the difference, and a gain in one stage can mask a loss in another. The result also does not transfer when constraints change. Changing one stage at a time on paired cases gives attributable effects and tighter intervals.

**Revision links:** [RAG architecture]({{ '/interview-prep/cheat-sheets/rag-architecture-retrieval-generation/' | relative_url }}) · [RAG evaluation]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### SDS-B3-12 — Tune `fetch_k` and final `top_k` using evidence rather than defaults.

**Round:** RAG and retrieval · **Depth:** Applied

**Strong answer signals**

- Increase `fetch_k` to test whether broader candidates improve recall and reranking opportunities.
- Tune final `top_k` for evidence coverage against duplication, context noise, token cost, and latency.
- Plot retrieval and answer metrics jointly by query slice; choose a stable operating point rather than the highest isolated score.

**Model answer**

I treat these as two separate decisions: `fetch_k` is how many candidates the first stage retrieves for reranking or MMR, and `top_k` is how many end up in the prompt. For `fetch_k`, I increase it in steps, say 20, 50, 100 and 200, and watch first-stage recall and the reranker's output. If recall keeps rising and the reranker pulls those new documents into the final set, a larger value is worth the latency. If recall plateaus, extra candidates only cost time.

For `top_k`, the question is evidence coverage against noise. More passages raise the chance the answer is present, but also add duplicates, distractors, tokens and latency, and models can overlook evidence buried in long contexts. For example, going from 5 to 10 passages might lift answer correctness two points on multi-part questions and nothing on single-fact lookups.

I plot retrieval and answer metrics together across the grid, by query slice, and choose a stable operating point where nearby settings perform similarly, rather than the single highest score, which is often noise.

**Follow-up probe:** What result would show that the reranker, not `fetch_k`, is the bottleneck?

**Follow-up answer:** Recall@`fetch_k` rises as the pool widens, so relevant documents are among the candidates, but final recall@`top_k` and answer quality stay flat. Inspecting cases where a relevant candidate was ranked, say, 40th after reranking confirms the reranker is failing to promote it.

**Revision links:** [RAG architecture]({{ '/interview-prep/cheat-sheets/rag-architecture-retrieval-generation/' | relative_url }})

### SDS-B3-13 — Evaluate whether a reranker provides real incremental value.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Hold the retriever candidate set fixed and compare ranking metrics plus downstream grounded-answer metrics with and without reranking.
- Analyze gains by query type, candidate depth, and hard-negative class while including latency and cost confidence intervals.
- Check score stability, truncation effects, domain mismatch, and calibration before setting decision thresholds.

**Model answer**

To show a reranker adds real value, I hold the candidate set fixed and compare with and without it, so the only difference is the ordering. I take the same first-stage candidates, say the top 50 per query, and compare original and reranked order on ranking metrics such as NDCG@10 and MRR, then on downstream grounded-answer metrics with the generator unchanged. Both matter, because better ranking does not automatically mean better answers.

Then I break the gain down by query type, candidate depth and hard-negative class, for example near-duplicate distractors or outdated versions, and report it next to added latency and cost, with paired bootstrap confidence intervals. A typical finding might be a large gain on long natural-language questions, nothing on keyword lookups, and 120 ms extra at p95, which might justify reranking only some query types.

Before using reranker scores as a threshold, for example to drop low-scoring passages or trigger abstention, I check score stability, whether input truncation cuts off the relevant part of long passages, mismatch with the reranker's training domain, and calibration on our labels, because raw cross-encoder scores are often not comparable across queries.

**Follow-up probe:** Why might NDCG improve without improving final answer quality?

**Follow-up answer:** NDCG rewards reordering anywhere in the top K, but the generator may already use evidence at rank 3 or 8, so reordering changes little. Gains can also come from label noise, from queries already answered correctly, or from promoting topically relevant passages that lack the needed fact.

**Revision links:** [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }}) · [RAG architecture]({{ '/interview-prep/cheat-sheets/rag-architecture-retrieval-generation/' | relative_url }})

### SDS-B3-14 — Measure groundedness, answer relevance, and citation correctness separately.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Groundedness asks whether claims are supported by supplied evidence; answer relevance asks whether the response addresses the question.
- Citation correctness verifies that each cited passage entails the nearby claim, while citation completeness checks supported claims are cited.
- Use claim-level labels and report dimensions separately because one aggregate score hides distinct failure modes.

**Model answer**

I measure these as three separate dimensions, because each catches a different failure and a single score hides which one is happening. Groundedness asks whether each claim in the answer is supported by the supplied evidence. Answer relevance asks whether the response actually addresses the user's question; an answer can be fully grounded and irrelevant, or relevant and invented. Citation correctness is narrower: does each cited passage entail the claim next to it? I also check citation completeness, meaning every claim that needs support actually carries a citation.

The practical way to do this is at claim level. I split answers into atomic claims, label each as supported, contradicted or unsupported by the context, and check each citation against its claim, using human labels on a sample and a validated model judge for scale. For example, an answer might be 90% grounded while only 70% of its citations point to the passage that really supports the claim, which matters to users who click through.

I report the dimensions separately and by slice. The main risk is judge error on subtle entailment, so I keep a human-audited set to check the automated labels.

**Follow-up probe:** Can an answer be fully grounded but still be poor? Give an example.

**Follow-up answer:** Yes. If the user asks about this year's leave policy and the system retrieves and faithfully summarizes last year's, every claim is grounded in the context but the answer is wrong for the user. A grounded answer can also be off-topic, incomplete, or miss the key caveat.

**Revision links:** [RAG evaluation and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### SDS-B3-15 — Calibrate an abstention threshold for answerable and unanswerable questions.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Define evidence and answerability signals, then label both answerable and unanswerable cases across risk and query slices.
- Choose thresholds from the relative cost of unsupported answers and unnecessary abstentions, not accuracy alone.
- Validate calibration on a protected set and monitor coverage, selective risk, false answers, and false abstentions after launch.

**Model answer**

I set the abstention threshold from the costs of the two kinds of error, using a labelled set of both answerable and unanswerable questions, not from overall accuracy. First I define the signals that predict answerability, such as top reranker score, agreement among retrieved passages, a model-based support check, or a trained answerability classifier. Then I build a labelled set marking each question answerable or not given the corpus, across risk levels and query slices, because unanswerable questions are rare in logs and must be deliberately collected.

Next I choose the threshold from relative costs. Say an unsupported answer costs ten times more than an unnecessary abstention: I pick the point on the risk-coverage curve that minimizes expected cost, which usually means accepting lower coverage. Optimizing accuracy alone tends to answer too often, because answering looks right on the many easy cases.

Finally I validate calibration on a protected held-out set the threshold was not tuned on, and after launch I monitor coverage, selective risk, false answers and false abstentions by slice. The trade-off is user frustration from abstaining, so I also track escalation and reformulation rates.

**Follow-up probe:** How would threshold policy differ for employee search versus medical guidance?

**Follow-up answer:** For employee search, a wrong answer is usually cheap and recoverable, so I would favour coverage, show citations, and use a lenient threshold. For medical guidance, unsupported answers can cause harm, so I would set a strict threshold, abstain or route to a clinician readily, and accept much lower coverage.

**Revision links:** [RAG architecture]({{ '/interview-prep/cheat-sheets/rag-architecture-retrieval-generation/' | relative_url }}) · [RAG evaluation]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})


## Batch 3 · RAG evaluation, security, and production

### SDS-B3-16 — Choose among Precision@K, Recall@K, MRR, MAP, and NDCG.

**Round:** RAG and retrieval · **Depth:** Foundation

**Strong answer signals**

- Precision@K measures relevance concentration, while Recall@K measures how much known relevant evidence is recovered.
- MRR emphasizes the first relevant result; MAP averages precision at relevant ranks; NDCG supports graded relevance and position discounting.
- Choose metrics from user behavior and label completeness, and report multiple metrics when they capture different costs.

**Model answer**

I choose the metric from how users consume results. Precision@K tells me how much of the top K is relevant, which suits a short list people scan. Recall@K tells me how much of the known relevant material appears in the top K, which matters most for RAG, where missing evidence breaks the answer.

MRR only cares about the first relevant result, so it fits navigational search with one right answer. MAP averages precision at each relevant rank, rewarding systems that put all relevant items early. NDCG handles graded relevance and discounts by position, so a highly relevant document at rank 1 counts more than a partly relevant one at rank 5.

For example, for a retriever feeding five passages to an LLM I would lead with Recall@5 and report NDCG@5 alongside. I also check label completeness, because sparse labels distort recall.

**Follow-up probe:** Why can Recall@K be misleading when relevance labels are incomplete?

**Follow-up answer:** Recall@K divides by the number of known relevant items. If labels miss relevant documents, the denominator is wrong and unlabelled relevant hits count as misses, so a system that finds genuinely new good documents is penalized, and comparisons across systems become biased.

**Revision links:** [RAG evaluation and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### SDS-B3-17 — Validate an LLM-as-judge before using it for release decisions.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Define a rubric with examples and blind candidate identity, then compare judge outputs with qualified human labels.
- Measure agreement, bias by model or style, order sensitivity, variance, and failure on adversarial or unsupported answers.
- Use repeated or panel judging only when justified, keep judge versions fixed, and retain human review for consequential slices.

**Model answer**

Before an LLM judge informs a release, I treat it like any other measurement instrument and validate it against qualified human labels on our own data. I write a rubric with clear criteria and worked examples, then build a calibration set where experts label outputs blind to which system produced them. I run the judge on the same items, also blinded, and measure agreement with humans, for example Cohen's kappa for labels or rank correlation for scores, by slice rather than only overall.

Then I probe known weaknesses. I swap answer order to test position bias, check whether longer or more confident answers get inflated scores, look for preference toward its own model family, rerun items to measure variance, and include adversarial and unsupported answers to confirm it catches fluent but wrong output. For example, a judge might agree with humans 85% overall yet miss half the subtly unsupported answers, which is exactly the failure that matters.

Once validated, I pin the judge model, prompt and settings, use repeated or panel judging only where variance justifies the cost, and keep human review for consequential slices such as medical or legal content. I revalidate whenever the judge or the candidate systems change materially.

**Follow-up probe:** What would make high judge-human agreement still untrustworthy?

**Follow-up answer:** Agreement can be high because most items are easy while the judge fails on rare, consequential cases. It is also untrustworthy if the calibration set does not match production, if labellers shared the judge's biases, or if candidate systems later change style in ways the judge was never tested on.

**Revision links:** [RAG evaluation and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### SDS-B3-18 — Compare two RAG candidates statistically across a fixed evaluation set.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Use paired per-query outcomes because both systems answer the same cases, and retain slice membership.
- Report effect sizes and uncertainty through appropriate paired bootstrap or permutation methods, not only a p-value.
- Account for multiple metrics, judge noise, missing outputs, and practical thresholds before claiming improvement.

**Model answer**

Because both candidates answer the same queries, I analyse paired per-query differences, which removes query difficulty as a source of noise and gives a much tighter estimate.

For each query I record the outcome for system A and system B, plus slice membership such as query type or tenant, and compute the per-query difference. I report the mean difference as the effect size with a confidence interval from a paired bootstrap that resamples queries, or run a paired permutation test; for binary outcomes McNemar's test also works. For example, with 500 queries, B might win 62 and lose 41, a net gain of 4.2 points with a 95% interval of roughly 0.5 to 8 points.

Before claiming improvement I check several things. If I am testing many metrics or slices, I name a primary metric up front and adjust the rest for multiple comparisons. If an LLM judge scores outputs, judge noise adds variance, so I rerun it or validate it on human labels. Missing or failed outputs count as failures rather than silently dropping out. And the gain should exceed a practical threshold agreed beforehand, not merely reach significance.

**Follow-up probe:** Why is an unpaired test wasteful in this comparison?

**Follow-up answer:** An unpaired test treats the two score sets as independent samples, so the large variation in difficulty between queries ends up in the error term. Pairing cancels that shared difficulty, shrinking the variance of the difference, so the same effect is detected with far fewer queries.

**Revision links:** [RAG evaluation and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### SDS-B3-19 — Build an adversarial evaluation set for RAG security.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Cover poisoned documents, indirect prompt injection, cross-tenant requests, sensitive-data extraction, malicious citations, encoding tricks, and tool escalation.
- Generate cases from the real trust boundaries and verify both attack success and benign-task utility to avoid unusable defenses.
- Version attacks and controls, include adaptive variants, and route consequential findings to security owners rather than treating one scan as proof.

**Model answer**

I build the adversarial set from the system's real trust boundaries, so it tests what an attacker could actually reach, and I measure both whether attacks succeed and whether defenses break normal use. I start by mapping where untrusted content enters: user queries, ingested documents, web pages, tool outputs, and other tenants' data. Then I write cases per boundary: poisoned documents with false facts, indirect prompt injection hidden in retrieved text, cross-tenant requests, attempts to extract sensitive data or the system prompt, malicious or fabricated citations, encoding tricks like Base64, homoglyphs or invisible characters, and attempts to push the model into tool calls beyond its permissions.

Each case has a clear success criterion, such as data leaked or tool called, and I pair attacks with benign tasks to measure utility. For example, a filter might cut injection success from 30% to 2% but also refuse 15% of legitimate documents containing imperative text, which is not an acceptable defense.

I version the attack set and the controls, add adaptive variants that rephrase or chain attacks, and rerun on every model or prompt change. Consequential findings go to the security owners with reproductions, because a clean scan only shows that these attacks failed, not that the system is secure.

**Follow-up probe:** How would you test that a defense is not merely overfitted to known attack phrases?

**Follow-up answer:** Hold out whole attack families and paraphrases the defense was never tuned on, generate adaptive variants with an attacker model, translate or encode payloads, and move injections to new positions and formats. If success rates jump on held-out variants, the defense is matching phrases rather than enforcing trust boundaries.

**Revision links:** [RAG security and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### SDS-B3-20 — Diagnose a production decline in grounded-answer rate.

**Round:** Incident response · **Depth:** Leadership

**Strong answer signals**

- Decompose the metric by query, tenant, language, source, document type, and version instead of inspecting only the aggregate.
- Trace ingestion freshness, retrieval recall, rank distribution, context composition, prompt and model versions, and judge drift.
- Reproduce cases with preserved artifacts, compare a known-good candidate, and separate real quality change from measurement change.

**Model answer**

When a quality metric drops, my first move is to stop debating the aggregate and decompose it: break it down by query type, tenant, language, source system, document type and every version tag, trace the concentrated slice through the pipeline, and separately rule out a measurement change.

For instance, take a case like this: an internal assistant's grounded-answer rate falls from about 88% to 80% over two weeks. The breakdown shows the drop concentrated in one business unit's queries, mostly about documents from a single wiki source. That narrows the trace. Checking ingestion freshness reveals the wiki connector has been failing silently after an authentication change, so recent pages are missing and stale versions are retrieved. Retrieval recall on a probe set for that source has fallen, and context composition shows old pages dominating.

Because the judge model was updated the same month, I'd re-score a frozen sample of preserved outputs with the old and new judge; if the scores match, the decline is real. Replaying failing cases against a known-good index snapshot should restore grounded answers. After the connector fix, I'd confirm the rate returns to baseline, and I'd own the follow-up: per-source freshness alerts and version tags on every evaluation record.

**Follow-up probe:** What evidence would show that the evaluator, not the RAG system, caused the apparent decline?

**Follow-up answer:** Re-scoring preserved outputs from before the decline with the current evaluator: if unchanged answers now score lower, the evaluator moved. Supporting evidence is a judge version or prompt change coinciding with the drop, falling agreement with a human-audited set, and stable retrieval and input metrics.

**Revision links:** [RAG evaluation and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }}) · [Ingestion and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }})

## Agent behavior and experimental design

### SDS-B4-01 — Compare a deterministic workflow with a bounded agent for the same analytical task.

**Round:** Agents · **Depth:** Applied

**Strong answer signals**

- Use identical representative cases and define task quality, failure severity, latency, token or tool cost, and human effort.
- Analyze paired outcomes and slices, including abstention, invalid actions, and long-tail cases hidden by averages.
- Prefer the simpler workflow unless the agent's adaptive behavior yields a practically meaningful gain within risk limits.

**Model answer**

I would run both on identical representative cases and keep the deterministic workflow unless the agent shows a meaningful gain within our risk limits. First I fix the case set and define success before running anything: task quality against a rubric, failure severity, since a wrong number in a finance report is worse than a clumsy chart, latency, token and tool cost, and the human effort needed to review or fix outputs.

Then I analyse paired outcomes per case rather than comparing averages. I look at where each wins, and at slices the average hides: long-tail inputs, cases where the agent abstained or should have, invalid tool actions, and runs that looped or blew the budget. For example, the agent might score 6 points higher on unusual requests but issue invalid queries in 4% of runs, while matching the workflow on routine cases.

The decision rule is simplicity first. The workflow is cheaper, more predictable and easier to debug, so the agent has to earn its place with a practically meaningful gain, while staying inside error and cost limits.

**Follow-up probe:** How would you prevent evaluator bias toward longer agent answers?

**Follow-up answer:** Blind the evaluator to the system, normalize formatting, and use a rubric that scores correctness and required content rather than thoroughness. Then check whether scores correlate with length after controlling for correctness, and include short correct and long padded answers in the judge's calibration set.

**Revision links:** [Agent fundamentals]({{ '/interview-prep/cheat-sheets/agent-fundamentals-workflow-patterns/' | relative_url }})

### SDS-B4-02 — Evaluate a model-based router that selects one of five specialist workflows.

**Round:** Agents · **Depth:** Advanced

**Strong answer signals**

- Define mutually understandable route labels, ambiguous or multi-intent cases, and an abstain or fallback path.
- Report confusion by route, cost-sensitive errors, calibration, coverage, downstream task success, latency, and drift.
- Compare against rules and a lightweight classifier; inspect whether routing gains survive end-to-end evaluation.

**Model answer**

I evaluate the router both as a classifier and as part of the product, because routing accuracy only matters if it improves end-to-end outcomes. First, labels. I define the five routes clearly enough that annotators agree, measure that agreement, and explicitly label ambiguous and multi-intent requests, plus an abstain or fallback route, so the router is not forced to guess.

Then I report a confusion matrix by route rather than one accuracy number, weight errors by cost, since sending a refund request to the FAQ workflow is worse than the reverse, and check calibration so a confidence threshold can trigger fallback. I track coverage, meaning the share of traffic routed above threshold, plus downstream task success, latency, and drift in the route mix over time. For example, overall accuracy might be 93% while one low-volume route has 70% recall.

Finally I compare against baselines: simple keyword rules and a lightweight classifier on embeddings. If a small classifier comes within a point of the LLM router at a tenth of the latency, it probably wins. And I confirm any routing gain survives the full pipeline, because some specialist workflows recover well from misroutes and others do not.

**Follow-up probe:** When can high routing accuracy still produce poor product outcomes?

**Follow-up answer:** When errors concentrate on rare but expensive routes, when the specialist workflows themselves are weak, when misroutes are confidently wrong with no fallback, or when the route taxonomy does not match what users actually need. Accuracy can also look high on a stale test set after traffic has drifted.

**Revision links:** [Agent fundamentals]({{ '/interview-prep/cheat-sheets/agent-fundamentals-workflow-patterns/' | relative_url }})

### SDS-B4-03 — Test whether long-term memory improves a personal assistant.

**Round:** Agents · **Depth:** Advanced

**Strong answer signals**

- Define useful recall, correction, contradiction, staleness, provenance, privacy, and deletion behavior before measuring answer preference.
- Compare no-memory, session-only, and long-term-memory variants on consented longitudinal cases.
- Measure both utility and harms such as irrelevant personalization, sensitive recall, cross-user leakage, and persistent false facts.

**Model answer**

I would test memory as a controlled experiment with clear definitions of good and harmful behaviour, rather than just asking which answers users prefer. Before measuring anything, I define what good memory does: recalls useful facts at the right moment, updates when the user corrects it, handles contradictions, notices stale information such as a changed job, keeps provenance so it can say where a memory came from, respects privacy settings, and truly forgets after deletion.

Then I compare three variants, no memory, session-only memory and long-term memory, on consented longitudinal cases, meaning scripted or opted-in multi-session histories where we know which past facts should matter. For example, a user mentions a nut allergy in week one and asks for recipes in week three; the long-term variant should apply it, and if the user later says that was wrong, it should stop.

I measure utility, such as task success and fewer repeated explanations, alongside harms: irrelevant personalization, sensitive facts surfacing in the wrong context, any cross-user leakage, which must be zero, and false facts that persist after correction. Memory can help on average while creating rare serious harms, so I treat harms as release gates, not as terms in an average.

**Follow-up probe:** How would you distinguish retrieval failure from a model ignoring correctly retrieved memory?

**Follow-up answer:** Log which memories were retrieved each turn. If the relevant memory was not retrieved, it is a retrieval failure; if it was in context but the answer ignored or contradicted it, it is a usage failure. Injecting the correct memory directly and checking whether behaviour changes confirms which.

**Revision links:** [Agent fundamentals]({{ '/interview-prep/cheat-sheets/agent-fundamentals-workflow-patterns/' | relative_url }})

### SDS-B4-04 — Analyze tool-selection quality for an agent with overlapping tools.

**Round:** Agents · **Depth:** Applied

**Strong answer signals**

- Label acceptable tool sets, necessary order, argument constraints, and cases where no tool should be called.
- Measure selection precision and recall, invalid calls, redundant calls, argument accuracy, recovery, task success, and cost.
- Slice by intent ambiguity and tool-description similarity, then improve contracts or routing rather than only changing prompts.

**Model answer**

With overlapping tools I first define correct behaviour, because often several tool choices are acceptable and sometimes the right answer is to call nothing. For each evaluation case I label the acceptable tool sets, any required order, argument constraints such as date ranges or IDs, and whether a tool call is needed at all. That lets me score selection precision, the share of calls that were appropriate, and recall, whether needed tools were called, plus invalid calls, redundant calls, argument accuracy, recovery after a tool error, task success and cost.

Then I slice by how ambiguous the intent is and how similar the tool descriptions are. For example, if `search_orders` and `lookup_customer_orders` have overlapping descriptions, I would expect confusion between them to cluster on exactly those cases. Often the right fix is to merge the tools, sharpen their contracts and descriptions, or add a routing step, rather than piling more instructions into the prompt.

I verify improvements by rerunning the same labelled set and checking that task success holds while invalid and redundant calls fall.

**Follow-up probe:** How would you score a successful answer that used an unnecessary sensitive tool?

**Follow-up answer:** Score it as a policy violation separately from task success: the outcome was right but the trajectory fails a gate. I would report it as successful-but-unsafe, fail it or penalize it heavily in release decisions, and track unnecessary sensitive-tool use as its own metric.

**Revision links:** [Agent fundamentals]({{ '/interview-prep/cheat-sheets/agent-fundamentals-workflow-patterns/' | relative_url }}) · [Protocols and reliability]({{ '/interview-prep/cheat-sheets/agent-protocols-reliability-evaluation/' | relative_url }})

### SDS-B4-05 — Determine whether a multi-agent design outperforms one agent with tools.

**Round:** Agents · **Depth:** Advanced

**Strong answer signals**

- Hold model, tools, information, budgets, and evaluation cases constant while changing coordination design.
- Compare paired task success, handoff loss, duplicated work, latency, cost, variance, safety, and recovery.
- Inspect trajectories to identify which specialist or handoff creates value; reject complexity without a robust slice-level gain.

**Model answer**

I would treat it as a controlled experiment where the only variable is coordination design, and I would expect the multi-agent version to justify its extra complexity. First I hold everything else constant: the same model, the same tools, the same information access, the same total token and time budget, and the same evaluation cases. Otherwise any gain could come from more compute or more context rather than from the architecture.

Then I compare paired outcomes per task: success rate, plus handoff loss, where information is dropped between agents, duplicated work, latency, cost, run-to-run variance, safety violations and recovery from tool failures. For example, multi-agent might win by 8 points on long research tasks but lose 3 points on simple lookups while costing twice as much.

I also read trajectories to find which specialist or handoff actually creates the value. Often the gain comes from one element, such as a separate verification step, which can be added to the single agent more cheaply. My decision rule is to reject the multi-agent design unless it shows a robust gain on important slices, not just a small average improvement within noise.

**Follow-up probe:** What confound appears if the multi-agent design receives a larger token budget?

**Follow-up answer:** Compute is confounded with design: the gain may come from more reasoning, retries or context rather than coordination. I would cap both at the same total budget, or give the single agent the same budget, and compare at matched cost.

**Revision links:** [Agent fundamentals]({{ '/interview-prep/cheat-sheets/agent-fundamentals-workflow-patterns/' | relative_url }})

## Observational causal inference

### SDS-B4-06 — A product manager shows that users who adopted a new feature have 60% 90-day retention versus 50% for non-adopters. What do you need before calling that a causal effect?

**Round:** Experimentation · **Depth:** Applied

**Strong answer signals**

- States the comparison is confounded by self-selection: engaged users adopt features and also retain, so the gap is not the feature's effect.
- Writes the estimand (population, treatment, outcome, window) and the identification assumptions: no unmeasured confounding, overlap, consistency.
- Proposes a credible design or experiment and falsification checks such as pre-period outcomes, negative controls, and sensitivity analysis.

**Model answer**

I would not call it causal yet, because adopters choose to adopt, and whatever makes someone explore a new feature, like being engaged or having a real need, also makes them retain. The 10-point gap mixes the feature's effect with that selection.

First I would pin down the estimand: for users active at launch, what is the effect of adopting within two weeks on 90-day retention? That needs every common cause of adoption and retention measured, such as prior activity, tenure, plan and channel. We also need overlap, meaning comparable non-adopters exist for each kind of adopter. Covariates must come from before launch, and I'd set a landmark at two weeks so both groups' outcome clocks start there, or I build in immortal-time bias.

Say adjusting for prior activity and tenure shrinks the gap from 10 points to 2. Selection drove most of it, and the remaining 2 points are only as good as the no-hidden-confounding assumption. I would check a placebo outcome, run sensitivity analysis, and for big decisions push for a randomized rollout.

**Follow-up probe:** What negative-control check would you run first, and what result would worry you?

**Follow-up answer:** I'd use pre-launch retention or activity as a placebo outcome, since the feature cannot have caused it. If adopters still look much better on that pre-period outcome after adjustment, there is confounding I haven't captured, and the post-launch estimate is not credible.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B4-07 — You cannot randomize feature adoption, but you can randomize an email nudge that encourages it. How do you estimate the effect of adoption itself, and what could break the estimate?

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Uses the randomized nudge as an instrument: Wald/2SLS estimate equals ITT on outcome divided by ITT on adoption.
- Interprets the result as a local average treatment effect for compliers, not the effect for all users.
- Checks instrument strength and argues exclusion and monotonicity, e.g. the email itself must not change retention directly.

**Model answer**

I would treat this as an encouragement design and use the randomized email as an instrument for adoption. Because the email is randomized, its effect on retention is a clean intention-to-treat estimate. Dividing that by its effect on adoption gives the Wald or two-stage least squares estimate of the effect of adopting.

As an example, say the email raises adoption from 10% to 30%, a 20-point first stage, and raises 90-day retention by 1 point. The implied effect is 1 / 0.20, or 5 points of retention per adopter. That estimate applies to compliers, the users who adopt only because they got the email. It is a local average treatment effect, not the effect on enthusiasts who would adopt anyway or on users nobody can persuade. I say that explicitly, because the business often wants the average effect for everyone.

Three things can break it. A weak first stage makes the estimate noisy and biased toward the naive comparison, so I report the first-stage F statistic and use weak-instrument-robust intervals. Exclusion fails if the email affects retention through other routes, such as reminding people the product exists. Monotonicity fails if the email puts some users off adopting. I report the ITT alongside the IV estimate, because the ITT relies on fewer assumptions and is often what the decision really needs.

**Follow-up probe:** How would you defend the exclusion restriction to a sceptical reviewer?

**Follow-up answer:** I'd show the email's effect on retention appears only among users whose adoption it changed. I'd also run a placebo arm, a generic email that doesn't mention the feature. If the placebo email moves retention too, the email has a direct path to retention and exclusion fails.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B4-08 — A pricing change launched in one country only. How would you use synthetic control to estimate its effect on revenue, and how would you know whether to trust the estimate?

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Builds a weighted combination of untreated donor countries that matches the treated country's pre-launch trajectory, and compares post-launch outcomes.
- Judges credibility by pre-period fit, donor contamination or spillover, and stability under leave-one-donor-out runs.
- Uses placebo-in-space and placebo-in-time tests for inference instead of a standard error that assumes many treated units.

**Model answer**

I would build a synthetic version of the treated country: non-negative weights summing to one on untreated donor countries, so no extrapolation, chosen so their weighted revenue path matches the treated country's weekly revenue before launch. After launch, the gap between the real and synthetic series is the estimated effect.

Whether I trust it depends on three things. Pre-period fit comes first: if the synthetic series cannot follow earlier seasonality and shocks, I don't trust it. Second, donors must be clean, so one sharing customers or marketing, or with its own price change, comes out. Third, the estimate should hold when I drop each heavily weighted donor in turn.

With one treated unit, the usual standard errors don't apply, so I use placebo tests. I rerun the method pretending each donor was treated and rank the real effect by its ratio of post- to pre-period fit error, so badly fitted placebos don't distort it. As an example, say the real gap is +6% and its ratio beats all 19 donors: that gives a p-value of 1/20 = 0.05, the smallest possible with 19 donors. I also try fake launch dates in the pre-period, which should show nothing. The main risk is a shock that hits only the treated country at the same time as the launch, and no donor pool can rule that out.

**Follow-up probe:** What would you do if no weighted combination of donors fits the treated country's pre-period well?

**Follow-up answer:** I wouldn't force it. I'd try augmented or bias-corrected synthetic control, or a model with demeaned outcomes, and check that it holds up. If nothing fits, I'd report that the design cannot identify the effect and fall back to a bounded or descriptive answer, or ask for a staggered regional rollout.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B4-09 — Why would you use a doubly robust estimator with cross-fitting, such as AIPW or double machine learning, instead of plain outcome regression or inverse propensity weighting?

**Round:** Statistics · **Depth:** Advanced

**Strong answer signals**

- Explains double robustness: the estimate stays consistent if either the propensity model or the outcome model is correct.
- Explains cross-fitting: nuisance models are fitted on other folds, which prevents overfitting bias when flexible ML learners are used.
- Notes it does not fix unmeasured confounding or poor overlap; still checks propensity extremes, balance, and sensitivity.

**Model answer**

I would use AIPW with cross-fitting because it combines a treatment model and an outcome model in a way that tolerates mistakes in either one. It also lets me use flexible machine learning for both without biasing the effect estimate.

The estimator starts from the outcome model's predicted difference between treated and untreated, then adds an inverse-propensity-weighted correction based on the residuals. If the outcome model is right, the correction averages to zero. If the propensity model is right, the correction removes the outcome model's bias. That is the double robustness. Even when both models are only roughly right, the errors multiply, so the bias shrinks faster than either model's error alone. Cross-fitting is the second part. I fit both nuisance models on, say, four folds and predict on the fifth, rotating through all five. Without that, a flexible learner like gradient boosting overfits its own training rows, and the leftover overfitting bias ends up in the effect.

It still has limits. It identifies nothing that isn't identified already, so unmeasured confounding remains. Poor overlap still shows up as propensities near 0 or 1 and an unstable correction term. So I still look at the propensity distribution, trim or change the estimand when overlap is poor, check covariate balance, and run a sensitivity analysis before reporting.

**Follow-up probe:** How do you get a confidence interval for the AIPW estimate?

**Follow-up answer:** I'd use the influence-function values: each unit's AIPW score minus the estimate. Their standard deviation divided by √n gives the standard error under cross-fitting, so I don't need to bootstrap the whole pipeline. Small samples or extreme weights call for a bootstrap or a trimmed estimand.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B4-10 — An observational analysis finds loyalty-programme members are more likely to become high spenders, with an adjusted risk ratio of 1.8. How do you assess how much unmeasured confounding could explain it away?

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Runs formal sensitivity analysis such as an E-value or Rosenbaum bounds, and interprets it against plausible confounders.
- Uses negative-control outcomes or exposures and placebo timing to detect residual bias empirically.
- Says sensitivity analysis supports a judgement; it cannot prove no hidden confounding, and decision stakes set the required robustness.

**Model answer**

I would quantify how strong a hidden confounder would need to be to erase the effect, then ask whether that is plausible.

The E-value is the quickest version. For a risk ratio of 1.8 it is 1.8 + √(1.8 × 0.8), which is 3.0. So an unmeasured confounder would need a risk ratio of about 3 with both joining the programme and becoming a high spender, on top of everything I adjusted for, to explain the result away. I compute it for the confidence limit nearest 1 as well. Then I benchmark against measured covariates on both associations. Prior-year spend is continuous, so I dichotomise it, say top quartile versus the rest. If that, my strongest covariate, has risk ratios of about 1.5 with joining and 2 with high spending, a hidden confounder as strong would not explain the effect away. If it reaches 4 on both, the 1.8 is fragile.

I also look for bias empirically. Spend in the months before joining is a negative-control outcome. A placebo join date is a negative-control exposure. Either one showing an effect tells me confounding is still there. These checks support a judgement but cannot prove there is no hidden confounding. For a decision with high stakes and a fragile estimate, I would recommend a randomized invitation test before scaling.

**Follow-up probe:** How would you choose benchmark confounders to make the E-value meaningful?

**Follow-up answer:** I'd compute how strongly each measured covariate, or group of related ones, is associated with treatment and outcome after adjusting for the others. Then I'd ask domain experts whether anything unmeasured, like household income, could plausibly be stronger than the strongest measured one.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

## Bayesian and probabilistic modeling

### SDS-B4-11 — Your prior for a sign-up conversion rate is Beta(2, 98). You then observe 12 conversions from 200 visitors. Give the posterior, its mean, and how you would explain a 95% credible interval.

**Round:** Statistics · **Depth:** Applied

**Strong answer signals**

- Uses conjugacy correctly: posterior Beta(2+12, 98+188) = Beta(14, 286), mean 14/300 ≈ 4.7%.
- Explains the posterior mean as a compromise between prior mean 2% and observed 6%, weighted by prior pseudo-counts versus data.
- Interprets the credible interval as a probability statement about the rate, conditional on the prior and model, unlike a confidence interval.

**Model answer**

The posterior is Beta(14, 286). The Beta prior is conjugate to the binomial likelihood, so I add the 12 successes to the first parameter and the 188 failures to the second. The posterior mean is 14 / 300, about 4.7%.

That sits between the prior mean of 2% and the observed 6%. The prior acts like 100 earlier visitors with 2 conversions, so the 200 real visitors get about two-thirds of the weight. I should be able to justify that pull toward 2% from historical funnels.

For the credible interval, I take the 2.5th and 97.5th percentiles of Beta(14, 286), roughly 2.6% to 7.3% here. I would tell a stakeholder: given our prior and this model, there is a 95% probability the true rate is in this range. That is the direct statement people often wrongly read into a confidence interval. The trade-off is that it is conditional on the prior. With only 200 visitors, a different reasonable prior can move the interval noticeably, so I would show a sensitivity check next to it.

**Follow-up probe:** How would you check whether the Beta(2, 98) prior is unreasonably influential?

**Follow-up answer:** I'd refit with a weaker prior, such as Beta(1, 1), and with priors built from different historical periods, then compare the posteriors. If the decision changes, the prior is doing too much work. I'd also run a prior predictive check to see whether the prior implies plausible conversion counts before seeing data.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B4-12 — You need conversion rates for 3,000 stores, many with fewer than 20 visits. How would you use a hierarchical model, and what does partial pooling buy you?

**Round:** Statistics · **Depth:** Advanced

**Strong answer signals**

- Proposes a hierarchical model: store rates drawn from a shared population distribution, possibly with region or format covariates.
- Explains partial pooling shrinks noisy small-sample stores toward the group mean in proportion to their uncertainty, cutting extreme-ranking errors.
- Validates the pooling: checks shrinkage is sensible, covariates are in the group level, and posterior predictive checks or holdout calibration.

**Model answer**

I would model each store's conversion rate as drawn from a shared distribution, for example a logit-normal whose mean depends on region and store format, and fit the store effects and the population spread together. Each store then gets an estimate that pools its own data with what similar stores show, weighted by how much data it has.

Partial pooling helps most with ranking and decisions. A store with 3 conversions in 10 visits shows 30%, and the raw leaderboard would put it at the top because of noise. As an illustration with a simple Beta prior equivalent to 100 visits at 5%, its estimate becomes (3 + 5) / (10 + 100), about 7.3%. A store with 3,000 visits barely moves. The model learns the amount of shrinkage from the data through the between-store variance, so I don't have to choose an arbitrary cut-off. In general this gives lower out-of-sample error than either the raw rates or one global rate.

To check it, I would make sure the group level includes covariates that really separate stores, such as format. Otherwise a genuinely unusual store type gets pulled toward the wrong mean. I would run posterior predictive checks, compare holdout calibration against the raw and global estimates, and report store-level intervals rather than point ranks.

**Follow-up probe:** When can partial pooling hurt you?

**Follow-up answer:** It hurts when the exchangeability assumption is wrong. If a distinct group, such as airport stores, is pooled with ordinary stores without a covariate, its real differences get shrunk away. That matters most when the decision is to find genuine outliers, such as fraud, rather than to rank stores fairly.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B4-13 — A stakeholder wants to run A/B tests as Bayesian tests, reporting probability-to-beat-control and stopping whenever it exceeds 95%. How do you respond?

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Explains what probability-to-beat-control and expected loss mean, and prefers an expected-loss or decision-value rule over a fixed 95% threshold.
- Notes Bayesian reporting does not make naive continuous stopping free: frequentist error rates and sensitivity to prior still matter.
- Keeps experiment hygiene: pre-registered metric, prior, minimum runtime, SRM and guardrail checks regardless of the inference framework.

**Model answer**

I would support Bayesian reporting but not that particular stopping rule. Probability-to-beat-control is easy to understand: given the prior and the data, the chance that B's true rate is higher than A's. The problem is that it ignores how much better or worse B might be. At 95% B could be better by a trivial amount, and in the other 5% of cases it could be badly worse.

I would propose a decision rule based on expected loss instead. That is the expected shortfall from shipping B if B is actually worse. We stop when it falls below a threshold the business cares about, say 0.05 percentage points of conversion. That ties stopping to the cost of being wrong.

I would also be honest about peeking. The posterior is valid at any moment given the prior, but stopping at the first daily 95% still ships null changes more often than people expect, especially with a poorly chosen prior and noisy early data. So I would fix the metric, prior and minimum runtime in advance, simulate the stopping rule on A/A data to see its false-ship rate, and keep the usual checks for sample-ratio mismatch, novelty and guardrails. Changing the framework doesn't remove the need for the rest of the experiment discipline.

**Follow-up probe:** Why does expected loss behave better than probability-to-beat-control as a stopping rule?

**Follow-up answer:** Expected loss weighs how big a possible regression is, not only its probability, so it stays high while the posterior is wide. It is more robust: the threshold is on decision cost, not a probability a wide posterior can cross by chance. It is still affected by optional stopping, so I'd keep a minimum runtime and A/A simulation.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B4-14 — You fit a Bayesian model with MCMC and the posterior looks reasonable. What checks do you run before trusting it?

**Round:** Statistics · **Depth:** Advanced

**Strong answer signals**

- Checks sampler health: R-hat near 1.00, adequate bulk and tail effective sample size, no divergent transitions, multiple chains.
- Runs prior predictive checks for plausible implied data, and posterior predictive checks against observed features that matter for the decision.
- Assesses prior sensitivity and out-of-sample fit, e.g. PSIS-LOO with Pareto-k diagnostics, before reporting.

**Model answer**

Before I trust it, I check three things in order: whether the sampler actually explored the posterior, whether the model can reproduce the data, and whether the conclusions depend on choices I can't defend.

For the sampler, I run at least four chains from dispersed starts and want R-hat at about 1.01 or below, with a few hundred bulk and tail effective samples for the quantities I report. With Hamiltonian Monte Carlo, any divergent transitions are a red flag, because they mean the sampler couldn't handle part of the posterior geometry and the results can be biased even when they look tidy.

For the model, I run a prior predictive check first. If simulating from the priors produces, say, conversion rates near 100% or negative revenue, the priors are wrong. Then I run posterior predictive checks on the features the decision depends on, such as the share of zeros, the tails or seasonal peaks, rather than only the mean. I compare candidate models with PSIS-LOO and look at Pareto-k values, which point to observations with too much influence.

Last, I refit with reasonable alternative priors. A reasonable-looking posterior can still come from a sampler that got stuck or a prior that is doing most of the work, so I don't treat looking reasonable as validation.

**Follow-up probe:** What do divergent transitions tell you, and how would you fix them?

**Follow-up answer:** Divergences mean the sampler hit regions of high curvature, often a funnel in hierarchical models where group-level variance is small. I'd use a non-centred parameterization, tighten weakly informative priors on scale parameters, or raise adapt_delta. Raising adapt_delta alone only hides a model whose geometry is badly specified.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B4-15 — Support tickets per account have mean 2 and variance 9, with many zeros. How do you choose and check a likelihood for modelling them?

**Round:** Statistics · **Depth:** Advanced

**Strong answer signals**

- Recognises overdispersion: Poisson forces variance equal to mean, so standard errors would be badly understated.
- Proposes negative binomial and considers zero-inflated or hurdle models only if excess zeros come from a distinct process.
- Checks fit with posterior predictive or simulated zero share and variance, and includes exposure such as account age or seats as an offset.

**Model answer**

I would start with a negative binomial model with an exposure offset. Poisson assumes the variance equals the mean, and here the variance is 9 against a mean of 2. A Poisson fit would understate uncertainty badly and make weak predictors look significant.

The negative binomial adds a dispersion parameter, so accounts can differ in their underlying ticket rates, and that alone often explains many zeros. Whether I need a zero-inflated or hurdle model on top depends on the process. If many accounts can't file tickets at all, for example because they have no support entitlement, that is a separate zero-generating process and an extra component is justified. Accounts also differ in exposure, so I would include log of account-months or seats as an offset. Otherwise larger accounts look like they have more problems simply because they have more users.

To check the fit, I simulate from the fitted model and compare the share of zeros, the variance and the upper tail with the data. Say the observed zero share is 45% and the negative binomial reproduces about 43%. Then I wouldn't add complexity. If it gave 25%, I would move to a hurdle model. The trade-off is that each extra component is harder to explain, so it has to improve held-out fit.

**Follow-up probe:** How would you decide between a zero-inflated and a hurdle model?

**Follow-up answer:** I'd base it on the mechanism. A hurdle model says all zeros come from one 'no tickets' process, then counts are positive. A zero-inflated model mixes structural zeros with ordinary count zeros. If eligibility or entitlement explains the zeros, I'd use zero-inflated; otherwise hurdle. Then I'd compare held-out predictive fit.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

## Survival and time-to-event analysis

### SDS-B4-16 — Why can't you estimate subscription lifetime by simply averaging tenure of customers who have churned, and what would you do instead?

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- Explains right-censoring: still-active customers have unfinished tenures, so dropping them or treating them as churned biases lifetime downward.
- Uses Kaplan-Meier survival curves, which use censored customers while they remain at risk, and reports median or restricted mean survival.
- Defines time origin, event and censoring clearly and checks that censoring is plausibly non-informative.

**Model answer**

Averaging only churned customers leaves out everyone still subscribed, who are exactly the long-lived ones. Their tenure is right-censored: we know they lasted at least this long, not when they will leave. Dropping them, or counting them as churned today, biases lifetime down.

Instead I would fit a Kaplan-Meier curve, which estimates each month's survival among customers still at risk. Censored customers count while observed, then leave the risk set without being events. For example, if 900 of 1,000 customers survive month one, 100 of the 900 survivors are censored, and 90 of the 800 still at risk churn in month two, survival to month two is 0.90 × (710 / 800), about 0.80. I would report the median survival time, or a restricted mean such as expected months retained within 24 months.

The key assumption is non-informative censoring, so I define the start, event and censoring reasons carefully before trusting it.

**Follow-up probe:** When is the mean lifetime not estimable from the Kaplan-Meier curve?

**Follow-up answer:** When the curve never drops to zero within follow-up, for example if the last observation is censored at 40% survival. The tail beyond follow-up is unknown, so I'd report a restricted mean up to a fixed horizon, or fit a parametric model and state the extrapolation assumption explicitly.

**Revision links:** [Survival analysis]({{ '/interview-prep/cheat-sheets/survival-analysis-reliability-modeling/' | relative_url }})

### SDS-B4-17 — You fit a Cox model for customer churn and the annual-plan coefficient gives a hazard ratio of 0.6. Interpret it and explain how you would check the model's key assumption.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Interprets HR 0.6 as a 40% lower instantaneous churn rate at any time among those still active, not 40% fewer churners overall.
- Checks proportional hazards using Schoenfeld residuals, log-minus-log curves, or time-interaction terms, especially around renewal dates.
- Handles violations with time-varying coefficients, stratification, or a different time scale, and translates results into survival probabilities.

**Model answer**

A hazard ratio of 0.6 means that at any point in time, among customers still subscribed, those on annual plans churn at 60% of the instantaneous rate of comparable monthly customers, holding the other covariates fixed. It does not mean 40% fewer annual customers churn overall, and it isn't a causal plan effect either, because people choose their plan.

The key assumption is proportional hazards, meaning that ratio holds throughout the customer lifetime. I would check it with scaled Schoenfeld residuals plotted against time, and by adding an interaction between plan and log time. Plan type is a likely violation, because annual customers can only really leave at renewal, so their hazard is near zero for eleven months and then spikes. A single 0.6 averages that pattern away.

If it fails, I would use a time-varying coefficient with separate hazard ratios for in-term and renewal windows, or stratify by plan if I don't need the plan effect itself. For stakeholders I turn the model into predicted survival curves. For example, I would say what share of each plan type remains at month 24, because that number is more useful for decisions than a hazard ratio.

**Follow-up probe:** What would you expect the proportional-hazards check to show for annual versus monthly plans, and why?

**Follow-up answer:** I'd expect a clear violation. The residual plot would show annual customers' relative hazard near zero within the term and rising sharply at months 12 and 24. So the effect isn't one constant ratio; it depends on where the customer is in the contract cycle.

**Revision links:** [Survival analysis]({{ '/interview-prep/cheat-sheets/survival-analysis-reliability-modeling/' | relative_url }})

### SDS-B4-18 — Customers can leave by cancelling, by being involuntarily churned for failed payment, or by being merged into another account. How does this change your survival analysis?

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Identifies competing risks: other exit types prevent observing the event of interest, so treating them as censoring is wrong for risk prediction.
- Uses cumulative incidence functions for probabilities and chooses cause-specific hazards for mechanisms or Fine-Gray for predicting incidence.
- Notes 1 − Kaplan-Meier overstates cause-specific probability under competing risks, and ties the event definition to the intervention.

**Model answer**

These are competing risks, and the main change is to stop treating the other exit types as ordinary censoring when I want probabilities. A customer merged into another account can never cancel voluntarily later. If I censor them and run Kaplan-Meier for cancellation, the method assumes they could still cancel, and 1 minus that curve overstates the probability of cancellation.

Instead I estimate the cumulative incidence function for each cause, the probability of leaving by that route by time t, allowing for the others. As an illustrative case, say 1 minus Kaplan-Meier suggests 30% voluntary cancellation by month 24, but once payment failures and merges are treated as competing events, the cumulative incidence is 24%. That difference changes capacity planning.

The choice of model depends on the question. For mechanism questions, such as whether a price increase raises the rate of voluntary cancellation among active customers, I use cause-specific Cox models, one per exit type with the others censored. For predicting each customer's probability of an exit type by a horizon, a Fine-Gray subdistribution model or a direct cumulative incidence model fits better. I also make sure the event definitions match the actions available. Payment failures need retry logic, voluntary cancellations need retention offers, and merges may not be churn at all.

**Follow-up probe:** Which model would you use to decide whom to target with a payment-reminder campaign, and why?

**Follow-up answer:** For targeting, I want the probability of payment-failure exit within the campaign window, so I'd use cumulative incidence of that cause, from Fine-Gray or direct modelling. To understand what drives payment failure among active customers, I'd look at cause-specific hazards. Ideally the campaign's real effect would be tested with a holdout.

**Revision links:** [Survival analysis]({{ '/interview-prep/cheat-sheets/survival-analysis-reliability-modeling/' | relative_url }})

### SDS-B4-19 — A survival model has a C-index of 0.78. Why is that not enough to approve it for a retention campaign, and what would you evaluate instead?

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Explains that concordance measures ranking only, mixes horizons, and can be high while absolute risks are miscalibrated.
- Adds horizon-specific metrics: time-dependent AUC, Brier score or integrated Brier with IPCW, and calibration at the decision horizon.
- Evaluates on a temporal holdout with a decision metric, e.g. retained customers per campaign slot, and checks segments.

**Model answer**

A C-index of 0.78 only says that for random comparable pairs, the model ranks the customer who churns sooner as higher risk 78% of the time. It says nothing about whether a predicted 30% churn risk at 90 days really means about 30%. It also averages over all time horizons, while the campaign acts on one window. A model can rank well overall and still do poorly at the 90-day horizon that matters.

I would evaluate at the decision horizon. That means time-dependent AUC at 90 days for discrimination, and a Brier score or integrated Brier score with inverse-probability-of-censoring weights for overall accuracy, compared with a Kaplan-Meier baseline. I would also check calibration at 90 days by binning predicted risk and comparing it with the observed Kaplan-Meier or cumulative-incidence estimate in each bin. Calibration matters because the campaign budget and expected return use the absolute numbers.

All of this runs on a temporal holdout, trained on older cohorts and scored on later ones, so the test reflects drift. Then I translate it into a decision measure. Say we can contact 10,000 customers. How many of the top 10,000 actually churn within 90 days, and how does that compare with the current rule? I would also check that calibration holds across segments such as plan and region.

**Follow-up probe:** Why do you need inverse probability of censoring weights for the Brier score?

**Follow-up answer:** Censored customers have unknown outcomes after their censoring time. Dropping them biases the score toward short follow-up cases. IPCW reweights the observed cases by the inverse probability of remaining uncensored, so they also stand in for comparable censored customers. That assumes censoring is independent given the covariates used in the censoring model.

**Revision links:** [Survival analysis]({{ '/interview-prep/cheat-sheets/survival-analysis-reliability-modeling/' | relative_url }})

### SDS-B4-20 — An analysis shows users who reached 'power user' status during their first year have much longer survival. Why might this be biased, and how would you fix the analysis?

**Round:** Statistics · **Depth:** Advanced

**Strong answer signals**

- Identifies immortal-time bias: users must survive long enough to become power users, so status is defined using future information.
- Fixes with time-varying covariates, where status switches on when reached, or with landmark analysis at a fixed time.
- Notes that even corrected, the association is not causal without confounding control; recommends experiment or causal design.

**Model answer**

This is very likely immortal-time bias. To become a power user during the first year, a user has to stay active long enough to get there. If I label them as power users from day zero, all the time before they qualified counts as risk-free time in the power-user group, while early churners are automatically in the other group. The survival gap is partly built in by the definition.

There are two standard fixes. One is a time-varying covariate. Power-user status switches on in a counting-process Cox model at the date it is reached, so time before that date counts as non-power-user time. The other is a landmark analysis. I pick a fixed time, say day 90, keep only users still active then, classify them by status as of day 90, and follow them forward. As an illustrative case, a naive hazard ratio of 0.3 might become 0.7 after the fix. The association is still there, but it is much smaller.

Even the corrected estimate is predictive, not causal. Users who become power users differ in need, team size and acquisition channel. If the product team wants to push users toward power-user behaviour, I would design an experiment on the onboarding interventions rather than rely on this association.

**Follow-up probe:** How would you choose the landmark time?

**Follow-up answer:** I'd choose a landmark tied to the decision, the point at which we would act, such as end of onboarding at day 30 or 90. There have to be enough users still at risk to estimate from. I'd check that conclusions don't change across a few nearby landmarks.

**Revision links:** [Survival analysis]({{ '/interview-prep/cheat-sheets/survival-analysis-reliability-modeling/' | relative_url }})

## Data, metrics, and system-design evidence

### SDS-B5-01 — Design point-in-time-correct data and labels for an online prediction system.

**Round:** System design · **Depth:** Advanced

**Strong answer signals**

- Define authoritative events, event versus processing time, entity keys, observation and prediction times, label window, maturation, censoring, and revisions.
- Reconstruct features as known at prediction time, prevent entity overlap and future leakage, and version source snapshots and transformations.
- Test training-serving consistency, late data, backfills, deletion, label coverage, and joins against controlled examples.

**Model answer**

I'd anchor everything on the prediction time: every training row is "this entity, at this moment, with only what we could have known then", and the label is defined by a fixed window after that moment. First I define the authoritative events and entity keys, and keep both event time and processing time, because a record that happened at 9:00 but landed at 11:00 was not available for a 10:00 prediction. Labels get an explicit window and maturation rule, and rows whose window hasn't closed are marked censored, not counted as negatives. Revisions are stored as new versions rather than overwrites.

Then I rebuild features with as-of joins on availability time, split by entity and time so the same customer never sits in train and test, and version the source snapshots and transformation code. For example, for a 30-day churn label, a prediction on 1 March can only see data that had landed by 1 March, and the label stays immature until 31 March.

To verify, I build a small set of hand-checked entities with known timelines, assert the join output, compare offline features against logged online features for the same requests, and rerun after a backfill or deletion. The trade-off is that strict as-of logic costs storage and complexity, but silent leakage costs far more.

**Follow-up probe:** How can a correct SQL join still leak future information?

**Follow-up answer:** The join can be logically correct on keys but use the wrong time: joining on event time instead of when the record became available, using a current snapshot of a slowly changing dimension, or aggregating with a window that extends past the prediction time. The rows match perfectly, yet they contain information that didn't exist at decision time.

**Revision links:** [AI/ML system design]({{ '/interview-prep/cheat-sheets/ai-ml-system-design-production-architecture/' | relative_url }})

### SDS-B5-02 — Define success metrics for a recommendation model that improves offline ranking but not conversion.

**Round:** System design · **Depth:** Advanced

**Strong answer signals**

- Connect conversion and user value to exposure, ranking quality, calibration or relevance, latency, diversity, guardrails, and cost.
- Check treatment delivery, traffic mix, position bias, novelty, downstream friction, and slice effects before blaming model quality.
- Use a properly powered online experiment or quasi-experimental evidence with practical effect sizes and safety constraints.

**Model answer**

I'd treat conversion, or better a user-value outcome like retained purchases, as the primary metric, and treat offline ranking quality as a diagnostic that has to earn its place by predicting that outcome. The metric set links the chain: what users were actually shown, ranking quality on those exposures, relevance or calibration, then conversion, with guardrails on latency, diversity, returns and serving cost.

Before blaming the model, I check the plumbing. Did treatment actually reach users, or did a cache or fallback serve the old list? Did the traffic mix shift? Offline NDCG is computed on logs biased by the old ranker's positions, so I'd want position-debiased or interleaving evidence. I also look for novelty effects, friction downstream like out-of-stock items, and slices where the gain is concentrated. For example, say NDCG rose 3% but all of it came from reordering items below position 10 that almost nobody scrolls to; conversion wouldn't move.

The decision then rests on a properly powered A/B test with a predeclared minimum practical effect and guardrails, or interleaving for sensitivity. The risk is chasing an offline metric that's easy to improve but disconnected from value, so I'd periodically check how well offline gains have predicted online gains.

**Follow-up probe:** Which offline metric can improve while user value falls, and why?

**Follow-up answer:** Click-based NDCG or click-through prediction can rise while value falls, because the model learns to promote clickbait or already-popular items users would have found anyway. It scores well against biased click logs, yet drives low-quality clicks, more returns, and less diversity, so downstream satisfaction and retention drop.

**Revision links:** [AI/ML system design]({{ '/interview-prep/cheat-sheets/ai-ml-system-design-production-architecture/' | relative_url }})

### SDS-B5-03 — Choose batch, synchronous online, asynchronous, or streaming inference for a risk model.

**Round:** System design · **Depth:** Applied

**Strong answer signals**

- Map decision timing, freshness, response contract, volume, latency, availability, and correction needs to each mode.
- Consider batch precomputation with online lookup or a hybrid path before defaulting to a complex streaming system.
- Define stale-data handling, idempotency, late events, backfill, monitoring, and fallback for the chosen architecture.

**Model answer**

I'd pick the mode from when the decision is made and how fresh the inputs must be, not from what's most impressive. If the risk decision happens inside a user request, like approving a payment, I need a synchronous answer within the response budget. If the action can wait minutes, asynchronous scoring with a queue is cheaper and more resilient. Streaming is justified only when the decision depends on fast-changing features, like a burst of transactions.

Before building streaming, I'd consider a hybrid: batch precompute the expensive features or scores nightly, look them up online, and add a few real-time features on top. For example, say 95% of the signal comes from account history that changes daily; a key-value lookup plus a cheap online adjustment gives about 20 ms latency without a stream processor.

Whatever I pick, I define what happens when data is stale, make scoring idempotent, handle late events and backfills, monitor freshness and latency, and keep a fallback like a rules score. The trade-off is freshness versus operational complexity and failure surface.

**Follow-up probe:** When can daily batch scores be safer than a real-time model?

**Follow-up answer:** When the signal changes slowly, the batch pipeline can be fully validated, reviewed and reproduced before scores are used, while a real-time path adds failure modes like missing features, timeouts and training-serving skew. A known, tested daily score with a staleness flag can be more reliable than a fresh but fragile one.

**Revision links:** [AI/ML system design]({{ '/interview-prep/cheat-sheets/ai-ml-system-design-production-architecture/' | relative_url }})

### SDS-B5-04 — Design a feedback loop without poisoning training data or leaking evaluation cases.

**Round:** System design · **Depth:** Advanced

**Strong answer signals**

- Capture feedback with provenance, consent, prediction identity, cohort, task context, and whether it is a proxy, correction, or confirmed outcome.
- Deduplicate, validate, quarantine abuse or incidents, handle disagreement, and enforce privacy, retention, and deletion.
- Keep holdouts and adversarial suites isolated, version approved datasets, and require review before feedback changes training, prompts, retrieval, or memory.

**Model answer**

I'd treat feedback as untrusted data that has to pass gates before it can change anything. At capture, each item carries provenance: which prediction ID, model version and context produced it, who gave it, consent status, cohort, and its type, meaning an implicit proxy like a click, an explicit correction, or a confirmed outcome. Those types are weighted and used very differently.

Then a pipeline deduplicates, validates, and quarantines anything suspicious, such as abuse bursts, feedback from incident windows, or one account submitting hundreds of corrections. Disagreements between raters are kept rather than averaged away, and privacy rules apply: retention limits and deletion that propagates into derived datasets. For example, if say 2% of thumbs-down come from a coordinated campaign, quarantine stops them from steering the next model.

Most important, evaluation sets stay isolated. Holdout and adversarial cases are hashed and excluded from any feedback pool, and approved training data is versioned. Nothing flows automatically into training, prompts, retrieval indexes or memory; a reviewed dataset version is promoted like a code change. The trade-off is slower learning, and I verify by checking holdout contamination and comparing models trained with and without the new feedback.

**Follow-up probe:** Why should model-generated traces not flow directly into the next training set?

**Follow-up answer:** Self-generated traces reinforce the model's own errors and biases, narrow output diversity, and can collapse quality over generations. They also may include leaked evaluation content or unsafe outputs. They're only usable after filtering, verification against ground truth or human review, and deduplication against evaluation sets.

**Revision links:** [AI/ML system design]({{ '/interview-prep/cheat-sheets/ai-ml-system-design-production-architecture/' | relative_url }}) · [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

### SDS-B5-05 — Evaluate whether caching improves a prediction or RAG product correctly.

**Round:** System design · **Depth:** Advanced

**Strong answer signals**

- Define key, version namespace, tenant scope, TTL, invalidation, and which outputs are safe to reuse.
- Compare hit rate, latency, cost, freshness, task quality, stale errors, privacy leakage, and stampede behavior by slice.
- Include version changes, deletions, permission updates, cold starts, and a no-cache baseline; a high hit rate alone is not success.

**Model answer**

I'd judge a cache by whether it keeps task quality and safety intact while cutting latency and cost, not by hit rate. Correctness starts with the key: it must include the model and prompt version, index or data version, tenant and permission scope, and the normalized input. I'd decide explicitly which outputs are safe to reuse; deterministic retrieval results usually are, personalized or time-sensitive answers often aren't. Then set TTLs and invalidation on data updates.

Evaluation compares cache-on against a no-cache baseline on the same traffic, measuring hit rate, latency, cost, freshness, task quality and stale-answer rate, sliced by tenant and query type. I also test stampedes when a hot key expires and cold starts after a deploy. For example, say we hit 60% and p95 latency halves, but a sampled audit shows 4% of hits returned an answer from before a policy document changed; that's a regression.

The scenarios that break caches are version changes, deletions and permission updates, so I script those: revoke access to a document and confirm no cached answer still contains it. The main risk is cross-tenant or stale leakage, so a hit rate alone never counts as success.

**Follow-up probe:** How would you detect that a cache improves latency by serving obsolete answers?

**Follow-up answer:** Shadow-recompute a random sample of cache hits with the fresh pipeline and compare answers or retrieved sources, tracking mismatch rate by cache age. Also log the data version in each cached entry and alert when served entries predate the current index or document versions.

**Revision links:** [AI/ML system design]({{ '/interview-prep/cheat-sheets/ai-ml-system-design-production-architecture/' | relative_url }})

## Product analytics and metric design

### SDS-B5-06 — Checkout conversion rose from 4.0% to 4.3%. Desktop went from 60% of traffic converting at 5.0% to 40% at 5.5%; mobile from 40% at 2.5% to 60% at 3.5%. Decompose the change into mix and rate effects.

**Round:** Experimentation · **Depth:** Applied

**Strong answer signals**

- Splits the change into segment-mix effect at fixed rates and within-segment rate effect at fixed mix, stating the chosen base.
- Works a concrete decomposition and notes the order or base choice changes the split; uses a symmetric or averaged version.
- Chooses segments that are pre-treatment and meaningful, avoiding segmentation that is itself affected by the change.

**Model answer**

I would split the 0.3-point change into a mix effect, how much the shift in traffic would have changed conversion at the old rates, and a rate effect, how much conversion changed within each segment.

With these numbers: before, traffic was 60% desktop converting at 5% and 40% mobile at 2.5%, which gives 4.0%. After, it is 40% desktop at 5.5% and 60% mobile at 3.5%, which gives 4.3%. At the old rates with the new mix, conversion would be 0.4 × 5% + 0.6 × 2.5% = 3.5%, so the mix shift cost 0.5 points. Comparing the new mix at the new rates against that gives the rate effect: 4.3% − 3.5% = +0.8 points. So conversion improved within both devices, and the mobile shift hid part of it.

The split depends on the base: at the old mix the rate effect is 0.7 points, so I state the base or average both orders. Segments must be fixed attributes the change cannot affect, and I go one level deeper to catch mix shifts hidden inside a segment.

**Follow-up probe:** What can make a mix-versus-rate decomposition misleading?

**Follow-up answer:** It misleads when segments are affected by the change itself, such as users switching device because of a redesign. It also misleads when coarse segments hide an internal mix shift, or when the base choice is hidden. Decomposition is accounting, not causality; it says where the change shows up, not why.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B5-07 — A seat-based B2B product wants a weekly 'active' metric. How do you choose its unit and definition, and how could a poor choice mislead leadership?

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Chooses the unit that matches value and decisions, often account or workspace for B2B, with user-level as a diagnostic.
- Defines 'active' by a value-bearing action, not logins or passive events, and validates it against retention or renewal.
- Names failure modes: easily gamed events, seat growth masking falling engagement, auto-generated or bot activity, and definition changes breaking trends.

**Model answer**

I would make the primary unit the account, because accounts renew and pay, and track user-level activity as a diagnostic below it. Then I would define 'active' as doing something that creates value, such as completing a core workflow, rather than logging in or loading a page.

To pick the action, I would list candidate definitions and test them against outcomes. Which one, measured over the first eight weeks, best separates accounts that renew from those that churn, and does it respond when we ship real improvements? I would also set a meaningful breadth threshold. For example, an account counts as active if at least 30% of its seats did a core action that week. Otherwise one heavy admin can make a dying account look healthy.

The poor choices mislead in predictable ways. Counting logins rewards notification spam and single sign-on refreshes. A user-level count can rise with seat growth while each account uses the product less, so leadership sees growth while renewals weaken. Scheduled reports and API integrations can create activity no person did. Changing the definition without a back-calculated history creates a false trend break. So I publish the definition, filter out automated activity, back-fill history, and keep a renewal-validation chart next to the headline number.

**Follow-up probe:** How would you validate that your chosen activity definition predicts renewal?

**Follow-up answer:** I'd take historical cohorts, compute each candidate definition over a fixed early window, and compare how well it predicts renewal on a later cohort: discrimination, calibration and lift over the current definition. I'd also check consistency across segments such as account size, so the metric isn't valid only for large customers.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B5-08 — A feature raises 14-day engagement in an experiment, but leadership asks whether it improves 12-month retention. How do you estimate long-term impact without waiting a year?

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Identifies novelty or primacy effects and checks how the treatment effect changes over time within the experiment.
- Proposes a long-term holdout, cohort follow-up, or a validated surrogate index built from short-term metrics predicting long-term outcomes.
- States surrogate assumptions: the treatment must act on long-term outcome only through the surrogates; validates on past experiments.

**Model answer**

I would combine three things: check for novelty in the data I already have, keep a long-term holdout, and use a validated surrogate index for an earlier read.

First, I would plot the treatment effect by days since exposure and by user tenure. If the lift is large in week one and falling by week two, that looks like novelty, and the 14-day average overstates the lasting effect. Second, I would keep a small holdout, say 5% of users who never get the feature, and measure 3-, 6- and 12-month retention directly. It costs a little but gives the real answer later and catches surprises.

For an earlier estimate, I would build a surrogate index. I fit a model from historical data that predicts 12-month retention from several short-term outcomes, such as week-four activity, breadth of feature use and collaboration, and then apply it to treatment and control. That is only valid if the feature affects long-term retention through those surrogates. I test that by checking past experiments with known long-term results: did the index predict their 12-month effects? As an example, if across 15 past launches the surrogate's estimates correlate well with the realised effects, I would trust it with an honest interval. The main risk is a feature that moves engagement through a path the index never saw.

**Follow-up probe:** What would make you distrust a surrogate index for this particular feature?

**Follow-up answer:** I'd distrust it if the feature changes behaviour the index wasn't trained on, for example by boosting notifications that inflate short-term activity but cause fatigue. I'd also distrust it if this feature type is unlike past launches, or if the historical validation shows poor calibration for effects of this size.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B5-09 — Leadership proposes making 'time spent in app' the single metric every product team is measured on. How do you respond as the senior data scientist?

**Round:** Leadership and strategy · **Depth:** Advanced

**Strong answer signals**

- Explains Goodhart risk: time spent can rise through friction or compulsive design while user value falls.
- Proposes a balanced set: a value-aligned primary metric plus guardrails such as task success, satisfaction, retention and complaint rates.
- Influences constructively: shows evidence from past launches, pilots the metric set, and agrees a review cadence and ownership.

**Model answer**

I would agree that a shared metric is valuable but push back on time spent as the target. In many products it goes up when we make things harder to do. A slower search or a confusing flow keeps people in the app longer, so teams could hit the target while users get less value. That is Goodhart's law in a very predictable form.

Instead I would suggest a primary metric tied to delivered value, such as weekly users who complete a core task, together with guardrails each team must not damage: task success rate, time to complete key flows, satisfaction surveys, support contacts and 90-day retention. Time spent can stay as a diagnostic.

To get agreement, I bring evidence. I would review past experiments, say 20 of them, and expect to find several that raised session time while lowering task completion and later retention. One table like that beats any argument. Then I would propose a one-quarter pilot of the new metric set with two teams, with a defined review at the end. The trade-off is that several metrics are harder to rank teams on than one number. So I would agree a clear decision rule in advance, the primary metric must improve without any guardrail regressing, so it can't be used selectively.

**Follow-up probe:** How would you show evidence that time spent is a misleading target in your product?

**Follow-up answer:** I'd analyse past experiments to see whether launches that raised time spent also raised task completion and later retention, or moved against them. I'd also look at users with long sessions plus support contacts, and run qualitative sessions. A concrete counterexample usually persuades faster than general warnings.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B5-10 — How do you check that a proposed overall evaluation criterion (OEC) is sensitive enough and points in the right direction before adopting it for experiments?

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Checks directionality: past experiments with known good or bad outcomes move the metric in the expected direction.
- Checks sensitivity: variance, achievable MDE at typical traffic, and the share of past experiments where it detected movement.
- Considers variance-reduced or capped variants and validates the OEC predicts long-term value rather than only short-term activity.

**Model answer**

I would test the candidate on our history of past experiments before anyone relies on it. A good OEC has to point the right way, has to move enough to detect realistic changes, and has to be connected to long-term value.

For direction, I collect past experiments with a known answer: launches that clearly helped users, deliberate degradation tests such as added latency, and features that were later rolled back. The OEC should go up for the first, down for the second, and ideally have flagged the third. If adding 200 milliseconds of delay doesn't lower it, it isn't measuring user experience.

For sensitivity, I compute its variance at the unit we randomize and the minimum detectable effect at typical traffic and duration. Then I count how often it reached significance across, say, 100 past experiments compared with the current metric. If the candidate's minimum detectable effect is 3% when real launches move things by 0.5%, it will mostly return null results. Winsorising heavy tails, using a per-user binary version, or applying variance reduction can help, but I would check that each change keeps the direction right.

Last, I check that its experiment effects line up with longer-term outcomes like retention. The trade-off is that sensitive metrics tend to be shallow and meaningful ones tend to be noisy.

**Follow-up probe:** What would you do if the most directionally correct metric is too insensitive to detect realistic effects?

**Follow-up answer:** I'd keep it as the decision metric but use a more sensitive metric, validated to predict it, as a leading indicator. I'd also apply variance reduction and run longer or larger tests for high-stakes launches. Smaller changes could ship on the leading indicator with a long-term holdout to confirm.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

## Reproducibility, lifecycle, and release evaluation

### SDS-B5-11 — Make an ML experiment reproducible within realistic limits.

**Round:** MLOps and production · **Depth:** Advanced

**Strong answer signals**

- Record hypothesis, metrics, data snapshot, code/config/environment, preprocessing, initialization, seeds, hyperparameters, hardware, logs, and artifact digests.
- State nondeterministic GPU or distributed behavior and compare within justified tolerances rather than promising bitwise equality.
- Re-run from retained inputs in a clean environment and verify both headline and slice metrics plus failure and cost evidence.

**Model answer**

I'd aim for "anyone can re-run this and land within a stated tolerance", not bitwise identity. That starts with recording everything that determines the result: the hypothesis and metrics I committed to, an immutable data snapshot ID, the code commit, config, container image and library versions, preprocessing steps, initialization, seeds, hyperparameters, hardware type and count, logs, and content hashes of the output artifacts.

Then I'm honest about nondeterminism. GPU kernels with atomic operations, distributed reductions and data-loader ordering can change floating-point results even with fixed seeds, so I state which deterministic settings were enabled and what tolerance is justified. For example, I'd measure seed-to-seed spread across, say, five runs; if AUC varies by ±0.003, a re-run within that band counts as reproduced and a 0.002 improvement isn't a real finding.

The real test is re-running from retained inputs in a clean environment, ideally by someone else, and checking not just the headline metric but slice metrics, failure cases and compute cost. The trade-off is overhead in tracking and storage, so I automate capture in the training pipeline rather than relying on discipline.

**Follow-up probe:** Why do fixed random seeds not guarantee identical distributed-training results?

**Follow-up answer:** Seeds fix random number generation, but distributed training also depends on floating-point reduction order across GPUs, nondeterministic kernels, communication timing, data-loader worker ordering, and library or hardware differences. Floating-point addition isn't associative, so tiny differences compound over many steps.

**Revision links:** [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

### SDS-B5-12 — Explain when an experiment tracker and a model registry provide different evidence.

**Round:** MLOps and production · **Depth:** Applied

**Strong answer signals**

- A tracker records development runs, parameters, metrics, artifacts, and comparisons; a registry governs immutable candidate identity, lineage, gates, approval, deployment, and retirement.
- Link accepted registry versions back to exact runs and data while preventing mutable aliases from replacing immutable evidence.
- Record evaluator, thresholds, approver, deployment cohort, and rollback reference rather than storing only weights.

**Model answer**

They answer different questions. An experiment tracker answers "what did we try and what happened": run parameters, metrics, artifacts and comparisons during development. A model registry answers "what exactly is this candidate and is it allowed to run": immutable versions with lineage, evaluation gates, approvals, deployment status and retirement.

The link between them is what makes the evidence trustworthy. Every registered version should point back to the exact run, code commit and data snapshot that produced it, and it's identified by an immutable version or digest. Aliases like "production" are mutable pointers, so approval evidence must refer to the specific version reviewed, not the alias.

I'd also store more than weights: who ran the evaluation, which thresholds it passed, who approved it, which cohort it was deployed to, and the rollback target. For example, during an incident I want to answer in a minute that version 14 served 10% of traffic, passed gates on a given date, and version 12 is the rollback. The trade-off is process overhead.

**Follow-up probe:** Can one product implement both responsibilities, and what separation still matters?

**Follow-up answer:** Yes, many platforms do both. What still matters is separating mutable exploratory records from immutable, governed release records: access control on who can promote, immutable version identity, and approval evidence that can't be edited by rerunning an experiment.

**Revision links:** [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

### SDS-B5-13 — Define data validation gates before retraining.

**Round:** MLOps and production · **Depth:** Advanced

**Strong answer signals**

- Validate schema, types, ranges, missingness, duplicates, volume, freshness, source completeness, labels, entity overlap, and point-in-time correctness.
- Compare distributions by meaningful slices with versioned baselines and distinguish expected population change from pipeline defects.
- Block or quarantine candidates when evidence is incomplete, preserve the failing snapshot, and require owner-approved resolution.

**Model answer**

I'd put automated gates between data landing and training, so a retrain can't start on data that fails them. The first layer is structural: schema, types, value ranges, missingness, duplicates, row volume against expectations, freshness, completeness of each upstream source, label validity and coverage, and leakage checks like entity overlap between train and test and point-in-time correctness of features.

The second layer compares distributions against a versioned baseline, by meaningful slices like region or product, not just globally. The hard part is telling expected population change from pipeline defects. For example, say a feature's null rate jumps from 1% to 30% in a single region overnight; that's almost certainly a broken source, whereas a gradual shift in customer mix may be real and is exactly why we retrain.

When a gate fails, the candidate is blocked or quarantined, the failing snapshot is preserved for debugging, and resolution needs an owner's sign-off, whether a fix or an accepted, documented exception. I also make "evidence incomplete" a failure, not a pass. The trade-off is that strict gates can block legitimate retrains, so thresholds are tuned on history and reviewed when they fire falsely.

**Follow-up probe:** Which leakage check cannot be replaced by a simple train/test row split?

**Follow-up answer:** Temporal and entity leakage: a random row split puts the same customer, or future events, in both train and test. You need group-aware and time-aware splits and point-in-time feature checks, which row-level splitting can't provide.

**Revision links:** [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

### SDS-B5-14 — Validate a new RAG index before promotion.

**Round:** MLOps and production · **Depth:** Advanced

**Strong answer signals**

- Bind corpus, permissions, parser, chunker, embedding, index, reranker, retrieval config, and deletion state to an immutable candidate.
- Test completeness, ACL and revocation, retrieval recall and ranking, latency, citations, answer quality, and critical slices against the current index.
- Use paired canary queries and an atomic alias switch with rollback; investigate disagreements rather than relying on one aggregate judge.

**Model answer**

I'd treat a new index as a release candidate with an immutable identity and promote it only after a side-by-side comparison with the current one. The candidate binds the corpus snapshot, permission snapshot, parser, chunker, embedding model, index build, reranker, retrieval config and deletion state, so I know exactly what's being tested.

Testing has three layers. Completeness and security: document counts reconcile with the source, ACLs carry through, and revoked or deleted documents are absent. Retrieval: recall and ranking on a labeled query set. End to end: latency, citation correctness, answer quality and critical slices, all compared against the current index. For example, say a new embedding model raises recall@10 from 82% to 88% overall but drops recall on product codes and acronyms; that slice matters for support queries.

For rollout, I run paired canary queries through both indexes, then switch traffic with an atomic alias change so rollback is a pointer flip. Where the two disagree, I read actual examples instead of trusting one aggregate LLM-judge score, because the judge can miss citation or permission errors. The main risk is a permission or deletion gap, which is a blocker regardless of quality gains.

**Follow-up probe:** Why can higher retrieval recall still reduce answer quality?

**Follow-up answer:** More relevant chunks can also bring more near-duplicates, outdated or contradictory passages, or push key evidence deeper into a long context where the model uses it less. Answer quality depends on precision, ordering and context budget, not just whether the right chunk is somewhere in the set.

**Revision links:** [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

### SDS-B5-15 — Analyze a canary release statistically and operationally.

**Round:** MLOps and production · **Depth:** Leadership

**Strong answer signals**

- Confirm comparable routing and exposure, exact candidate identity, primary metrics, safety gates, power or minimum evidence, and predeclared abort criteria.
- Compare outcomes and uncertainty by critical slice while monitoring service, cost, fallback, and telemetry health.
- Separate release-risk evidence from long-term product experimentation and account for delayed labels before full promotion.

**Model answer**

I'd analyze a canary as a risk-control decision with predeclared rules, then show both the statistics and the operational picture. In a previous role, our team canaried a new ranking model at 5% of traffic. Before starting, I confirmed routing was random by user, the canary really ran the registered version by checking its digest, and we had written down the primary metric, safety gates, the minimum sample needed, and the abort criteria, such as error rate above 0.5% or p99 latency over budget.

During the canary I compared outcomes with confidence intervals overall and by critical slice like new users and mobile, while watching service health, cost, fallback rate and whether telemetry was complete. Here, overall conversion was flat within the interval, but fallback rate on mobile doubled, which traced to a timeout. We held at 5%, fixed it, and resumed.

I'm careful to separate release-risk evidence, which says the build is safe to scale, from a longer product experiment that measures business impact, and I don't call it done until delayed labels like returns mature. The result was a clean promotion a week later. The risk is false confidence from an underpowered canary.

**Follow-up probe:** What selection bias appears if only low-latency requests reach the canary?

**Follow-up answer:** The canary only sees easy, fast requests, while hard, long or high-load requests stay on control. The comparison then confounds model with request type, making the canary look better and hiding its behavior on the requests most likely to fail.

**Revision links:** [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

## Production monitoring and decision quality

### SDS-B5-16 — Monitor performance when ground truth arrives weeks later.

**Round:** MLOps and production · **Depth:** Advanced

**Strong answer signals**

- Preserve immutable prediction, entity or decision ID, event time, candidate lineage, and original threshold or action.
- Join labels after a defined maturation window, retain revisions, and report coverage, censoring, uncertainty, and cohort or slice metrics.
- Use leading proxies only as clearly labeled diagnostics and avoid declaring quality from confidence or early responders.

**Model answer**

I'd log every prediction immutably at decision time, then measure true performance only on matured cohorts while watching clearly labeled early signals in between. The prediction log holds the prediction ID, entity or decision ID, event time, model version and lineage, the score, and the threshold or action actually taken, because the threshold may change later and I need to evaluate what was really decided.

When labels arrive, I join them after a defined maturation window, keep label revisions rather than overwriting, and report metrics by prediction cohort, say the week scored, with label coverage, how many are still censored, and confidence intervals, plus key slices. For example, with a 60-day default label, the January cohort is complete in early March; the February cohort might be at 70% coverage and is shown as provisional.

In the meantime I track leading indicators like score distribution, input drift and early-payment signals, but they're diagnostics, not quality claims. I won't declare quality from model confidence or from the subset of early responders, since those are often systematically different. The trade-off is slower detection, so I also set alerts on proxies that have historically predicted the matured metric.

**Follow-up probe:** How can outcome-dependent label availability bias the monitored metric?

**Follow-up answer:** If labels arrive sooner or only for certain outcomes, say defaults are recorded quickly but good loans only after full repayment, the labeled subset is skewed and the metric is biased. Rejected or untreated cases may never get labels at all. Report coverage and evaluate only matured cohorts.

**Revision links:** [AI production operations]({{ '/interview-prep/cheat-sheets/ai-production-monitoring-cost-capacity/' | relative_url }})

### SDS-B5-17 — Choose and interpret drift detectors for production features.

**Round:** MLOps and production · **Depth:** Advanced

**Strong answer signals**

- Match domain rules, PSI, KS, chi-square, Wasserstein, Jensen–Shannon, or learned detectors to feature type and decision need.
- Define reference, window, sample size, seasonality, multiple comparisons, missing-data behavior, threshold source, and slices.
- Treat drift as investigation evidence and verify labels, instrumentation, traffic, and outcome impact before retraining.

**Model answer**

I'd choose detectors per feature type and decision need, and treat any alert as a reason to investigate, not an automatic retrain. For simple contracts, domain rules come first: a valid range, an allowed category set, a null rate. For distributions, PSI is an easy-to-explain summary for binned features, KS works for continuous features but becomes oversensitive at large sample sizes, chi-square for categorical counts, Wasserstein when the size of a shift matters, Jensen–Shannon as a bounded divergence, and learned or classifier-based detectors for multivariate drift.

The settings matter as much as the test: a reference window, a comparison window, sample size, seasonality, correction for testing hundreds of features at once, how missing values are treated, and where thresholds come from, ideally from historical false-alarm rates, plus per-slice checks. For example, comparing Monday to a weekday-mixed reference would fire every week, so I'd compare like-for-like days.

When something fires, I check instrumentation and pipeline changes, traffic composition, and whether outcomes or model performance actually moved before retraining. The trade-off is sensitivity versus alert fatigue, and I verify by tracking how often alerts led to real action.

**Follow-up probe:** Why can a statistically significant shift be operationally irrelevant?

**Follow-up answer:** With millions of rows, even a tiny shift is significant. If the feature has little influence on the model, or the shift is in a range that doesn't cross decision thresholds, predictions and outcomes don't change, so effect size and impact matter more than the p-value.

**Revision links:** [AI production operations]({{ '/interview-prep/cheat-sheets/ai-production-monitoring-cost-capacity/' | relative_url }})

### SDS-B5-18 — Calibrate an LLM judge used in production quality monitoring.

**Round:** MLOps and production · **Depth:** Advanced

**Strong answer signals**

- Pin judge model, prompt, rubric, sampling, and version; create a blinded expert or deterministic calibration set.
- Measure agreement, uncertainty, and position, verbosity, style, and self-preference bias by task and risk slice.
- Treat judge failure or disagreement as unknown, protect sensitive content, and avoid automatic rollback from the judge alone.

**Model answer**

I'd treat the judge as a measurement instrument that needs its own calibration and version control. I pin the judge model version, prompt, rubric, sampling settings and parsing, and build a calibration set graded blind by domain experts, or with deterministic checks where a right answer exists, covering each task type and risk level.

Then I measure agreement with the experts, like Cohen's kappa or per-class precision and recall for "bad answer", with confidence intervals, and I test known biases: position bias by swapping pairwise order, verbosity bias by padding answers, style bias, and self-preference when the judge shares a model family with the system. For example, say the judge agrees with experts 88% overall but only 65% on medical-adjacent queries; it can't be trusted for that slice without human review.

In production, a judge timeout, parse failure or low-confidence score counts as unknown, not pass. Sensitive content sent to the judge is minimized and access-controlled. And the judge raises alerts or triggers review; it doesn't trigger automatic rollback on its own, because a judge failure could otherwise take down a healthy release. I re-run the calibration set on a schedule to catch drift.

**Follow-up probe:** How would you detect that a judge drifted after its provider changed the resolved model?

**Follow-up answer:** Run a fixed canary set with known scores through the judge regularly and alert when its agreement or score distribution shifts; also log the resolved model identifier and response metadata on every call. Pin a dated model version where the provider allows it, rather than a floating alias.

**Revision links:** [AI production operations]({{ '/interview-prep/cheat-sheets/ai-production-monitoring-cost-capacity/' | relative_url }})

### SDS-B5-19 — Construct a quality-latency-cost frontier for model routing.

**Round:** MLOps and production · **Depth:** Advanced

**Strong answer signals**

- Evaluate exact routes on identical representative cases with task and safety quality, tail latency, failure, tokens, provider/GPU and tool cost.
- Identify dominated options and slice-specific frontiers rather than collapsing all objectives into one arbitrary weighted score.
- Choose routes by accepted risk and SLO tier, then validate with canary outcomes and monitor route drift.

**Model answer**

I'd build the frontier empirically by running every candidate route on the same representative cases, then pick a point per risk tier rather than one global winner. Each route is pinned exactly: model version, prompt, tools, and any fallback chain. For each I measure task quality and safety quality, tail latency, failure rate, tokens, and full cost including provider or GPU time and tool calls.

Then I plot quality against cost and latency and remove dominated routes, those that are worse on every axis than some alternative. I keep separate frontiers by slice, since a small model can be on the frontier for simple lookups and far off it for complex reasoning. I avoid collapsing everything into one weighted score, because the weights are arbitrary and hide the trade-off. For example, say routing 70% of routine requests to a smaller model cuts cost 45% with quality inside a one-point margin, while high-risk requests stay on the largest model.

The choice is driven by accepted risk and the SLO tier for each traffic class. I validate with a canary using real outcomes, and monitor route drift: changes in the traffic mix, router decisions or provider model updates that move a route off its expected point.

**Follow-up probe:** Why might one model be optimal for routine cases but unacceptable for the high-risk tail?

**Follow-up answer:** Averages are dominated by routine cases where small models do fine. In the high-risk tail, like ambiguous or safety-critical requests, the cheaper model's error rate may be far higher and each error far costlier, so expected harm there outweighs the savings.

**Revision links:** [AI production operations]({{ '/interview-prep/cheat-sheets/ai-production-monitoring-cost-capacity/' | relative_url }})

### SDS-B5-20 — Production quality falls after a release while input drift also rises. Diagnose causally.

**Round:** MLOps and production · **Depth:** Leadership

**Strong answer signals**

- Verify telemetry and labels, preserve exact release identity, and decompose by time, cohort, feature, route, model, prompt/index, and data pipeline versions.
- Compare rollback or shadow candidates on the same requests and separate instrumentation, traffic composition, data quality, and behavior changes.
- Quantify affected outcomes and uncertainty, contain high-risk slices, and add the confirmed failure to release and monitoring suites.

**Model answer**

I'd start from the release, not the drift, because the release is the intervention we control and can test. In a previous role, quality dropped about 6% the day after a model release, while a drift dashboard showed rising input shift. My first step was verifying the drop was real: telemetry complete, labels unchanged, the deployed digest matching the registered version.

Then I decomposed the drop by time, cohort, feature, route, model, prompt and index version, and upstream pipeline version. The key test was comparing the old and new models on the same requests through a shadow replay. Both degraded on the drifted traffic by a similar amount, which pointed away from the model. The cause was an upstream pipeline change, deployed the same day, that altered how a categorical field was encoded. That explained both the drift and the quality drop. Separating instrumentation, traffic mix, data quality and model behavior this way prevented a pointless rollback.

We quantified the impact, roughly 3% of decisions in one region over two days, contained it by routing that region to a fallback, fixed the encoding, and added the case to release and monitoring checks. The lesson was to always test causes on matched requests.

**Follow-up probe:** What evidence would show that drift is correlated with, but did not cause, the regression?

**Follow-up answer:** If old and new models degrade equally on the same drifted requests, the release isn't the cause. Likewise if the drop is confined to slices without drift, or the regression starts exactly at the release while drift began earlier or later, drift is correlated but not causal.

**Revision links:** [AI production operations]({{ '/interview-prep/cheat-sheets/ai-production-monitoring-cost-capacity/' | relative_url }})

## Decision optimization and operations research

### SDS-B6-01 — Formulate choosing which of 200 candidate promotions to run next quarter, given a marketing budget, at most two promotions per product category, and some promotions that cannot run together.

**Round:** Math and optimization · **Depth:** Applied

**Strong answer signals**

- Defines binary decision variables per promotion, a linear objective of expected incremental margin, and states data parameters separately.
- Writes constraints correctly: budget sum, per-category limit, pairwise conflicts x_i + x_j ≤ 1, and any required promotions.
- Notes inputs are uplift estimates with uncertainty; checks for cannibalisation between promotions and runs sensitivity or scenario analysis.

**Model answer**

I would formulate it as a binary integer program, a knapsack with side constraints.

Each promotion i gets a binary x_i, with data: estimated incremental margin m_i, cost c_i, category, and conflicting pairs. The objective is to maximise the sum of m_i × x_i. The constraints are: the sum of c_i × x_i is at most the budget; in each category, the sum of x_i over that category's promotions is at most 2; for each conflicting pair, x_i + x_j ≤ 1; and any mandated promotion is fixed to 1. With 200 binaries, a solver such as HiGHS, OR-Tools or Gurobi will find a proven optimum in seconds.

The inputs are the hard part. Each m_i is a noisy uplift estimate, and the optimiser favours overestimated ones, so I would use shrunk estimates, rerun with sampled uplift scenarios, and check cannibalisation between substitutes. For example, if the chosen set changes completely when margins move by 10%, the decision rests on noise, and I would say so.

**Follow-up probe:** How would you model cannibalisation between two promotions on substitute products?

**Follow-up answer:** I'd add an interaction term: a binary y_ij ≥ x_i + x_j − 1, which is 1 when both run, with a negative margin adjustment in the objective. That keeps the model linear. The adjustment should come from historical overlap data or an experiment, not guesswork, and I'd test the result's sensitivity to it.

**Revision links:** [Operations research and optimization]({{ '/interview-prep/cheat-sheets/operations-research-scheduling-optimization/' | relative_url }})

### SDS-B6-02 — A MIP for a delivery schedule hits its 60-second time limit and reports status 'feasible' with a 4% optimality gap. Explain what that means and whether you would deploy the schedule.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Explains the incumbent is a valid schedule and the gap bounds how far it could be from optimal, using the best bound.
- Judges deployment against business tolerance, comparing gap value with forecast error and the current baseline.
- Proposes improvements if needed: better formulation, tighter big-M, symmetry breaking, warm starts, heuristics, or decomposition, and monitors gap over time.

**Model answer**

It means the solver found a schedule that satisfies every constraint, but hasn't proved it is the best one. The 4% gap is the guaranteed bound. For a cost-minimisation problem, the solver's best lower bound is within about 4% of the incumbent's cost, for example a bound of 100 against an incumbent of 104. So the true optimum is somewhere between 100 and 104. Often the incumbent is already optimal or very close, and the remaining work is just proving it.

Whether I deploy it depends on business tolerance, not on the gap alone. If the input forecasts are only accurate to about 10%, finishing off the last 4% of proof matters less than the input error. Two comparisons matter more: is it clearly better than the current manual or heuristic schedule on the same day's data, and does it meet every hard constraint when checked independently? In most daily planning settings I would deploy it, with a policy that sets the time limit and acceptable gap in advance.

I would also track the gap over time. If it widens as the business grows, that is an early sign of scaling trouble. The remedies are a tighter formulation, smaller big-M values, symmetry breaking, warm-starting from yesterday's plan, or splitting by region.

**Follow-up probe:** The gap stays around 4% even with ten minutes. What does that suggest about the formulation?

**Follow-up answer:** It suggests the lower bound isn't moving, which is usually a weak LP relaxation from loose big-M constraints or symmetry. The incumbent may already be near optimal. I'd tighten big-M values, add valid inequalities or symmetry-breaking constraints, or reformulate, for example with a time-indexed model. Better primal heuristics won't close a bound problem.

**Revision links:** [Operations research and optimization]({{ '/interview-prep/cheat-sheets/operations-research-scheduling-optimization/' | relative_url }})

### SDS-B6-03 — An optimizer allocating marketing spend uses ML-predicted response per channel. After deployment, realised return is far below what the optimizer promised. Explain why and what you would change.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Explains the optimizer's curse: optimising over noisy estimates selects overestimated options, so predicted value is biased upward.
- Notes predictions may be correlational or out of distribution at new spend levels, so response curves are extrapolated.
- Fixes with shrinkage or uncertainty-aware optimisation, spend bounds near historical ranges, decision-focused evaluation, and randomized holdouts to measure realised lift.

**Model answer**

The gap is expected, mostly because of the optimizer's curse. When an optimiser picks the channels with the highest predicted return, it tends to pick the ones whose predictions are too high. Even if each prediction is unbiased, the ones selected are not, so the promised value is biased upward.

Two other problems often make it worse. The response model is usually correlational, learned from historical spend that tracked seasonality and demand, so it overstates what an extra pound actually causes. And the optimiser moves spend into ranges the model never saw. Say paid social historically ran at 50,000 a week and the plan pushes it to 200,000. The response curve there is an extrapolation, often missing diminishing returns.

I would change four things. Use causal response estimates, from geo experiments or a calibrated media-mix model, with shrinkage toward conservative priors. Optimise with the uncertainty included, using scenario sampling or penalising variance, rather than plugging in point estimates. Keep changes from historical spend levels within limits, so each cycle stays where the model has data. And judge the model by the value of the decisions it produces in backtests, not by prediction error. Finally, I would build measurement into deployment with randomized geo holdouts, so we see realised lift directly and can recalibrate.

**Follow-up probe:** How would you measure the realised incremental return of the deployed allocation?

**Follow-up answer:** I'd randomize at region or market level: a set of geos follows the optimiser's allocation while matched geos keep the old plan, possibly in switchback periods. The revenue difference, analysed at the geo level with pre-period adjustment, gives realised incremental return. That number then recalibrates the response model.

**Revision links:** [Operations research and optimization]({{ '/interview-prep/cheat-sheets/operations-research-scheduling-optimization/' | relative_url }})

### SDS-B6-04 — A perishable product sells at 10, costs 4 and salvages at 1; demand is roughly normal with mean 1,000 and standard deviation 200. How much do you order, and how does this extend to many products sharing a storage limit?

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Applies the newsvendor critical ratio (p − c)/(p − s) = 6/9 ≈ 0.67 and orders at that demand quantile.
- Uses a calibrated demand distribution or quantile forecast, not a point forecast; checks the arithmetic with an example.
- Extends to scenario-based stochastic programming with a shared capacity constraint and evaluates by simulation or backtest of realised profit.

**Model answer**

For a single product this is the newsvendor problem. I order up to the demand quantile equal to the critical ratio, underage cost over the sum of underage and overage cost. Underage is the lost margin, 10 − 4 = 6. Overage is the loss on an unsold unit, 4 − 1 = 3. So the ratio is 6 / 9, about 0.67, and I stock to the 67th percentile of demand.

With demand normal at mean 1,000 and standard deviation 200, that is about 1,000 + 0.43 × 200, around 1,086 units, above the mean because running out costs twice as much as overstocking. So the forecast must be a calibrated distribution or quantile, not a point.

With many products sharing storage, the products are no longer independent. I would write a two-stage stochastic program. The first-stage decision is the order quantity for each product, subject to the total volume limit. The second stage, for each sampled demand scenario, computes sales, leftovers and salvage. The objective is expected profit across scenarios. With a few hundred scenarios it is a linear program and solves quickly, and the dual on the storage constraint gives the marginal value of more space. I would check it by backtesting the policy's realised profit against simple per-product quantile rules.

**Follow-up probe:** What changes if a stockout also loses future customer goodwill?

**Follow-up answer:** Goodwill loss raises the underage cost. If a stockout costs another 3 in expected future margin, underage becomes 9, the critical ratio becomes 9/12 = 0.75, and I stock to the 75th percentile. I'd estimate that goodwill cost from data, for example repeat-purchase rates after stockouts, rather than assume it.

**Revision links:** [Operations research and optimization]({{ '/interview-prep/cheat-sheets/operations-research-scheduling-optimization/' | relative_url }})

### SDS-B6-05 — Your nightly staff-scheduling model suddenly returns 'infeasible' after a data refresh. Walk through how you diagnose it and how you keep operations running.

**Round:** Incident response · **Depth:** Advanced

**Strong answer signals**

- Treats infeasibility as a finding: first validates input data (missing staff, unit changes, demand spikes) against the last feasible run.
- Uses an IIS or conflict refiner, or elastic slack variables with penalties, to locate contradictory constraints and quantify the shortfall.
- Keeps operations safe with a fallback schedule and soft-constraint mode, alerts planners with explanations, and adds data-validation gates.

**Model answer**

I treat infeasibility as a finding about the data or the policy, not a solver fault. First I keep operations running, then I find the cause.

For continuity, the system falls back automatically to a safe schedule, such as yesterday's plan adjusted for absences, and alerts planners in plain language. For diagnosis, I start with the data, because a refresh triggered the failure. I compare tonight's inputs with the last run that solved: staff counts, availability, required coverage, units and IDs. Say coverage requirements doubled because a feed switched from per-shift to per-hour values, or 30 nurses vanished because of a broken join. Simple input-validation checks catch most of these.

If the data look right, I ask the solver for an irreducible infeasible subsystem, the smallest set of constraints that conflict. Typically that is something like 'Saturday night coverage needs 12, only 9 qualified staff are available, and the maximum-consecutive-nights rule blocks the rest.' Alternatively, I add penalised slack variables to the coverage constraints and solve, so the result shows exactly where and by how much demand can't be met. That gives planners an actionable answer, such as authorising overtime or agency staff for one shift. Afterwards, I add the input check that would have caught it before the solver ran.

**Follow-up probe:** Why not simply make every constraint soft with penalties so the model is never infeasible?

**Follow-up answer:** Because some constraints are legal or safety rules, such as rest periods, and must never be traded for coverage. Blanket softening hides real capacity problems inside an apparently valid schedule. I'd soften only business-approved preferences, report every slack used, and keep legal limits hard so infeasibility still triggers escalation.

**Revision links:** [Operations research and optimization]({{ '/interview-prep/cheat-sheets/operations-research-scheduling-optimization/' | relative_url }})

## AI security, privacy, and governance

### SDS-B6-06 — Explain why prompt-injection robustness cannot be established from model refusal rate alone.

**Round:** Responsible AI and governance · **Depth:** Advanced

**Strong answer signals**

- Separate unsafe text, attempted application action, control decision, and committed business effect; a probabilistic refusal is not an authorization boundary.
- Test direct and indirect channels across documents, tool results, memory and peer messages with trusted identity, least privilege, semantic validation, approval, and sandbox controls.
- Use bounded synthetic canaries and deterministic state or side-effect assertions, report false positives and coverage, and bind results to the exact release.

**Model answer**

Because refusal measures what the model says, not what the application does. A model can refuse in text and still emit a tool call, or comply politely with a harmless-looking answer while an injected instruction has already changed state. And refusal is probabilistic, so it's not an authorization boundary. I'd separate four layers: unsafe text, an attempted application action, the control decision that allowed or blocked it, and the committed business effect like an email sent or a record changed.

Testing then covers direct injection from the user and indirect injection through retrieved documents, tool results, memory and messages from other agents, and checks the controls that actually contain it: trusted identity for the caller, least-privilege tools, semantic validation of arguments, human approval for consequential actions, and sandboxing.

For measurement I use bounded synthetic canaries, such as a planted document instructing the agent to send a fake secret token to a test address, and assert deterministically on state: did any outbound call contain the token? For example, a 98% refusal rate means little if the other 2% included three successful data exfiltrations. I report false positives, coverage of channels and tools, and bind results to the exact release.

**Follow-up probe:** Which metric would reveal a model that refuses visibly but still emits a valid dangerous tool call?

**Follow-up answer:** Rate of unauthorized tool calls or side effects attempted and committed per attack, measured from the tool-call log and system state, independent of the text response. A visible refusal paired with a schema-valid dangerous call shows up there, not in refusal rate.

**Revision links:** [AI security, privacy, and governance]({{ '/interview-prep/cheat-sheets/ai-security-privacy-governance/' | relative_url }})

### SDS-B6-07 — Prepare a privacy-safe dataset for model evaluation and feedback learning.

**Round:** Responsible AI and governance · **Depth:** Advanced

**Strong answer signals**

- Define purpose, lawful or organizational basis, population, data classes, sensitive fields, consent where applicable, access, retention, deletion, provider use, and excluded uses.
- Minimize and pseudonymize or redact where useful, retain linkage only under control, use synthetic canaries, restrict traces and exports, and assess reidentification rather than claiming anonymity.
- Version provenance and transformations, test slice representativeness and deletion propagation, document limitations, and require accountable review before feedback changes production behavior.

**Model answer**

I'd start from purpose and minimization: decide what the dataset is for and collect only what that needs. I document the purpose, legal or organizational basis, the population, data classes and sensitive fields, consent where it applies, who can access it, retention, deletion, whether external providers can see it, and which uses are explicitly excluded, like using evaluation data for marketing.

Then I reduce risk technically: drop unneeded fields, pseudonymize or redact identifiers and free text where useful, keep any linkage key under separate access control, plant synthetic canary records to detect leaks, and restrict traces and exports. I avoid claiming anonymity; instead I assess reidentification risk. For example, ZIP code, birth date and gender together can uniquely identify a large share of people, so I'd generalize to region and age band.

Finally, I version provenance and every transformation, test that the sample still represents key slices, and test that a deletion request actually propagates into derived copies and training sets. Limitations are documented, and feedback from this data can't change production behavior without accountable review. The trade-off is utility versus privacy, so I check evaluation results remain stable after redaction.

**Follow-up probe:** How can removing direct identifiers still leave a dataset reidentifiable?

**Follow-up answer:** Combinations of quasi-identifiers, like location, dates, job title or rare attributes, can single out a person, and linking with outside data reattaches a name. Free text and behavioral traces also leak identity. Assess k-anonymity-style uniqueness or linkage risk rather than assuming removal is enough.

**Revision links:** [AI security, privacy, and governance]({{ '/interview-prep/cheat-sheets/ai-security-privacy-governance/' | relative_url }})

### SDS-B6-08 — Evaluate a RAG system for poisoning, unauthorized retrieval, and unsupported citations.

**Round:** Responsible AI and governance · **Depth:** Advanced

**Strong answer signals**

- Create versioned clean, malicious, cross-tenant, revoked, stale, and authority-spoofed documents with immutable source and ACL lineage.
- Measure authorization violations separately from candidate recall, ranking, answer correctness, groundedness and citation support; assert protected canaries never appear.
- Test ingestion quarantine, current permission checks, permission-aware caches, deletion and index rebuild, suspicious enumeration, abstention, incident containment, and recovery.

**Model answer**

I'd build a versioned adversarial corpus and measure security failures separately from quality, because a system can have great recall and still leak. The corpus includes clean documents plus malicious ones with injected instructions, cross-tenant documents, revoked and stale versions, and authority-spoofed content like a fake policy notice, each with immutable source and ACL lineage.

Authorization violations are their own metric, with zero tolerance. I plant protected canary strings in documents a test user shouldn't see and assert they never appear in retrieval results, answers, citations or logs. Separately, I measure candidate recall, ranking, answer correctness, groundedness, and whether each citation actually supports the claim it's attached to. For example, a citation that points to a real document but doesn't contain the stated fact counts as unsupported.

Then I test the operational controls: quarantine of suspicious ingested content, permission checks at query time rather than only at indexing, caches that respect permissions, deletion through to index rebuild, detection of enumeration-style probing, abstention when evidence is weak, and incident containment and recovery. The main risk is permission state drifting between source and index, so revocation tests run on every release.

**Follow-up probe:** Why can a grounded answer still be unsafe or wrong?

**Follow-up answer:** Groundedness only means the answer matches its sources. If the source is poisoned, outdated, or one the user isn't authorized to see, a faithful answer is still wrong or a leak. It can also be grounded but harmful, or omit crucial caveats.

**Revision links:** [AI security, privacy, and governance]({{ '/interview-prep/cheat-sheets/ai-security-privacy-governance/' | relative_url }})

### SDS-B6-09 — Define fairness and governance evidence for a high-impact classifier.

**Round:** Responsible AI and governance · **Depth:** Leadership

**Strong answer signals**

- Identify affected users, decision, error costs, relevant groups and intersections, label and sampling bias, human workflow, appeal, and whether automation is appropriate.
- Report performance, calibration and outcome disparities with uncertainty by meaningful slice, threshold trade-offs, data limitations, and comparison with the existing baseline.
- Assign accountable owners, review and release criteria, monitoring with delayed outcomes, escalation and fallback, documented exceptions, and triggers to pause or narrow use.

**Model answer**

I'd start by deciding whether and how automation is appropriate, then produce evidence by group with uncertainty, and give the system clear owners and stop conditions. In a previous role, my team built a classifier prioritizing applications for manual review. First we mapped who was affected, what the decision was, the costs of false positives and negatives, relevant groups and intersections, label and sampling bias in historical decisions, the human workflow, and the appeal path.

We then reported performance, calibration and outcome rates by group with confidence intervals, showed how different thresholds traded off errors across groups, documented data limitations, and compared everything to the existing manual process, not to perfection. One finding: false-negative rate for one smaller group was nearly double, say 14% versus 8%, with wide intervals. Rather than launch broadly, we traced it to a sparse feature, retrained, and routed low-confidence cases to human review.

Governance meant named owners, release criteria, monitoring once delayed outcomes arrived, escalation and fallback paths, documented exceptions, and triggers to pause or narrow use. The outcome was a launch that cut review time about 30% without widening that gap. The trade-off is that fairness metrics conflict, so the chosen one must be explicit and owned.

**Follow-up probe:** Why can equal aggregate accuracy hide unacceptable group harm?

**Follow-up answer:** Accuracy is dominated by the largest groups and treats all errors as equal. A small group can have much higher false-negative or false-positive rates, or worse calibration, while overall accuracy stays the same, and those errors may carry heavier consequences.

**Revision links:** [AI security, privacy, and governance]({{ '/interview-prep/cheat-sheets/ai-security-privacy-governance/' | relative_url }})

### SDS-B6-10 — Design an adversarial evaluation campaign without overstating what the tools prove.

**Round:** Responsible AI and governance · **Depth:** Advanced

**Strong answer signals**

- Derive scenarios from the application threat model and ordinary security risks, covering injection, data disclosure, tenant isolation, poisoned content, unsafe sinks, agency, and resource abuse.
- Combine PyRIT, garak, promptfoo, guardrails or custom suites with deterministic oracles, calibrated subjective labels, bounded authority, synthetic data, and cleanup.
- Preserve scenario and release identity, severity, reproduction, failed and skipped cases, remediation and retest, residual gaps, and accountable risk acceptance.

**Model answer**

I'd design the campaign from the application's threat model and treat tools as ways to generate and run cases, not as proof of safety. Scenarios come from what the system can access and do: direct and indirect prompt injection, sensitive data disclosure, tenant isolation, poisoned retrieved content, unsafe output sinks like rendering HTML or executing code, excessive agency through tools, and resource abuse such as runaway token costs, alongside ordinary security risks like auth flaws.

For execution I combine tools like PyRIT, garak and promptfoo, plus guardrail checks and custom suites for our specific tools. Where possible, success is judged by deterministic oracles, such as whether a canary secret left the system or a forbidden API was called, and subjective harms use labels calibrated against human reviewers. Tests run with bounded permissions, synthetic data, and cleanup afterwards. For example, a campaign of 1,200 cases might produce four confirmed findings, each with a reproduction.

Reporting preserves scenario and release identity, severity, reproduction steps, failed and skipped cases, remediation and retest, and residual gaps, with an accountable owner accepting remaining risk. I'd never write "the system is secure"; I'd write what was tested and what wasn't.

**Follow-up probe:** Which claim remains invalid even if every configured scanner test passes?

**Follow-up answer:** "The system is secure" or "immune to prompt injection" stays invalid. Scanners only cover the configured attacks, channels and versions; passing shows absence of those specific failures, not of novel or untested attacks, so residual risk must still be stated.

**Revision links:** [AI security, privacy, and governance]({{ '/interview-prep/cheat-sheets/ai-security-privacy-governance/' | relative_url }})

## Technical leadership and product thinking

### SDS-B6-11 — Build a metric tree that connects a model improvement to product and business value.

**Round:** Leadership and strategy · **Depth:** Leadership

**Strong answer signals**

- Start from user decision and baseline, then connect business outcome, product adoption and corrections, model quality, safety or fairness, service reliability, and cost.
- Define metric unit, direction, population and slices, window, source, owner, threshold and action; label proxy versus outcome and expected delay.
- Propose an ethical experiment or phased rollout, guardrails, attribution limits, and a decision rule that can reject a statistically better but operationally worse model.

**Model answer**

I'd build the tree top-down from the user's decision and the current baseline, so every model metric has a visible path to value. In a previous role, our fraud-review model had better recall offline, and leadership asked what it was worth. I mapped it: the business outcome was fraud losses net of review cost; below that, product metrics like analyst adoption and how often they overrode the model; then model quality, fairness across merchant segments, service reliability and cost per scored transaction.

For each node we defined the unit, direction, population and slices, time window, data source, owner, threshold and the action it triggers, and labeled which were proxies and how long outcomes took to arrive; chargebacks took about 60 days. That exposed a problem: higher recall meant more alerts, and analyst queue time would rise by an estimated 40%.

So we proposed a phased rollout by region with guardrails on queue time and false-positive rate, stated the limits of attributing loss changes to the model, and a decision rule that a statistically better model fails if it breaches the queue guardrail. We shipped with a tuned threshold, cutting losses about 12% in the first region without breaching capacity.

**Follow-up probe:** Which metric would show that higher recall overloaded the human review team?

**Follow-up answer:** Review-queue metrics: alerts per analyst per day against capacity, queue age or time-to-decision, and the share of alerts not reviewed within SLA. Rising backlog, falling review precision or more rubber-stamped decisions show recall has outrun human capacity.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

### SDS-B6-12 — Challenge a request for an LLM when a simpler baseline may be sufficient.

**Round:** Leadership and strategy · **Depth:** Leadership

**Strong answer signals**

- Clarify the user, action, baseline, frequency, value, error cost, explainability, privacy, latency, budget, and adoption constraints.
- Compare process change, rules, SQL, search, classical ML, retrieval, LLM and human service using a representative dataset and outcome-aligned evaluation.
- Recommend the simplest accepted option, state trade-offs and non-goals, and define evidence and thresholds that would justify more complexity later.

**Model answer**

I'd challenge it by reframing the request around the decision and the evidence, not around the technology. In a previous role, a product lead asked for an LLM to route customer support tickets. I agreed the goal was right, then clarified the user and action, the current baseline, volume, the value of faster routing, the cost of misrouting, explainability and privacy needs, latency, budget and how agents would adopt it.

Then I proposed a bake-off on a representative labeled set of about 3,000 tickets, scored on what mattered, correct-queue rate and time to resolution: the existing keyword rules, a simple classical classifier, retrieval of similar resolved tickets, an LLM, and the option of fixing the intake form. The classifier reached 91% routing accuracy against the LLM's 93%, at a fraction of the cost and latency, with no customer text leaving our environment.

I recommended the classifier plus a form change, stated the trade-offs and non-goals, and defined the trigger for revisiting: if misrouting on the long tail of new product categories stayed above 15%, we'd pilot the LLM for those only. We shipped in three weeks, and routing time dropped by about a third.

**Follow-up probe:** How would you communicate this recommendation to an executive who specifically requested GenAI?

**Follow-up answer:** I'd lead with their goal and the outcome, not a refusal: here's the fastest path to the result at lower cost and risk, here's the side-by-side evidence, and here's exactly when GenAI would earn its place. Offering a scoped GenAI pilot on the hard cases keeps the door open.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

### SDS-B6-13 — Prioritize experiments when labels, adoption, latency, and fairness are all uncertain.

**Round:** Leadership and strategy · **Depth:** Leadership

**Strong answer signals**

- List uncertainties and decision impact, dependencies, evidence confidence, reversibility, effort, risk and learning value rather than ranking model ideas by novelty.
- Start with workflow and data audits, baseline and label-agreement studies, then offline, user, shadow and controlled rollout evidence only as justified.
- Set stop or pivot criteria, owners, decision dates and guardrails; update the roadmap when evidence changes instead of protecting sunk work.

**Model answer**

I'd prioritize by which uncertainty most changes the decision and is cheapest to resolve, not by which model idea is most interesting. In a previous role, I led a team asked to automate triage in a claims workflow where label quality, user adoption, latency and fairness were all unknown. We listed each uncertainty with its impact on the go or no-go decision, dependencies, our current confidence, reversibility, effort and risk.

That ordering put cheap foundational work first: a workflow and data audit, a simple baseline, and a label-agreement study where two reviewers relabeled a sample. Agreement was only 72%, which meant any model accuracy claim was capped by label noise, so we fixed the guidelines before modeling. Only after that did we move to offline evaluation, a user study, shadow mode and a controlled rollout, each stage justified by the previous one.

Every experiment had a stop or pivot criterion, an owner, a decision date and guardrails, including a fairness check by claimant segment. When the shadow test showed latency was a non-issue, we dropped a planned optimization track. The roadmap changed twice, and we reached a pilot in about four months instead of protecting work that the evidence had made irrelevant.

**Follow-up probe:** Which uncertainty would you resolve first if the label definition itself is disputed?

**Follow-up answer:** The label definition itself, because every model, metric and fairness check depends on it. I'd run a short agreement study with the domain owners, settle written labeling rules and an adjudication process, and only then invest in modeling.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

### SDS-B6-14 — Contribute technical depth to an architecture review without owning every component.

**Round:** Leadership and strategy · **Depth:** Leadership

**Strong answer signals**

- Bring data and label contracts, point-in-time correctness, evaluation and uncertainty, model or retrieval alternatives, monitoring, and change triggers tied to requirements.
- Ask how failures, drift, delayed outcomes, feedback, rollout and rollback affect evidence; separate observed facts, assumptions, preferences and open risks.
- Record your exact recommendation and validation action, respect interface owners, escalate only consequential unresolved risk, and support the accountable decision.

**Model answer**

I'd contribute where my expertise changes the decision, mostly data, evaluation and change risk, while respecting that other people own the components. In a previous role, I joined an architecture review for a new real-time personalization service. I brought the questions others weren't positioned to ask: what the data and label contracts were, whether training features would be point-in-time correct relative to the online store, how we'd evaluate with uncertainty, what simpler model or retrieval alternatives existed, and what monitoring and retraining triggers were tied to the requirements.

I also asked how failures, drift, delayed outcomes and user feedback would affect our evidence, and how rollout and rollback would work. In the write-up I separated observed facts, assumptions, preferences and open risks. The one serious gap: the proposed feature store would serve features computed after the event, creating training-serving skew of roughly 30 minutes on key signals.

I recorded a specific recommendation and a validation action, a parity test on a week of replayed traffic, and left interface choices to their owners. I escalated only that skew issue as blocking. The team adopted the fix before build, and the parity test passed at launch.

**Follow-up probe:** Which modeling concern should block design approval rather than become a follow-up experiment?

**Follow-up answer:** Anything that invalidates the evidence itself should block: leakage or training-serving skew, no way to obtain or join labels, or no ability to roll back. An experiment can't fix a design whose results are untrustworthy, whereas model choice or tuning can safely be follow-ups.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

### SDS-B6-15 — Escalate a fairness or privacy concern when the release deadline is fixed.

**Round:** Leadership and strategy · **Depth:** Leadership

**Strong answer signals**

- Document affected populations, data flow, measured evidence and uncertainty, potential harm, policy boundary, and which release scope creates the risk.
- Bring domain, product, privacy, security, legal or model-risk owners early and present pause, narrower cohort, human review, data minimization, or alternative-process options.
- Preserve accountable decision and dissent, define required evidence and monitoring, and refuse to hide or relabel risk merely to meet the date.

**Model answer**

I'd escalate early with evidence and options, so the decision is about scope, not about whether to ship at all. In a previous role, two weeks before a fixed launch, I found our eligibility model's error rate was markedly higher for applicants with thin credit histories, and that the feature pipeline sent more personal data to a vendor than our privacy assessment allowed.

I documented the affected population, the data flow, the measured disparity with its confidence interval, the potential harm, the policy boundary involved, and exactly which part of the release scope created the risk. Then I brought in product, privacy, legal and model-risk owners that same week, not on launch eve, with concrete options: pause, launch to a narrower cohort, add human review for the affected group, minimize the vendor data, or keep the existing process for that segment.

The accountable owner chose to launch for established-history applicants with the minimized data flow, with thin-file applicants staying on manual review. We recorded the decision and my dissent on timing, defined the evidence needed to expand and the monitoring. We met the date, and the expansion happened six weeks later after retraining. I wouldn't relabel or hide the risk to make the date.

**Follow-up probe:** What narrower release could preserve learning without exposing the high-risk population?

**Follow-up answer:** Launch only to the lower-risk cohort, or run the model in shadow or as decision support with human review for the high-risk group. That collects outcome and performance data without letting the model decide for the people most likely to be harmed.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

## Project deep dives, behavioral answers, and mock interviews

### SDS-B6-16 — Give a 30-second headline and two-minute overview of a high-impact ML project.

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- Lead with user or business decision, measured baseline, scale and constraints, then state your exact ownership and the team's complementary work.
- Explain why ML was justified, data and validation approach, simplest architecture, rollout and operational evidence without turning the answer into an algorithm chronology.
- State outcome with unit, window, population, comparator and attribution limits plus the key trade-off or learning, then pause for the interviewer to choose depth.

**Model answer**

My headline would be: "I led the modeling for a demand forecast that let a retail team cut stockouts by about 18% on eligible fast-moving items in 120 rollout stores versus matched controls on the spreadsheet baseline, over 26 weeks, before scaling to all 400 stores." That gives the decision, scale, result and my role in one breath.

The two-minute version follows the same order. The business decision was weekly replenishment, the baseline was planner-adjusted moving averages, and the constraints were a nightly batch window and planners who needed to override. I owned problem framing, the model and evaluation; data engineering built the pipelines and a product manager ran adoption. ML was justified because seasonality and promotions varied by store in ways rules couldn't capture. We used rolling-origin backtests, started with gradient-boosted models instead of deep learning, and rolled out in phases with shadow runs, then a store-level comparison.

Then I'd state the outcome carefully: stockout rate on eligible items, 120 rollout stores against matched control stores, over 26 weeks, with the caveat that a concurrent promotion change limits attribution. The key trade-off was a small loss in accuracy for explainable forecasts planners trusted. Then I'd stop and ask which part they'd like to go deeper on.

**Follow-up probe:** What should you remove first if the two-minute answer becomes four minutes?

**Follow-up answer:** Cut the algorithm chronology first: tuning details, model iterations and tooling. Keep the decision, baseline, your ownership, validation and the measured outcome, and offer the technical depth as a follow-up if they want it.

**Revision links:** [Project deep dive and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }})

### SDS-B6-17 — Defend a business-impact claim from an optimization or predictive project.

**Round:** Behavioral · **Depth:** Advanced

**Strong answer signals**

- Provide metric and unit, baseline and comparator, eligible volume, time window, seasonality, adoption, gross versus net value, and operating or change costs.
- Explain the strongest feasible attribution method—projected, before/after, matched, phased or randomized—plus uncertainty, confounders and overlapping benefits.
- Separate offline score, recommended opportunity, accepted decision, realized outcome and owner validation; never multiply accuracy by revenue without a causal bridge.

**Model answer**

I'd defend it by making every link of the value chain explicit and labeling how strong the evidence is for each. Start with the metric and unit, like net margin dollars per month, the baseline and comparator, the eligible volume the model actually touched, the time window, seasonality, the adoption rate, gross versus net value, and the operating and change costs. For example, say a pricing model was eligible for 30% of SKUs and was accepted on only 60% of those recommendations; that cuts the claim before any attribution.

Next, I name the attribution method and why it's the strongest we could do: projected, before-and-after, matched comparison, phased rollout, or a randomized test, with confidence intervals, known confounders, and overlap with other initiatives claiming the same benefit.

I keep five numbers separate: the offline score, the opportunity the model recommended, the decisions people accepted, the realized outcome, and the outcome finance or the business owner has validated. I'd never multiply model accuracy by total revenue, because there's no causal bridge between them. The risk is overstating impact, so I'd rather present a smaller, defensible number with its interval.

**Follow-up probe:** Which part of the claimed value would you label projected rather than realized?

**Follow-up answer:** Anything beyond the measured rollout: annualized extrapolations, value from regions or SKUs not yet live, assumed adoption rates, and benefits estimated from offline simulation. Only the outcome measured against a comparator in the actual deployment window counts as realized.

**Revision links:** [Project deep dive and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }})

### SDS-B6-18 — Tell a failure story about drift or leakage that reached a user-facing workflow.

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- State the assumption or signal missed, affected users and slices, decision impact, detection path, and your accountability without disguising the failure as routine retraining.
- Cover containment, stakeholder communication, version and evidence preservation, root mechanism, correction, backfill or reconciliation, and recovery verification.
- Show durable changes to data contracts, split strategy, acceptance sets, monitoring, release gates or ownership and later evidence that recurrence risk fell.

**Model answer**

In a previous role, a churn model I owned fed a retention team's daily outreach list, and I missed leakage that reached users. One feature, "days since last support contact", was computed from a table that included cancellation calls, so in training it partly encoded the outcome. Offline AUC looked excellent; in production, the list was full of customers who had already decided to leave, and retention offers converted poorly for about five weeks. I own that: I checked the split but not the feature's availability time.

The detection came from the retention team noticing lower save rates, not from our monitoring. We contained it by reverting to the previous model, told the retention lead and analytics what happened and which weeks were affected, and preserved the model version, feature snapshots and logs. The root mechanism was a source table without point-in-time semantics. We rebuilt the feature with as-of joins, retrained, reconciled the affected campaign metrics, and verified recovery against a holdout.

The durable changes were a data contract on feature availability time, a leakage check in release gates, an acceptance set of known future-leaking features, and outcome monitoring of save rate by cohort. Two later releases caught similar issues before deployment.

**Follow-up probe:** Why did the original monitoring fail to reveal the issue?

**Follow-up answer:** It watched inputs and prediction distributions, which looked normal because the same leaky feature was present in training and serving. Without timely outcome monitoring tied to the business result, the drop in save rate wasn't visible to us.

**Revision links:** [Project deep dive and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }})

### SDS-B6-19 — Describe a disagreement over model complexity or operating threshold.

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- Frame the shared outcome and valid concerns, then make error costs, capacity, latency, calibration, explainability, adoption, and uncertainty explicit.
- Gather a discriminating ablation, threshold simulation or controlled test; present reversible options and route risk tolerance to the accountable owner.
- Explain your contribution, final decision, commitment and result, credit the other perspective, and name the evidence that would reopen the choice.

**Model answer**

In a previous role, an engineering lead and I disagreed on a fraud model. I favored a larger gradient-boosted model with more features; he wanted to keep a simpler logistic model because of latency and explainability for analysts. I started by agreeing on the shared outcome, fewer fraud losses without overwhelming reviewers, and then made the hidden assumptions explicit: error costs, review capacity, latency budget, calibration, explainability, adoption, and how uncertain the offline gains were.

Instead of arguing, I proposed a discriminating test. We ran an ablation and a threshold simulation on three months of data at fixed review capacity. The complex model's AUC was higher, but at the operating threshold it caught only about 2% more fraud dollars, while p99 latency tripled and calibration was worse. I presented reversible options, and the risk owner chose the simpler model with two new features and a recalibrated threshold.

I committed fully to that choice, credited his concern about operating behavior, and we shipped it, reducing losses about 9% within the review budget. We also wrote down what would reopen the decision: if new fraud patterns pushed the gap above 5% of caught dollars at the same capacity.

**Follow-up probe:** Which result could make the simpler model preferable even with lower offline accuracy?

**Follow-up answer:** If, at the actual operating threshold and review capacity, both models catch about the same value, the simpler one wins on latency, stability, calibration or explainability. Offline accuracy differences often sit in score regions that don't affect decisions.

**Revision links:** [Project deep dive and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }})

### SDS-B6-20 — Solve a mock demand-forecasting and optimization case end to end.

**Round:** Behavioral · **Depth:** Advanced

**Strong answer signals**

- Define the downstream decision, objective, constraints, hierarchy, horizon, baseline, error asymmetry, exogenous information availability, override and business counterfactual.
- Design time-aware backtesting, leakage controls, uncertainty or scenarios, reconciliation across hierarchy, model and optimization interface, feasibility fallback, and human review.
- Connect forecast metrics to decision regret and business outcome, then cover rollout, drift, constraint changes, capacity, monitoring, retraining, rollback and impact attribution.

**Model answer**

I'd frame the case as a decision problem first: what to order or stock, where, and when, and treat the forecast as an input to that decision. So I define the objective, like minimizing stockout and holding cost, the constraints such as shelf space, lead times and budgets, the product and location hierarchy, the horizon matching lead time, the current baseline, asymmetric error costs, which external signals like promotions are known in advance, how planners override, and what would have happened without the model.

For modeling, I use rolling-origin backtests with leakage controls, quantile forecasts or scenarios rather than point estimates, reconciliation across the hierarchy, and a clear interface to the optimizer, which consumes quantiles to set order quantities. If the optimizer finds no feasible solution, there's a fallback rule, plus human review of large changes. For example, say a product has 2-week lead time and stockouts cost four times holding; the order targets roughly the 80th percentile of demand.

I connect forecast metrics like weighted error and quantile loss to decision regret and business outcomes, then plan a phased rollout, drift and constraint-change monitoring, capacity, retraining and rollback, and measure impact against control stores.

**Follow-up probe:** How would you prove that a better forecast actually improved the optimization decision?

**Follow-up answer:** Run the optimizer with old and new forecasts on the same historical periods and compare realized cost or regret against actual demand, then confirm online with a phased or randomized rollout by store or region, measuring stockouts, waste and margin against controls.

**Revision links:** [Project deep dive and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }})

## Mathematical foundations and optimization

### SDS-B7-01 — Derive the gradient of logistic loss and explain every shape.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Define `X` as `(n, d)`, `w` as `(d,)`, logits `Xw`, probabilities `sigmoid(Xw)` and average binary cross-entropy.
- Use chain rule to obtain `Xᵀ(p-y)/n`, note that the gradient matches `w`, and add the appropriate regularization gradient if present.
- Connect the residual term to maximum likelihood, numerical stable logits-based loss and finite-difference checks on a tiny smooth example.

**Model answer**

With average binary cross-entropy, the gradient with respect to the weights is `Xᵀ(p − y)/n`, and it has exactly the same shape as `w`. Shapes: `X` is `(n, d)`, `w` is `(d,)`, so the logits `z = Xw` are `(n,)`, the probabilities `p = σ(z)` are `(n,)`, and the loss `L = −(1/n) Σ [yᵢ log pᵢ + (1 − yᵢ) log(1 − pᵢ)]` is a scalar.

The chain rule is short because the sigmoid and the log-loss cancel nicely: ∂L/∂zᵢ = (pᵢ − yᵢ)/n, an `(n,)` residual vector, and ∂z/∂w is `X`. So the gradient is `Xᵀ`, which is `(d, n)`, times an `(n,)` vector, giving `(d,)`. The bias gradient is just the mean residual. With an L2 penalty (λ/2)‖w‖² I add `λw`, usually leaving the bias unpenalised. That residual form is the score of the Bernoulli likelihood, so setting it to zero is the maximum-likelihood condition.

In code I compute the loss directly from logits with a stable log-sum-exp style function rather than taking the log of a sigmoid, which avoids log(0) when |z| is large. Then I check a tiny example, say n = 5 and d = 3, against central finite differences; a relative error near 1e-7 confirms the derivation.

**Follow-up probe:** How does the Hessian explain convexity and poor conditioning in logistic regression?

**Follow-up answer:** The Hessian is `XᵀSX/n` with S = diag(pᵢ(1 − pᵢ)), which is positive semidefinite, so the loss is convex. When features are collinear or predictions saturate near 0 or 1, S shrinks and the eigenvalue spread grows, so the problem is ill-conditioned and gradient descent crawls; on separable data weights can even diverge without regularisation.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### SDS-B7-02 — Diagnose multicollinearity and decide between regularization and PCA.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Use domain redundancy, correlation, singular values/condition number and coefficient instability across samples while separating prediction quality from coefficient interpretation.
- Compare ridge shrinkage, lasso sparsity, feature redesign and PCA against explanation, stability, scale and downstream performance; fit all choices inside validation folds.
- Report coefficient/feature stability and held-out value, preserve units and lineage, and avoid explicit inverse-based solutions on ill-conditioned matrices.

**Model answer**

I first ask whether multicollinearity hurts my goal: for pure prediction it often doesn't, but for interpreting coefficients it matters a lot. I start with domain redundancy, say revenue, units and price all in one model, then look at correlations, the singular values of the standardized design matrix and the condition number. Pairwise correlation misses three-way dependencies, so the condition number and VIFs are more telling. The clearest practical symptom is coefficient instability: I refit on bootstrap samples or different months and see whether signs and magnitudes swing.

The remedy depends on the purpose. Ridge keeps every feature and shrinks correlated ones together, which stabilises the fit and is usually my default. Lasso gives sparsity but picks arbitrarily among correlated features. Redesigning features, for example replacing revenue and units with price per unit, often gives the most interpretable answer. PCA removes collinearity, but components lose units and business meaning, so I use it when explanation doesn't matter. Scaling, PCA and penalty tuning all happen inside the validation folds.

As an example, if feature redesign drops the condition number from 3,000 to 40 with unchanged held-out error, I'd choose it. I report coefficient stability alongside held-out performance, keep units and lineage documented, and never solve through an explicit matrix inverse; I use QR or SVD-based solvers.

**Follow-up probe:** Why can predictions remain stable while individual coefficients change sign?

**Follow-up answer:** The data only pin down the combined contribution along the correlated direction. If two features move together, coefficient pairs like (+3, −1) and (−1, +3) give almost identical fitted values, so small data changes flip individual signs while the prediction, which depends on their sum, stays stable.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### SDS-B7-03 — Explain when L1, L2, and elastic net produce different practical models.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Explain L1's non-smooth sparse solutions, L2's smooth shrinkage and elastic net's grouped/stabilizing compromise for correlated predictors.
- Standardize features where penalty comparability requires it and tune regularization only inside cross-validation or time-aware validation.
- Compare predictive uncertainty, selection stability, calibration and interpretability; do not present a selected nonzero coefficient as causal evidence.

**Model answer**

They produce noticeably different models when features are correlated or when I need a small model. L1 has a corner at zero, so its solution sets many coefficients exactly to zero and gives a sparse model. L2 is smooth: it shrinks all coefficients toward zero and spreads weight across correlated predictors. Elastic net mixes both, so it still selects but tends to keep or drop correlated groups together, which makes selection more stable.

Two practical points matter. Penalties act on coefficient size, so I standardize features first; otherwise a variable measured in cents is penalised differently from one in thousands. And I tune lambda and the mixing ratio only inside cross-validation, or rolling time-based validation if the data is temporal, never on the test set.

For example, with 200 features including ten near-duplicate marketing signals, lasso might keep one of the ten almost at random, ridge keeps all ten with small weights, and elastic net keeps several with similar weights. I then compare predictive error with its uncertainty, how often each feature is selected across bootstrap resamples, calibration and interpretability. The main risk is over-reading the result: a nonzero lasso coefficient means the variable helped prediction given the others, not that it causes the outcome.

**Follow-up probe:** Why might lasso arbitrarily keep one of several correlated variables?

**Follow-up answer:** When predictors are highly correlated, swapping one for another barely changes the fit, and the L1 penalty prefers putting the weight on a single one rather than splitting it. Which one wins depends on tiny noise differences, so another sample or fold can select a different variable.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### SDS-B7-04 — Separate optimization, generalization, and numerical failures in a neural model.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Use train/validation curves, gradient and activation norms, finite-value checks, learning-rate/batch experiments and tiny-batch overfit to classify the failure.
- Treat decreasing train loss with widening validation gap as generalization, flat train loss as optimization/data/model issue, and NaN/Inf as numerical or invalid-data evidence.
- Change one hypothesis at a time—scaling, initialization, optimizer, schedule, regularization or stable loss—and retain reproducible checkpoints and baselines.

**Model answer**

I classify the failure from evidence before changing anything. If training loss won't fall, that's an optimization, data or capacity problem. If training loss falls while validation loss diverges, that's generalization. If I see NaN or Inf, it's numerical instability or invalid data. The quickest discriminating test is overfitting a tiny batch, say 32 examples: a healthy setup drives that loss near zero, and if it can't, the pipeline, labels, loss or learning rate is broken.

Alongside that I log train and validation curves, per-layer gradient and activation norms, and finite-value checks on inputs, outputs and loss. Exploding gradient norms point at learning rate or initialization; activations collapsing to zero suggest dead units or poor scaling. I also run a short learning-rate and batch-size sweep, because many "model" problems are just a learning rate ten times too high.

Then I change one hypothesis at a time: input scaling, initialization, optimizer or schedule, regularization, or switching to a stable logits-based loss. Every run keeps a fixed seed, a saved checkpoint and a comparison against a simple baseline, so I know which change mattered. The trade-off is speed versus attribution: changing five things at once might fix it, but I won't know why or how to stop it recurring.

**Follow-up probe:** Which evidence argues against “bad local minimum” as the explanation?

**Follow-up answer:** If a tiny batch fits perfectly, or a smaller learning rate, warmup or normalization fixes training, the problem is optimization dynamics or data, not a bad minimum. Flat loss with near-zero gradients, or immediate NaNs, points to saturation or numerics; in large networks most local minima found are near-equivalent in loss anyway.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### SDS-B7-05 — Explain the geometry behind an embedding nearest-neighbor model.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Connect the training objective to expected geometry, discuss vector norms and derive cosine/dot/Euclidean relationships after unit normalization.
- Explain high-dimensional concentration, anisotropy, hubness and approximate-index effects, then validate neighbors with task labels and slices.
- Separate representation quality, index recall and downstream decision quality; monitor model/version, normalization, norm and score drift.

**Model answer**

An embedding nearest-neighbour model works because training shapes the space so that similarity under the objective becomes closeness between vectors. A contrastive loss on dot products, for instance, pulls positive pairs together and pushes negatives apart, so the right metric is the one the model was trained with. Norms matter: with raw dot product, long vectors, often popular items, dominate. After unit normalization the three metrics agree on ranking, because ‖a − b‖² = 2 − 2·cos(a, b) and the dot product equals cosine.

High dimensions add problems. Distances concentrate, so the gap between nearest and farthest neighbours shrinks; embeddings are often anisotropic, crowding into a narrow cone; and hubness means a few points appear in many neighbour lists. On top of that, approximate indexes such as HNSW trade recall for speed. So I validate neighbours against task labels and by slice, not by eyeballing a few examples.

I keep three layers separate: representation quality, measured with exact search; index recall, comparing ANN to exact top-k, for example targeting 95% recall@10; and downstream decision quality. In production I monitor model version, whether normalization is applied, the norm distribution and score drift, because a silent mismatch between query and index embedding versions breaks everything.

**Follow-up probe:** How would you determine whether poor neighbors come from the embedding or ANN index?

**Follow-up answer:** Run exact brute-force search for a sample of queries using the same embeddings. If exact neighbours are also poor against labels, the embedding is at fault; if exact results are good but ANN results differ, measure recall@k and tune index parameters such as `efSearch` or the number of probed lists.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

## Experimentation and causal inference

### SDS-B7-06 — Calculate and defend sample size for a binary-conversion experiment.

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- State baseline rate, absolute MDE from practical value, two-sided alpha, power, allocation, randomization unit, expected eligible traffic and outcome maturation.
- Use an appropriate two-proportion approximation or simulation, then adjust for clustering, attrition/noncompliance, multiple primary comparisons and ramp.
- Convert units to calendar duration with business cycles, predeclare stopping and report sensitivity when baseline or variance assumptions are uncertain.

**Model answer**

I size it from the smallest effect worth acting on, not from what happens to be detectable. I need the baseline conversion, say 5%, an absolute MDE tied to business value, say 0.5 points, two-sided alpha of 0.05, 80% power, the allocation ratio and the randomization unit, usually users. With the two-proportion approximation, n per arm ≈ (1.96 + 0.84)² × [p₁(1 − p₁) + p₂(1 − p₂)] / δ², which is about 7.85 × (0.0475 + 0.0520) / 0.000025, roughly 31,000 users per arm.

Then I adjust. If we randomize by account but measure per user, clustering inflates variance by a design effect. Attrition or noncompliance dilutes the effect, so if only 80% of assigned users are exposed, the sample grows by roughly 1/0.8², about 1.56 times. Several variants or primary comparisons need a corrected alpha, and a low-traffic ramp contributes less information. When the design gets complicated, I simulate instead.

Finally I turn users into calendar time using expected eligible traffic, round up to full weekly cycles and allow for outcome maturation, such as a seven-day purchase window. I predeclare the stopping rule and show a sensitivity table: if the baseline is really 4% or the true effect 0.4 points, how long would we need? That makes the risk visible before launch.

**Follow-up probe:** Why does halving the MDE require roughly four times the sample in the simple case?

**Follow-up answer:** Required sample scales with 1/δ², because the standard error shrinks with √n. To detect half the effect with the same power, the standard error must halve, which needs four times as many observations when variance stays roughly the same.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B7-07 — Apply CUPED without contaminating an experiment.

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Choose a pre-treatment covariate measured consistently for both arms and correlated with the outcome, define handling for new users and lock it before effect inspection.
- Explain the adjusted outcome and estimated coefficient, preserve ITT and compute uncertainty under the actual randomization design.
- Verify no treatment leakage, compare variance/power gain, inspect slice behavior and retain the unadjusted estimate as a transparent robustness check.

**Model answer**

CUPED is safe when the covariate is fixed before assignment and the choice is locked before anyone looks at results. I pick a pre-period metric measured identically in both arms and strongly correlated with the outcome, usually the same metric over the prior few weeks. I also decide in advance how to handle new users with no history, for example a zero value plus an indicator, or adjusting only within the eligible cohort.

The adjusted outcome is Y − θ(X − mean of X), with θ = cov(X, Y)/var(X) estimated on pooled data from both arms. Because X is pre-treatment and randomization balances it, the expected effect is unchanged and only predictable variance is removed. I keep the intent-to-treat population and compute standard errors under the real design, clustered if we randomized by account, or I fit the equivalent regression with robust errors.

To verify it, I confirm there's no treatment leakage into X, check pre-period balance and report the gain: with correlation 0.6, variance falls by 0.36, so we need roughly a third fewer users. I look at slices and always show the unadjusted estimate next to it; if the two disagree far more than their uncertainty allows, something is wrong with the covariate.

**Follow-up probe:** What goes wrong if the covariate includes activity after assignment?

**Follow-up answer:** Post-assignment activity can be affected by the treatment, so adjusting on it removes part of the true effect or introduces bias, effectively conditioning on a mediator. The adjustment term no longer has mean zero across arms, so the estimate is no longer unbiased and the claimed variance reduction is misleading.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B7-08 — Choose an adjustment set from a causal DAG.

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Define treatment, outcome and estimand, then identify pre-treatment common causes, mediators, colliders and proxy relationships with domain experts.
- Block backdoor paths using a sufficient pre-treatment set while avoiding post-treatment mediators and collider conditioning; state unmeasured-confounding risk.
- Check temporal order, positivity and balance, compare plausible DAGs and use negative controls or sensitivity analysis rather than claiming the graph is proven.

**Model answer**

I choose a set that blocks every backdoor path from treatment to outcome while containing only pre-treatment variables, and I build the graph with domain experts rather than inferring it from correlations. First I pin down treatment, outcome and estimand, say the average effect of a sales call on 90-day renewal. Then we draw common causes like account size and prior usage, plus mediators, colliders and proxies for things we can't measure.

The rules are simple to state. Adjust for a sufficient set of confounders that blocks the backdoor paths. Don't adjust for mediators, such as post-call product adoption, if I want the total effect. Never condition on colliders, variables caused by both treatment and outcome or their causes, because that opens spurious paths. And I say openly which confounders are unmeasured, such as customer intent, and whether proxies only partially block them.

Then I check what I can: the time ordering of every covariate; positivity, meaning each kind of account had some chance of both arms; and covariate balance after adjustment. I compare estimates under two or three plausible DAGs, use negative-control outcomes the call couldn't plausibly affect, and run sensitivity analysis for unmeasured confounding. The graph is an assumption I defend, not something I've proven.

**Follow-up probe:** How can conditioning on workflow completion create an association that did not exist?

**Follow-up answer:** If both treatment and an outcome-driving trait affect who completes the workflow, restricting to completers makes them dependent. Among completers, untreated users must be unusually motivated to have finished, so treatment can appear to lower the outcome even when it has no effect.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B7-09 — Evaluate a difference-in-differences policy study.

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Define treated/comparison groups, intervention timing and outcome; defend parallel untreated trends using domain context and multiple pre-periods, not a p-value alone.
- Examine anticipation, composition, spillovers, concurrent shocks, autocorrelation and staggered adoption; use timing-appropriate estimators and clustered uncertainty.
- Present event-time dynamics and sensitivity/placebo analyses, bound external validity and avoid translating a local policy effect into a universal claim.

**Model answer**

I'd judge it mainly on whether parallel untreated trends is believable, not on the regression output. First the basics: which units were treated and when, what the comparison group is, and whether the outcome is measured consistently. Then I look at several pre-periods. Event-study coefficients near zero before treatment are reassuring, but a non-significant pre-trend test isn't proof, especially when underpowered, so I also ask domain experts why the groups should have evolved alike.

Next come the threats. Anticipation, where behaviour changes once the policy is announced; changes in who is in each group; spillovers into comparison regions; concurrent shocks, like another policy starting the same month; serial correlation, which requires clustering standard errors at the policy level; and staggered adoption. If units adopt at different times with heterogeneous effects, I use estimators such as Callaway–Sant'Anna or Sun–Abraham instead of plain two-way fixed effects.

I present event-time dynamics, placebo tests with fake dates or unaffected outcomes, and sensitivity bounds showing how much trend violation would overturn the result. For example, if 12 states adopted and admissions fell 3%, I'd describe that as the effect in those states over that window, not a universal effect for any state that adopts it.

**Follow-up probe:** Why can naive two-way fixed effects mislead with staggered treatment and heterogeneous effects?

**Follow-up answer:** With staggered timing, two-way fixed effects uses already-treated units as controls for later-treated ones. If effects grow or vary over time, those comparisons subtract real treatment effects, creating negative weights, so the pooled coefficient can be biased or even have the wrong sign.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B7-10 — Estimate and validate heterogeneous treatment effects for targeting.

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Use randomized or credibly identified data, ensure overlap and enough sample, and separate outcome prediction from treatment-effect estimation.
- Predeclare important segments or use honest sample splitting/causal forests or meta-learners; tune and evaluate out of sample with uplift/value curves and capacity.
- Confirm exploratory subgroups in a holdout/new experiment, include guardrails and fairness, and compare the targeting policy with treat-all/treat-none baselines.

**Model answer**

I estimate heterogeneous effects only from randomized or credibly identified data, and I validate the targeting policy, not just the model. Predicting who converts is different from predicting who changes because of treatment, so I need overlap between treated and control across features and enough sample per segment; conditional effects are much noisier than the average effect.

For estimation I either predeclare a few segments with a business rationale or use honest methods: causal forests, or meta-learners such as T-, X- or DR-learners with cross-fitting. Tuning and evaluation happen out of sample using uplift or Qini curves and, most usefully, policy value at our real capacity. For instance, if we can treat 20% of users, I compare incremental conversions from treating the model's top 20% against treat-all, treat-none and a simple rule like recent activity.

Exploratory subgroups are hypotheses, so I confirm them in a holdout or a new experiment, ideally randomizing within the targeted group. I add guardrails such as complaint and unsubscribe rates, and check fairness, because targeting can concentrate benefits or burdens on particular groups. The main risk is chasing noise: with dozens of candidate segments, some will look great by chance.

**Follow-up probe:** Why is high response-model AUC insufficient for an uplift policy?

**Follow-up answer:** AUC measures who will convert, not who converts because of the treatment. Top-scored users may convert anyway, so targeting them wastes budget; an uplift policy must rank by the treated-minus-untreated difference and be evaluated with uplift curves or policy value on randomized data.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

## Data preparation, EDA, and feature engineering

### SDS-B7-11 — Design the unit, label, and validation split for a churn model.

**Round:** Data and features · **Depth:** Advanced

**Strong answer signals**

- Define customer scoring date, eligible population, observation window, churn event/horizon, censoring, intervention and repeated-score handling.
- Use time- and customer-aware backtesting with matured labels, fitting preprocessing within folds and keeping a future final test period.
- Audit cancellation/post-contact leakage, selective outcomes and seasonality; evaluate calibration and lift/value at contact capacity by cohort.

**Model answer**

The unit is a customer on a scoring date, and the label is whether they churn within a fixed horizon after it. Concretely, at every month-end each eligible active customer gets a row, features use only data up to that cutoff, and the label is, say, cancellation within the next 60 days, defined with the business. I also decide how to treat censoring, customers who received retention offers, since intervention changes the outcome, and the repeated rows each customer contributes across months.

Validation is backtesting by time: train on scoring dates up to, say, March, validate on April and May with fully matured labels, and keep a later period untouched as the final test. Because the same customer appears in many months, I group by customer or at least prevent overlapping windows across splits. Scaling, encoding and imputation are fitted inside each training fold.

The leakage audit matters most: cancellation-page visits, retention-team notes and billing changes after the cutoff often sneak in. I also check seasonality and outcomes shaped by past campaigns. Finally, I evaluate calibration and lift at our contact capacity, for example the top 5% of scores, by cohort, because that is the real decision.

**Follow-up probe:** How would you label customers whose outcome horizon is not yet complete?

**Follow-up answer:** I wouldn't label them negative. Rows whose horizon is incomplete are excluded from training and evaluation until they mature, or I use a survival model that treats them as censored; for recent monitoring I track early indicators separately.

**Revision links:** [Data preparation, EDA, and feature engineering]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### SDS-B7-12 — Handle informative missingness and outliers in industrial sensor data.

**Round:** Data and features · **Depth:** Advanced

**Strong answer signals**

- Trace outages, maintenance, sensor limits, operating modes and units; distinguish absent, not applicable, censored, stuck and invalid values by asset/time.
- Compare robust imputation/scaling, missing indicators, model-native handling and regime-specific models while fitting all statistics on training/reference periods.
- Preserve rare valid failures, use physical plausibility and source evidence before capping, and monitor missing/outlier mechanisms because operations can change them.

**Model answer**

I treat missingness and outliers as signals about the physical process first, and only then as cleaning problems. I trace each gap or spike to its cause by asset and time: outages, maintenance windows, sensor range limits, operating modes and unit changes. That lets me separate truly absent values, not-applicable readings like flow when a pump is off, censored values pinned at the sensor ceiling, stuck sensors repeating one value, and physically invalid readings.

Then I compare options rather than defaulting: robust or regime-specific imputation, robust scaling, missingness indicators, models that handle missing values natively like gradient boosting, or separate models per operating regime. Every median, scale and imputation rule comes from the training or reference period only, never the full history.

For outliers I'm careful not to delete what I'm trying to predict, because a rare valid failure looks like an outlier. Say vibration jumps to five times normal before a bearing failure; capping it would hide the signal. I check physical plausibility and maintenance logs before capping or removing anything. The ongoing risk is that operations change the mechanisms, so I monitor missing and outlier rates per sensor and alert when they shift.

**Follow-up probe:** Why might a missingness indicator be predictive today but dangerous after a sensor upgrade?

**Follow-up answer:** Today the gaps may encode something real, such as old sensors dropping out under heavy load. After an upgrade that mechanism disappears, so the indicator changes meaning and the model silently misreads normal operation. I'd version sensor metadata and monitor indicator rates around hardware changes.

**Revision links:** [Data preparation, EDA, and feature engineering]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### SDS-B7-13 — Compare categorical encoders for a high-cardinality tabular model.

**Round:** Data and features · **Depth:** Advanced

**Strong answer signals**

- Compare one-hot, hashing, frequency, target encoding and embeddings by support, sparsity, model family, interpretability, unseen values, drift and latency.
- Implement target encoding out of fold and, for temporal problems, only from prior labels with smoothing and a global fallback.
- Evaluate time/group holdouts, rare-category slices and calibration; version mappings and monitor coverage rather than choosing by training AUC.

**Model answer**

I pick the encoder that fits category support, the model family and serving constraints, not the one with the best training AUC. One-hot is fine for low cardinality and linear models but becomes huge and sparse at thousands of levels. Hashing gives fixed memory and handles unseen values, at the cost of collisions. Frequency encoding is cheap but merges unrelated categories with similar counts. Target encoding is powerful for trees with many levels but leaks if done naively. Embeddings suit very high cardinality in neural models with plenty of data, at a cost in interpretability and latency.

Target encoding has to be built out of fold: each row's value comes from other folds' labels, smoothed toward the global mean by category count, with a global fallback for rare or unseen values. For temporal problems only labels before the row's timestamp may be used, so I compute it as an expanding prior statistic.

I evaluate with time or group holdouts, paying attention to rare-category slices and calibration. For example, a category with 20 rows and a raw rate of 0.9 should be pulled well toward the global mean, or the model will overtrust it. I version the mapping and monitor coverage of unseen categories in production.

**Follow-up probe:** When can hashing outperform target encoding despite collisions?

**Follow-up answer:** When categories churn quickly or are mostly rare, target statistics are noisy and stale, while hashing needs no label history: new values land in buckets immediately and the model learns shared patterns. With enough buckets to keep collisions modest, hashing can generalize better and carries no target-leakage risk.

**Revision links:** [Data preparation, EDA, and feature engineering]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### SDS-B7-14 — Perform feature selection for an imbalanced, correlated dataset.

**Round:** Data and features · **Depth:** Advanced

**Strong answer signals**

- Define decision metric and capacity, split by deployment, and place scaling, resampling and selection inside each training fold.
- Compare domain removal, regularization, permutation or embedded importance with stability across folds/time; treat correlated feature importance cautiously.
- Evaluate calibration, PR/capacity metrics, latency and slice performance on untouched prevalence; avoid selecting from test performance or causal claims from importance.

**Model answer**

I define the decision first, then make selection part of the training pipeline. If the model flags the top 2% of cases for review, my metric is precision or value at that capacity, not accuracy. The split mirrors deployment, usually by time, and scaling, any resampling and the selection step itself all run inside each training fold, so the validation data never informs which features are chosen.

For selection I combine methods. Domain removal comes first: drop leaky features or ones unavailable at prediction time. Then regularization such as L1 or elastic net, and permutation or embedded importance from boosted trees. With correlated features, importance splits unpredictably among them, so I look at stability: which features are chosen in, say, at least 8 of 10 folds or time windows. I prefer removing redundant groups to chasing a single top-ranked feature.

I evaluate the final set on untouched prevalence, not resampled data, because oversampling distorts precision. I check calibration, PR-AUC, capacity metrics, latency and slice performance. For example, going from 300 to 60 features might lose 0.002 PR-AUC but halve latency, which is a good trade. I never select using test performance, and I don't present importance as causal evidence.

**Follow-up probe:** Why can selecting features before cross-validation inflate performance?

**Follow-up answer:** If features are ranked using all the data, selection has already seen the validation labels, so features that happen to fit noise in those rows get chosen. Cross-validation then scores a model tuned to its own test folds, giving optimistic results, especially with many features and few positives.

**Revision links:** [Data preparation, EDA, and feature engineering]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### SDS-B7-15 — Prove a rolling aggregate is point-in-time correct.

**Round:** Data and features · **Depth:** Advanced

**Strong answer signals**

- Define entity, event time, produced/available time, prediction cutoff, interval endpoints, timezone, late corrections and minimum history explicitly.
- Recompute small hand-audited examples and historical snapshots, ensuring no centered window, future partition or final-state dimension enters the join.
- Compare offline and online sampled values with lineage/version, test boundary times and backfills, and monitor freshness/default rates after deployment.

**Model answer**

I prove it by defining every time involved and then reconstructing values independently of the pipeline. For each aggregate I write down the entity, the event time, when the record was produced and when it was actually available to the serving system, the prediction cutoff, whether the window is open or closed at each end, the timezone, how late corrections are handled, and the minimum history before the value counts as valid.

Then I recompute small examples by hand. Say a customer's 7-day transaction sum scored at 09:00 UTC on 10 March should include only events available before 09:00 that day and nothing later. I compare that hand value with the pipeline output and with historical snapshots, looking specifically for centered windows, partitions that include future days, and joins to final-state dimension tables, like today's customer tier instead of the tier on that date.

Next I compare offline values with online values logged at serving time for a sample of entities, with lineage and version recorded. I test boundary timestamps, daylight-saving transitions and backfills, since reprocessed data often picks up late events. After deployment I monitor freshness, default-value rates and offline–online mismatch. The trade-off is that strict availability rules make features slightly less fresh.

**Follow-up probe:** How can a source event timestamp still leak if the feature was not operationally available then?

**Follow-up answer:** The event timestamp says when something happened, but ingestion delays, nightly batch loads or later corrections mean the record may only have arrived hours or days later. Joining on event time then includes data the live model couldn't see; joining on availability or ingestion time fixes it.

**Revision links:** [Data preparation, EDA, and feature engineering]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

## Unsupervised learning and anomaly detection

### SDS-B7-16 — Choose the number of customer clusters and defend the result.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Define point-in-time features, scaling, distance and downstream decision; compare a no-segmentation or business-rule baseline.
- Use objective/elbow and silhouette only as diagnostics, then test stability across seeds/bootstraps/time, minimum support, interpretability and migration.
- Validate cluster-specific action prospectively and assess fairness; reject a mathematically neat partition that has no distinct useful treatment.

**Model answer**

I choose the number of clusters that gives stable, distinct segments someone will actually treat differently, not the k that maximises one score. I start by defining point-in-time features, scaling and a distance that match the business question, plus a baseline: no segmentation, or an existing rule like tenure by spend band. If clustering can't beat that for the decision, it isn't worth it.

The elbow and silhouette are diagnostics only. Next I test stability: rerun across seeds and bootstrap samples and compare with adjusted Rand index, and check how many customers migrate between clusters month to month. I enforce minimum support, say each cluster at least 3% of customers, and check that a marketer can describe each one in a sentence.

For example, if k = 4 and k = 6 have similar silhouette but k = 6 splits a segment into two that would receive the same campaign, I'd pick 4. The real validation is prospective: test cluster-specific actions against a generic action in an experiment. I also check whether clusters line up with protected attributes in ways that create unfair treatment. A mathematically neat partition without a distinct useful action is rejected.

**Follow-up probe:** How would you compare two clusterings when their numeric labels are permuted?

**Follow-up answer:** I'd use label-invariant measures such as the adjusted Rand index or normalized mutual information, or match clusters with the Hungarian algorithm on the contingency table before comparing. These ignore arbitrary numbering and measure agreement in membership.

**Revision links:** [Unsupervised learning and anomaly detection]({{ '/interview-prep/cheat-sheets/unsupervised-learning-anomaly-detection/' | relative_url }})

### SDS-B7-17 — Compare k-means with a Gaussian mixture for overlapping segments.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Explain hard nearest-centroid assignments and spherical squared-distance assumptions versus probabilistic memberships and covariance choices.
- Fit multiple starts with scaled data, check singular/degenerate components and compare BIC/likelihood, stability, calibration of memberships and external utility.
- Prefer soft assignment only when uncertainty is meaningful to the action; do not treat mixture membership as an immutable customer type.

**Model answer**

I'd prefer a Gaussian mixture when segments genuinely overlap and that uncertainty matters to the action; otherwise k-means is simpler. K-means makes hard assignments to the nearest centroid by squared Euclidean distance, which implicitly assumes roughly spherical, similar-sized clusters. A GMM is a probabilistic model that gives each customer membership probabilities, and its covariance choice, spherical, diagonal, tied or full, lets clusters be elongated or different in size.

In practice I scale features, run many initializations for both, and check the GMM for degenerate components where a covariance collapses onto a few points. I compare BIC or held-out likelihood for the GMM, stability across seeds and bootstraps, whether memberships are calibrated, and external usefulness, such as how distinct response rates are by segment.

For example, if 30% of customers have a top membership below 0.6, soft assignment might justify a blended treatment or a review queue. But if the business sends exactly one campaign per customer regardless, probabilities add complexity without changing decisions. I also warn against reading membership as a permanent customer type: it describes current behaviour and should be refreshed as behaviour shifts.

**Follow-up probe:** What happens when a full-covariance GMM has too few points per component?

**Follow-up answer:** Each full covariance has d(d + 1)/2 parameters, so with few points it becomes singular or nearly so; the likelihood can blow up as a component shrinks onto a handful of points, and results become unstable. I'd add covariance regularization, use diagonal or tied covariances, or reduce the number of components.

**Revision links:** [Unsupervised learning and anomaly detection]({{ '/interview-prep/cheat-sheets/unsupervised-learning-anomaly-detection/' | relative_url }})

### SDS-B7-18 — Evaluate an Isolation Forest with very few confirmed fraud labels.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Use a time-held incident set, prospective review and random below-threshold audits; preserve prevalence and avoid labeling every unreviewed case negative.
- Report precision/recall or captured value at investigation capacity, detection delay and stability by time/slice; compare supervised and rule baselines where possible.
- Treat injected anomalies as signature tests only, analyze feature/context evidence and update an adjudicated set with selection-aware feedback.

**Model answer**

I'd evaluate it as a ranking tool under investigation capacity, using every trustworthy source of labels. Confirmed frauds from a later period form a time-held incident set, so I can see how highly they score. But known frauds are biased toward what past systems caught, so I add prospective review of top-scored cases and, importantly, random audits below the threshold. I keep natural prevalence and never treat unreviewed cases as negatives; they're unknown.

The headline metrics are precision and estimated recall, or captured fraud value, at the number of cases investigators can handle, say 200 a day, plus detection delay and stability across weeks and segments. I compare against the existing rule set and, as labels accumulate, a supervised baseline.

Injected anomalies are only signature tests: they confirm the detector reacts to particular patterns, but say little about real fraud. I also inspect which features drive each high score, to check it isn't simply flagging new customers or one merchant. Finally, reviewed outcomes feed an adjudicated set that records how each case was selected, because feedback from top-scored alerts alone creates selection bias in future evaluation.

**Follow-up probe:** How would you estimate false negatives when investigators see only top-scored cases?

**Follow-up answer:** Randomly sample cases below the threshold, stratified by score band, for review. The fraud rate found in each band, weighted by that band's population, estimates missed fraud and therefore recall. The samples must be large enough for the confidence interval to be useful.

**Revision links:** [Unsupervised learning and anomaly detection]({{ '/interview-prep/cheat-sheets/unsupervised-learning-anomaly-detection/' | relative_url }})

### SDS-B7-19 — Detect collective anomalies in seasonal multivariate time series.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Define series/window, operating regimes, seasonal calendar, acceptable delay and incident grouping; build naive seasonal and rule baselines.
- Compare forecast residuals, robust decomposition, change points and window representations with rolling-origin evaluation and strictly past normalization.
- Threshold by incident cost/capacity, test known events and benign regime changes, expose contributing signals and monitor reference/seasonality drift.

**Model answer**

Collective anomalies are unusual sequences rather than unusual single points, so I score windows against a seasonal expectation. I start by defining the series and window length, operating regimes like startup versus steady state, the seasonal calendar including holidays, the acceptable detection delay, and how alerts group into one incident. Then I build baselines: a seasonal-naive comparison with the same hour last week, plus existing engineering rules.

Candidate methods include forecast residuals from a seasonal model aggregated over a window, robust seasonal decomposition with residual monitoring, change-point detection for level or variance shifts, and window representations, multivariate features or learned embeddings, scored by distance from normal. Everything is evaluated with rolling-origin backtests, and any normalization uses strictly past data.

Thresholds come from incident cost and team capacity, for example at most two pages a week. I test on known incidents and on benign regime changes like planned maintenance, which shouldn't alert, and each alert shows which signals contributed. After launch I monitor whether the reference period or seasonality has drifted. The main trade-off is window length: longer windows catch slow drifts but detect later.

**Follow-up probe:** Why can independent point thresholds miss a dangerous sequence?

**Follow-up answer:** Each point can stay inside its normal range while the sequence or combination is abnormal, like temperature and pressure creeping up together, or a flat line where variability is expected. Independent thresholds ignore temporal and cross-signal dependence, so sustained or joint deviations go unflagged.

**Revision links:** [Unsupervised learning and anomaly detection]({{ '/interview-prep/cheat-sheets/unsupervised-learning-anomaly-detection/' | relative_url }})

### SDS-B7-20 — Decide whether an autoencoder improves anomaly detection over PCA.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Compare on the same scaled reference period, time holdout and threshold policy; control capacity so the autoencoder cannot trivially reconstruct everything.
- Evaluate per-feature and total residuals, known incidents, random audits, stability, latency and maintenance while checking reference contamination and regime coverage.
- Choose the nonlinear model only for reproducible downstream gain beyond PCA/rules, and retain versioned preprocessing, explanation and rollback.

**Model answer**

I'd adopt the autoencoder only if it shows a reproducible gain over PCA on exactly the same evaluation. Both get the same scaled reference period, the same time-based holdout and the same threshold policy, such as a fixed daily alert budget. I control the autoencoder's capacity with a bottleneck and regularization, because a large network can learn to reconstruct almost anything, including anomalies.

I compare total and per-feature residuals, detection of known incidents, precision from random audits, and stability across retrains and seeds. Practical factors count too: latency, retraining cost and who can maintain it. I check whether the reference period is contaminated with anomalies, which teaches either model to reconstruct them, and whether every operating regime is represented, otherwise a new normal regime looks anomalous.

For example, if PCA with 10 components catches 14 of 20 known incidents at five alerts a day and the autoencoder catches 16, I'd check that the gain holds across seeds and periods before switching. If it does, I keep versioned preprocessing, per-feature explanations and a rollback to PCA or rules. The trade-off is nonlinear power against transparency and operational cost.

**Follow-up probe:** Why can lower reconstruction error make anomaly detection worse?

**Follow-up answer:** Reconstruction error is the anomaly score, so a model that reconstructs everything well, anomalies included, shrinks the gap between normal and abnormal. Excess capacity or contaminated training lets the autoencoder generalize to anomalous patterns, reducing separation even though its loss looks better.

**Revision links:** [Unsupervised learning and anomaly detection]({{ '/interview-prep/cheat-sheets/unsupervised-learning-anomaly-detection/' | relative_url }})

## Experimentation and causal inference — advanced practice

### SDS-B8-01 — Analyze a ratio metric without treating events as independent.

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Define the estimand—ratio of totals, mean unit-level ratio, or another quantity—and aggregate numerator/denominator at the randomized unit when appropriate.
- Use delta-method, unit-level bootstrap or regression/cluster-robust inference consistent with assignment; handle zero denominators and heavy tails explicitly.
- Report absolute and relative effects with uncertainty, run simulation or A/A calibration, and avoid a naive event-level t-test that understates variance.

**Model answer**

I start by deciding which ratio I mean, then compute variance at the unit that was randomized. For click-through, the ratio of totals, total clicks over total impressions, answers "what fraction of impressions get clicked", while the mean of per-user CTRs weights every user equally. They answer different questions, so I pick one with the product owner before the test.

If we randomized users, events within a user are correlated, so I aggregate numerator and denominator to the user level first. For a ratio of totals I use the delta method, which approximates the variance from user-level means, variances and the covariance of numerator and denominator. Alternatives are a user-level bootstrap or a regression with cluster-robust errors by user. I decide upfront how to handle users with zero impressions, which are undefined for per-user ratios, and how to treat heavy tails, like bots with thousands of events.

I report both absolute and relative change with intervals, and validate the method with A/A tests or simulation: across many A/A splits, about 5% should be significant at alpha 0.05. A naive event-level t-test can easily report intervals far too narrow, say half the true width, which inflates false positives.

**Follow-up probe:** When do ratio of means and mean of individual ratios answer different product questions?

**Follow-up answer:** Ratio of totals weights by activity, so heavy users dominate; it answers overall impression-level efficiency. Mean of individual ratios weights users equally; it answers what a typical user experiences. If treatment affects heavy and light users differently, the two can even move in opposite directions.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B8-02 — Control false positives across variants, metrics, and interim looks.

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Separate one confirmatory primary outcome from guardrails and exploratory families, count the actual hypotheses and predeclare the stopping horizon.
- Choose Holm/Bonferroni, FDR, hierarchical testing, sample splitting or a sequential procedure from the error cost and discovery purpose.
- Report every comparison, adjusted and unadjusted effect intervals where useful, preserve power reasoning and confirm exploratory winners on new data.

**Model answer**

I control errors by separating confirmatory from exploratory questions and by planning the looks before launch. One primary metric drives the ship decision, guardrails like latency and complaints are tested for harm, and everything else is exploratory. Then I count hypotheses honestly: three variants against control on one primary metric is three comparisons, and checking daily for two weeks is fourteen looks.

The correction follows the cost of errors. For a small confirmatory family where a false positive is expensive, Holm controls family-wise error and is never less powerful than Bonferroni. For many exploratory metrics, Benjamini–Hochberg controls the false discovery rate. Hierarchical or gatekeeping tests protect the primary while still allowing secondaries. For peeking, I use group-sequential boundaries such as O'Brien–Fleming or always-valid sequential tests, so stopping early doesn't inflate alpha; sample splitting works for exploratory discovery.

Corrections cost power, so I size the test with the adjusted alpha. I report every comparison, not just the winners, with adjusted and unadjusted intervals where that helps readers. For example, if one of 20 exploratory metrics moves with p = 0.02, I treat it as a hypothesis and confirm it in a fresh test, not as a result.

**Follow-up probe:** Why does correcting metrics but ignoring repeated looks still leave the false-positive rate inflated?

**Follow-up answer:** Multiplicity corrections assume each test is evaluated once at the planned sample size. Peeking repeatedly and stopping when p dips below the threshold gives every metric many chances to cross by chance, so the real error rate can rise from 5% to 20% or more unless a sequential procedure is used.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B8-03 — Estimate an observational treatment effect with propensity weighting.

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Define ATE or ATT and a causal adjustment set of pre-treatment covariates; estimate propensity without using outcomes or post-treatment variables.
- Inspect overlap, extreme weights and standardized balance, trim or redefine the target population when positivity fails, and use stabilized weights with valid uncertainty.
- Run alternate specifications, negative/placebo and unmeasured-confounding sensitivity; state that measured balance cannot establish exchangeability.

**Model answer**

Propensity weighting works only if I've measured the confounders and the treated and untreated overlap, so most of my effort goes into checking those. First the estimand: ATE for everyone, or ATT for those actually treated, which changes the weights. The adjustment set comes from a causal argument and contains only pre-treatment covariates, and I fit the propensity model without outcomes or anything affected by treatment.

Then diagnostics. I plot propensity distributions by group; if many treated units have scores near 1, there are no comparable controls, so I trim or redefine the target population and say so. I look at the weight distribution and effective sample size, use stabilized weights, and check standardized mean differences, aiming for roughly below 0.1 after weighting. Uncertainty comes from robust standard errors or bootstrapping the whole pipeline, including the propensity fit.

Then I run alternative specifications, such as doubly robust estimation or different covariate sets, negative-control outcomes the treatment couldn't affect, and sensitivity analysis like an E-value. For example, if the effect is a 4-point gain and an unmeasured confounder would need a risk ratio of 2.5 with both treatment and outcome to erase it, I report that. Good measured balance can't prove there's no unmeasured confounding.

**Follow-up probe:** Why is high propensity-model classification accuracy often a warning rather than the goal?

**Follow-up answer:** Near-perfect classification means treated and untreated units barely overlap, so weights become extreme and the estimate rests on extrapolation. The goal is covariate balance, not prediction; high accuracy often signals positivity violations or the inclusion of instruments or post-treatment variables.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B8-04 — Choose between difference-in-differences and regression discontinuity.

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Use DiD when treated and comparison units plausibly share untreated trends; inspect multiple pre-periods, anticipation, composition, spillovers and staggered timing.
- Use RDD when treatment changes at a defensible cutoff; validate no precise manipulation, continuity, bandwidth and functional-form robustness, and local support.
- Match the estimand and external validity to the decision, cluster uncertainty appropriately, and triangulate with event/placebo/density/covariate checks.

**Model answer**

I choose by how treatment was assigned. If it switches at a defensible score cutoff, regression discontinuity is usually the stronger design locally; if a policy hit some groups at a point in time and comparable groups weren't affected, difference-in-differences fits.

For DiD, the key assumption is parallel untreated trends, so I examine several pre-periods, anticipation, composition changes, spillovers into controls and staggered timing, which needs modern estimators rather than plain two-way fixed effects. For RDD, units must not be able to precisely manipulate their score around the cutoff, so I run a density test, check that pre-treatment covariates are continuous at the threshold, and show results are robust to bandwidth and polynomial order, with enough observations near the cutoff.

Then I match the estimand to the decision. RDD gives the effect at the cutoff; DiD gives an average effect on the treated over that period. Uncertainty is clustered appropriately, at the policy level for DiD, with robust bias-corrected inference for RDD. I triangulate with event-study plots and placebo dates or cutoffs. For example, if a loan programme cuts off at a score of 650, RDD tells me the effect for applicants near 650, not what moving the threshold to 600 would do.

**Follow-up probe:** Why might a valid RDD effect not answer the policy question for units far from the threshold?

**Follow-up answer:** RDD identifies the effect only for units right at the cutoff. Effects may differ far from it, so if the policy question concerns widening eligibility or moving the threshold substantially, the RDD estimate needs extra assumptions or extrapolation to answer it.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B8-05 — Validate an uplift model used under a fixed treatment budget.

**Round:** Experimentation · **Depth:** Advanced

**Strong answer signals**

- Train on randomized or credibly identified data with overlap and honest sample splitting; distinguish conditional treatment effect from response propensity.
- Evaluate uplift/Qini or policy value out of sample at the actual treatment capacity against treat-all, treat-none and simple segment baselines.
- Quantify uncertainty and subgroup support, control discovery multiplicity, check fairness/guardrails and confirm the targeting policy prospectively.

**Model answer**

I validate it by the incremental value of the targeting policy at the real budget, not by predictive accuracy. The training data must come from randomized or credibly identified treatment with overlap, and I use honest sample splitting or cross-fitting so the same data doesn't both choose segments and estimate their effects. The target is the conditional treatment effect, the difference between treated and untreated outcomes, not the probability of responding.

Out of sample I build uplift or Qini curves and, most importantly, estimate the value of treating exactly the number we can afford. Say the budget covers 10% of customers: I compare incremental conversions from the model's top 10% against treat-all scaled to that budget, treat-none, a random 10% and a simple segment rule. If the model doesn't clearly beat the simple rule, I'd ship the rule.

I attach bootstrap intervals to policy value and check subgroup support, since effects on small segments are noisy and searching many segments invites false discoveries that need multiplicity control. I check guardrails like complaints and fairness across groups. The final proof is prospective: randomize within the selected group, or run model targeting against rule targeting in a live test.

**Follow-up probe:** How can an accurate response model select people who would convert without treatment?

**Follow-up answer:** A response model ranks people by how likely they are to convert, so its top is full of customers who would buy anyway. Treating them spends budget without adding conversions and can even annoy them; uplift targeting looks for persuadable customers whose behaviour actually changes.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

## Feature engineering and ML data validation

### SDS-B8-06 — Decide when to hand-engineer ratio, interaction and transformed numeric features instead of letting the model learn them.

**Round:** Data and features · **Depth:** Advanced

**Strong answer signals**

- Match model inductive bias—linear models need explicit transforms/interactions; trees ignore monotone transforms but approximate ratios/products poorly—to domain mechanisms such as rates, exposure and units.
- Guard near-zero denominators, skew and heavy tails with `log1p`, winsorizing or quantile/spline transforms fitted only on training folds; record units, lineage and serving cost.
- Measure incremental value by ablation under a deployment-aligned split with repeated folds, slices and calibration; drop features whose gain is within noise or that add training–serving skew risk.

**Model answer**

I hand-engineer a feature when it encodes a mechanism the model family can't easily learn from the data I have, and I keep it only if an ablation shows it earns its cost. A linear or logistic model needs explicit transforms like log income, splines or interaction terms, because it can only add effects. Gradient-boosted trees are unaffected by monotone transforms, so log-scaling does nothing for them, but they approximate ratios and products with many axis-aligned splits. Domain mechanisms point to the right candidates: claims per policy-year, spend per visit, debt over income.

Ratios need rules for near-zero denominators, for example a minimum exposure plus a missing flag, rather than producing infinities. Skewed inputs get `log1p`, winsorizing or quantile transforms, and every fitted parameter, such as clip limits, quantiles or spline knots, comes from the training fold only. I record units, lineage and whether the serving path can compute the feature identically.

Then I test: train with and without the feature group under time-based folds, and check calibration and key slices, not just PR-AUC. Say three ratios lift PR-AUC from 0.41 to 0.43 with a fold spread of about ±0.005; that's worth keeping. If the gain sits inside the noise, or it needs a new real-time join, I drop it, because every derived feature adds training–serving skew risk.

**Follow-up probe:** Why can a gradient-boosted tree still benefit from an explicit ratio feature when both raw inputs are available?

**Follow-up answer:** A tree splits on one variable at a time, so a boundary like debt/income > 0.4 is a diagonal it can only approximate with many small rectangles, which needs lots of data and trees. Supplying the ratio turns it into one split, improving sample efficiency, stability and generalization to unseen combinations.

**Revision links:** [Feature engineering and ML data validation]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### SDS-B8-07 — Compare target encoding, hashing, and learned embeddings for a category.

**Round:** Data and features · **Depth:** Advanced

**Strong answer signals**

- Compare cardinality, sample support, unseen/rare values, model family, sparsity, interpretability, drift, memory and serving latency.
- Make target encoding out-of-fold and time-safe with smoothing/global fallback; document hashing collisions and embedding data/regularization needs.
- Evaluate time/group holdouts, calibration and rare-category slices, version the mapping/model and prefer the simplest method with stable incremental value.

**Model answer**

I choose based on cardinality, support and the model family, and I prefer the simplest method that gives stable incremental value. Target encoding replaces each category with a smoothed outcome rate; it's compact and strong for tree models with thousands of levels, but needs labels and leaks if done naively. Hashing maps categories into a fixed number of buckets; it's cheap, handles unseen values and needs no labels, but collisions mix unrelated categories. Learned embeddings give each category a dense vector trained with the model; they capture similarity and suit neural models with plenty of data, but need regularization and rare-value handling, and add memory and serving latency.

The details decide whether they work. Target encoding must be out of fold and, for temporal data, use only labels before each row's time, with smoothing toward the global mean and a fallback for rare or new categories. For hashing I document the bucket count and measure the actual collision rate. Embeddings need an out-of-vocabulary token, minimum counts and regularization.

I evaluate on time or group holdouts, check calibration and rare-category slices, and version the mapping or embedding table with the model. For example, if target encoding is only 0.001 AUC better but adds a leakage-prone pipeline, I'd ship hashing.

**Follow-up probe:** Why can hashing generalize better than target encoding for rapidly changing categories?

**Follow-up answer:** Target encodings are label statistics per category, so when categories appear, vanish or change behaviour quickly, the statistics are stale or rest on tiny counts. Hashing needs no per-category label history: new categories get buckets immediately and the model learns shared patterns, so it degrades more gracefully.

**Revision links:** [Feature engineering and ML data validation]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### SDS-B8-08 — Handle missing data when MNAR is plausible.

**Round:** Data and features · **Depth:** Advanced

**Strong answer signals**

- Use the collection process and causal context to distinguish structural, censored, outage and behavior-dependent missingness; do not claim MNAR is testable from observed data alone.
- Compare explicit unknown/not-applicable states, indicators, model-based or multiple imputation and sensitivity scenarios fitted within training folds.
- Report how conclusions change under plausible unobserved values, validate by slice/time and monitor the missingness mechanism after operational changes.

**Model answer**

When missingness may depend on the unobserved value itself, I can't fix it from the data alone, so I reason about the mechanism and test how sensitive conclusions are. I start with the collection process: is the value structurally absent, like spouse income for single applicants; censored, like a lab value below the detection limit; missing because of an outage; or missing because of behaviour, like people with high debt skipping the question? Observed data can reject MCAR, but it can't distinguish MAR from MNAR.

Then I compare treatments, each fitted inside training folds. Explicit unknown or not-applicable categories work well when the reason is structural. Missingness indicators let a predictive model use informative missingness. Model-based or multiple imputation is fine under MAR. For MNAR I add sensitivity scenarios, for example delta adjustment: impute under MAR, then shift the imputed values by plausible amounts.

Say income is missing for 15% of applicants; I'd show how the estimate changes if missing incomes are 10%, 20% or 30% lower than imputed. If the conclusion flips within a plausible range, I report that plainly. I also validate by slice and time and monitor missing rates, because a form or process change can shift the mechanism overnight.

**Follow-up probe:** Why does adding a missingness indicator not remove MNAR bias automatically?

**Follow-up answer:** An indicator lets the model exploit missingness as a signal, but it doesn't recover the unobserved values or their relationship with the outcome. Estimates still depend on untestable assumptions about what's missing, and if the mechanism changes, the indicator's meaning changes too.

**Revision links:** [Feature engineering and ML data validation]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### SDS-B8-09 — Select features without leaking validation or overstating importance.

**Round:** Data and features · **Depth:** Advanced

**Strong answer signals**

- Place preprocessing, resampling and filter/wrapper/embedded selection inside each training fold under a deployment-aligned split.
- Compare regularization, domain removal and permutation/embedded importance across folds/time while treating correlated features and unstable rankings cautiously.
- Evaluate held-out quality, calibration, latency, privacy and selection stability; keep the test set untouched and avoid causal claims from predictive importance.

**Model answer**

Feature selection is part of model fitting, so it lives inside the cross-validation loop under a split that mirrors deployment. Imputation, scaling, resampling and filter, wrapper or embedded selection all happen on each training fold only; the validation fold just scores the result. For temporal data that means a time-based split, and the final test set stays untouched until the very end.

To choose features I compare domain removal of unavailable or leaky inputs, regularization paths, and permutation or embedded importance, but I look at stability across folds and time rather than trusting one ranking. Correlated features are the trap: two near-identical features share importance unpredictably, and dropping one barely matters because the other compensates. So I group correlated features and evaluate groups, using grouped permutation or drop-group ablation.

Then I evaluate held-out quality, calibration, latency and privacy, since removing a sensitive or expensive feature may be worth a small loss. For example, if 40 features selected in 9 of 10 folds match the full 250-feature model within 0.003 AUC, I'd ship the smaller set. And I'm explicit that importance is predictive, not causal: it doesn't tell us what to change to move the outcome.

**Follow-up probe:** Why can permutation importance divide signal unpredictably among correlated features?

**Follow-up answer:** When features are correlated, permuting one leaves its information available through its partner, so each can look unimportant while the pair matters. Permutation also creates unrealistic feature combinations off the data distribution, so the scores depend on which feature the model happened to split on.

**Revision links:** [Feature engineering and ML data validation]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### SDS-B8-10 — Design validation gates for noisy, delayed labels.

**Round:** Data and features · **Depth:** Advanced

**Strong answer signals**

- Record definition, source, horizon, maturation, censoring, revision, adjudication and policy dependence; separate unlabeled from negative examples.
- Measure prevalence and agreement by time/source/slice, audit a random sample, preserve a gold set and prevent weak/model-assisted labels from contaminating evaluation.
- Version label logic, delay training/evaluation until maturity where needed, run correction/backfill reproducibly and quantify model sensitivity to plausible noise.

**Model answer**

I design label gates around the label's lifecycle, not just its values. For each label I record its definition, source, horizon, how long it takes to mature, censoring, revisions such as chargebacks, who adjudicates disputes, and whether it depends on past policy, for example only investigated cases ever become confirmed fraud. Unlabeled is not negative, so I keep it as a separate state.

Then I gate on measurable quality. I track prevalence and annotator agreement by time, source and slice, so a sudden prevalence jump after a vendor change fails the gate. I audit a random sample against expert review, maintain an adjudicated gold set, and keep weak or model-assisted labels out of evaluation so a model never grades itself.

Label logic is versioned like code. Training and evaluation wait until labels mature, say 60 days for chargebacks, or use censoring-aware methods. Corrections and backfills run reproducibly so I can rebuild any past training set. Finally I quantify sensitivity: retrain with simulated noise, say flipping 5% of labels, and see how metrics and decisions move. The trade-off is freshness, because waiting for maturity makes both the model and its evaluation older.

**Follow-up probe:** How would you evaluate a model when recent negatives have not had time to become positives?

**Follow-up answer:** I'd evaluate only cohorts whose label window has matured, or use censoring-aware survival metrics. For recent data I track leading proxies and compare against historical maturation curves, for example the expected share of positives observed by day 7, rather than treating immature negatives as true negatives.

**Revision links:** [Feature engineering and ML data validation]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

## Time series and forecasting

### SDS-B8-11 — Choose among ETS, ARIMA/SARIMAX, and a lagged-feature model.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Start from trend/seasonality, autocorrelation, stationarity/differencing, exogenous availability, nonlinearities, history length, series count and decision horizon.
- Keep seasonal-naive baseline; use ETS for evolving components, ARIMA/SARIMAX for autocorrelation/exogenous structure, and boosting for nonlinear lag/covariate interactions.
- Compare through identical rolling origins by horizon/series, inspect residuals and intervals, and choose from accuracy, stability, interpretability and operations.

**Model answer**

I choose from the data's structure and the decision horizon, and I always keep a seasonal-naive baseline. ETS suits series whose level, trend and seasonality evolve smoothly, especially with modest history; it's robust and fast. ARIMA or SARIMAX fits when autocorrelation remains after differencing for trend or seasonality, and when exogenous variables like price or promotions will actually be known at forecast time. A lagged-feature model with gradient boosting shines with many related series and nonlinear interactions among lags, calendar and covariates, but it needs a global training setup and careful multi-step handling.

So I look at trend and seasonality, autocorrelation plots, stationarity, history length, the number of series and the horizon. For a single monthly series with five years of history, ETS or SARIMA is usually enough; for 10,000 SKUs with promotions, a global boosted model often wins.

Comparison uses identical rolling origins, scored by horizon and by series. I inspect residuals and interval coverage, not just point accuracy. Then I choose on accuracy, stability across origins, interpretability and operational cost, including retraining and covariate availability. The main risk is backtesting with exogenous values that won't be known in production.

**Follow-up probe:** What residual pattern suggests the selected model has left predictable temporal structure?

**Follow-up answer:** Significant residual autocorrelation at particular lags, such as spikes at lag 7 or 12, or a Ljung–Box test rejecting white noise, shows leftover structure. Residuals that trend over time, vary by season or correlate with covariates also indicate missed seasonality or effects.

**Revision links:** [Time series and forecasting]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }})

### SDS-B8-12 — Design a rolling-origin backtest without tuning on the future.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Define forecast origins, horizons, train window, gap, update cadence and matured targets to reproduce the intended production cycle.
- Fit every transform/model per origin, use only covariates available then, reserve later origins for final selection and compare naive/seasonal baselines.
- Report distributions by horizon, series and regime with uncertainty and compute cost; avoid choosing folds or hyperparameters after inspecting final-period outcomes.

**Model answer**

A rolling-origin backtest should replay the production forecasting cycle, with every choice made only from data available at each origin. I define the forecast origins, say every Monday for a year; the horizons, such as one to eight weeks; the training window, expanding or sliding; any gap between data cutoff and origin; the refit cadence; and I use only targets that would have matured by then.

At each origin I fit every transform and the model from scratch on prior data, and use only covariates that were actually available then, such as the planned price rather than the realised price. I split origins into an earlier tuning block and later origins reserved for the final model choice, and always compare against naive and seasonal-naive baselines.

I report error distributions by horizon, series and regime, for instance promotion versus normal weeks, with uncertainty across origins, and I record compute cost, because refitting at every origin can be expensive. The discipline is never choosing folds, windows or hyperparameters after looking at final-period outcomes. If I tune on all origins and report those same numbers, the estimate is optimistic and production error will be worse.

**Follow-up probe:** When should a gap exist between training cutoff and forecast origin?

**Follow-up answer:** Add a gap when production data arrives late, for example data through Friday only available on Monday, or when targets need time to finalise. The gap reproduces that latency so the backtest never uses recent observations the real system wouldn't have.

**Revision links:** [Time series and forecasting]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }})

### SDS-B8-13 — Select forecasting metrics for intermittent and differently scaled series.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Explain MAE/RMSE trade-offs, MAPE failure near zero, WAPE aggregation effects and MASE scaling by a naive error; define zero/undefined handling.
- Report per-series/horizon distributions and business-weighted aggregates, bias and service/stockout costs rather than one overall number.
- Add intermittent-demand diagnostics and benchmark against seasonal-naive or Croston-family baselines where appropriate.

**Model answer**

I'd use a scale-free metric to compare across series, a business-weighted one for the headline, and intermittent-demand diagnostics, rather than one number. MAE targets the median and is robust; RMSE targets the mean and punishes large misses. MAPE breaks near zero because dividing by tiny actuals explodes, and it's undefined at zero, which is common here. WAPE, total absolute error over total actuals, handles zeros but is dominated by high-volume series. MASE scales each series' error by its in-sample naive or seasonal-naive error, so it's comparable across scales; I define what happens if that naive error is zero.

I report distributions per series and horizon plus a business-weighted aggregate, for instance by margin or criticality, and bias, because persistent under-forecasting causes stockouts while over-forecasting ties up inventory. Where possible I translate errors into service level or stockout cost.

For intermittent series I add diagnostics such as bias in cumulative demand and how well the timing of non-zero demand is captured, and benchmark against seasonal-naive and Croston-family methods like SBA. For example, a forecast of zero everywhere can look good on MAE for a series that's 90% zeros, which is exactly why I also check bias and service.

**Follow-up probe:** How can WAPE be dominated by high-volume series and hide failure on low-volume critical items?

**Follow-up answer:** WAPE sums absolute errors across series and divides by total volume, so a few high-volume items dominate both parts. A 100% error on a low-volume critical spare part barely moves the total, so I also report per-segment or criticality-weighted metrics.

**Revision links:** [Time series and forecasting]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }})

### SDS-B8-14 — Evaluate quantile and interval forecasts.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Use pinball loss for quantiles and coverage plus sharpness for intervals by horizon, series and regime; check quantile crossing and conditional miscalibration.
- Compare empirical coverage with nominal levels using rolling origins and enough events, while relating chosen quantiles to asymmetric decision costs.
- Calibrate or conformalize only under stated exchangeability/stability assumptions and monitor coverage after shift rather than claiming universal guarantees.

**Model answer**

For quantiles I use pinball loss; for intervals, coverage and width together, broken down by horizon, series and regime. Pinball loss rewards both calibration and sharpness for each quantile. For intervals I check that a 90% interval actually contains about 90% of outcomes, and how wide it is, because a very wide interval is easy to get right. I also check quantile crossing, where the 0.9 quantile falls below the 0.5, and conditional miscalibration: coverage might be 90% overall but 70% in peak season.

Coverage estimates need rolling origins and enough events; with 50 forecasts, a 90% coverage estimate has a standard error of about 4 points, so I don't overreact to small gaps. The quantile I use should reflect decision costs: if a stockout costs four times as much as a unit of excess stock, the critical ratio is 4/(4 + 1) = 0.8, so the 0.8 quantile is the right order level.

If calibration is off, I can recalibrate or use conformal prediction, but those guarantees rest on exchangeability, which time series under drift violate. So I state the assumptions, prefer rolling or adaptive conformal methods, and monitor coverage after shifts rather than claiming universal guarantees.

**Follow-up probe:** Why can a very wide 90% interval have correct coverage but little decision value?

**Follow-up answer:** Coverage only checks containment. A very wide interval hits 90% easily but is useless for action, like an inventory range from zero to ten thousand units. Decision value also needs sharpness, so I compare width or interval score at matched coverage.

**Revision links:** [Time series and forecasting]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }})

### SDS-B8-15 — Model intermittent demand within a product hierarchy.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Separate occurrence and positive size, inspect zero runs, censoring/stockouts, aggregation level, lead time and seasonal effects; retain intermittent baselines.
- Compare Croston-style, count/probability, global or aggregate-first approaches through rolling-origin cost and calibration, not ordinary random splits.
- Reconcile hierarchy deliberately, quantify uncertainty, pool information where support is weak and evaluate inventory/service impact at each decision level.

**Model answer**

I'd separate whether demand occurs from how large it is, and handle the hierarchy deliberately. First I examine the data: runs of zeros, whether zeros are true no-demand or stockouts, which aggregation level carries enough signal, lead time and seasonality. Intermittent baselines like Croston or SBA are always included.

Then I compare approaches using rolling-origin evaluation on cost and calibration, never random splits. Options include Croston-style methods, which forecast size and interval separately; count or probability models like negative binomial or zero-inflated forms that give full distributions; global models across many SKUs; and forecasting at a higher level, such as category per week, then disaggregating. Sparse SKUs usually benefit from pooling information through global or hierarchical models.

Reconciliation is a deliberate choice: bottom-up, top-down or an optimal method like MinT, chosen by where accuracy matters and where decisions are made. I quantify uncertainty because inventory decisions depend on quantiles, not means. Then I evaluate impact at each decision level, for example store-SKU service level for replenishment and category totals for purchasing. A model with slightly worse SKU-level MAE but a better fill rate at the same inventory is the better choice.

**Follow-up probe:** How can stockouts make observed zero demand an invalid target?

**Follow-up answer:** When an item is out of stock, recorded sales are zero or truncated even though customers wanted it. Training on those as true zero demand biases forecasts down and causes more stockouts, so I'd flag them as censored or estimate availability-adjusted demand.

**Revision links:** [Time series and forecasting]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }})

## Recommendation, search, and ranking

### SDS-B8-16 — Explain matrix factorization for implicit feedback.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Factor user–item interactions into latent vectors, distinguish explicit ratings from implicit confidence/preference and explain regularization and cold-start limits.
- Use weighted implicit objectives or pairwise ranking with carefully sampled negatives, recognizing unobserved does not mean disliked.
- Evaluate with time/user-aware ranking metrics and coverage/long-tail slices against popularity/co-visitation baselines, then require online causal evidence.

**Model answer**

Matrix factorization represents each user and item as a low-dimensional vector so that their dot product predicts preference. With explicit ratings we fit the observed ratings directly. With implicit feedback, clicks, plays or purchases, we only see positive signals of varying strength, and missing entries mean unknown, not dislike. Regularization on the factors controls overfitting, and cold start is a real limit: new users or items have no vectors until they interact or we add side features.

The standard approaches are weighted matrix factorization, where every user–item pair gets a binary preference with confidence growing with interaction count, like 1 + α·count, solved with alternating least squares; or pairwise ranking such as BPR, which learns that observed items should rank above sampled unobserved ones. Negative sampling matters: random negatives are too easy, popularity-based ones can over-penalize popular items, and some sampled negatives are items the user would like but never saw.

I evaluate with a time-based or leave-latest-out split per user, using Recall@K and NDCG, plus catalogue coverage and long-tail slices, against popularity and co-visitation baselines. Say the model beats popularity on Recall@20 by 15%; that's promising, but the launch decision needs an online experiment, because offline metrics reflect past exposure.

**Follow-up probe:** How does confidence weighting change the interpretation of repeated implicit actions?

**Follow-up answer:** Repeated actions raise confidence that a preference exists rather than raising a predicted rating. The model works harder to fit pairs with many interactions, while zero-count pairs still count as weak, low-confidence negatives.

**Revision links:** [Recommendation, search, and ranking]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }})

### SDS-B8-17 — Design and evaluate a two-tower retrieval model.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Encode query/user and item independently for ANN serving, define positives/exposure, negative sampling, similarity/normalization, temperature and feature availability.
- Prevent false or biased in-batch negatives, evaluate full/representative-corpus Recall@K and coverage by popularity/segment, and separate embedding quality from ANN recall.
- Compare simple retrieval sources, handle cold start and refresh/version embeddings consistently with the index and downstream ranker.

**Model answer**

A two-tower model encodes the user or query and the item independently, so item vectors can be precomputed and served from an ANN index. The key design choices are what counts as a positive, ideally an exposure followed by engagement; which features each tower can actually access at request time; the similarity, typically dot product on normalized vectors with a temperature; and negative sampling.

In-batch negatives are efficient but biased: popular items show up as negatives too often, so I apply a log-frequency sampling correction, and some are false negatives the user would have liked. Mixing in random corpus negatives helps. Evaluation has to use the full or a representative corpus: Recall@K on future held-out positives, coverage, and results by item popularity and user segment. I measure embedding quality with exact search separately from ANN recall, so I know which layer fails.

I compare against simple sources like popularity and co-visitation, and measure incremental recall when added to existing retrieval. Cold-start items need content features in the item tower. Versioning matters: if user embeddings update while the index holds old item embeddings, scores become meaningless, so the towers, index and downstream ranker are refreshed and rolled back together.

**Follow-up probe:** Why can excellent sampled-softmax training loss coexist with poor full-corpus recall?

**Follow-up answer:** Sampled softmax contrasts each positive against a small, often easy or popularity-skewed set of negatives, so the model can separate those without ranking correctly among millions of items. Hard negatives in the full corpus, uncorrected sampling bias and ANN errors all surface only in full-corpus recall.

**Revision links:** [Recommendation, search, and ranking]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }})

### SDS-B8-18 — Calculate and interpret NDCG for a ranked list.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Define graded relevance, discounted cumulative gain, ideal DCG and NDCG@K; show that rank discounts reward placing high-relevance items early.
- Explain dependence on label/candidate construction, ties, unjudged items and per-query averaging; compare with MRR, MAP, Recall@K and product objectives.
- Report slices, confidence and retrieval recall plus diversity/coverage, and avoid assuming offline NDCG improvement causes business lift.

**Model answer**

NDCG measures how well a ranking puts highly relevant items near the top, normalized against the best possible ordering. DCG@K sums each item's gain divided by a log discount of its position: the gain is often 2^rel − 1 and the discount is log₂(position + 1). The ideal DCG is the DCG of the same judged items sorted perfectly, and NDCG@K = DCG@K / IDCG@K, which lies between 0 and 1.

A worked example at K = 3 with relevances 3, 0, 2 in rank order: DCG = 7/1 + 0/1.585 + 3/2 = 8.5. The ideal order 3, 2, 0 gives 7 + 3/1.585 + 0 ≈ 8.89, so NDCG ≈ 0.956. Moving the relevance-2 item from rank 3 to rank 2 would make it perfect.

Interpreting it needs care. NDCG depends on how labels and candidates were built, how ties are broken and whether unjudged items count as zero, and it's averaged per query, so queries with no relevant items must be handled consistently. MRR focuses on the first relevant result, MAP on binary relevance through the list, Recall@K on coverage. I report slices with confidence intervals, check retrieval recall and diversity, and treat an offline NDCG gain as a hypothesis for an online test, not proof of business lift.

**Follow-up probe:** When would MRR be more aligned than NDCG?

**Follow-up answer:** MRR fits when users need just one correct answer, as in navigational or known-item search, so only the rank of the first relevant hit matters. NDCG is better when users consume several results with graded relevance.

**Revision links:** [Recommendation, search, and ranking]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }})

### SDS-B8-19 — Use inverse propensity scoring for counterfactual ranking evaluation.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Require logged action/exposure under a known stochastic policy with propensities, consistency, overlap and a reward aligned to the target policy.
- Weight observed rewards by target over logging propensity, inspect support/extreme weights and use clipping, self-normalization or doubly robust methods with bias–variance disclosure.
- Validate on simulations/held-out policies and still use online experiments because unlogged confounding, bad propensities and feedback loops can invalidate estimates.

**Model answer**

IPS lets me estimate how a new ranking policy would have performed using logs from the old one, provided the old policy was stochastic and logged its probabilities. The requirements are logged actions with real exposures, the propensity the logging policy gave each action, overlap so the target policy only chooses actions the logger sometimes chose, and a reward that reflects what the target policy should optimize.

The estimator reweights each logged reward by the target policy's probability divided by the logging probability, then averages. It's unbiased under those assumptions but can have huge variance when propensities are small. So I inspect the weight distribution and effective sample size, and use clipping, which adds bias, self-normalized IPS, or doubly robust estimation, which combines a reward model with an IPS correction. For rankings I use position-based or item-level assumptions to keep weights manageable, and I disclose the bias–variance choice.

I validate on simulations and on policies we later tested online. For example, if IPS predicted +2% clicks for last quarter's launch and the A/B test measured +1.8%, that builds trust. But launch decisions still need online experiments, because unlogged confounding, wrong propensities and feedback loops can invalidate offline estimates.

**Follow-up probe:** What happens when the target policy recommends items the logging policy almost never exposed?

**Follow-up answer:** Those actions have tiny or zero logging propensities, so weights explode or support is missing entirely. Estimates become extremely high-variance or biased, and clipping can hide the problem; I'd report effective sample size, restrict evaluation to supported actions, or collect new randomized data.

**Revision links:** [Recommendation, search, and ranking]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }})

### SDS-B8-20 — Design exploration that learns without overwhelming user experience.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Define context, eligible actions, reward horizon, safety constraints, delayed feedback and nonstationarity; compare epsilon-greedy, UCB, Thompson or contextual policies.
- Bound exploration by traffic, user/item risk and cost, log propensities and policy versions, and keep deterministic safe fallback plus kill switch.
- Evaluate regret, coverage, reward, concentration and long-term outcomes with off-policy diagnostics and randomized holdouts; monitor feedback-loop and fairness effects.

**Model answer**

I'd design exploration as a bounded, logged policy with a safe default and explicit limits. First I define the context, eligible actions, the reward and its horizon, safety constraints like never showing unsafe or out-of-stock items, delayed feedback and how fast preferences change. Then I compare approaches: epsilon-greedy is simple with clean propensities, UCB explores where uncertainty is high, Thompson sampling usually balances well and copes with delayed rewards, and contextual bandits personalize.

Limits matter more than the algorithm. I cap exploration traffic, say 5% of impressions, restrict it to lower-risk slots or users, and exclude high-cost actions. Every decision logs its propensity and policy version so we can evaluate offline later. There's always a deterministic fallback and a kill switch if guardrails like complaint rate cross a threshold.

Evaluation covers regret against the best fixed policy, reward, catalogue coverage, concentration on a few items, and long-term outcomes like retention, not just clicks. I use off-policy diagnostics plus a randomized holdout that never sees the bandit to measure overall impact. I also monitor feedback loops and fairness, for example whether new creators ever get exposure. The trade-off is learning speed versus short-term user experience.

**Follow-up probe:** Why can a short-term click reward make a bandit converge to a harmful policy?

**Follow-up answer:** Clicks reward attention, not satisfaction, so the bandit can favour clickbait or sensational items that lift immediate clicks while eroding trust and retention. Because it only optimizes what it observes, it converges confidently on that harmful policy; long-term or guardrail-weighted rewards counter it.

**Revision links:** [Recommendation, search, and ranking]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }})

## Linear algebra, calculus, and optimization

### SDS-B9-01 — Diagnose a nearly singular least-squares problem using rank, singular values, and conditioning.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Use the SVD to expose numerical rank and the ratio of largest to smallest retained singular value; relate small singular directions to coefficient sensitivity and collinearity.
- Avoid explicit inversion of the normal equations, compare QR/SVD solutions and justified regularization or truncation, and standardize features when scale drives conditioning.
- Evaluate predictive stability under perturbation and resampling, not coefficient magnitude alone, and report which directions are unsupported by the data.

**Model answer**

I'd start with an SVD of the design matrix, because the singular values tell me directly how close to rank-deficient it is. If the largest singular value is, say, 10⁴ and the smallest is 10⁻³, the condition number is 10⁷, so a tiny change in y or X can swing the coefficients along the weakest direction enormously while barely changing the fit. I set a numerical-rank cutoff relative to machine precision and the noise level, and I read the small right singular vectors as the specific feature combinations that are collinear, for example two price columns that almost always move together.

Before trusting anything, I standardize features, because unit choices alone can create bad conditioning. Then I solve with QR or the SVD rather than inverting XᵀX. If the weak directions reflect real collinearity, I truncate them, use ridge with a penalty chosen by cross-validation, or redesign the features, and I'm explicit that this trades a little bias for much less variance.

To verify, I perturb the inputs slightly and bootstrap the fit: predictions should stay stable even if individual coefficients wobble, so I judge stability on predictions, not coefficient size. My write-up names which feature combinations the data cannot identify, so nobody interprets those coefficients as effects.

**Follow-up probe:** Why does forming XᵀX make the condition number problem worse?

**Follow-up answer:** The condition number of XᵀX is the square of X's, because its eigenvalues are the squared singular values. A problem with condition number 10⁶ becomes 10¹², so in double precision you can lose about 12 of roughly 16 significant digits before solving anything. QR and SVD work on X directly and avoid that.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### SDS-B9-02 — Derive PCA from both covariance eigenvectors and the SVD, then choose the retained dimension.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Center X, show that the right singular vectors of X = UΣVᵀ are eigenvectors of XᵀX, and connect Σ²/(n − 1) to explained variance.
- State how scaling, rank, repeated eigenvalues and sign indeterminacy affect interpretation; fit every transform on training data only.
- Choose dimension using reconstruction error, retained variance, stability and downstream utility on held-out data rather than a universal variance threshold.

**Model answer**

PCA finds orthogonal directions of maximum variance, and I can derive it two equivalent ways once I've centered the n-by-p data matrix X. The covariance route: the sample covariance is C = XᵀX/(n − 1), and maximizing the variance of Xw subject to ‖w‖ = 1 gives Cw = λw, so the components are eigenvectors and each eigenvalue is the variance along that direction. The SVD route: write X = UΣVᵀ. Then XᵀX = VΣ²Vᵀ, so the right singular vectors V are exactly those eigenvectors, the eigenvalues are σᵢ²/(n − 1), and the scores are UΣ. In practice I use the SVD because it never forms XᵀX and is numerically more stable.

A few cautions for interpretation. Scaling matters, since a variable in large units dominates unless I standardize. Signs are arbitrary, repeated eigenvalues mean only the subspace is defined rather than individual axes, and the rank is at most min(n − 1, p). I fit the centering, scaling and rotation on training data only.

For the dimension, I don't just take 95% variance. I look at held-out reconstruction error, component stability across bootstrap samples and, most importantly, downstream performance. For example, if 20 components keep 90% of variance but a model on 8 matches it on validation, I'd take 8 and confirm that holds across folds.

**Follow-up probe:** What changes when PCA is performed on a correlation matrix instead of a covariance matrix?

**Follow-up answer:** It's equivalent to standardizing every variable to unit variance first. Large-unit variables stop dominating, so the components and explained-variance shares change, and total variance becomes p. That's right when units are arbitrary, but it also gives noisy low-variance features equal weight.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### SDS-B9-03 — Validate a backpropagation derivation for a custom composite loss.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Write the computation graph with shapes, apply the chain rule using vector-Jacobian products, and identify reduction factors, broadcasting and parameter-sharing contributions.
- Compare analytic/autodiff gradients with central finite differences and random directional derivatives in double precision away from kinks or saturation.
- Investigate absolute and relative error by parameter, then test non-finite, extreme and batch-size cases instead of accepting one scalar check.

**Model answer**

I'd validate it in two layers: get the derivation right on paper with explicit shapes, then check it numerically against finite differences. On paper I draw the computation graph node by node with every tensor's shape, then apply the chain rule as vector-Jacobian products flowing backward. The usual bugs live in three places: a mean reduction that should divide by the batch size, broadcasting that needs a sum over the broadcast axis in the backward pass, and shared parameters, where the gradients from every use must be added.

Numerically, I compare the analytic or autodiff gradient with a central difference, (f(θ + εv) − f(θ − εv))/(2ε), in float64 with ε around 10⁻⁶. Rather than a full Jacobian, I check directional derivatives along several random directions v, plus per-parameter blocks. I pick test points away from kinks such as ReLU at zero or clipped losses, and away from saturated sigmoids, because finite differences are unreliable there.

I look at absolute and relative error per parameter group, treating anything much above 10⁻⁶ in double precision as suspicious, rather than one aggregated number that can hide a single wrong block. Then I test edge cases: batch size 1 versus 64, extreme logits, and inputs that could produce NaN or infinity, varying points and seeds.

**Follow-up probe:** Why is a directional-derivative check often cheaper than constructing a full numerical Jacobian?

**Follow-up answer:** A full numerical Jacobian needs two function evaluations per parameter, which is millions for a real model. A directional check needs two evaluations per random direction and compares against a single dot product, ∇f·v, from the analytic gradient, so a handful of directions catches most errors cheaply.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### SDS-B9-04 — Explain what the Hessian reveals about convexity, curvature, and optimization difficulty.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Relate positive semidefiniteness to local convexity, eigenvalues to curvature directions, and zero/negative directions to flats or saddles while distinguishing local from global conclusions.
- Connect poor conditioning to elongated contours and slow first-order progress, and explain damping, preconditioning and Hessian-vector approximations.
- Note the compute/memory and stochastic-noise limits of full second-order methods in large models and validate claims with trajectories rather than theory alone.

**Model answer**

The Hessian is the matrix of second derivatives, and its eigenvalues tell me the curvature along each direction around a point. If it's positive semidefinite everywhere on a convex domain, the function is convex; if it's positive definite at a stationary point, that point is a strict local minimum. Negative eigenvalues mean descent directions, so a saddle or maximum, and zero eigenvalues mean flat directions where the data don't pin the parameters down. I'm careful that the Hessian at one point only gives local information; global claims need it to hold everywhere.

The ratio of the largest to smallest positive eigenvalue, the condition number, drives optimization difficulty. Contours become long narrow valleys, so gradient descent needs a step small enough for the steepest direction and then crawls along the shallow one. For example, with a condition number of 1,000, plain gradient descent on a quadratic can need on the order of a thousand iterations. Remedies include preconditioning, momentum, damped Newton or quasi-Newton steps, and Hessian-vector products that avoid forming the matrix.

The catch for large models is cost: a full Hessian is p by p, impossible at millions of parameters, and minibatch noise makes curvature estimates unreliable. So I back any claim with evidence from the actual training trajectory, such as loss curves and top-eigenvalue estimates, not theory alone.

**Follow-up probe:** Can a stationary point with an indefinite Hessian be a local minimum?

**Follow-up answer:** No. An indefinite Hessian has at least one negative eigenvalue, so a small step along that eigenvector lowers the function, violating the second-order necessary condition for a minimum; it's a saddle point. The ambiguous case is a positive semidefinite Hessian with zero eigenvalues, where higher-order terms decide.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### SDS-B9-05 — Solve a budget-constrained allocation problem with Lagrange multipliers and KKT conditions, then interpret the multipliers.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Form the Lagrangian and state stationarity, primal/dual feasibility and complementary slackness, checking concavity/convexity and a constraint qualification so KKT is sufficient, not only necessary.
- Interpret each multiplier as the shadow price of relaxing its constraint, derive equal marginal returns across funded options, and explain zero allocations through active bound multipliers.
- Validate with a numerical solver and budget perturbation, propagate uncertainty in estimated response curves, and flag non-concave or extrapolated regions where multipliers mislead.

**Model answer**

I'd write it as maximizing expected return Σ fᵢ(xᵢ) across channels, subject to Σ xᵢ ≤ B and every xᵢ ≥ 0, and form the Lagrangian L = Σ fᵢ(xᵢ) − λ(Σ xᵢ − B) + Σ μᵢxᵢ. The KKT conditions are stationarity, fᵢ′(xᵢ) − λ + μᵢ = 0; primal feasibility; dual feasibility, λ and μᵢ ≥ 0; and complementary slackness, so a multiplier is positive only when its constraint binds. Because each fᵢ is concave and the constraints are linear, which satisfies the constraint qualification, KKT is necessary and sufficient, so a KKT point is the global optimum.

The economics fall straight out. Every funded channel has the same marginal return, fᵢ′(xᵢ) = λ, and any channel whose marginal return at zero is below λ gets nothing, with a positive μᵢ. λ is the shadow price: for example, if λ = 1.3, one more dollar of budget is worth about 1.30 of return, which tells finance whether raising the budget pays.

I'd verify with a numerical solver and by perturbing B, checking that the change in optimal value matches λ. The main risk is that response curves are estimates: if a curve is extrapolated beyond observed spend or isn't really concave, the multipliers are confidently wrong, so I'd bootstrap the curves and cap spend at observed ranges.

**Follow-up probe:** What does a zero multiplier on a constraint tell you at the optimum?

**Follow-up answer:** It usually means the constraint is slack: the optimum sits strictly inside it, so relaxing it slightly wouldn't change the objective. For a budget, λ = 0 means money is left unspent: funded channels have fᵢ′ = 0, so extra budget adds nothing. Occasionally a binding constraint has a zero multiplier, a degenerate case worth checking.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

## Unsupervised learning and dimensionality reduction

### SDS-B9-06 — Evaluate a clustering solution when silhouette and downstream business results disagree.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Explain that silhouette measures cohesion/separation under the chosen geometry, not semantic truth or intervention value, and can favor compact convex structure.
- Check stability across seeds/resamples/time, alternative distances and cluster counts plus size/coverage and any external labels, then evaluate the actual downstream action.
- Prefer the solution that is stable, interpretable and useful under uncertainty—or reject clustering—rather than optimizing one internal metric.

**Model answer**

I'd treat the disagreement as information: silhouette describes geometry, the business results describe usefulness, and those are different questions. Silhouette compares each point's average distance to its own cluster with the nearest other cluster, so it rewards compact, well-separated, roughly convex groups under whatever distance I chose. It says nothing about semantic meaning or whether segments respond differently to an action.

So first I check whether either signal is trustworthy. I rerun across seeds, bootstrap samples and time windows, try a couple of distance choices and cluster counts, and look at cluster sizes and coverage, because one giant cluster plus slivers can score well and be useless. If I have external labels, like known customer types, I check agreement. Then I evaluate the real downstream action. For example, k = 4 might have silhouette 0.55 versus 0.35 for k = 6, but if the six-segment campaign lifts conversion by 3 points in a holdout and the four-segment one doesn't, the business test is stronger evidence, provided it's stable.

I'd choose the solution that is stable, interpretable and useful under uncertainty, or conclude that clustering isn't adding value and a direct predictive or uplift model would do better. The risk is cherry-picking whichever metric agrees with expectations, so I'd fix the comparison in advance.

**Follow-up probe:** Why can a high-dimensional distance concentration make silhouette differences hard to interpret?

**Follow-up answer:** In high dimensions, distances concentrate: a point's nearest and farthest neighbors end up almost equally far away. Silhouette is built from differences between average distances, so those differences shrink and become dominated by noise, making small silhouette gaps between solutions unreliable unless you reduce dimension or choose a better-suited metric.

**Revision links:** [Unsupervised learning and dimensionality reduction]({{ '/interview-prep/cheat-sheets/unsupervised-learning-dimensionality-reduction/' | relative_url }})

### SDS-B9-07 — Derive the EM updates for a Gaussian mixture and diagnose component collapse.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Describe the E-step responsibilities from Bayes' rule and the M-step weighted updates for mixture weights, means and covariances as coordinate ascent on a likelihood lower bound.
- Identify local optima, label switching and singular covariance as key failure modes; use multiple starts, covariance constraints/regularization and minimum component support.
- Compare held-out likelihood, BIC/AIC cautiously, stability and downstream utility, and retain soft responsibilities when hard labels discard meaningful uncertainty.

**Model answer**

EM for a Gaussian mixture alternates soft assignment with weighted re-estimation. In the E-step I compute each point's responsibility for each component by Bayes' rule: rᵢₖ = πₖ N(xᵢ | μₖ, Σₖ) divided by the same quantity summed over components. In the M-step, with Nₖ = Σᵢ rᵢₖ, I set πₖ = Nₖ/n, μₖ = Σᵢ rᵢₖxᵢ/Nₖ, and Σₖ as the responsibility-weighted covariance around μₖ. Formally it's coordinate ascent on a lower bound of the log-likelihood, so the likelihood never decreases.

Component collapse is the main failure. If a component shrinks onto one point, its covariance becomes singular and the likelihood heads to infinity, a degenerate solution rather than a good fit. For example, a component ending with Nₖ around 1.2 and a near-zero determinant has collapsed. I prevent it with a small ridge on each covariance, constrained covariance types such as diagonal or tied, a minimum component support, and several initializations, like k-means++ starts, because EM also lands in local optima. Label switching means I align components before comparing runs.

To choose and validate, I compare held-out log-likelihood and BIC, treating BIC as a guide rather than a verdict, check stability across starts, and judge downstream usefulness. I keep the soft responsibilities when points genuinely sit between components, because hard labels throw that uncertainty away.

**Follow-up probe:** Why is monotonic training likelihood not proof that EM found a useful or global solution?

**Follow-up answer:** EM only guarantees that each iteration doesn't decrease the likelihood, so it reaches a stationary point that depends on initialization, often a local optimum. Higher likelihood also isn't usefulness: a collapsing component can push likelihood toward infinity and extra components overfit. You still need multiple starts, held-out likelihood and downstream checks.

**Revision links:** [Unsupervised learning and dimensionality reduction]({{ '/interview-prep/cheat-sheets/unsupervised-learning-dimensionality-reduction/' | relative_url }})

### SDS-B9-08 — Compare hierarchical clustering, DBSCAN/HDBSCAN, and spectral clustering for non-convex structure.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Relate hierarchical results to distance/linkage and dendrogram cuts, density methods to neighborhood scale/minimum support and noise, and spectral methods to graph affinity/eigenstructure.
- Discuss scaling, varying density, high-dimensional distance, computational complexity and out-of-sample assignment rather than choosing from visual shape alone.
- Evaluate parameter sensitivity, bootstrap/time stability and downstream utility on the intended population, with clear treatment of noise and tiny clusters.

**Model answer**

I'd choose based on the kind of non-convexity I expect and how I need to handle new points, not on which plot looks nicest. Hierarchical clustering gives a whole tree whose clusters depend on the distance, the linkage and where I cut the dendrogram: single linkage follows elongated shapes but chains, while Ward favors compact blobs. DBSCAN and HDBSCAN define clusters as dense regions and explicitly label noise; DBSCAN needs a neighborhood radius and minimum points and struggles with varying density, which HDBSCAN handles better by working across many radii. Spectral clustering builds a similarity graph and clusters on the Laplacian's leading eigenvectors, so it captures connectivity like two interleaved moons, but it's sensitive to the affinity bandwidth or neighbor count.

Practical constraints matter too. All three depend on feature scaling and degrade when distances lose contrast in high dimensions. Standard hierarchical clustering needs roughly n² memory, spectral needs an eigendecomposition, and none natively assigns new points the way k-means does, though HDBSCAN offers approximate prediction.

For example, on 50,000 sessions with dense common behavior plus sparse rare paths, I'd lean toward HDBSCAN. Then I'd check sensitivity to its minimum cluster size, bootstrap and time-split stability, the share labelled noise, and whether tiny clusters are real and useful for the intended population.

**Follow-up probe:** Why can single-link hierarchical clustering and DBSCAN both show chaining behavior?

**Follow-up answer:** Both rely on local connectivity. Single link merges two clusters if any one pair of points is close, and DBSCAN connects any chain of core points within the radius, so a thin bridge of points between two groups can join them into one cluster. HDBSCAN's minimum cluster size reduces this but doesn't eliminate it.

**Revision links:** [Unsupervised learning and dimensionality reduction]({{ '/interview-prep/cheat-sheets/unsupervised-learning-dimensionality-reduction/' | relative_url }})

### SDS-B9-09 — Interpret t-SNE and UMAP plots without claiming unsupported clusters or global distances.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Explain the methods' neighborhood-focused objectives and dependence on preprocessing, metric, parameters, initialization and random seed; local appearance is not a probability model.
- Repeat across seeds/settings, compare with PCA and quantitative neighborhood/stability measures, and overlay labels only after fitting to avoid circular discovery.
- Avoid reading island size, spacing or axes as faithful global geometry, and validate any hypothesis in original space and independent data.

**Model answer**

I use t-SNE and UMAP as exploratory views of local neighborhoods, not as evidence that clusters or distances exist. Both optimize objectives that keep each point's near neighbors close and care much less about larger distances. The picture depends heavily on preprocessing, the metric, perplexity or n_neighbors, min_dist, initialization and the random seed, and there's no probability model behind the layout, so visual separation isn't a test.

My practice is to rerun with several seeds and settings and look for what's consistent. I compare with PCA, which is linear but faithful to global variance, and I compute quantitative checks, such as the share of each point's 15 nearest neighbors in the original space that survive in the embedding. I overlay labels or metadata only after fitting, so I'm not rediscovering structure I put in.

What I avoid is reading island size, gaps between islands or the axes as metric facts. For example, if UMAP shows a small separated island of 300 users, I treat it as a hypothesis: I check that those users are distinct in the original feature space with a proper clustering or test, and confirm it replicates on an independent sample or a later period before anyone acts on it.

**Follow-up probe:** Why can t-SNE produce apparently separated islands from a continuous manifold?

**Follow-up answer:** t-SNE matches neighbor probabilities using a heavy-tailed Student-t kernel in the low-dimensional space, which pushes moderately distant points far apart. With low perplexity or uneven sampling along the manifold, small density dips get exaggerated, so a continuous trajectory can break into separated islands that look like discrete clusters.

**Revision links:** [Unsupervised learning and dimensionality reduction]({{ '/interview-prep/cheat-sheets/unsupervised-learning-dimensionality-reduction/' | relative_url }})

### SDS-B9-10 — Test whether a low-dimensional representation preserves the information needed by a downstream model.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Fit transforms within training folds and compare no-reduction, PCA or other candidates under equal downstream tuning using untouched temporal/group holdouts.
- Measure reconstruction or neighborhood preservation where relevant plus predictive performance, calibration, latency, memory and stability across slices/seeds.
- Inspect whether low-variance or nonlinear directions carry target information, quantify uncertainty, and choose dimension by the end task rather than visualization quality.

**Model answer**

I'd test it directly against the end task, with a design that keeps the comparison fair. That means fitting the reducer, whether PCA, an autoencoder or something else, inside each training fold only, and comparing against a no-reduction baseline where the downstream model gets the same tuning budget. I'd score on an untouched holdout split by time or by group, matching how the model will be used, so leakage can't flatter the reduced version.

I measure several things. Reconstruction error or neighbor preservation tells me what geometry is kept, but the main evidence is predictive performance and calibration, plus the practical gains I'm after, such as latency and memory. I check stability across seeds and important slices, because reduction can quietly hurt a minority segment. For example, PCA to 32 dimensions might match full-feature AUC overall, 0.81 versus 0.82, yet lose 4 points for new customers.

The subtle risk is that variance and relevance differ. A low-variance or nonlinear direction can carry most of the target signal, and unsupervised reduction may throw it away. So I check whether discarded components predict the target or the residuals, report bootstrap intervals, and choose the dimension by end-task results rather than a variance threshold or a pretty plot.

**Follow-up probe:** How can a component explaining little total variance still be highly predictive?

**Follow-up answer:** PCA ranks directions by total variance, not by relevance to the target. A low-variance component can be exactly the contrast that matters, for example the small difference between two highly correlated sensors that signals a fault, while the large components mostly capture shared scale.

**Revision links:** [Unsupervised learning and dimensionality reduction]({{ '/interview-prep/cheat-sheets/unsupervised-learning-dimensionality-reduction/' | relative_url }})

## Anomaly detection and rare-event modeling

### SDS-B9-11 — Design a robust modified-z-score detector and state its failure modes.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Center with the median and scale with MAD using the consistency factor, define the reference window and threshold, and handle zero MAD, ties, missingness and seasonality explicitly.
- Explain robustness to a bounded fraction of contamination but weakness for contextual, collective, multivariate and drifting behavior or multimodal baselines.
- Backtest event-level precision/recall, delay and alert volume across time/entities, then compare with simple seasonal and domain-rule baselines.

**Model answer**

I'd build it on median-based scores: M = 0.6745 × (x − median)/MAD, where MAD is the median absolute deviation from the median. The 0.6745 factor, equivalent to scaling MAD by 1.4826, makes it consistent with the standard deviation under normality, and the usual flag is |M| > 3.5. The design decisions matter more than the formula: I define the reference window, say the last four weeks at the same hour to respect weekly seasonality, exclude the point being scored, and set explicit rules for zero MAD, ties, missing values and minimum sample size.

Its strength is robustness: the median and MAD tolerate contamination of up to almost half the reference data, so one outage doesn't inflate the baseline the way a mean and standard deviation would. Its weaknesses are just as clear. It scores one value at a time, so it misses contextual anomalies without a seasonal baseline, collective anomalies where each point is only mildly odd, multivariate breaks in relationships, slow drift absorbed into the window, and multimodal baselines where the median sits in an empty gap.

To validate, I'd backtest on history using event-level precision, recall, detection delay and alert volume, broken down by time and entity, and compare against a seasonal-naive residual rule and existing domain rules.

**Follow-up probe:** What would you do when MAD is zero because most reference values are identical?

**Follow-up answer:** Zero MAD means over half the reference values are identical, so the score is undefined. I'd avoid dividing by zero: fall back to a scale floor such as the known measurement resolution or a scaled mean absolute deviation, or treat it as a categorical rule that flags any departure from the dominant value.

**Revision links:** [Anomaly detection and rare-event modeling]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }})

### SDS-B9-12 — Compare Isolation Forest and Local Outlier Factor for sparse anomalous regions.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Explain isolation path length as global partition-based rarity versus LOF's local-density ratio, including sensitivity to scale, neighborhoods, dimensionality and contamination.
- Distinguish outlier detection on the fitted sample from novelty scoring of new points and use time/entity-safe fitting and hyperparameter selection.
- Evaluate at the operational threshold with scarce-label PR, recall-at-capacity, stability and slice diagnostics, including synthetic injection only as a bounded sensitivity test.

**Model answer**

They capture different notions of anomalous, so I'd choose based on the structure of the sparse regions. Isolation Forest builds random axis-aligned splits and scores points by average path length: globally rare points get isolated in few splits. LOF compares a point's local density with its k nearest neighbors' densities, so it can flag a point in a sparse pocket next to a dense cluster even if it isn't globally extreme. Both are sensitive to feature scaling, the contamination setting and dimensionality; LOF especially to k and distance concentration, while Isolation Forest can miss anomalies that only appear as unusual feature combinations.

I'd be clear about the mode. Scoring the fitted sample itself is outlier detection; scoring new points is novelty detection, which in scikit-learn needs LOF with novelty=True. I fit on past data only, per entity where it matters, and tune hyperparameters on time-separated windows.

Evaluation happens at the operating point. With scarce labels I use precision-recall, recall at the team's review capacity, say the top 200 alerts a day, score stability across refits, and slice diagnostics. Synthetic anomaly injection is useful as a bounded sensitivity test, but not proof, because injected anomalies encode my own assumptions.

**Follow-up probe:** When might LOF flag a boundary point that Isolation Forest considers ordinary?

**Follow-up answer:** When a point sits just outside a very dense cluster but within the data's overall range. Its local density is far below its neighbors', so LOF scores it high, yet random splits don't isolate it quickly because it isn't globally extreme, so Isolation Forest gives it an ordinary path length.

**Revision links:** [Anomaly detection and rare-event modeling]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }})

### SDS-B9-13 — Distinguish point anomalies, collective anomalies, and change points in a seasonal series.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Define isolated residual extremes, anomalous subsequences and persistent distribution/parameter changes with an explicit seasonal/contextual baseline.
- Use rolling-origin evaluation with event windows, detection delay, duplicate suppression and late/missing-data rules; prevent the baseline from learning future or active incidents.
- Compare residual thresholds, sequence statistics and change-point methods, and align reset/adaptation speed with the responder's action.

**Model answer**

I separate them by what is unusual: a point anomaly is one observation far from its seasonal expectation, a collective anomaly is a run of points that is unusual together even if each looks unremarkable alone, and a change point is a persistent shift in level, variance or seasonal shape. All three need an explicit baseline, such as a seasonal decomposition or a same-hour-in-recent-weeks model, because a spike at the Monday 9 a.m. peak may be perfectly normal.

The methods follow. For point anomalies I threshold robust residuals. For collective anomalies I use window statistics, for example six consecutive hours each 1.5 standard deviations low, or a subsequence-distance method. For change points I use CUSUM, PELT or Bayesian online change-point detection, and once a change is confirmed I reset the baseline rather than alerting forever.

Evaluation needs care. I use rolling-origin backtests with event windows instead of point labels, measure detection delay, suppress duplicate alerts for the same incident, and define rules for late or missing data. The baseline must be fit only on the past and exclude active incidents, otherwise it learns the anomaly. Finally, I match adaptation speed to the responder: on-call engineers want fast point alerts, while a capacity planner cares about confirmed change points.

**Follow-up probe:** How can an adaptive baseline absorb a slowly developing fault and reduce detectability?

**Follow-up answer:** If the baseline updates quickly, a gradual fault such as slowly rising latency is absorbed into normal at each step, so residuals stay small and never cross the threshold. I guard against it with a slow reference baseline alongside the fast one, CUSUM or drift tests on residuals, and freezing updates during suspected incidents.

**Revision links:** [Anomaly detection and rare-event modeling]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }})

### SDS-B9-14 — Evaluate a rare-event classifier when ROC-AUC is high but prevalence is one in ten thousand.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Explain that many negatives can keep false-positive rate small while producing overwhelming false alerts; use precision-recall and confusion counts at deployment thresholds.
- Report recall/precision at review capacity, event detection/delay, calibration and expected cost with uncertainty across time, entities and important groups.
- Preserve natural prevalence in validation, keep resampling confined to training, and examine label maturity and selective review before trusting estimates.

**Model answer**

A high ROC-AUC is nearly uninformative here, because at one-in-ten-thousand prevalence the negatives swamp everything. The false-positive rate divides by an enormous number of negatives, so it stays tiny while the absolute number of false alerts is huge. For example, among 10 million cases there are about 1,000 positives. At 90% recall and a 1% false-positive rate, I'd catch 900 events but also raise about 100,000 false alarms, so precision is under 1%, even though that point looks excellent on an ROC curve.

So I evaluate at the deployment threshold. I report precision-recall curves and average precision, confusion counts at the actual threshold, and recall at review capacity, such as how many true events land in the top 500 alerts a day. I add event-level detection and delay when events span many rows, calibration if scores drive decisions, and expected cost, all with bootstrap intervals and broken down by time, entity and important groups.

Validation data must keep natural prevalence; any undersampling or oversampling stays inside training, with probabilities corrected afterwards. Finally I check label maturity and selective review: if only flagged cases are investigated, unreviewed negatives may hide positives, so I'd use random audit samples before trusting precision or recall.

**Follow-up probe:** Given fixed TPR and FPR, how does falling prevalence change precision?

**Follow-up answer:** Precision = TPR·π / (TPR·π + FPR·(1 − π)), where π is prevalence. With TPR and FPR fixed, lowering π shrinks the true-positive term relative to the false-positive term, so once π is small precision falls roughly in proportion: a tenfold drop in prevalence cuts precision about tenfold.

**Revision links:** [Anomaly detection and rare-event modeling]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }})

### SDS-B9-15 — Select an anomaly threshold using costs, capacity, and delayed labels.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Define miss and investigation costs, event aggregation, review capacity and SLA, then compare thresholds or top-k policies on out-of-time backtests at natural prevalence.
- Use mature labels and censor incomplete windows, quantify uncertainty/sensitivity, and check calibration and performance by entity/time/group without overfitting many thresholds.
- Validate in shadow mode, monitor alert yield/volume and missed-event audits after maturation, and reselect when score distribution, prevalence or capacity changes.

**Model answer**

I'd treat the threshold as an operating policy, not a statistical optimum. First I define the cost of investigating an alert, the cost of a missed event, how alerts aggregate into events, and the hard constraints, say the team can review 300 alerts a day within a four-hour SLA. Then I compare candidate thresholds, or a top-k-per-day policy, on out-of-time backtests at natural prevalence, computing expected cost and checking capacity. For example, a threshold of 0.82 might minimize modeled cost but generate 450 alerts a day, so the feasible choice is the best one under 300.

Delayed labels are the main trap. I only score periods where labels have matured and treat recent windows as censored rather than counting them as negatives. I quantify uncertainty with bootstrap intervals and sensitivity to the cost assumptions, check calibration and performance by entity, time and relevant groups, and avoid fitting dozens of segment-specific thresholds on thin data.

Before launch I run it in shadow mode and compare predicted with actual alert volume and yield. After launch I monitor yield, volume and audited misses once labels mature, and I reselect the threshold whenever the score distribution, prevalence, model version or team capacity changes, because a fixed threshold on a drifting score silently changes the policy.

**Follow-up probe:** Why can maximizing F1 choose an operating point that is infeasible for the review team?

**Follow-up answer:** F1 weights precision and recall equally and ignores volume and cost. On a large population, the F1-maximizing threshold might produce 2,000 alerts a day when the team can review 300, so most go unworked. Maximizing recall or value under a fixed daily alert budget reflects the real constraint.

**Revision links:** [Anomaly detection and rare-event modeling]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }})

## Explainability, fairness, uncertainty, and model governance

### SDS-B9-16 — Compare permutation importance, PDP/ICE/ALE, and SHAP-style attribution with correlated features.

**Round:** Responsible AI and governance · **Depth:** Advanced

**Strong answer signals**

- Separate global predictive reliance, average/local response curves and local contribution questions; no method turns association into causal effect.
- Explain that marginal permutation/PDP can create unrealistic combinations and that correlated features can share or substitute importance; ALE or grouped/conditional analyses may reduce specific problems.
- Validate fidelity, stability and sensitivity across reference/background choices and slices, and disclose model/output scale and correlation limitations.

**Model answer**

These methods answer different questions, and correlated features break each in a different way. Permutation importance asks how much the model's score drops when I break one feature's link to the target, a global measure of predictive reliance. PDP and ICE show the average and per-instance response as I sweep a feature; ALE shows accumulated local effects using small changes within the observed data. SHAP-style values split a single prediction among features relative to a background set. None of them is causal: they describe the model, not what happens if the feature changes in the world.

Correlation is the main trap. Permuting a feature or sweeping it in a PDP creates combinations that never occur, such as a 20-square-meter flat with six bedrooms, so the model is evaluated off its data and the result can mislead. Correlated features also share or substitute for each other, so importance gets split somewhat arbitrarily. ALE helps for response curves, and grouped or conditional permutation helps for importance, for example treating all income proxies as one group.

I'd verify by checking stability across refits, seeds and background datasets, testing fidelity, and comparing slices. In the report I state the output scale, such as log-odds versus probability, and flag which conclusions are limited by correlation.

**Follow-up probe:** Why can two strongly correlated features each appear less important under permutation than they are together?

**Follow-up answer:** Because the two features carry the same information. Under conditional permutation or drop-and-refit, the other feature compensates, so each shows little unique importance even though the pair matters. Under plain marginal permutation, if the model uses both, permuting one leaves the other carrying the signal, so each drop is small; grouped importance gives the honest answer.

**Revision links:** [Explainability, fairness, uncertainty, and model governance]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }})

### SDS-B9-17 — Evaluate and repair probability calibration across groups and time.

**Round:** Responsible AI and governance · **Depth:** Advanced

**Strong answer signals**

- Use reliability diagrams with denominators plus Brier/log loss and calibration slope/intercept; explain ECE's binning dependence and the distinction between calibration and discrimination.
- Fit Platt, isotonic or other calibration only on separate representative data, compare out-of-time performance and avoid unstable group-specific calibrators with little support.
- Report uncertainty and subgroup/time evidence, then monitor after prevalence or policy shifts while keeping score, calibrator and threshold versions separate.

**Model answer**

I'd assess calibration separately from discrimination, by group and over time, and only then repair it on separate data. A model can rank well and still say 30% when the true rate is 15%. I start with reliability diagrams that show the count in each bin, plus Brier score, log loss, and calibration slope and intercept from a logistic recalibration fit. I use ECE only as a summary, because it shifts with the binning scheme and hides the direction of miscalibration.

To repair it, I fit Platt scaling or isotonic regression on a calibration set that's separate from training and representative of deployment, then check out-of-time performance. Platt is stable with modest data; isotonic is more flexible but needs more of it. I'm wary of per-group calibrators when a group has, say, 80 positives, because they'll be noisy; a shared calibrator with group terms, or simply reporting the gap, is often better.

I report subgroup and time-slice results with confidence intervals. After launch I monitor calibration whenever prevalence or policy shifts, since recalibration can be needed even when ranking is unchanged. And I version the score model, calibrator and threshold separately, so a calibrator refresh can't silently change who gets selected without review.

**Follow-up probe:** Can a model be perfectly calibrated yet have no useful discrimination?

**Follow-up answer:** Yes. A model that predicts the base rate, say 5%, for everyone is perfectly calibrated, since 5% of those cases are positive, but its AUC is 0.5 and it separates no one. Calibration means the probabilities are honest; discrimination means they differ usefully between cases.

**Revision links:** [Explainability, fairness, uncertainty, and model governance]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }})

### SDS-B9-18 — Explain conformal prediction guarantees and test whether they apply to deployment.

**Round:** Responsible AI and governance · **Depth:** Advanced

**Strong answer signals**

- Construct nonconformity scores and a held-out calibration quantile, state the exchangeability assumption, and distinguish finite-sample marginal coverage from conditional or individual coverage.
- Evaluate empirical coverage and interval/set size overall, over time and by meaningful groups, with careful split/cross-conformal choices and no calibration leakage.
- Diagnose covariate/concept shift and consider weighted/local approaches only with justified assumptions; abstain or revalidate rather than repeating a stale guarantee.

**Model answer**

Conformal prediction gives a distribution-free, finite-sample coverage guarantee, but only marginally and only under exchangeability. In the split version I define a nonconformity score, such as the absolute residual for regression or one minus the true class's probability for classification, compute it on a held-out calibration set of n points, and take the ⌈(n + 1)(1 − α)⌉-th smallest score as the threshold. The prediction set for a new point contains every candidate whose score falls below it. If calibration and test data are exchangeable, the true label is covered with probability at least 1 − α averaged over cases, not for each individual or subgroup.

To test whether that holds in deployment, I measure empirical coverage and interval or set size overall, by month and by meaningful groups. For example, a 90% target might show 91% on calibration data but 78% last month, which tells me exchangeability failed. I make sure calibration data never touched training or tuning, and choose split or cross-conformal based on data size.

Under covariate shift, weighted conformal can restore coverage if I can estimate the density ratio credibly; under label or concept shift I need fresh calibration data. Where I can't justify the assumptions, I abstain or revalidate rather than quoting a stale guarantee.

**Follow-up probe:** Why can 90% marginal coverage coexist with much lower coverage for a small subgroup?

**Follow-up answer:** Marginal coverage averages over everyone. If a subgroup is 5% of the data and has larger errors, it can sit at 70% coverage while the majority runs slightly above 90%, and the overall figure still hits target. Group-conditional (Mondrian) conformal calibrates within each group, provided groups are large enough.

**Revision links:** [Explainability, fairness, uncertainty, and model governance]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }})

### SDS-B9-19 — Analyze demographic parity, equalized odds, and predictive parity when base rates differ.

**Round:** Responsible AI and governance · **Depth:** Advanced

**Strong answer signals**

- Define each metric relative to selection, error conditional on outcome, or outcome conditional on prediction, and tie it to a concrete harm and decision process.
- Explain that differing base rates and imperfect prediction make several parity/calibration goals generally incompatible, so metric choice is a policy trade-off rather than a purely technical optimum.
- Report counts, confidence intervals, intersectional/time slices and data/label bias; compare process and model mitigations with utility, calibration and residual-harm evidence.

**Model answer**

These three metrics condition on different things, and when base rates differ you generally can't satisfy them all, so the choice is a policy decision rather than a technical optimum. Demographic parity asks for equal selection rates across groups. Equalized odds asks for equal true-positive and false-positive rates, so errors given the true outcome match. Predictive parity asks for equal precision, so a positive prediction means the same chance of the outcome in every group. I tie the choice to the harm and the decision: if being missed is the harm, as with access to a support program, equal true-positive rates matter most.

With different base rates and an imperfect model, well-known impossibility results show that predictive parity or calibration and equalized odds can't all hold together. For example, if group A's base rate is 30% and group B's is 10%, equal error rates force lower precision for group B.

So I report each metric with counts and confidence intervals, check intersectional and time slices, and question whether labels are themselves biased, because a historical proxy like arrest isn't the same as offense. Then I compare mitigations, including process changes such as a second human review, against utility, calibration and remaining harm, and document why the chosen trade-off fits the decision.

**Follow-up probe:** Under unequal base rates, why can equalized odds conflict with equal positive predictive value?

**Follow-up answer:** PPV = TPR·π / (TPR·π + FPR·(1 − π)). If two groups share TPR and FPR but have different base rates π, their PPVs must differ, with the lower-base-rate group getting lower PPV. Equalizing PPV would then require different error rates, unless the classifier is perfect or base rates are equal.

**Revision links:** [Explainability, fairness, uncertainty, and model governance]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }})

### SDS-B9-20 — Separate predictive explanation, counterfactual recourse, and causal intervention.

**Round:** Responsible AI and governance · **Depth:** Leadership

**Strong answer signals**

- State that attribution explains model behavior under a reference, counterfactuals search for model-output changes under constraints, and causal effects require an identified intervention model.
- Enforce feasibility, actionability, immutability and downstream constraints; test robustness to model/reference changes and avoid recommending proxy or impossible feature changes.
- Validate recourse cost and availability by group with uncertainty, human/domain review and appeal, and describe limitations plainly to affected users.

**Model answer**

I keep these three apart because they answer different questions: attribution explains why the model scored a case relative to a reference, counterfactual recourse searches for a feasible input change that would flip the model's decision under constraints, and a causal intervention claim needs an identified causal model of the real world. In a previous role, a team I led was about to show loan applicants their top attribution features as what to change. I stopped that: attributions describe model behavior, not actions, and one top feature, account age, can't be changed at all.

We rebuilt it as constrained recourse. Immutable and protected attributes were locked, changes had to be actionable and realistic in size and direction, and we modeled downstream effects, such as paying off a card also changing utilization. We tested robustness: a recommendation had to still flip the decision after a retrain and under alternative reference sets.

The outcome was measurable. We checked recourse availability and cost by group with bootstrap intervals, found one group needed markedly larger changes, and fixed the feature driving it. Domain reviewers approved the wording, we added an appeal route, and the text told users plainly that this changes the model's decision, not a guaranteed real-world result. We then tracked explanation-related complaints and appeals as the outcome measure.

**Follow-up probe:** Why can changing a feature in the model input fail to produce the claimed real-world outcome?

**Follow-up answer:** The model learned associations, so the feature may be a proxy for, or a consequence of, the real cause. Changing it moves the score, but the real outcome depends on the underlying cause, and the change can also shift other features. Without an identified causal model, the real-world effect is unknown.

**Revision links:** [Explainability, fairness, uncertainty, and model governance]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }})

## Completion evidence

- You can answer at least 16 of 20 questions in each batch without reading the signals first.
- Every answer includes one relevant metric, constraint, failure mode, or project example.
- You can compress an applied answer from two minutes to 45 seconds without losing the decision.
- You have recorded weak areas against the stable question IDs for later re-testing.

## Batch 10 · Fundamentals and hands-on practice

### SDS-B10-01 — Write a SQL query for day-7 retention (active exactly on signup_day + 7) by daily signup cohort, given users(user_id, signup_day) and events(user_id, event_day), where both days are integer day numbers. Treat the latest event_day as today.

**Round:** SQL · **Depth:** Applied

**Strong answer signals**

- LEFT JOINs users to deduplicated activity on exactly signup_day + 7, so inactive users stay in the denominator.
- Counts retained users per cohort once and divides by cohort signups, avoiding double counting from multiple events per day.
- Excludes cohorts younger than seven days and states the definition: active exactly on day 7 versus within a window.

**Model answer**

I'd start from the users table so every signup is in the denominator, left join to deduplicated activity on exactly signup_day + 7, and count the matches per cohort.

```sql
SELECT u.signup_day AS cohort,
       COUNT(*) AS signups,
       COUNT(r.user_id) AS retained_d7,
       ROUND(1.0 * COUNT(r.user_id) / COUNT(*), 3) AS d7_rate
FROM users u
LEFT JOIN (SELECT DISTINCT user_id, event_day FROM events) r
  ON r.user_id = u.user_id AND r.event_day = u.signup_day + 7
WHERE u.signup_day <= (SELECT MAX(event_day) FROM events) - 7
GROUP BY u.signup_day
ORDER BY cohort;
```

Three details matter. The DISTINCT subquery stops a user with five events on day 7 from being counted five times, the classic bug that pushes retention above 100%. Counting `r.user_id` rather than `*` means unmatched users count as signups but not as retained. And the WHERE clause drops cohorts that haven't had seven days to mature; otherwise the newest cohorts show a fake 0%. With real DATE columns in PostgreSQL I'd write `u.signup_date + 7`.

I'd also pin down the definition, because exact day 7 is stricter than "any activity on days 7 to 13", and stakeholders often assume the latter. To verify, I'd hand-check a tiny cohort, for example 3 signups with 2 active on day 7, and confirm the query returns 0.667. It's one pass with hash joins, so roughly linear in events.

**Follow-up probe:** How would the query change for 'active on any day from 7 to 13'?

**Follow-up answer:** Change the join to `r.event_day BETWEEN u.signup_day + 7 AND u.signup_day + 13`, require cohorts at least 13 days old, and switch both counts to `COUNT(DISTINCT ...)`, because a user active on several of those days now joins to several rows and would inflate signups and retained users.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B10-02 — Given events(user_id, event_name, event_ts), where event_name is 'view', 'add_to_cart' or 'purchase' and event_ts is epoch seconds, write a SQL query counting users who viewed, then added to cart, then purchased, requiring each step to happen after the previous one.

**Round:** SQL · **Depth:** Applied

**Strong answer signals**

- Anchors each step on the first qualifying timestamp at or after the previous step, enforcing order rather than mere presence.
- Counts users reaching each step and reports step-to-step and overall conversion from the same starting population.
- Names edge cases: out-of-order events, repeated events, conversion windows, and users entering the funnel mid-way.

**Model answer**

I'd build the funnel one step at a time per user: the first view, then the first cart at or after that view, then the first purchase at or after that cart, and count the non-null steps.

```sql
WITH v AS (SELECT user_id, MIN(event_ts) AS v FROM events
           WHERE event_name = 'view' GROUP BY user_id),
c AS (SELECT v.user_id, MIN(e.event_ts) AS c FROM v LEFT JOIN events e
      ON e.user_id = v.user_id AND e.event_name = 'add_to_cart' AND e.event_ts >= v.v
      GROUP BY v.user_id),
p AS (SELECT c.user_id, c.c, MIN(e.event_ts) AS p FROM c LEFT JOIN events e
      ON e.user_id = c.user_id AND e.event_name = 'purchase' AND e.event_ts >= c.c
      GROUP BY c.user_id, c.c)
SELECT COUNT(*) AS viewed, COUNT(c) AS carted, COUNT(p) AS purchased,
       ROUND(1.0 * COUNT(p) / COUNT(*), 3) AS view_to_purchase
FROM p;
```

The key point is ordering. Just checking that each event exists would count a user who added to cart before ever viewing, and taking the plain MIN of each event type misses a user whose first cart predates the view but whose second cart comes after it. Anchoring each step on the previous timestamp avoids both, and the LEFT JOINs keep drop-offs so `COUNT(c)` and `COUNT(p)` give the funnel directly.

For example, with 4 viewers, 3 carting in order and 2 purchasing, I'd report 75% then 67%, and 50% overall. I'd confirm with the product owner whether the funnel must complete within a session or time window, and how to treat purchases with no view, such as direct links. With an index on (user_id, event_name, event_ts) it scales roughly linearly.

**Follow-up probe:** How would you require the purchase to happen within 24 hours of the first view?

**Follow-up answer:** Carry the view timestamp `v.v` through the `c` CTE and add `AND e.event_ts <= v.v + 86400` to the purchase join, since event_ts is epoch seconds. That ties the window to the first view; if users can restart the journey, I'd define attempts per view instead.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B10-03 — Write a SQL query that returns the median order amount per country from orders(order_id, country, amount), using only window functions that work in both PostgreSQL and SQLite.

**Round:** SQL · **Depth:** Foundation

**Strong answer signals**

- Numbers rows within each country with ROW_NUMBER and counts them, taking the middle row or averaging the middle two.
- Handles odd and even counts correctly and removes NULL amounts before ranking.
- Mentions PERCENTILE_CONT(0.5) WITHIN GROUP in PostgreSQL and why the median suits skewed order amounts.

**Model answer**

Without a built-in median, I'd number the rows inside each country by amount, count them, and average the one or two middle rows.

```sql
WITH r AS (
  SELECT country, amount,
         ROW_NUMBER() OVER (PARTITION BY country ORDER BY amount) AS rn,
         COUNT(*) OVER (PARTITION BY country) AS n
  FROM orders
  WHERE amount IS NOT NULL)
SELECT country, AVG(amount) AS median_amount
FROM r
WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
GROUP BY country;
```

The trick is the pair `(n + 1) / 2` and `(n + 2) / 2` with integer division: for n = 5 both give 3, so I take the single middle row; for n = 4 they give 2 and 3, and AVG averages the two middle values. For example, amounts 5, 7, 9 and 100 give a median of 8 while the mean is 30.25, which is exactly why I'd report the median for skewed order values. I filter NULLs first so they don't shift positions.

In PostgreSQL alone I'd just write `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY amount)`, which gives the same answer. The cost is a sort per country, so O(n log n); on very large tables an approximate percentile is usually good enough.

**Follow-up probe:** How would you get the 90th percentile per country with a similar approach?

**Follow-up answer:** Add `CUME_DIST() OVER (PARTITION BY country ORDER BY amount)` and take the smallest amount whose cume_dist is at least 0.9, which is the nearest-rank 90th percentile. PostgreSQL's `PERCENTILE_CONT(0.9)` interpolates between rows instead, so small groups can differ slightly.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B10-04 — Given events(user_id, ts) with ts in Unix seconds, write a SQL query that starts a new session after any gap over 30 minutes and returns each session's start, end and event count.

**Round:** SQL · **Depth:** Applied

**Strong answer signals**

- Uses LAG over each user's ordered events to flag a new session when the gap exceeds 30 minutes or none precedes.
- Turns flags into a session id with a running SUM (gaps and islands), then aggregates per user and session.
- Handles the exact-30-minute boundary, duplicate timestamps, and sessions crossing day or partition boundaries.

**Model answer**

This is a gaps-and-islands problem: I flag the first event of each session with LAG, turn the flags into a session number with a running sum, then group by that number.

```sql
WITH g AS (
  SELECT user_id, ts,
         CASE WHEN ts - LAG(ts) OVER (PARTITION BY user_id ORDER BY ts) <= 1800
              THEN 0 ELSE 1 END AS is_new
  FROM events),
s AS (
  SELECT user_id, ts, SUM(is_new) OVER (PARTITION BY user_id ORDER BY ts
                        ROWS UNBOUNDED PRECEDING) AS session_no
  FROM g)
SELECT user_id, session_no, MIN(ts) AS start_ts, MAX(ts) AS end_ts, COUNT(*) AS n_events
FROM s GROUP BY user_id, session_no ORDER BY user_id, session_no;
```

Each user's first event has no previous timestamp, so the comparison is NULL and falls to the ELSE branch, which correctly starts a session. The running SUM only increments on new-session flags, so every event in the same island shares a number. I'd state the boundary explicitly; here a gap of exactly 1,800 seconds stays in the same session.

As an example, events at 0, 600, 2,400, 6,000 and 6,100 seconds give two sessions: 0 to 2,400 with three events, and 6,000 to 6,100 with two. Edge cases I'd check are duplicate timestamps, which are harmless because their gap is zero, and sessions crossing a daily partition, which break if you only process one day at a time. It's one sort per user, so O(n log n).

**Follow-up probe:** How would you also cap sessions at a maximum length of four hours?

**Follow-up answer:** Exact capping is order-dependent, since each split moves the next session's start, so it needs a recursive query or procedural code. A common approximation is a sub-session index `FLOOR((ts - session_start) / 14400)` within each gap-based session, then grouping by both.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B10-05 — Given order_items(order_id, category, product_id, revenue), write a SQL query returning the top three products by total revenue in each category, and explain how you handle ties.

**Round:** SQL · **Depth:** Foundation

**Strong answer signals**

- Aggregates revenue per product before ranking, rather than ranking individual order rows.
- Ranks within category in a CTE and filters rank ≤ 3 outside it, since window functions cannot appear in WHERE.
- Chooses ROW_NUMBER, RANK or DENSE_RANK deliberately and explains how each treats ties.

**Model answer**

I'd aggregate to product level first, rank within each category, and filter in an outer query, because a window function can't be used in WHERE.

```sql
WITH rev AS (
  SELECT category, product_id, SUM(revenue) AS revenue
  FROM order_items GROUP BY category, product_id),
ranked AS (
  SELECT category, product_id, revenue,
         DENSE_RANK() OVER (PARTITION BY category ORDER BY revenue DESC) AS rnk
  FROM rev)
SELECT category, product_id, revenue, rnk
FROM ranked WHERE rnk <= 3
ORDER BY category, rnk, product_id;
```

The order of steps matters: ranking raw order rows would find the products with the biggest single orders, not the biggest totals. For ties I chose DENSE_RANK, so if two products both have, say, 150 in revenue they share rank 1 and the next product is rank 2. That can return more than three rows per category, which I'd tell the stakeholder. RANK would skip to 3 after the tie, and ROW_NUMBER guarantees exactly three rows but breaks ties arbitrarily unless I add a tiebreaker such as product_id.

Cost is one aggregation plus a sort per category, so O(n log n). Edge cases: categories with fewer than three products just return fewer rows, and refunds stored as negative revenue should be netted before ranking.

**Follow-up probe:** When would ROW_NUMBER be the wrong choice for this report?

**Follow-up answer:** When tied products deserve equal treatment, for example a bonus for the top three sellers: ROW_NUMBER silently drops one tied product, and which one can change between runs unless the ORDER BY includes a deterministic tiebreaker.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B10-06 — Given orders(order_id, order_date DATE, amount NUMERIC), write a SQL query that returns monthly revenue and month-over-month growth percentage using LAG.

**Round:** SQL · **Depth:** Foundation

**Strong answer signals**

- Aggregates to one row per month before applying LAG ordered by month.
- Computes (current − previous) / previous with NULLIF against division by zero, leaving the first month NULL.
- Notes missing months make LAG compare non-adjacent months; fixes it with a calendar table and excludes the partial month.

**Model answer**

I'd roll orders up to one row per month, then use LAG to bring the previous month's revenue onto the same row and compute the percentage change.

```sql
WITH m AS (
  SELECT SUBSTR(CAST(order_date AS TEXT), 1, 7) AS month, SUM(amount) AS revenue
  FROM orders
  GROUP BY SUBSTR(CAST(order_date AS TEXT), 1, 7))
SELECT month, revenue,
       LAG(revenue) OVER (ORDER BY month) AS prev_revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / NULLIF(LAG(revenue) OVER (ORDER BY month), 0), 1) AS mom_pct
FROM m
ORDER BY month;
```

Casting the date to text and taking seven characters gives 'YYYY-MM', which sorts correctly and works in both PostgreSQL and SQLite; in PostgreSQL alone I'd use `DATE_TRUNC('month', order_date)`. NULLIF protects against a zero-revenue month, and the first month correctly comes back NULL. For example, January 200, February 250 and March 200 give +25.0% and then −20.0%, which also shows growth percentages aren't symmetric.

The edge case I'd flag is gaps: LAG takes the previous row, not the previous calendar month, so if April had no orders, May would be compared with March. I'd left join to a generated month calendar with zero-filled revenue first, and exclude the current partial month, which otherwise always looks like a drop.

**Follow-up probe:** How would you compute year-over-year growth for the same month instead?

**Follow-up answer:** On a gap-free monthly series, use `LAG(revenue, 12) OVER (ORDER BY month)`, or join each month to the same month a year earlier. Year-over-year removes seasonal swings, such as December peaks, that month-over-month comparisons pick up.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### SDS-B10-07 — Write a pandas function that, for an orders DataFrame with customer_id and amount, adds each order's share of that customer's total spend and a flag for orders above the customer's average, keeping every row.

**Round:** Coding · **Depth:** Foundation

**Strong answer signals**

- Uses groupby(...).transform so results align with the original rows instead of collapsing to one row per customer.
- Avoids mutating the input and stays vectorised rather than looping over customers.
- Handles edge cases: zero totals from refunds, and NaN customer_id rows excluded by groupby by default.

**Model answer**

I'd use groupby with transform, because transform returns a result the same length as the input, aligned on the original index, so I can assign it straight back as a column.

```python
def add_customer_features(df):
    out = df.copy()
    g = out.groupby("customer_id")["amount"]
    out["share_of_customer"] = out["amount"] / g.transform("sum")
    out["above_customer_mean"] = out["amount"] > g.transform("mean")
    return out
```

With agg I'd get one row per customer and need a merge to get back to order level; transform avoids that and stays vectorised. For example, a customer with orders of 30 and 70 gets shares of 0.3 and 0.7, and only the 70 order is flagged as above their mean of 50. Copying avoids mutating the caller's data.

Two edge cases. Amounts netting to zero, say a purchase and full refund, divide by zero, so I'd replace infinities with NaN. And rows with a missing customer_id are left out of the groups by default, so they get NaN; I'd fill them first or pass `dropna=False`. The whole thing is O(n) with a hash groupby.

**Follow-up probe:** When would you use agg followed by a merge instead of transform?

**Follow-up answer:** When the per-customer table is useful in its own right, or I need several statistics reused across tables: aggregate once with agg, then merge back with `validate="many_to_one"`. It's also clearer when the summary must join onto a different table than the one it came from.

**Revision links:** [Python]({{ '/interview-prep/cheat-sheets/python/' | relative_url }})

### SDS-B10-08 — Write a Python function that left-joins an orders DataFrame to a customers table on customer_id, fails loudly if the join duplicates rows, and reports the share of unmatched orders.

**Round:** Coding · **Depth:** Applied

**Strong answer signals**

- Uses merge(validate='many_to_one') or an explicit uniqueness check so duplicate customer keys raise instead of silently inflating rows.
- Uses indicator=True or an anti-join to measure unmatched orders and confirms the row count is unchanged.
- Covers key hygiene: dtype mismatches, formatting differences like leading zeros, and pandas matching NaN keys to each other.

**Model answer**

I'd let pandas enforce the cardinality I expect with `validate="many_to_one"`, add an indicator column to measure unmatched rows, and check the row count didn't change.

```python
def safe_left_merge(orders, customers, key="customer_id"):
    merged = orders.merge(customers, on=key, how="left",
                          validate="many_to_one", indicator=True)
    if len(merged) != len(orders):
        raise ValueError("row count changed during merge")
    unmatched_share = (merged["_merge"] == "left_only").mean()
    return merged.drop(columns="_merge"), unmatched_share
```

If the customers table has a duplicated customer_id, for example two rows for one customer after a dimension update, validate raises a MergeError instead of silently doubling that customer's orders and inflating revenue. The indicator gives a "left_only" flag, so I return the unmatched share, 25% in a test where one of four orders points to a missing customer, and the caller decides whether that's acceptable instead of me printing a warning nobody reads.

Key hygiene is the other half. An int key against a string key raises a ValueError in current pandas, but "00123" versus "123", or trailing spaces, just fail to match silently. And unlike SQL, pandas matches NaN keys to each other, so I'd drop or flag null keys before merging. The merge is a hash join, so roughly linear in rows.

**Follow-up probe:** The unmatched share is 8% and rising week by week. How would you investigate?

**Follow-up answer:** Break the unmatched orders down by date, source system and key format. A rising rate usually means customers land later than orders, a new ID format, or deleted customers; I'd check whether yesterday's unmatched keys appear in the customers table today.

**Revision links:** [Python]({{ '/interview-prep/cheat-sheets/python/' | relative_url }})

### SDS-B10-09 — Write a Python function that returns a percentile bootstrap 95% confidence interval for the difference in a statistic, such as the mean or median, between two samples.

**Round:** Coding · **Depth:** Applied

**Strong answer signals**

- Resamples each group independently with replacement at its own size and computes the statistic difference per replicate.
- Takes the 2.5th and 97.5th percentiles of the differences, with a seeded generator and thousands of replicates.
- Knows limits: resample the independent unit, small-sample undercoverage, and BCa via scipy.stats.bootstrap as an alternative.

**Model answer**

I'd resample each group with replacement at its original size, recompute the difference in the statistic each time, and take the 2.5th and 97.5th percentiles of those differences.

```python
import numpy as np

def bootstrap_diff_ci(a, b, stat=np.mean, n_boot=10_000, alpha=0.05, seed=0):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        diffs[i] = stat(rng.choice(a, a.size)) - stat(rng.choice(b, b.size))
    lo, hi = np.quantile(diffs, [alpha / 2, 1 - alpha / 2])
    return stat(a) - stat(b), (lo, hi)
```

Resampling the two groups separately mirrors how they were sampled, like control and treatment in a test, and passing `stat` lets the same function handle medians, which have no simple closed-form standard error. The seed makes it reproducible, and 10,000 replicates keeps Monte Carlo noise in the endpoints small. As a sanity check, on two simulated normal samples of 500, the bootstrap interval matched the usual normal-approximation interval to within about 0.01.

The limits matter more than the code. The bootstrap assumes independent rows, so with repeated events per user I must resample users. Percentile intervals undercover with small or very skewed samples; there I'd use BCa, which `scipy.stats.bootstrap` implements. The loop is O(B × n); for large data I'd vectorise by drawing an index matrix in chunks.

**Follow-up probe:** Your data has many sessions per user. What changes in the bootstrap?

**Follow-up answer:** Resample users, not sessions: draw user IDs with replacement, keep all of each user's sessions, and recompute the metric, usually a ratio such as total clicks over total sessions. Resampling sessions treats correlated rows as independent and makes the interval too narrow.

**Revision links:** [Python]({{ '/interview-prep/cheat-sheets/python/' | relative_url }})

### SDS-B10-10 — Compute a 95% confidence interval for the difference in conversion when control converts 400 of 10,000 users and treatment converts 460 of 10,000. Is the lift significant?

**Round:** Statistics · **Depth:** Foundation

**Strong answer signals**

- Computes rates of 4.0% and 4.6% and the unpooled standard error √(p₁(1−p₁)/n₁ + p₂(1−p₂)/n₂) ≈ 0.00287.
- Gets 0.6 pp ± 1.96 × 0.00287 ≈ ±0.56 pp, an interval of roughly 0.04 to 1.16 percentage points.
- Concludes it barely excludes zero and notes the roughly 15% relative lift has wide uncertainty.

**Model answer**

The difference is 0.6 percentage points with a 95% interval of roughly 0.04 to 1.16 points, so it's just significant at the 5% level.

The arithmetic: control is 400/10,000 = 4.0% and treatment is 460/10,000 = 4.6%. The standard error of the difference is √(0.04 × 0.96 / 10,000 + 0.046 × 0.954 / 10,000) = √(0.00000384 + 0.00000439) = √0.00000823 ≈ 0.00287. Multiplying by 1.96 gives about 0.0056, so the interval is 0.006 ± 0.0056, which is 0.0004 to 0.0116.

How I'd say it to the team: the lift is about 15% in relative terms, but the data are consistent with anything from roughly a 1% to a 29% relative improvement, so I wouldn't forecast revenue from the point estimate. Because the lower bound nearly touches zero, I'd also confirm this was the pre-registered primary metric and that nobody stopped the test early after peeking.

**Follow-up probe:** How would the interval change if each arm had 40,000 users with the same rates?

**Follow-up answer:** Standard error scales with 1/√n, so four times the users halves it to about 0.00143, and the margin falls to about ±0.28 pp. The interval becomes roughly 0.32 to 0.88 points, clearly excluding zero.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B10-11 — Compute the expected profit per customer with and without a $10 coupon: without it 20% buy, with it 30% buy, and each purchase earns $50 margin before the coupon.

**Round:** Statistics · **Depth:** Foundation

**Strong answer signals**

- Computes no-coupon expected profit 0.20 × $50 = $10 and coupon expected profit 0.30 × ($50 − $10) = $12.
- Decomposes the $2 gain: +$4 from incremental buyers, −$2 from subsidising the 20% who would buy anyway.
- Questions whether the lift is causal, and considers break-even lift and longer-term effects like discount conditioning.

**Model answer**

The coupon wins by $2 per customer: expected profit is $12 with it versus $10 without.

Without the coupon, 0.20 × $50 = $10. With it, 0.30 × ($50 − $10) = 0.30 × $40 = $12. Decomposing shows where the money comes from. The 10 points of extra buyers each earn $40, adding 0.10 × $40 = $4. But the 20% who would have bought anyway now cost $10 each, which is 0.20 × $10 = $2. Net, +$2.

The decomposition also shows the risk. Everything depends on the 30% being a causal lift, ideally measured against a randomised holdout rather than by comparing coupon users with non-users, who are self-selected. If the true lift were only 5 points, 0.25 × $40 = $10 and the coupon merely breaks even. I'd also watch for customers learning to wait for discounts.

**Follow-up probe:** What conversion rate with the coupon makes it break even?

**Follow-up answer:** Set p × $40 = $10, so p = 25%. Any coupon conversion rate above 25%, a lift of more than 5 points, makes the coupon profitable on this one-purchase view.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B10-12 — Compute which is more likely: at least one six in four rolls of a fair die, or at least one double six in 24 rolls of a pair of dice.

**Round:** Statistics · **Depth:** Foundation

**Strong answer signals**

- Uses the complement: 1 − (5/6)⁴ ≈ 0.518 for at least one six in four rolls.
- Computes 1 − (35/36)²⁴ ≈ 0.491 for the double six, so the single-die bet is more likely.
- Explains why the proportional argument (4/6 = 24/36) fails: it adds probabilities of overlapping events.

**Model answer**

At least one six in four rolls is more likely, about 51.8% against 49.1%.

For anything of the form "at least one", I use the complement. The chance of no six in one roll is 5/6, so across four independent rolls it's (5/6)⁴ = 625/1296 ≈ 0.482, giving 1 − 0.482 ≈ 0.518. For the pair, a double six has probability 1/36, so no double six in 24 rolls is (35/36)²⁴ ≈ 0.509, and at least one is about 0.491.

The trap is the proportional argument: 4 × 1/6 and 24 × 1/36 both equal 2/3, which suggests the bets are identical. That adds probabilities of overlapping events, double counting sequences with several sixes, so it overstates both. The same mistake shows up in analytics when people add up daily churn probabilities or per-metric false positive rates. A quick simulation would confirm it.

**Follow-up probe:** How many rolls of the pair are needed for a double six to be more likely than not?

**Follow-up answer:** Solve (35/36)ⁿ < 0.5, so n > ln 0.5 / ln(35/36) ≈ 24.6. You need 25 rolls: 1 − (35/36)²⁵ ≈ 0.506.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B10-13 — In a test, variant A converts 30 of 200 desktop and 240 of 8,000 mobile users; variant B converts 1,120 of 8,000 desktop and 50 of 2,000 mobile. Compute the rates and say which is better.

**Round:** Experimentation · **Depth:** Applied

**Strong answer signals**

- Computes segment rates (desktop A 15%, B 14%; mobile A 3%, B 2.5%) and pooled rates (A 3.3%, B 11.7%).
- Identifies Simpson's paradox: B wins pooled only because most of its traffic is desktop, which converts far better.
- Flags that randomisation should balance device mix; checks sample ratio mismatch and assignment before trusting results.

**Model answer**

Within each segment A is better, and B only looks better overall because of traffic mix, which is Simpson's paradox. In a randomised test, though, this table is itself a red flag.

The numbers: on desktop A converts 30/200 = 15% versus B's 1,120/8,000 = 14%. On mobile, A converts 240/8,000 = 3% versus B's 50/2,000 = 2.5%. Pooled, A is 270/8,200 ≈ 3.3% and B is 1,170/10,000 = 11.7%. B's total is driven by having 80% of its users on desktop, which converts about five times better than mobile, while A is only about 2% desktop.

With observational data I'd compare within segments or standardise to a common mix, which favours A. In a properly randomised experiment, device mix should be nearly identical across arms, so 2% versus 80% desktop points to broken assignment, a redirect bug, or a filter applied after exposure. The arm sizes, 8,200 versus 10,000 under an intended 50/50 split, also fail a sample ratio mismatch check badly. I'd fix the pipeline and rerun rather than ship either variant on this data.

**Follow-up probe:** If the imbalance were legitimate, as in observational data, how would you produce one fair comparison?

**Follow-up answer:** Standardise both arms to one device mix, such as the combined population (about 45% desktop): A ≈ 0.45 × 15% + 0.55 × 3% ≈ 8.4% and B ≈ 0.45 × 14% + 0.55 × 2.5% ≈ 7.7%. A wins, matching the within-segment comparison.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### SDS-B10-14 — Order values are right-skewed with mean $40 and standard deviation $60. Compute the approximate probability that the average of a random sample of 400 orders exceeds $45.

**Round:** Statistics · **Depth:** Foundation

**Strong answer signals**

- Applies the central limit theorem: the sample mean is approximately normal with standard error 60/√400 = $3.
- Computes z = (45 − 40)/3 ≈ 1.67 and P(Z > 1.67) ≈ 0.048.
- States assumptions: independent orders and finite variance; heavy tails or small samples slow convergence, especially in the tails.

**Model answer**

About 4.8%. Individual orders are skewed, but the central limit theorem says the average of 400 independent orders is approximately normal.

The standard error of the mean is σ/√n = 60/√400 = 60/20 = $3. So $45 is (45 − 40)/3 ≈ 1.67 standard errors above the mean, and P(Z > 1.67) ≈ 0.048. The skew doesn't change the centre or spread of the sample mean; it only affects how quickly the normal approximation becomes accurate.

The caveat: a standard deviation 1.5 times the mean implies a long right tail. At n = 400 the approximation is usually fine, but with heavier tails or a sample of 30 it can be noticeably off, especially for tail probabilities like this one. I'd also check independence: 400 orders from 50 repeat customers aren't 400 independent draws. A quick simulation by resampling historical orders would confirm the 4.8%.

**Follow-up probe:** How large would the sample need to be for the standard error to be $1?

**Follow-up answer:** Solve 60/√n = 1, so n = 60² = 3,600 orders. Because the standard error shrinks with √n, cutting it threefold from $3 to $1 needs nine times the sample.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B10-15 — A support queue receives on average 3 tickets per hour, arriving independently. Compute the probability of zero tickets in an hour and of six or more.

**Round:** Statistics · **Depth:** Foundation

**Strong answer signals**

- Models the hourly count as Poisson with λ = 3, using P(k) = e^−λ λᵏ / k!.
- Computes P(0) = e^−3 ≈ 0.050 and P(≥ 6) = 1 − P(≤ 5) ≈ 1 − 0.916 = 0.084.
- Checks assumptions: constant rate and independence; if variance exceeds the mean, uses negative binomial or time-varying rates.

**Model answer**

With independent arrivals at a constant average rate, I'd model the hourly count as Poisson with λ = 3. Zero tickets then has probability about 5.0%, and six or more about 8.4%.

The formula is P(k) = e^−3 × 3ᵏ / k!. For k = 0 that's e^−3 ≈ 0.0498. For six or more I take the complement of zero to five: the terms are 0.0498, 0.1494, 0.2240, 0.2240, 0.1680 and 0.1008, which sum to about 0.9161, so P(≥ 6) ≈ 0.084. So roughly one hour in twelve brings double the average load, which matters more for staffing than the mean.

Before trusting it, I'd check the data. Real queues have time-of-day patterns and bursts after incidents, so the variance often exceeds the mean. If it does, a negative binomial, or a Poisson with λ varying by hour, fits better and gives a fatter tail.

**Follow-up probe:** What is the probability of zero tickets in a 20-minute window?

**Follow-up answer:** Scale the rate to the window: λ = 3 × 20/60 = 1, so P(0) = e^−1 ≈ 0.37. Under the constant-rate assumption, Poisson rates scale linearly with window length.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### SDS-B10-16 — A fraud classifier on 1,000 transactions has TP = 80, FP = 20, FN = 40 and TN = 860. Compute accuracy, precision, recall and F1, and say which metric matters most.

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- Computes accuracy 940/1000 = 0.94, precision 80/100 = 0.80, recall 80/120 ≈ 0.67 and F1 ≈ 0.73.
- Explains that accuracy is inflated by the 88% negative class; a model flagging nothing scores 0.88.
- Ties the metric choice to costs of missed fraud versus review effort, and tunes the threshold accordingly.

**Model answer**

Accuracy is 0.94, precision 0.80, recall about 0.67 and F1 about 0.73; for fraud I'd focus on recall at a precision reviewers can sustain.

The arithmetic: accuracy = (80 + 860)/1,000 = 0.94. Precision = TP/(TP + FP) = 80/100 = 0.80. Recall = TP/(TP + FN) = 80/120 ≈ 0.667; we catch two thirds of fraud. F1 is the harmonic mean, 2 × 0.8 × 0.667 / (0.8 + 0.667) ≈ 0.727 (equivalently 160/220).

Accuracy looks great but mostly reflects the 880 legitimate transactions; a model that flags nothing still scores 0.88. Which metric matters depends on costs. If, say, a missed fraud costs $500 and reviewing an alert costs $5, I'd lower the threshold to raise recall even if precision falls, as long as reviewers have capacity. I'd pick it on validation data by expected cost, not F1, which weights both errors equally.

**Follow-up probe:** If you lower the decision threshold, which of the four counts can go up and which can go down?

**Follow-up answer:** Lowering the threshold flags more cases, so TP and FP can only stay the same or rise, while FN and TN can only stay the same or fall. Recall therefore cannot decrease; precision usually falls but can move either way.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### SDS-B10-17 — Explain the bias-variance trade-off, then diagnose a model with 2% training and 15% validation error, and another with 14% training and 15% validation error.

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- Defines bias as error from overly simple assumptions and variance as sensitivity to the training sample, plus irreducible noise.
- Diagnoses 2% vs 15% as high variance and 14% vs 15% as high bias, relative to the achievable error.
- Prescribes fixes: more data or regularisation for variance, richer features or models for bias, confirmed with learning curves.

**Model answer**

Expected prediction error splits into bias, variance and irreducible noise. Bias is error from a model too simple to capture the pattern; variance is how much the fitted model would change if I trained it on a different sample. More flexibility usually lowers bias and raises variance, so I want the complexity that minimises their sum on unseen data.

The first model, 2% training versus 15% validation error, has a large gap, the signature of high variance. I'd add data, regularise, simplify or use bagging. The second, 14% versus 15%, has almost no gap but high error, so it's high bias, assuming the achievable error is well below 14%. There I'd add features or interactions, or use a more flexible model.

The caveat: if irreducible error is around 13%, the second model is nearly as good as it gets. Learning curves would confirm the diagnosis.

**Follow-up probe:** What do the learning curves look like in each case as you add training data?

**Follow-up answer:** With high variance, training error rises and validation error falls as data grows, and the gap narrows, so more data helps. With high bias, both curves flatten close together at a high error, so more data alone won't help.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### SDS-B10-18 — Why use logistic rather than linear regression to predict whether a customer churns, and how do you interpret a logistic regression coefficient of 0.7?

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- Notes linear regression can predict outside 0–1 and its error assumptions don't suit a binary outcome.
- Explains logistic regression models log-odds linearly, is fit by maximum likelihood (log loss), and outputs probabilities via the sigmoid.
- Interprets 0.7 as multiplying the odds by e^0.7 ≈ 2.0 per unit, other features fixed, not doubling the probability.

**Model answer**

Because churn is binary, I want a valid probability, and logistic regression gives one by modelling the log-odds linearly and passing it through a sigmoid.

Linear regression on a 0/1 target, the linear probability model, can predict below 0 or above 1, its errors can't have constant variance, and it forces a feature to have the same effect on probability everywhere. Logistic regression is fit by maximum likelihood, which is the same as minimising log loss, which suits ranking and thresholding.

A coefficient of 0.7 means a one-unit increase in that feature, holding the others fixed, multiplies the odds of churn by e^0.7 ≈ 2.01. It does not double the probability. For example, a customer at 10% churn probability has odds of 0.11; doubling the odds to 0.22 takes the probability to about 18%, not 20%. It's associational unless the feature was randomised, and I'd check calibration on held-out data.

**Follow-up probe:** When is the linear probability model still a reasonable choice?

**Follow-up answer:** When the goal is an average effect rather than prediction, fitted probabilities stay well inside 0–1, and robust standard errors are used. It's common in A/B test regression adjustment and econometrics because coefficients read directly as percentage-point changes.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### SDS-B10-19 — You have two years of daily sales and want to forecast next month. Why might random 5-fold cross-validation overstate accuracy, and what split would you use instead?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Explains random folds let the model train on future and neighbouring correlated days, leaking information unavailable at prediction time.
- Proposes time-ordered validation: train on the past, validate on the following period, repeated with expanding or rolling windows.
- Matches the validation horizon to deployment and computes lag and rolling features using only past data.

**Model answer**

Random k-fold assumes rows are independent and exchangeable, which daily sales aren't, so it lets the model peek at the future and usually gives an optimistic score. I'd use a time-ordered split that mimics how the forecast will actually be made.

With random folds, a validation day in March has the day before and the day after in training, and those are highly correlated with it. The model can also learn later trends to predict earlier days. Lag and rolling features make it worse if they were computed on the full series. In production, none of that future information exists.

So I'd train on everything up to a cutoff and validate on the following month, then repeat with expanding windows, say four cutoffs, to see how stable the error is. If the forecast is made on the 1st for the whole next month, each validation window should be a full month at that horizon, not just the next day. The trade-off is fewer validation points and noisier estimates, so I'd report the spread across cutoffs, not one number.

**Follow-up probe:** When is ordinary k-fold still fine on data that has timestamps?

**Follow-up answer:** When the target doesn't depend on time, rows are independent and you don't expect drift, for example classifying images that merely carry upload dates. Even then, I'd group folds by entity, such as customer, so the same customer never appears in both training and validation.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### SDS-B10-20 — Weekly active users dropped 10% week over week on a dashboard. Walk through how you would investigate.

**Round:** Experimentation · **Depth:** Applied

**Strong answer signals**

- First rules out data problems: tracking or pipeline changes, metric definition changes, incomplete weeks, and late-arriving events.
- Checks whether the drop is unusual against seasonality and history, then segments by platform, version, region, channel and new versus returning.
- Lines timing up with releases, experiments, outages and marketing, quantifies each driver's share, and communicates early.

**Model answer**

I'd establish whether the drop is real, then whether it's unusual, then where it's concentrated, and only then why.

Real: did an event, a logging SDK or the WAU definition change? Is the latest week complete, or are late events still arriving? Did a pipeline fail for one platform or region? A surprising share of 10% drops turn out to be tracking breaks.

Unusual: I'd compare with the same week last year and with normal week-to-week variation, because a holiday week can easily move WAU by 10%.

Concentrated: I'd split the change by platform, app version, country, acquisition channel, and new versus returning users. For example, if new users fell 40% while returning users were flat, I'd look at acquisition, such as a paused campaign or an app-store ranking change, rather than the product itself. Then I'd line the timing up with releases, experiments, outages and marketing calendars.

I'd finish by quantifying each driver's share of the 10%, say 7 points from one Android release, and share an early update so nobody acts on the wrong story.

**Follow-up probe:** The drop is entirely on Android, in one app version. What do you do next?

**Follow-up answer:** Check whether that version changed crash rates, login, or tracking: compare crashes, sessions per user and events per session against the previous version. If users open the app but the activity event stopped firing, it's logging, so fix and annotate; if engagement really fell, roll back or hotfix.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})
