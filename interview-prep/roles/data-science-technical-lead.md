---
layout: "week"
status: "approved"
version: "1.9.0"
last_reviewed: "2026-12-05"
header_context: "Interview preparation"
back_label: "Interview prep"
back_url: "/interview-prep/"
toc_heading: "Interview sections"
pagination_label: "Interview prep hub"
pagination_url: "/interview-prep/"
title: "Data Science Technical Lead foundation interview bank"
description: "Two hundred guided questions with model answers for Data Science Technical Lead interviews."
summary: "Practise AI and data leadership across mathematical and optimization standards, unsupervised and rare-event products, uncertainty, fairness, governance, delivery, and business decisions."
permalink: "/interview-prep/roles/data-science-technical-lead/"
kicker_primary: "Data Science Technical Lead"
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

## Problem framing

### DSTL-B1-01 — Turn an ambiguous request to reduce churn into a model-ready problem.

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- Define user, decision, prediction unit, observation time, target, horizon, and intervention.
- Establish the current business baseline and cost/capacity constraints.
- Separate churn propensity from treatment effect when outreach changes outcomes.

**Model answer**

I'd turn it into a specific decision: which active subscribers should the retention team contact this week to reduce cancellations over the next 60 days. That forces me to pin down the user, the prediction unit (one account at a weekly snapshot), the observation time, the target (cancelled within the horizon, using no post-snapshot data), and the intervention we can actually take.

Next I'd get the baseline: today's churn rate, how the team currently picks who to call, and capacity, say 500 calls a week, plus the cost of an offer versus the value of a saved customer.

The key trap is that a high churn score isn't the same as being persuadable. If outreach changes outcomes, I'd use an uplift approach or at least a randomised holdout, so we measure customers saved, not just accurate predictions.

**Follow-up probe:** What label would you reject even if it is easy to calculate?

**Follow-up answer:** I'd reject labels that leak the outcome or the intervention, like an 'account closed' flag often recorded after a retention call, or 'no login in 7 days' when it just restates current inactivity. An easy label that doesn't match the decision or horizon is worse than useless.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### DSTL-B1-02 — When is a rule or dashboard better than a machine-learning model?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Use the simplest approach that meets decision quality, latency, and maintenance needs.
- Rules are strong when policy is explicit, data is sparse, and exceptions require auditability.
- Require measured incremental value over the baseline before accepting model complexity.

**Model answer**

A rule or dashboard is better whenever it meets the decision's quality, latency and maintenance needs, because every model adds monitoring, retraining and explanation cost. I start with the simplest thing and make the model earn its place.

Rules win when the policy is already explicit, like a regulatory threshold, when data is sparse or labels are rare, and when every exception must be auditable by someone outside the team. Dashboards win when a human makes the real decision and needs visibility, not an automated score. For example, if a fraud rule set catches 80% of losses and analysts can explain every hit, a model reaching 83% may not justify the extra operational burden.

So I'd require measured incremental value over that baseline, in business terms, on a fair holdout. The trade-off is that rules accumulate and go stale; if we're maintaining hundreds of hand-tuned exceptions, that's the signal a model may finally be cheaper.

**Follow-up probe:** How would you design a challenger test?

**Follow-up answer:** Run the rule as champion and the model as challenger on randomly assigned traffic, or score both in shadow on the same cases, with the primary metric, guardrails, sample size and decision threshold fixed upfront. Compare incremental value net of operating cost, over a period long enough to capture delayed outcomes.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

## Data reasoning

### DSTL-B1-03 — Why must you declare table grain before writing an analytical query?

**Round:** SQL · **Depth:** Foundation

**Strong answer signals**

- Grain defines what one row represents and which keys should be unique.
- It prevents one-to-many joins from multiplying facts and corrupting denominators.
- It guides aggregation, window partitions, and point-in-time joins.

**Model answer**

Because grain tells me what one row means, and without that I can't reason about whether my numbers are right. If an orders table is one row per order, then `order_id` must be unique, and I can test that before trusting anything.

The biggest practical reason is joins. If I join orders to order lines or payments, which are one-to-many, each order repeats and sums or counts quietly inflate. For example, an order with three line items gets its shipping fee counted three times, and a conversion rate's denominator is wrong.

Grain also decides how I aggregate, how I partition window functions, and how I do point-in-time joins. The check I'd run is a uniqueness test on the declared key before and after each join; if row counts jump unexpectedly, the grain changed.

**Follow-up probe:** Give an example where two valid tables have incompatible grains.

**Follow-up answer:** A daily account-balance snapshot is one row per account per day; a transactions table is one row per transaction. Both are valid, but joining them on account alone multiplies balances. You aggregate transactions to account-day first, then join on account and date.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### DSTL-B1-04 — How do you build a point-in-time correct feature from transaction history?

**Round:** SQL · **Depth:** Applied

**Strong answer signals**

- Anchor every feature to the prediction timestamp.
- Filter events to those available at that time and preserve effective/arrival timing.
- Validate with temporal tests and exclude late corrections unavailable online.

**Model answer**

I start by fixing the prediction timestamp for every training row, because each feature may only use what we would have known at that moment. If we score a customer at 9am on 1 March, 'spend in the last 30 days' uses transactions available by 9am that day, not ones that happened earlier but landed later.

That means keeping two times per event: when it happened (effective time) and when it reached our systems (arrival time), and filtering on arrival. For example, if card settlements arrive two days late, the online system genuinely won't see them, so training must mimic that lag. Late corrections and refunds that rewrite history are excluded unless they'd have been available online.

To verify, I'd write temporal tests asserting no feature uses data recorded after the cutoff, and compare offline-computed features with what the online system actually logged for the same entity and time. The main risk is a clean-looking batch table that already overwrites history and silently leaks.

**Follow-up probe:** How would you handle slowly changing customer attributes?

**Follow-up answer:** Store them as a type-2 slowly changing dimension with valid-from and valid-to timestamps, ideally plus recorded-at times, and join the version that was valid and known at the prediction timestamp. Never join today's snapshot to historical rows; that leaks later changes like a segment upgrade.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }}) · [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### DSTL-B1-05 — A KPI changes after a schema migration although row counts look similar. How do you investigate?

**Round:** SQL · **Depth:** Applied

**Strong answer signals**

- Compare definitions, keys, null semantics, filters, units, time zones, and late-arrival rules.
- Reconcile aggregates across old/new paths using controlled snapshots and key-level samples.
- Treat metric ownership and semantic contracts as part of the migration.

**Model answer**

My first assumption is that the meaning changed, not the volume, so I compare definitions before trusting either number. Similar row counts can hide a different key, new null handling, a changed filter, a unit switch from cents to dollars, or timestamps moving from local time to UTC, which shifts events across day boundaries. Late-arrival rules matter too: if the new pipeline cuts off at midnight instead of waiting six hours, recent days look lower.

Then I reconcile old and new paths on a frozen snapshot of the same source data. I compare aggregates by day and segment, then drill into key-level samples: keys present in only one path, and keys that match but with different values. For example, if revenue drops 3% and it's all in one region, a time-zone or currency issue is likely.

I'd also treat the metric definition as a contract with a named owner, so sign-off is part of the migration. Success is the KPI matching within an agreed tolerance, or a documented, approved reason why it shouldn't.

**Follow-up probe:** What would make you stop the rollout?

**Follow-up answer:** Unexplained differences above tolerance on a decision-critical metric, any duplicated or lost keys, or a discrepancy nobody can attribute. I'd also stop if downstream reports, targets or models consume the metric and their owners haven't signed off on the change.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

## Statistics and experimentation

### DSTL-B1-06 — Explain p-value, confidence interval, effect size, and power without mixing them up.

**Round:** Statistics · **Depth:** Foundation

**Strong answer signals**

- P-value measures extremeness under the null; it is not the probability the null is true.
- A confidence interval gives a range from a long-run coverage procedure and conveys precision.
- Effect size addresses practical magnitude; power is the probability of detecting a specified effect under assumptions.

**Model answer**

The p-value is the probability of seeing data at least as extreme as ours if the null hypothesis were true. It is not the probability that the null is true, and on its own it says nothing about how big the effect is.

A 95% confidence interval comes from a procedure that would cover the true value 95% of the time over repeated studies; practically, it shows the plausible range and how precise the estimate is. Effect size is the magnitude, like a 0.4-point lift in conversion, which tells you whether it matters. Power is the probability of detecting a specified true effect, say an 80% chance of detecting a 0.5-point lift, given sample size, variance and alpha.

The classic mix-up is reading a tiny p-value as a large effect; with huge samples, trivial effects become significant.

**Follow-up probe:** Which quantity should drive a product decision when they disagree?

**Follow-up answer:** The effect size and its confidence interval, judged against the minimum effect worth acting on given costs and risks. A significant result whose interval sits below that threshold isn't worth shipping, and a non-significant result from an underpowered test is inconclusive, not proof of no effect.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### DSTL-B1-07 — Design an A/B test for a new recommendation model.

**Round:** Statistics · **Depth:** Applied

**Strong answer signals**

- Choose randomization unit, eligibility, exposure, primary outcome, guardrails, and analysis window.
- Predefine minimum useful effect, sample size, stopping rule, and treatment policy.
- Check balance, sample-ratio mismatch, novelty, interference, attrition, and heterogeneous effects.

**Model answer**

I'd randomise at the user level, since recommendations shape whole sessions and users return, include only eligible users who would actually see the recommendation surface, and log exposure so the analysis matches who was treated. The primary outcome might be purchases per user, with guardrails like latency, diversity, returns and revenue.

Before launch I'd fix the minimum useful effect, sample size, analysis window, a fixed horizon or pre-registered sequential rule, and the decision policy, for example ship if conversion rises at least 1% relative with no guardrail breach. With an example baseline of 4% conversion, detecting a 1% relative lift needs a lot of traffic, which sets the duration.

During and after, I'd check sample-ratio mismatch, covariate balance, novelty effects by watching the trend over weeks, attrition, and heterogeneous effects such as new versus returning users. The main risk is interference: recommendations shift inventory and popularity for everyone, which can bias a simple user-level comparison.

**Follow-up probe:** What if users interact across treatment groups?

**Follow-up answer:** Then user randomisation breaks the no-interference assumption, so I'd use cluster randomisation by region, social cluster or market, or switchback designs over time. I'd accept wider intervals for an unbiased estimate, and check spillover by comparing control users who are heavily connected to treated users with those who aren't.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### DSTL-B1-08 — A stakeholder wants to stop an experiment early because the dashboard is positive. What do you do?

**Round:** Statistics · **Depth:** Leadership

**Strong answer signals**

- Explain peeking and the inflated false-positive risk under a fixed-horizon design.
- Use a pre-agreed sequential method or continue to the planned information threshold.
- Report uncertainty, guardrails, operational events, and practical significance.

**Model answer**

I wouldn't stop just because the dashboard is green, but I'd say yes quickly if we planned for it. First I'd explain peeking plainly: the test was designed for one look at a fixed sample. If you check daily and stop the first time it's significant, the false-positive rate can climb from 5% to well over 20%, so an early positive is weak evidence.

Then I'd offer a path. If we pre-registered a sequential method, like group-sequential boundaries or an always-valid confidence sequence, we use those boundaries and stop if one is crossed. If not, we continue to the planned sample size or information threshold; for example, if we're at 40% of planned traffic, I'd give a concrete date rather than a vague 'later'.

When we decide, I'd report the effect with its interval, not just a p-value, plus guardrails, any operational events like an outage or marketing campaign during the test, and whether the effect clears the practical threshold. Afterwards I'd make sequential designs the default for tests where early decisions are likely, so the trade-off between speed and error rate is chosen upfront, not under pressure.

**Follow-up probe:** When is stopping early still the right decision?

**Follow-up answer:** When a guardrail shows real harm to users, safety or revenue, stopping for harm is right. Also when a pre-registered sequential or futility boundary is crossed, or when an external event has invalidated the test.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

## Model development

### DSTL-B1-09 — Explain bias versus variance and how you diagnose each.

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- High bias appears as poor train and validation performance; high variance as strong train but weak validation.
- Use learning curves, simpler/stronger models, regularization, data, and error analysis.
- Separate model variance from invalid splits, leakage, or label noise.

**Model answer**

Bias is error from a model too simple to capture the pattern; variance is error from a model too sensitive to the particular training sample. High bias shows as poor performance on both training and validation; high variance as strong training but much weaker validation.

To diagnose, I plot learning curves. If both plateau at a poor level, more data won't help; I need better features or a stronger model. If there's a large gap that narrows with more data, regularisation, a simpler model or more data are the fixes. For example, 0.95 train AUC against 0.70 validation points to variance. Error analysis on the mistakes tells me where.

The catch is that a train–validation gap isn't always variance. Leakage, an invalid split or noisy labels can produce the same pattern, so I rule those out first.

**Follow-up probe:** Why can a more complex model have both lower bias and lower observed variance?

**Follow-up answer:** Because bias and variance aren't one dial. Ensembles like bagging, or boosting with early stopping and regularisation, average many learners, so they can fit more structure while being less sensitive to the sample. And with enough data, a flexible model's variance shrinks, so it can beat a simpler one on both.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### DSTL-B1-10 — Choose between logistic regression and gradient-boosted trees for a risk model.

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Compare baseline quality, nonlinearities, calibration, interpretability, latency, data size, and maintenance.
- Use leakage-safe validation and threshold decisions tied to cost.
- Do not assume the more complex model wins; quantify incremental value and explanation needs.

**Model answer**

I'd start with logistic regression as the baseline and move to gradient-boosted trees only if they show meaningful incremental value. Trees capture nonlinearities and interactions automatically and often win on large tabular data, but logistic regression is usually well calibrated, easy to explain, cheap to serve and simple to maintain.

The comparison must be fair: the same leakage-safe, time-based validation and the same features, evaluated where the decision happens. So beyond AUC, I'd set thresholds from costs, for example a missed default costing ten times a wrongly declined applicant, and compare expected loss at the operating point. If boosting cuts expected loss by 2%, I weigh that against explanation needs, latency and monitoring burden.

I'd also check calibration, since boosted scores often need recalibration. The risk of defaulting to the complex model is paying for complexity that fits noise; the risk of defaulting to the simple one is leaving value on the table, so the measured gap decides.

**Follow-up probe:** How would regulated review change your recommendation?

**Follow-up answer:** Regulated review expects clear reason codes, monotonic and stable relationships, and documented validation. I'd favour logistic regression or a scorecard, or boosting with monotonic constraints and stable explanations, accepting the complex model only if model-risk reviewers agree its adverse-action reasons are reliable.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### DSTL-B1-11 — For 1% positives and limited review capacity, which metrics matter?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Use precision/recall or PR-AUC, plus precision@K and recall@K at capacity.
- Select threshold with false-positive, false-negative, and review costs.
- Check calibration, prevalence, subgroup performance, and confidence intervals.

**Model answer**

With 1% positives, accuracy and even ROC-AUC can look great while the model is useless, so I'd focus on precision and recall, PR-AUC for overall ranking, and above all precision@K and recall@K where K is review capacity. If analysts can review 200 cases a day out of 20,000, the question is how many of those 200 are real and what share of all positives they catch.

Then I'd pick the threshold from costs: what a missed positive costs and what a false alarm costs in reviewer time and customer friction. For example, if a missed fraud costs £500 and a review costs £5, I'd accept many false positives up to capacity.

I'd also check calibration, because scores may drive prioritisation or reserves, and confirm validation prevalence matches production. Subgroup performance matters for fairness and coverage, and with so few positives I'd report confidence intervals, since precision@200 can swing a lot between samples.

**Follow-up probe:** Why is 99% accuracy nearly useless here?

**Follow-up answer:** Because a model that predicts 'negative' for everyone scores 99% accuracy while catching zero positives. Accuracy is dominated by the majority class, so it says nothing about the cases you care about or the cost of missing them.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### DSTL-B1-12 — How do you select a split strategy for customer and time-dependent data?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Match deployment: train on past and validate on future.
- Keep the same entity out of train and validation when memorization is possible.
- Fit preprocessing and feature selection inside each fold; protect a final test period.

**Model answer**

I pick the split that mimics deployment. If the model will score future behaviour, I train on the past and validate on a later period, often with rolling or expanding windows to check stability over time.

Second, when the same customer appears many times and the model could memorise customer-specific patterns, I keep each customer on one side only, using a grouped split, and I report new versus returning customers separately, as production will see both. For example, a churn model might score 0.85 AUC on a random row split and 0.72 on a proper time-and-customer split; the second is the honest number.

Third, all preprocessing, target encoding and feature selection are fitted inside each training fold, never on the full data. And I keep a final, untouched test period for one last check before release. The trade-off is less training data and noisier estimates, but that beats an optimistic number that collapses in production.

**Follow-up probe:** When would nested cross-validation be worth the cost?

**Follow-up answer:** When I'm tuning hyperparameters or selecting models heavily on a small dataset and need an unbiased estimate of the whole selection procedure, such as a regulated submission or a research comparison. With large data or a protected time-based test set, a single held-out set is usually enough.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### DSTL-B1-13 — Why can a high-AUC model still be unusable for decisions?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- AUC measures ranking, not probability accuracy or an operating threshold.
- Costs, capacity, calibration, subgroup behavior, and stability determine usefulness.
- Validate probabilities and choose thresholds on representative data.

**Model answer**

Because AUC only measures how well the model ranks positives above negatives across all thresholds. It doesn't say whether a score of 0.3 really means 30% risk, or how the model behaves at the single threshold you'll actually use.

Usefulness depends on the operating point. If capacity is 100 reviews a day, what matters is precision and recall in that top band, and a model with 0.90 AUC can still have poor precision there when positives are rare. If decisions use the probability directly, like pricing or expected loss, miscalibration costs money even with perfect ranking. And a model whose performance differs sharply across subgroups, or swings month to month, may be unusable for policy reasons.

So I'd validate calibration with reliability plots and Brier score, choose the threshold from costs and capacity on data representative of production, and check stability by segment and over time before anyone acts on the scores.

**Follow-up probe:** How would class weighting affect calibration?

**Follow-up answer:** Class weighting or oversampling changes the prevalence the model effectively learns, so predicted probabilities for the minority class are inflated. Ranking may be unaffected, but if probabilities matter I'd recalibrate on representative data, for example with Platt or isotonic scaling, or apply a prior correction.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

## Production and governance

### DSTL-B1-14 — Differentiate data drift, concept drift, and performance degradation.

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Data drift changes input distribution; concept drift changes the target relationship.
- Performance degradation is measured on outcomes and may occur with or without a drift alert.
- Use drift for diagnosis, not automatic retraining; require validation and rollout gates.

**Model answer**

Data drift is a change in the input distribution, like a new channel sending different customers. Concept drift is a change in the relationship between inputs and the target, so the same profile now carries different risk. Performance degradation is what we actually care about: worse results measured against real outcomes.

They don't line up neatly. Inputs can drift with no harm if the model generalises, and performance can fall with no input drift if the concept changes, say a new fraud tactic that looks like normal behaviour. For example, a PSI of 0.25 on income might fire an alert while precision stays flat.

So I use drift signals to diagnose and prioritise investigation, not to trigger automatic retraining, because retraining on shifted or broken data can make things worse. Any retrained model goes through the same validation gates, a comparison against the current model, and a controlled rollout before it replaces the incumbent.

**Follow-up probe:** What do you monitor before labels arrive?

**Follow-up answer:** Data quality and schema checks, input drift, prediction and score distributions, and proxy outcomes like early engagement or reviewer overrides. Where possible I'd also label a small, fast sample manually to estimate performance before full labels arrive.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### DSTL-B1-15 — Design the release path for a new scoring model.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Version data, features, code, model, thresholds, and contracts.
- Run offline gates, shadow or canary evaluation, human acceptance, and rollback-ready deployment.
- Monitor service, data, model, business, and fairness signals with clear ownership.

**Model answer**

I'd design it so every release is reproducible, gated and reversible. First, version everything that can change a decision: the training data snapshot, feature definitions, code, model artifact, thresholds, and the input/output contracts with consuming systems. A release is a bundle of those versions, not just a model file.

Then a staged path. Offline gates compare the candidate with the current model on a protected time-based test set, including calibration and subgroup slices. Next, shadow scoring on live traffic checks feature parity and latency without affecting decisions, then a canary, say 5% of traffic, with predefined success criteria. Before full rollout a named business owner signs off, and the previous model stays warm so rollback is a single switch.

In production I'd monitor five layers: service health like latency and errors, data quality and drift, score distributions, business outcomes, and fairness metrics, each with an owner and an alert threshold. The main risk is silent failure, such as a feature pipeline breaking while the service looks healthy, which is why data and score monitoring matter as much as uptime.

**Follow-up probe:** What must be reversible within minutes?

**Follow-up answer:** Traffic routing to the previous model version, threshold or policy changes, and any feature-flagged behaviour. That requires the previous model and its feature pipeline to stay deployed and compatible, so rollback is a configuration switch, not a rebuild.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Python]({{ '/interview-prep/cheat-sheets/python/' | relative_url }})

### DSTL-B1-16 — How do you communicate SHAP or feature importance responsibly?

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Describe model behavior, not causal effect.
- State the background data, correlation limitations, stability, and local/global scope.
- Pair explanations with error analysis, calibration, subgroup evidence, and domain review.

**Model answer**

I present SHAP as an explanation of how the model behaves, not of how the world works. A high SHAP value for 'number of support calls' means the model leans on that feature; it doesn't mean reducing calls would reduce churn. I say that explicitly, because people naturally read it causally.

I also state what changes the interpretation. SHAP values are relative to a background dataset, so I name it. Correlated features share or swap credit, so I group them or flag it; for example, if tenure and contract age are 0.9 correlated, the split of importance between them is fairly arbitrary. I check stability across retrains and bootstrap samples, and I keep local explanations of one decision separate from global importance across the population.

Finally, explanations never travel alone. I pair them with error analysis, calibration, subgroup performance and review by domain experts, who are often first to spot a feature acting as a proxy for something problematic. The risk is false confidence: a clean chart can make a weak or biased model look understood.

**Follow-up probe:** What would make an explanation misleading even if computed correctly?

**Follow-up answer:** An unrepresentative background dataset, correlated features splitting credit, a model that relies on leakage or a proxy, or one local explanation presented as a general rule. The computation can be exact while the story it suggests is wrong.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

## Leadership

### DSTL-B1-17 — Your team has five model ideas and capacity for two. How do you prioritize?

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Rank by decision value, feasibility, data readiness, risk, time to evidence, and reuse.
- Fund a baseline or discovery spike before large build commitments.
- Make trade-offs explicit, preserve stakeholder input, and define stop criteria.

**Model answer**

I rank ideas on a shared scorecard rather than by who argues hardest: decision value if it works, feasibility, data readiness, risk, time to first evidence, and reuse across projects.

In a previous role, a team I led had five requests and capacity for two. We scored them with the product leads in the room so their input shaped the weights. Two ideas were valuable but had no reliable labels, so instead of committing to builds we funded a two-week discovery spike on the more promising one to test data readiness and a baseline. The top two, a demand forecast and a lead-scoring model, went ahead with explicit stop criteria: if we couldn't beat the existing heuristic by an agreed margin within six weeks, we'd stop.

The forecast cleared the bar and cut stock-outs by about 8%. Lead scoring didn't, and we stopped it at week five, freeing capacity for the spike's follow-on. Some stakeholders were disappointed, so I published the scorecard and the reasoning, and committed to revisiting the backlog quarterly so deprioritised ideas had a clear route back.

**Follow-up probe:** How do you handle a politically important but low-evidence request?

**Follow-up answer:** I take it seriously but convert it into a small, time-boxed discovery spike with agreed evidence criteria rather than a full build. That respects the sponsor, makes the uncertainty visible, and gives everyone a fair point to decide whether to invest further or stop.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### DSTL-B1-18 — Two senior scientists disagree on model architecture. How do you resolve it?

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- Clarify the decision criteria and constraints before debating algorithms.
- Design the smallest fair experiment using shared data, metrics, and failure slices.
- Document the decision, dissent, follow-up trigger, and owner.

**Model answer**

I move the debate from algorithms to decision criteria. In a previous role, two senior scientists on a team I led disagreed between gradient-boosted trees with handcrafted features and a sequence-based neural network for a fraud problem, and the discussion was going in circles.

I got them to agree first on what 'better' meant: precision at our review capacity, latency under 50 ms, explainability for analysts, and maintenance cost. Then we designed the smallest fair experiment: the same time-based split, labels and metrics, plus agreed failure slices like new merchants, with two weeks each.

The neural model gained about 1.5 points of recall at capacity but doubled serving cost and was harder to explain. We chose boosting for launch and wrote a short decision record that included the dissenting view, a follow-up trigger, and an owner: if recall at capacity dropped more than two points as fraud patterns shifted, we'd revisit the sequence model, led by the scientist who had proposed it. Both felt heard, and we did revisit it eight months later with better data.

**Follow-up probe:** What if the statistically better model is operationally worse?

**Follow-up answer:** Then it isn't better for the decision. I'd put the operational costs, such as latency, reliability, maintenance and explainability, against the quality gain in business terms. If the gain doesn't pay for them, ship the simpler model and record the conditions under which the other would win.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### DSTL-B1-19 — How do you review a junior scientist's unexpectedly high validation score?

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- Start with target timing, duplicates, entity/time overlap, preprocessing leakage, and split design.
- Reproduce the pipeline and compare with simple baselines and ablations.
- Teach the reasoning without taking ownership away; add tests and review checkpoints.

**Model answer**

I treat it as a shared investigation, not an accusation, and start with the usual suspects: target timing, meaning features computed after the outcome; duplicates; the same entity or overlapping time windows in train and validation; preprocessing fitted on all the data, like target encoding before the split; and the split design itself.

In a previous role, a junior scientist on my team reported 0.97 AUC on a churn model when our baseline was around 0.75. Instead of taking over, I asked them to reproduce the pipeline from scratch while I reviewed, compare against a simple logistic baseline, and run ablations dropping the top features one at a time. One feature, days since last activity, was computed at extraction time, after many customers had already left. Removing it brought AUC to 0.79.

They presented the finding to the team, and we added an automated temporal-leakage test and a review checkpoint for any result that beats the baseline by a large margin. The outcome was an honest model and a scientist who now catches this kind of issue on their own.

**Follow-up probe:** Which evidence would persuade you the result is genuine?

**Follow-up answer:** It survives a clean time-based, entity-grouped split, holds on a later out-of-time period, degrades sensibly under ablations, has a plausible mechanism domain experts accept, and replicates when someone else rebuilds the pipeline. Ideally it also holds in a shadow test on live data.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### DSTL-B1-20 — Describe a project that failed or underperformed.

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- Own the decision and explain assumptions, evidence, warning signals, and business impact.
- Separate technical, data, product, and execution causes.
- Show the corrective action, reusable learning, and how future gates changed.

**Model answer**

In a previous role, I led a team building a model to predict which small-business customers would upgrade, and it underperformed. I own the decision to go straight to a complex model because offline results looked strong, about 0.82 AUC, and I assumed the sales team would act on the scores.

After launch, conversion from scored leads was barely better than the old rule, after roughly a quarter of effort. When we dug in, the causes separated clearly. Technically, the model was fine. The data was not: our label used an upgrade flag that sales often set retroactively, so it partly encoded their own prioritisation. On the product side, scores lived in a separate tool reps rarely opened. And in execution, I'd ignored a warning sign: only a third of reps used the scores during the pilot.

We rebuilt the label, embedded scores in the CRM, and ran a randomised rollout that then showed a 6% lift in upgrades. More importantly, I changed our gates: every project now needs a label audit, an adoption check in the pilot, and a baseline comparison before full build.

**Follow-up probe:** What would you do differently with half the original time?

**Follow-up answer:** I'd skip the complex model, put a simple baseline straight into the reps' workflow, and run a small randomised pilot. That would have exposed the label and adoption problems, the real causes, in weeks rather than months.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) · [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

## Batch 2 · Deep learning

### DSTL-B2-01 — When should a Data Science team choose deep learning over trees or linear models?

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Require a problem where representation learning, scale, unstructured data, or transfer provides measurable value.
- Compare against strong simple baselines under the same split, metrics, latency, cost, interpretability, and maintenance constraints.
- Factor data volume/quality, skills, hardware, iteration speed, and operational risk into the decision.

**Model answer**

I'd choose deep learning when representation learning gives a measurable advantage: unstructured inputs like images, text, audio or long event sequences, very large datasets, or when a pretrained model lets us transfer knowledge we couldn't learn ourselves. For typical tabular problems, well-tuned gradient-boosted trees are still usually as good or better, and much cheaper.

The decision has to come from a fair comparison: the same splits, metrics, and constraints on latency, cost, interpretability and maintenance. For example, on document classification a fine-tuned transformer might beat TF-IDF with logistic regression by 8 points of F1, which clearly justifies it; on a tabular credit model, a neural net that only matches boosting at triple the serving cost does not.

I'd also weigh the practical side: enough clean labelled data, whether the team can debug training, GPU availability and cost, iteration speed, and the operational risk of a less transparent model. So the simple baseline is the default, and deep learning has to earn its place on the metrics that drive the decision.

**Follow-up probe:** What evidence would make you reverse the deep-learning decision?

**Follow-up answer:** If the gain over a strong baseline disappears on out-of-time or subgroup tests, serving cost or latency breaks the budget, errors become hard to debug or explain to required reviewers, or retraining and maintenance slow delivery more than the quality gain is worth.

**Revision links:** [Deep learning]({{ '/interview-prep/cheat-sheets/deep-learning-neural-networks/' | relative_url }})

### DSTL-B2-02 — What must be versioned to reproduce a neural-network experiment?

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Data snapshot and split, labels, preprocessing, augmentation, tokenizer where relevant, code, config, seed, environment, and hardware/runtime.
- Architecture, initialization, optimizer, schedule, batch/accumulation, precision, checkpoints, and stopping rule.
- Metrics, slices, artifacts, and provenance; a random seed alone does not guarantee bitwise reproducibility.

**Model answer**

Everything that can change the result, not just the code and a seed. On the data side: the exact snapshot and split, label version, preprocessing, augmentation settings, and the tokenizer or vocabulary for NLP. Then the code commit, config, random seeds, and the environment: library, CUDA and driver versions, plus the hardware.

On the training side: architecture, initialisation, optimiser settings, learning-rate schedule, batch size and gradient accumulation, numeric precision, checkpoints and the early-stopping rule. For example, switching from fp32 to bf16, or from one GPU to eight with a different effective batch size, can move results noticeably.

Finally, the outputs: metrics, slice results, model artifacts, and provenance linking them back to every input. Even then, a seed alone doesn't guarantee bitwise reproducibility, because some GPU kernels are non-deterministic and floating-point summation order varies. So I aim for statistical reproducibility, running several seeds and reporting the spread, and enable deterministic modes when an audit needs exact replication.

**Follow-up probe:** Which differences are acceptable if exact reproducibility is impossible?

**Follow-up answer:** Metric differences within the normal seed-to-seed spread are acceptable if slice results and calibration stay within agreed tolerances. Differences that change model rankings, flip a release decision, or alter behaviour on critical slices are not, and need investigating.

**Revision links:** [Deep learning]({{ '/interview-prep/cheat-sheets/deep-learning-neural-networks/' | relative_url }})

### DSTL-B2-03 — How would you review a neural model that fails to learn?

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Verify labels, target alignment, input ranges, loss/activation compatibility, and a tiny-batch overfit test.
- Inspect gradients, activations, learning rate, initialization, frozen parameters, precision, and data-loader behavior.
- Compare with a trivial baseline and simplify until the failure boundary is isolated.

**Model answer**

I review it from the data inward, simplifying until the failure is isolated. First the basics: are labels correct and still aligned with inputs after shuffling or joins, are input ranges sensible, and does the loss match the output, for example a cross-entropy loss that expects logits while the model already applies softmax. Then the tiny-batch test: if the model can't drive loss near zero on ten examples, the bug is in the pipeline or model, not data volume.

Next, training dynamics. I'd inspect per-layer gradient norms for vanishing or exploding gradients, activation statistics for dead units, run a quick learning-rate sweep, confirm initialisation, check that parameters aren't accidentally frozen, look for NaNs or overflow from mixed precision, and verify the data loader isn't repeating batches or mis-ordering labels.

Throughout, I compare with a trivial baseline, like predicting the majority class or a linear model on the same features. If the network can't beat it, I strip the model down until it does, then add complexity back one piece at a time. As a lead, I'd turn this into a checklist the team runs before escalating.

**Follow-up probe:** Why is overfitting a tiny sample a useful diagnostic?

**Follow-up answer:** A model with enough capacity should memorise a handful of examples almost perfectly. If it can't, the problem isn't generalisation or data volume but a bug in labels, loss, gradients, optimiser or data loading, so it cheaply separates plumbing failures from modelling ones.

**Revision links:** [Deep learning]({{ '/interview-prep/cheat-sheets/deep-learning-neural-networks/' | relative_url }})

### DSTL-B2-04 — Decide between frozen features, partial unfreezing, and full fine-tuning.

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Start from task/data similarity, label volume, compute, latency, and catastrophic-forgetting risk.
- Frozen features are cheapest; partial unfreezing adapts later layers; full fine-tuning offers capacity at greater cost/risk.
- Use staged experiments, discriminative learning rates where appropriate, and a held-out evaluation.

**Model answer**

I decide from how similar the target task and data are to pretraining, how many labels I have, compute and latency budgets, and how much catastrophic forgetting of general ability matters.

Frozen features are cheapest: train a small head on fixed embeddings, which works well with few labels and a similar domain. Partial unfreezing adapts the later layers, which hold more task-specific features, while keeping early general features stable. Full fine-tuning gives the most capacity but costs more compute, needs more data, and risks overfitting and forgetting.

In practice I run it as a staged experiment. Say I have 2,000 labelled images: start frozen as the baseline, then unfreeze the top blocks with discriminative learning rates, lower for earlier layers, and only try full fine-tuning if a meaningful gap remains. Parameter-efficient methods like LoRA or adapters are a worthwhile middle option. Every stage is compared on the same held-out set, and I keep a final untouched test set, because the main risk is overfitting a small validation set through repeated comparisons.

**Follow-up probe:** How would domain shift change your plan?

**Follow-up answer:** Large domain shift, like natural photos to medical scans, makes frozen features less useful, so I'd expect to unfreeze more or fine-tune fully, possibly after continued self-supervised pretraining on unlabelled in-domain data. I'd also evaluate on the shifted slices specifically, not just the aggregate.

**Revision links:** [Deep learning]({{ '/interview-prep/cheat-sheets/deep-learning-neural-networks/' | relative_url }})

### DSTL-B2-05 — What production metrics matter for a neural model beyond accuracy?

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Latency percentiles, throughput, saturation, memory, cost, availability, and fallback behavior.
- Calibration, subgroup errors, robustness, drift, and delayed business outcomes.
- Model/data versions, rollback, hardware/kernel compatibility, and operational ownership.

**Model answer**

Beyond accuracy, I group what matters into service, model and operational health. Service: latency percentiles, especially p95 and p99 rather than the average, throughput, GPU or CPU saturation, memory, cost per thousand predictions, availability, and defined fallback behaviour when the model is slow or down.

Model: calibration if scores feed decisions, subgroup error rates, robustness to noisy inputs, input and output drift, and the delayed business outcomes the model is meant to move. For example, a model that improves offline F1 by two points but raises p99 latency from 80 to 300 ms might lose more conversions than it gains.

Operational: knowing which model and data versions are live, a tested rollback, compatibility with the target hardware and kernels, since quantisation or a driver change can alter outputs, and a clear owner for alerts outside working hours. The trade-off I watch is quality against cost and latency, so I set explicit budgets for both before deployment rather than discovering them in production.

**Follow-up probe:** Which metric could block deployment even when offline quality improves?

**Follow-up answer:** A p99 latency breach of the SLO, unacceptable cost per request, a calibration or subgroup regression on a critical population, or incompatibility with production hardware. Any of these can block release even when aggregate offline quality improves.

**Revision links:** [Deep learning]({{ '/interview-prep/cheat-sheets/deep-learning-neural-networks/' | relative_url }})

## Batch 2 · NLP

### DSTL-B2-06 — Frame an enterprise text-classification problem with ambiguous and evolving labels.

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Define decision, taxonomy owner, multilabel/unknown behavior, annotation policy, and escalation path.
- Establish classical baseline, representative time/source/language splits, and label-quality audits.
- Version taxonomy and map migrations; monitor new intents, ambiguity, and reviewer disagreement.

**Model answer**

I'd frame it around the decision first, say routing support tickets to the right team, and get a named taxonomy owner on the business side, because the labels will keep changing. Together we'd decide whether items can carry multiple labels, how unknown or out-of-scope text is handled, the annotation policy for ambiguous cases, and an escalation path when annotators disagree.

Before anything fancy I'd build a classical baseline, like TF-IDF with logistic regression, evaluated on splits that reflect reality: later time periods, each source system, and each language. I'd audit label quality by double-labelling a sample; if annotators agree only 70% of the time on some classes, that label noise roughly caps the measurable performance there.

Because labels evolve, I'd version the taxonomy and keep mappings when classes split or merge, so historical data can be migrated. In production I'd monitor the unknown rate, clusters of low-confidence items that may be new intents, and reviewer disagreement. The main risk is blaming the model for what is really a taxonomy problem.

**Follow-up probe:** How would you measure taxonomy quality separately from model quality?

**Follow-up answer:** Taxonomy quality: inter-annotator agreement per class, human confusion between classes, the rate of 'doesn't fit' items, and how often owners request changes. Model quality is then measured against adjudicated labels, so you can tell definition errors from model errors.

**Revision links:** [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }})

### DSTL-B2-07 — How do you build a trustworthy NLP labeling program?

**Round:** LLMs and NLP · **Depth:** Leadership

**Strong answer signals**

- Create operational definitions, positive/negative examples, edge cases, and adjudication rules.
- Measure inter-annotator agreement by label and slice; sample for coverage rather than convenience.
- Protect privacy, version instructions and datasets, audit disagreements, and feed model errors back without contaminating evaluation.

**Model answer**

Trust comes from clear definitions, measured agreement and careful governance. I start with operational definitions for each label, with positive and negative examples, documented edge cases and an adjudication rule for disagreements, written with the domain experts who own the decision.

Then I measure inter-annotator agreement, using Cohen's kappa or Krippendorff's alpha, per label and per slice, not just overall, because 0.8 overall can hide 0.4 on a rare but important class. Sampling is deliberate: stratified across sources, languages, time periods and rare classes, rather than whatever is easiest to pull.

Governance matters as much. I minimise and redact personal data before annotators see it, version guidelines and datasets so every label traces back to the instructions it was made under, and regularly audit disagreements to refine definitions. Model errors are great for finding hard examples, but they go into the training pool only; the evaluation set stays independently sampled, otherwise it gets skewed by the model's own weaknesses. The trade-off is cost, so I double-label a sample sized to estimate agreement reliably rather than everything.

**Follow-up probe:** What does low agreement tell you before model training?

**Follow-up answer:** That the definitions or guidelines are unclear, the label is inherently subjective, or annotators lack context. It caps achievable model performance, so I'd fix definitions, merge or split labels, or rethink the task before spending on training.

**Revision links:** [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }})

### DSTL-B2-08 — Choose among translation, multilingual models, and language-specific models.

**Round:** LLMs and NLP · **Depth:** Leadership

**Strong answer signals**

- Compare language coverage, label availability, privacy, domain terms, latency, cost, and maintenance.
- Translation centralizes modeling but adds errors and dependency; multilingual models share capacity; specialist models may win critical languages.
- Evaluate per language and dialect with fallback/review paths; never report only an aggregate.

**Model answer**

I'd choose per language based on coverage, labels and risk rather than one approach for everything. The inputs are which languages and dialects we need, labelled data per language, privacy limits on sending text to a translation service, domain terminology, latency, cost, and the maintenance burden of several models.

Translation into one pivot language centralises modelling and reuses one well-labelled model, but it adds translation errors, latency and an external dependency, and can mangle domain terms. A multilingual model shares capacity across languages and often transfers well to low-resource ones, which makes it a sensible default. A language-specific model may win where a language is critical, high-volume and well-labelled. For example, if 60% of traffic is in one language, a specialist there plus a multilingual model for the long tail is a reasonable mix.

Whatever we pick, I evaluate per language and, where it matters, per dialect, with human review or fallback paths for weak languages. I never report only an aggregate score, because a strong majority language can hide very poor performance elsewhere.

**Follow-up probe:** How do you prioritize languages for launch?

**Follow-up answer:** By traffic and business value, weighed against readiness and risk: available evaluation data, measured quality per language, and the cost of errors. I'd launch where quality is proven and route weaker languages to human review until they meet the bar.

**Revision links:** [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }})

### DSTL-B2-09 — Why can BLEU, ROUGE, or perplexity be insufficient for a business NLP system?

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Reference-overlap or likelihood metrics may not capture factuality, task completion, safety, or usefulness.
- Pair automatic metrics with task-specific checks, human rubrics, error slices, and operational outcomes.
- Define the decision each metric supports and avoid cross-dataset comparisons without context.

**Model answer**

Because they measure overlap with a reference or how likely text is under a model, not whether the output achieves the business goal. A summary can score well on ROUGE while stating a wrong fact, and a fluent, low-perplexity answer can still be unsafe, incomplete or useless. Valid outputs worded differently from the reference also get penalised.

So I pair automatic metrics with task-specific checks, like factual consistency with the source, schema validity or required fields, plus human rubric scoring on a sample, error analysis by slice, and operational outcomes such as resolution rate or time saved. For example, for a support-reply assistant I'd track agent edit rate and customer satisfaction, not just BLEU.

I'm also explicit about the decision each metric supports: cheap automatic metrics for regression testing during development, human review for release decisions. And I avoid comparing scores across datasets or tokenisers without context, because BLEU and perplexity aren't comparable across them.

**Follow-up probe:** What metric would you use for entity extraction versus summarization?

**Follow-up answer:** For entity extraction, entity-level precision, recall and F1, with exact or partial span-matching rules fixed upfront. For summarisation, factual consistency with the source, coverage of key points and human rubric ratings, with ROUGE only as a weak supporting signal.

**Revision links:** [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }})

## Batch 2 · Transformers

### DSTL-B2-10 — How do you explain transformer-family choice to a product team?

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Map encoder, decoder, or encoder-decoder strengths to the task and output contract.
- Compare quality, context, latency, memory, throughput, fine-tuning data, licensing, and deployment environment.
- Use workload benchmarks and a simple baseline; do not choose by parameter count alone.

**Model answer**

I explain it by the job and the output the product needs. Encoder models, like the BERT family, read the whole input and produce representations, so they're excellent for classification, extraction and search embeddings. Decoder models generate text token by token and suit open-ended generation, chat and following instructions. Encoder-decoder models map one sequence to another, like translation or structured summarisation.

Then I compare candidates on what the product actually cares about: quality on our task, context length needed, latency, memory and throughput at expected traffic, how much labelled data we have for fine-tuning, licensing terms, and whether it must run in our cloud, on-premise or on a device. For example, classifying a million tickets a day is a very different workload from drafting a few thousand customer emails.

Finally, I insist on a benchmark on our own data and workload, alongside a simple baseline like TF-IDF or a small fine-tuned model, rather than choosing by parameter count or leaderboard rank. The trade-off I make clear to the product team is usually flexibility versus cost, latency and control.

**Follow-up probe:** Which family would you shortlist for high-throughput classification?

**Follow-up answer:** A small fine-tuned encoder, such as a distilled BERT-style or modern efficient encoder, possibly quantised, for strong accuracy at low latency and cost. I'd compare it with a classical baseline and consider a decoder LLM only if the labels need reasoning or few-shot flexibility.

**Revision links:** [Transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }}) · [NLP]({{ '/interview-prep/cheat-sheets/nlp/' | relative_url }})

### DSTL-B2-11 — Why does a longer context window not automatically solve document understanding?

**Round:** LLMs and NLP · **Depth:** Leadership

**Strong answer signals**

- Attention cost, KV memory, latency, and lost-in-the-middle behavior grow with context.
- Irrelevant or conflicting text can reduce quality; position and truncation policies matter.
- Retrieval, chunking, summaries, and task-specific long-context evaluation remain necessary.

**Model answer**

Because fitting the whole document in the window doesn't mean the model uses it well. Long context costs more: full attention compute grows roughly quadratically with length, the KV cache grows linearly and eats memory, and latency and cost rise. Quality also degrades in known ways; models often use the beginning and end best and miss details in the middle, the 'lost in the middle' effect.

More text isn't always more information either. Irrelevant or conflicting passages can distract the model, and the order of content and what gets truncated at the limit change the answer. For example, a 200-page contract may have an amendment on page 150 overriding a clause on page 10; including everything doesn't guarantee the model resolves that correctly.

So retrieval, sensible chunking, hierarchical summaries and structured extraction still matter, often combined with long context rather than replaced by it. And I insist on task-specific long-context evaluation, with answers placed at different positions and questions that combine distant sections, instead of trusting the advertised window size.

**Follow-up probe:** What experiment compares long context with retrieval fairly?

**Follow-up answer:** Use the same model, documents and questions with known answers at varied positions, including multi-hop ones. Compare full long-context against tuned retrieval at reported cost, measuring accuracy, citation faithfulness, latency and cost per query, and break errors down by answer position and document length.

**Revision links:** [Transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }})

### DSTL-B2-12 — Explain prefill versus decode and why the distinction matters commercially.

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Prefill processes the input largely in parallel and scales with prompt length; decode generates tokens sequentially.
- They stress compute, memory bandwidth, KV cache, and batching differently.
- Cost and capacity planning need input/output distributions, concurrency, latency SLOs, and cache memory—not only average tokens.

**Model answer**

Prefill is when the model processes the whole prompt, largely in parallel, and builds the KV cache; its cost scales with prompt length and it's mostly compute-bound. Decode generates output one token at a time, each step reading the weights and the growing KV cache, so it's sequential and typically memory-bandwidth-bound.

That matters commercially because they stress hardware differently. Prefill drives time to first token; decode drives tokens per second and how long a request holds GPU memory. Batching helps decode a lot, but KV cache memory limits how many requests fit at once. For example, a RAG workload with 8,000-token prompts and 200-token answers is prefill-heavy, while a report generator with short prompts and 3,000-token outputs is decode-heavy, and they need different hardware and pricing assumptions.

So for cost and capacity planning I use the real distributions of input and output lengths, concurrency, separate latency SLOs for first token and full response, and KV cache memory, not average tokens per request, because averages hide the tails that blow up memory and latency.

**Follow-up probe:** How would very long outputs change your bottleneck?

**Follow-up answer:** Decode becomes the bottleneck: each request holds its KV cache and batch slot far longer, so memory bandwidth and cache capacity cap concurrency and latency grows with output length. I'd look at output limits, speculative decoding, KV cache paging or quantisation, and output-token pricing.

**Revision links:** [Transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }}) · [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})

### DSTL-B2-13 — A smaller GQA model nearly matches a larger MHA model. What evidence decides deployment?

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Compare task/safety slices, calibration, robustness, context behavior, and statistical uncertainty.
- Benchmark latency percentiles, throughput, concurrency, memory, power, and total cost on target hardware.
- Include licensing, tooling, quantization support, operational maturity, and rollback.

**Model answer**

The decision rests on evidence across quality, efficiency and operations, measured on our tasks and hardware. 'Nearly matches' has to hold where it matters: task and safety slices, calibration if we use confidences, robustness to messy inputs, behaviour at long context, and the statistical uncertainty on the gap, because a one-point difference on 500 examples may be noise.

On efficiency, GQA shares key-value heads across query heads, which shrinks the KV cache and usually helps memory and throughput at long context and high concurrency. But I'd benchmark on target hardware: latency percentiles, throughput at realistic concurrency, memory, power, and total cost per million tokens. For example, if the smaller model serves three times the concurrent users per GPU at equivalent quality, that's usually decisive.

Then the practical factors: licensing, tooling and inference-engine support, quantisation compatibility, operational maturity, and tested rollback. I'd deploy through a canary with the larger model as fallback and compare live outcomes before fully switching.

**Follow-up probe:** How would traffic shape alter the winner?

**Follow-up answer:** Long prompts and high concurrency favour the GQA model, because its smaller KV cache fits more requests per GPU. Low, bursty traffic with short contexts narrows the efficiency gap, so idle cost and small-batch latency matter more and the quality difference may decide.

**Revision links:** [Transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }})

## Batch 2 · LLM and Generative AI

### DSTL-B2-14 — A stakeholder asks to replace every classifier with an LLM. How do you respond?

**Round:** LLMs and NLP · **Depth:** Leadership

**Strong answer signals**

- Return to decisions, error costs, explainability, latency, privacy, and current baseline.
- Use LLMs where language variability or low-shot flexibility creates measured value; retain deterministic or smaller models where they meet the contract.
- Propose a bounded comparison with explicit quality, safety, cost, and operational gates.

**Model answer**

I'd welcome the ambition but go back to what each classifier decides and must guarantee. For every use case: the cost of errors, explainability or audit requirements, latency, privacy and data residency, and how good the current baseline already is. A fraud model answering in 20 ms with reason codes has a very different contract from a ticket-tagging model.

LLMs earn their place where language is varied and messy, labels are scarce, or categories change often, so few-shot flexibility saves real retraining work. Where a small model or deterministic rule already meets the contract, replacing it adds cost, latency and non-determinism for no benefit. For example, moving a classifier handling 10 million requests a day to an LLM could raise cost by orders of magnitude for a one-point accuracy gain.

So I'd propose a bounded comparison on two or three candidate use cases, with quality, safety, cost-per-decision, latency and operational-support gates agreed upfront. That gives the stakeholder a fast, evidence-based answer and avoids a blanket migration that would be hard to reverse.

**Follow-up probe:** Which use case would you reject immediately and why?

**Follow-up answer:** High-volume, low-latency decisions with strict audit needs, like real-time payment fraud scoring or credit decisions. An LLM adds cost, latency and non-determinism and makes adverse-action explanations harder, while existing models already meet the contract.

**Revision links:** [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})

### DSTL-B2-15 — Choose among prompt engineering, RAG, LoRA/QLoRA, and full fine-tuning.

**Round:** LLMs and NLP · **Depth:** Leadership

**Strong answer signals**

- Diagnose whether the gap is instruction, knowledge, domain language, output style, or model capability.
- Choose the least complex intervention and define data/evaluation requirements before training.
- Account for freshness, privacy, serving compatibility, rollback, and continuous maintenance.

**Model answer**

I'd diagnose the gap before picking a technique. Is the model failing to follow instructions, missing knowledge, unfamiliar with domain language, producing the wrong style, or genuinely lacking capability? Each points to a different fix.

Instruction and format problems usually yield to prompt engineering, examples and structured outputs. Missing or fast-changing knowledge, like product policies, calls for RAG, because it stays fresh and can cite sources. Consistent style, domain jargon or a narrow high-volume task may justify LoRA or QLoRA, which are cheaper to train and swap than full fine-tuning. Full fine-tuning is for deep behavioural change when we have the data, compute and team to sustain it. For example, if 70% of a support assistant's errors are outdated policy answers, fine-tuning won't fix it; retrieval will.

I choose the least complex intervention that closes the gap, and define the evaluation set and data requirements before training anything. I also weigh freshness, privacy of training data, serving support for adapters, rollback, and maintenance, since tuned models need redoing when the base model changes.

**Follow-up probe:** What result would prove fine-tuning was unnecessary?

**Follow-up answer:** If a strong prompt with examples, or prompt plus retrieval, matches the fine-tuned model on the held-out evaluation set within noise, at acceptable cost and latency. Running that non-training baseline first is the test; matching it means fine-tuning only added maintenance.

**Revision links:** [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})

### DSTL-B2-16 — Design an organization-wide LLM evaluation program.

**Round:** LLMs and NLP · **Depth:** Leadership

**Strong answer signals**

- Create versioned use-case datasets with deterministic metrics, human rubrics, safety cases, slices, and baselines.
- Separate development, release, and audit sets; control contamination and judge versions.
- Define owners, severity gates, review cadence, cost/latency budgets, regression triage, and promotion/rollback evidence.

**Model answer**

I'd build it as shared infrastructure with clear ownership, not a single benchmark. Each use case gets a versioned dataset of representative cases, with deterministic checks where possible, like schema validity or exact answers, human rubrics for subjective quality, safety and adversarial cases, slices by language or segment, and a baseline to compare against.

I'd separate three sets: a development set teams iterate on freely, a release set used only for go/no-go decisions, and a held-back audit set used rarely to detect overfitting to the others. Contamination control means keeping these out of prompts, fine-tuning data and shared logs, and any LLM judge is versioned and calibrated against human labels, since changing the judge changes the scores.

Governance makes it work: a named owner per use case, severity levels so a safety failure blocks release but a minor style regression doesn't, a review cadence, cost and latency budgets, regression triage, and documented promotion and rollback evidence. For example, an upgrade ships only if no severity-one cases regress and the rubric score stays within an agreed margin.

**Follow-up probe:** How do teams contribute cases without turning the set into an ungoverned dump?

**Follow-up answer:** Through a contribution process: each case uses a template with source, expected behaviour, severity and owner, is reviewed for duplicates, privacy and label quality, and enters the development set first. Only curated, stable cases are promoted to release sets, and stale cases are pruned periodically.

**Revision links:** [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})

### DSTL-B2-17 — What are the limits of LLM-as-judge?

**Round:** LLMs and NLP · **Depth:** Applied

**Strong answer signals**

- Judges can be position-, verbosity-, style-, model-, and prompt-biased and may miss domain errors.
- Calibrate against blinded human labels, randomize order, use explicit rubrics, measure agreement, and retain raw reasons.
- Use judges as one signal, not sole authority for safety or high-stakes correctness.

**Model answer**

LLM judges are useful for scale but biased in predictable ways. They can favour a particular position in pairwise comparisons, prefer longer and more confident answers, reward styles similar to their own, shift with prompt wording, and often miss domain errors, like a wrong dosage or legal clause that reads fluently.

So I calibrate a judge before trusting it: collect blinded human labels on a representative sample and measure agreement, for example Cohen's kappa by slice; randomise answer order and score both orders; use an explicit rubric with defined criteria; and keep the judge's raw reasons so disagreements can be audited. If agreement with experts is, say, 0.85 on tone but 0.5 on correctness, I'd only use it for tone.

The judge is one signal among several. For safety or high-stakes correctness, I rely on deterministic checks and expert review, with the judge used for triage. I also version the judge model and prompt, since an upgrade can silently shift every score.

**Follow-up probe:** When is pairwise judging stronger than absolute scoring?

**Follow-up answer:** Pairwise is stronger when differences are subtle or quality is subjective, such as comparing two model versions, because relative judgments are more consistent than absolute scores. Absolute scoring suits fixed pass thresholds or tracking one system over time.

**Revision links:** [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})

### DSTL-B2-18 — How do you evaluate hosted versus self-hosted LLMs for a portfolio of use cases?

**Round:** LLMs and NLP · **Depth:** Leadership

**Strong answer signals**

- Segment workloads by quality, sensitivity, latency, context, volume, and availability needs.
- Model total cost including idle capacity, engineering, upgrades, monitoring, support, and provider risk.
- Run representative benchmarks and design routing/fallback so the decision is not irreversible.

**Model answer**

I'd segment the portfolio rather than make one decision for everything. Each workload is characterised by required quality, data sensitivity, latency, context length, volume and availability. A high-volume, low-sensitivity classification job and a low-volume, highly sensitive legal-drafting tool may well land on different sides.

Then total cost, not just price per token. Self-hosting means GPUs that sit idle off-peak, engineering to build and run inference, upgrades as better open models appear, monitoring, security and on-call support. Hosted means usage fees plus provider risk: price changes, deprecations, rate limits and outages. As an illustrative example, a steady workload of a few hundred million tokens a day might justify self-hosting, while spiky, low-volume workloads rarely do.

I'd run representative benchmarks on our own tasks, measuring quality, latency and cost under realistic load, and decide per segment. Crucially, I'd put a routing layer with a common interface and fallbacks in front of everything, so workloads can move between providers and self-hosted models without rewriting applications. That keeps the decision reversible as prices and models change.

**Follow-up probe:** Which data-handling fact could override a cheaper option?

**Follow-up answer:** Whether the provider retains, logs or trains on our data, where it is processed and stored relative to residency rules, and whether contracts and regulation permit sending that data class at all. If a cheaper option fails those, it's disqualified regardless of price.

**Revision links:** [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})

### DSTL-B2-19 — How do you prevent framework enthusiasm from driving architecture?

**Round:** LLMs and NLP · **Depth:** Leadership

**Strong answer signals**

- Require a problem statement, baseline, measurable success, and explicit constraints before tool selection.
- Use small reversible spikes and architecture decision records comparing alternatives.
- Set standards for evaluation, security, ownership, operability, and decommissioning.

**Model answer**

I make the problem, not the tool, the first artefact. Before any framework is chosen, the team writes a short problem statement, the current baseline, measurable success criteria, and explicit constraints like latency, data sensitivity and who will operate it. That alone filters out many 'let's adopt the new framework' proposals.

In a previous role, a team I led wanted a new orchestration framework for an internal assistant. Rather than block it, we ran a two-week, reversible spike comparing it with a plain API-plus-code implementation on the same evaluation set, and recorded the outcome in an architecture decision record. The framework added layers of abstraction and made tracing harder, while quality was identical, so we chose the simpler path and saved an estimated month of integration work.

I also set standards any tool must meet before it becomes shared: evaluation support, security review, a named owner, operability like logging and versioning, and a decommissioning plan. The trade-off is some friction for enthusiastic engineers, so I keep it proportional: spikes are cheap and encouraged, while platform adoption needs evidence.

**Follow-up probe:** How do you keep innovation speed without creating platform sprawl?

**Follow-up answer:** Allow cheap, time-boxed experiments in a sandbox with light approval, but require a decision record, owner and operating standards before anything becomes shared infrastructure. Keep a small supported 'paved road' and review it regularly, retiring tools that lose their owners or users.

**Revision links:** [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }}) · [Transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }})

### DSTL-B2-20 — A model upgrade silently changes output behavior across teams. What do you do?

**Round:** Incident response · **Depth:** Leadership

**Strong answer signals**

- Freeze or roll back routing, identify affected versions/use cases, and communicate scope.
- Replay versioned cases, compare schemas/safety/task slices, and reconcile downstream effects.
- Add pinning, compatibility contracts, canaries, change notices, and release ownership before retrying.

**Model answer**

First I contain it: freeze or roll back routing to the previous model version for affected traffic, identify which use cases and teams are on the new version, and send a clear scope message even before we know the root cause. In a previous role, a team I led saw a provider model upgrade change JSON formatting and refusal behaviour, breaking two downstream parsers and quietly shifting a classification flow.

Next we replayed our versioned evaluation cases through old and new versions, comparing schema validity, safety behaviour and task slices, and worked with downstream owners to reconcile effects such as records mis-tagged during the incident. About 4% of outputs failed schema validation, concentrated in one use case.

Before retrying, we added version pinning so upgrades are explicit, compatibility contracts per consuming team, canary rollouts with automated checks, change notices to subscribed teams, and a named release owner for model upgrades. Two weeks later the upgrade went through the canary with no incidents. My takeaway was that a model version is a dependency like any library and needs the same release discipline.

**Follow-up probe:** Which evidence determines whether the upgrade can be restored safely?

**Follow-up answer:** Replay results showing versioned cases pass at or above the previous version on schemas, safety and critical slices, sign-off from affected downstream owners, a clean canary on live traffic with monitoring in place, and a tested rollback ready if behaviour shifts again.

**Revision links:** [LLM and Generative AI]({{ '/interview-prep/cheat-sheets/llm-generative-ai/' | relative_url }})


## Batch 3 · Embeddings and vector search

### DSTL-B3-01 — When should a team choose sparse, dense, or hybrid retrieval?

**Round:** RAG and retrieval · **Depth:** Applied

**Strong answer signals**

- Start from query types, corpus language, exact-token needs, semantic variation, freshness, latency, and permission constraints.
- Use sparse retrieval for strong lexical signals, dense retrieval for semantic matching, and hybrid only when evaluation shows complementary gains.
- Define a representative benchmark and operational budget before selecting an architecture or vendor.

**Model answer**

I choose from the queries and the corpus, not from fashion: sparse retrieval when exact tokens matter, dense when people paraphrase, and hybrid only when a benchmark shows the two find different relevant documents. So I first profile the query mix. Part numbers, error codes and clause IDs reward BM25; natural-language questions with vocabulary mismatch reward dense. I also check corpus languages, how fresh the index must be, the latency budget, and whether permission filters work cleanly in each index.

Before picking an architecture or vendor, I build a representative benchmark and an operating budget. For example, say 500 real queries with labelled evidence and a p95 target of 150 ms. If BM25 gets recall@20 of 0.71, dense gets 0.78, and reciprocal rank fusion gets 0.86 because the two retrieve different documents, hybrid has earned its place.

The trade-off is operational: hybrid means two indexes, fusion tuning, and twice the work keeping deletes and permissions in sync, so I only pay that cost when the gain holds up slice by slice.

**Follow-up probe:** Which query slices would you use to prove that hybrid retrieval adds value?

**Follow-up answer:** I would slice by exact-identifier queries, paraphrased natural-language questions, rare domain terms or acronyms, multilingual or code-switched queries, and recently added documents. Hybrid proves its value if it matches the best single retriever on each pure slice and clearly beats both on the mixed slices.

**Revision links:** [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }})

### DSTL-B3-02 — Lead the selection of an embedding model for a multilingual enterprise corpus.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Define languages, domains, query-document asymmetry, context length, vector size, licensing, hosting, privacy, and cost constraints.
- Evaluate on in-domain relevance judgments and hard negatives by language and business slice, not only public leaderboard averages.
- Include index size, encoding throughput, migration effort, versioning, and rollback in the decision record.

**Model answer**

I'd treat this as a constrained decision: write down the hard constraints first, then pick the best remaining model on our own labelled data, not on a leaderboard average. Constraints include which languages we serve and their volumes, the domains such as legal or engineering, query-document asymmetry (short queries against long passages, so models with query and passage modes matter), context length versus our chunk size, vector dimension, licensing for commercial use, whether we can self-host given privacy and residency rules, and cost.

Evaluation uses in-domain relevance judgments with hard negatives, like the same policy written for a different country, reported per language and business slice. As an invented example, a model can top the public average yet drop our Polish recall@20 from 0.82 to 0.69, and only per-language reporting shows that.

The decision record also covers operations. Say 20 million chunks at 1,024 float32 dimensions is roughly 82 GB before replicas, and about half that at 512 dimensions. I'd include encoding throughput for full re-embedding, migration effort, model and index versioning, and rollback by keeping the old index live until the new one passes shadow queries. The main risk is lock-in to a hosted model that gets deprecated, which forces another full re-embed.

**Follow-up probe:** How would you handle a model that wins overall but regresses the lowest-volume language?

**Follow-up answer:** I treat that language as a gate, not something averaged away: each language gets a minimum floor. If it regresses, options are routing that language to the incumbent or a specialist model, adding BM25 hybrid for it, or fine-tuning, and if none works, a business owner explicitly accepts the regression in writing.

**Revision links:** [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }})

### DSTL-B3-03 — Define the evaluation and acceptance criteria for a new ANN index.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Create exact-search ground truth and measure recall@K, ranking quality, filtered-query correctness, latency percentiles, throughput, and memory.
- Set slice-specific thresholds for tenants, languages, document types, and rare-query classes rather than relying on a single average.
- Require repeatable index builds, versioned parameters, capacity evidence, and a rollback path before production approval.

**Model answer**

I approve a new ANN index only against exact-search ground truth, judged per slice, with operational evidence and a rollback path. First I run brute-force nearest-neighbour search on a sample of real queries using the same embeddings, then measure recall@K of the ANN against it, ranking quality on labelled data, latency percentiles at target throughput, memory, and build time. Filtered queries get their own check, because graph indexes like HNSW can return too few or wrong results when a tenant or permission filter is very selective.

Thresholds are set by slice, not as one average. As an example, overall recall@10 of 0.97 can hide a small tenant with a restrictive filter sitting at 0.80, or a language or rare query class that degrades badly. Each of those slices needs its own floor, and failing any one blocks approval.

For production I require repeatable builds with versioned parameters such as M, efConstruction, efSearch and quantization settings, capacity evidence at peak load plus headroom, and the previous index kept warm for rollback. The core trade-off is recall against latency and memory; quantization saves a lot of memory but usually needs a rescoring step to recover recall.

**Follow-up probe:** Why is end-to-end answer quality alone insufficient for approving an ANN change?

**Follow-up answer:** Because the reranker and LLM can mask retrieval losses on an easy test set, and end-to-end scores are noisy and slow to move. A recall drop on filtered or rare queries may barely change average answer quality yet cause missing evidence or permission bugs later. Component metrics catch the regression and show exactly where it came from.

**Revision links:** [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }})

### DSTL-B3-04 — How do you govern authorization metadata in a retrieval platform shared by teams?

**Round:** RAG and retrieval · **Depth:** Leadership

**Strong answer signals**

- Define canonical ownership and semantics for tenant, principal, classification, retention, and source-access fields.
- Make missing or invalid authorization metadata fail closed and test enforcement across ingestion, retrieval, caches, and context assembly.
- Audit schema changes, access decisions, and index synchronization while minimizing sensitive data in logs.

**Model answer**

I govern authorization metadata as a shared contract: every field has a canonical meaning and a named owner, and anything missing or invalid is denied by default. The core fields are tenant, principal or group ACLs, classification, retention class, and a reference to source access, with written semantics, for example whether group membership is resolved at ingestion or at query time.

In a previous role, a team I led ran a retrieval platform shared by five product teams. After a connector upgrade, one source began emitting empty ACL fields, and the platform default treated those documents as visible to the whole tenant. I took ownership, switched the policy to fail closed, and quarantined bad documents at ingestion. We added enforcement tests at retrieval, at the answer cache, and at context assembly, because a cached answer can bypass the index filter entirely. Within a quarter, the quarantine rate fell below 0.5% and red-team tests found zero cross-permission retrievals.

We also audited schema changes through review, logged access decisions with document IDs and policy versions rather than content, and monitored the lag between a permission change at the source and the index. The trade-off is that failing closed hides some legitimate content, so we tracked quarantine volume and pushed fixes upstream.

**Follow-up probe:** Which team should own a permission-field migration, and what evidence must they provide?

**Follow-up answer:** The platform team owns it as schema owner, with source owners attesting to values. Evidence: a mapping of old to new semantics, backfill reconciliation counts, negative access tests passing before and after, a dual-read comparison showing no widened access, and a tested rollback plan.

**Revision links:** [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }}) · [RAG security and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### DSTL-B3-05 — Make a build-versus-buy decision for the vector-search layer.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Compare required scale, filtering, hybrid search, consistency, tenancy, availability, observability, portability, and team operating capability.
- Model total cost including data movement, replicas, index rebuilds, support, incident load, and exit or migration cost.
- Run a bounded proof against the real corpus and workload, then record assumptions, rejected options, and review triggers.

**Model answer**

My default is to buy unless a requirement we can't compromise on rules managed options out, and I decide with a bounded proof on our real workload. The comparison covers scale in vectors and queries per second, filtering under permissions, hybrid search, consistency for deletes, multi-tenancy, availability, observability, portability, and honestly whether our team can operate it at 3 a.m.

In a previous role I led this decision for about 50 million chunks. On list price, one managed service looked about 40% cheaper than self-hosting. Once we modelled data movement, replicas for availability, full index rebuilds whenever we changed embedding models, support, expected incident load and exit cost, the gap mostly closed. We ran a two-week proof on our real corpus and query log: one vendor lost recall on restrictive tenant filters, and self-hosting needed roughly one and a half engineers to run. We bought the other managed option and recorded our assumptions, the rejected options, and review triggers such as cost per query or vector count crossing set limits. We launched in six weeks at a p95 of about 120 ms.

The main risk is lock-in, which we reduced by keeping our own source of truth and embeddings so we could rebuild elsewhere.

**Follow-up probe:** What requirement would make a seemingly cheaper managed service unacceptable?

**Follow-up answer:** Failing a hard requirement: data residency or customer-managed keys for regulated tenants, deletes not becoming invisible within our required window, or recall collapsing on filtered queries under real permission rules. If any of those fails, a lower price is irrelevant.

**Revision links:** [Embeddings and vector search]({{ '/interview-prep/cheat-sheets/embeddings-vector-search/' | relative_url }})


## Batch 3 · Document ingestion, chunking, and indexing

### DSTL-B3-06 — Define contracts and ownership for a multi-source ingestion program.

**Round:** RAG and retrieval · **Depth:** Leadership

**Strong answer signals**

- Inventory sources, owners, formats, update and deletion semantics, permissions, data quality, retention, and expected service levels.
- Define a canonical document model and versioned stage contracts for parsing, provenance, chunking, embedding, indexing, and publication.
- Assign operational ownership, reconciliation metrics, quarantine handling, replay procedures, and change-review triggers.

**Model answer**

I'd start with an inventory and a canonical document model, then make every pipeline stage a versioned contract with a named owner. For each source we record the owner, formats, how updates and deletions are signalled, the permission model, data quality, retention rules, and the expected service level.

In a previous role, a team I led inherited an ingestion program with about twelve sources, including wikis, ticketing and file shares, where failures belonged to nobody. We defined a canonical document with a stable ID, source version, ACL, provenance and content hash, and put versioned contracts between parsing, chunking, embedding, indexing and publication. Each stage got an operational owner and reconciliation metrics, such as daily source counts against indexed counts. Bad documents went to quarantine instead of being silently dropped, and we could replay any stage from raw storage. Within two months, reconciliation gaps fell from roughly 4% to under 0.3%, and detecting a broken connector went from days to hours.

We also set change-review triggers for format changes, new permission models and schema bumps. The trade-off is more process upfront, which slowed onboarding a new source by about a week, but it removed a whole class of silent data problems.

**Follow-up probe:** What should happen when a source owner cannot provide reliable deletion events?

**Follow-up answer:** Fall back to periodic full-listing reconciliation: compare the source's current inventory with the index and delete anything missing, with an agreed and disclosed staleness bound. If the source cannot even provide a reliable listing, it stays out of scope for sensitive or regulated content.

**Revision links:** [Ingestion, chunking, and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }})

### DSTL-B3-07 — Design an experiment to choose chunking strategy and size.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Hold the corpus, embedding model, retriever, and evaluator stable while comparing structural, semantic, parent-child, and fixed-window variants.
- Measure retrieval relevance, evidence completeness, citation precision, answer quality, latency, index size, and duplicate concentration.
- Analyze results by document type and query class, then select a policy with explicit exceptions rather than one global number.

**Model answer**

I'd run a controlled comparison where only the chunking policy changes. The corpus snapshot, embedding model, retriever settings, reranker, prompt and evaluator stay fixed, and the variants are structural chunks following headings and sections, semantic chunks, parent-child where small chunks are retrieved but the parent section is returned, and fixed windows of, say, 256, 512 and 1,024 tokens with overlap.

I measure retrieval relevance as recall of labelled evidence, evidence completeness meaning whether the retrieved text holds every fact needed, citation precision, answer quality, latency, index size, and duplicate concentration, where the top results are crowded with overlapping copies of the same passage. Then I analyse by document type and query class, because results usually differ. In an invented example, 512-token windows might win on short FAQs while parent-child wins on long policies where answers span several sections.

So the output is a policy with explicit exceptions, for example structural chunking by default and row-group chunking for tables, rather than one global number. The main risk is overfitting to the evaluation set, which I check by confirming the choice on a held-out query set.

**Follow-up probe:** How would you prevent the evaluation answers from leaking into the chunking decision?

**Follow-up answer:** Split queries into a development set for tuning and a locked test set evaluated once at the end. Label evidence as source spans independent of chunk boundaries so no variant is favoured, and keep graders blind to which variant produced each result.

**Revision links:** [Ingestion, chunking, and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }})

### DSTL-B3-08 — Establish lineage, deletion, and retention controls for a RAG corpus.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Trace every chunk to source identity, source version, parser, chunker, embedding model, index version, and access policy.
- Define deterministic deletion and replacement behavior across raw storage, derived artifacts, indexes, caches, backups, and evaluation samples.
- Prove controls with reconciliation and negative retrieval tests, while documenting legal or policy owners for retention decisions.

**Model answer**

Every chunk needs a lineage record, and deletion must be a deterministic process I can prove rather than best effort. Lineage ties each chunk to its source ID, source version, parser version, chunker version, embedding model, index version, and the access policy applied.

For deletion and replacement, a delete event or a reconciliation finding triggers removal from raw storage, extracted text, embeddings, every index version including shadow indexes, answer and semantic caches, and evaluation samples that copied the text. Backups either age out on a documented schedule or use per-source encryption keys that can be destroyed. Replacements write the new version and retire the old one atomically, so users never retrieve both. Legal hold is an explicit flag that overrides deletion, and the retention rules belong to named legal or policy owners, not to engineers.

To prove it works, I run daily reconciliation between source and index counts and negative retrieval tests. For example, we delete a canary document containing a unique phrase and assert that no query returns it after the agreed window, say 24 hours. The trade-off is extra storage and pipeline complexity for lineage, but without it a deletion request becomes an investigation.

**Follow-up probe:** How do you demonstrate that a deleted source is no longer answerable from stale caches?

**Follow-up answer:** Plant a canary document with a unique phrase, query it until answers are cached, delete the source, then after the deletion window replay exact and paraphrased queries through every cache layer and confirm no answer or citation appears. Including document or index versions in cache keys makes invalidation automatic.

**Revision links:** [Ingestion, chunking, and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }})

### DSTL-B3-09 — Scope support for tables, images, and scanned documents.

**Round:** RAG and retrieval · **Depth:** Leadership

**Strong answer signals**

- Start from user tasks and evidence requirements, then measure how often each content type affects critical answers.
- Compare native extraction, OCR, layout-aware parsing, table serialization, multimodal models, and human fallback with quality and cost evidence.
- Ship explicit supported and unsupported cases with confidence checks instead of implying universal document understanding.

**Model answer**

I scope this from user tasks: support the content types that actually drive critical answers, and say clearly what we don't support. The first step is measuring how often answer evidence lives in tables, images or scans for the questions that matter.

In a previous role, a team I led built an assistant for finance analysts. Sampling critical questions, we found about 30% depended on tables, around 10% on scanned contracts, and under 5% on diagrams. We compared native PDF extraction, OCR, layout-aware parsing, serialising tables to Markdown, multimodal page descriptions, and human fallback, using accuracy on labelled questions and cost per page. We shipped layout-aware table support and OCR for scans with a confidence threshold, so low-confidence pages were flagged as possibly incomplete. Diagrams were declared unsupported in the product. Accuracy on table questions went from about 55% to 85% on our evaluation set.

The main trade-off was cost: running a multimodal model on every page cost roughly ten times more, so we used it only on pages the cheaper parser flagged. We tracked accuracy per content type afterwards so the supported list stayed honest.

**Follow-up probe:** When is excluding a difficult document type the responsible product decision?

**Follow-up answer:** When errors are costly and you cannot reach or even measure acceptable accuracy, such as handwritten scans in a compliance workflow. Excluding them, telling users clearly, and routing to a human is more responsible than producing confident wrong answers.

**Revision links:** [Ingestion, chunking, and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }})

### DSTL-B3-10 — Plan capacity and change management for incremental indexing.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Forecast source growth, update bursts, embedding throughput, index-build time, storage, replicas, and deletion or compaction work.
- Separate freshness SLOs from backfill objectives and reserve capacity for retries, migrations, and incident replay.
- Use versioned shadow indexes, reconciliation gates, controlled cutover, and observable rollback for material changes.

**Model answer**

I plan capacity from a forecast of change, not just corpus size, and treat material index changes like deployments with shadow indexes and rollback. The forecast covers source growth, update bursts such as month-end or bulk migrations, embedding throughput per GPU or API rate limit, index build time, storage, replicas, and deletion and compaction work, since graph indexes accumulate tombstones that need cleaning.

I separate the freshness SLO from backfill objectives. For example, 95% of updates searchable within 15 minutes is a freshness target, while re-embedding 40 million chunks in five days is a backfill target, and they must not compete. Say normal load is 200,000 updates a day with bursts of two million; I'd reserve about 30% headroom for retries, migrations and incident replay so a backfill never starves freshness.

For material changes, such as a new embedding model or index parameters, I build a versioned shadow index, pass reconciliation gates on document counts and recall against the current index, cut over by swapping an alias, and keep the old index ready for observable rollback. The trade-off is temporarily doubled storage during cutover, which has to be in the capacity plan.

**Follow-up probe:** Which freshness metric would you present to a business owner?

**Follow-up answer:** The share of source changes, including deletions, that are searchable within the agreed window, for example 98% within 15 minutes, plus the age of the oldest unprocessed change. It directly answers how stale an answer could be.

**Revision links:** [Ingestion, chunking, and indexing]({{ '/interview-prep/cheat-sheets/document-ingestion-chunking-indexing/' | relative_url }})


## Batch 3 · RAG architecture, retrieval, and generation

### DSTL-B3-11 — Choose among RAG, fine-tuning, long-context prompting, and deterministic search.

**Round:** RAG and retrieval · **Depth:** Leadership

**Strong answer signals**

- Separate knowledge freshness, behavior adaptation, reasoning, exact lookup, latency, cost, privacy, and audit requirements.
- Prefer the simplest approach that satisfies the task, and combine techniques only when their distinct contribution is measurable.
- Define baselines, excluded uses, evaluation criteria, and an exit path before committing to a platform.

**Model answer**

I separate the requirements first, then choose the simplest approach that meets them. Fresh knowledge with citations points to RAG; changing behaviour, format or tone points to fine-tuning; a small bounded document set may just need long-context prompting; and exact lookups like order status belong in deterministic search or a database query. I also weigh latency, cost, privacy and audit needs.

In a previous role, a team wanted to fine-tune a model on product manuals to answer support questions. I asked for baselines before committing. Deterministic search on error codes solved about 40% of queries, RAG with citations handled most of the rest, and fine-tuning added little factual accuracy while being impossible to refresh weekly as manuals changed. We shipped search plus RAG, defined excluded uses such as warranty or legal advice, and documented an exit path from the vendor. Later we added a small fine-tune only for output format, after measurement showed an eight-point gain in format compliance.

The trade-off with combining techniques is more cost and more to evaluate, so each component had to show its distinct contribution through an ablation before it stayed in.

**Follow-up probe:** What problem does fine-tuning solve that document retrieval does not?

**Follow-up answer:** Fine-tuning changes behaviour: output format, tone, domain terminology, task skills like classification, or getting a smaller, cheaper model to match a larger one. It is poor at supplying fresh, citable, permission-scoped facts, which is retrieval's job.

**Revision links:** [RAG architecture]({{ '/interview-prep/cheat-sheets/rag-architecture-retrieval-generation/' | relative_url }})

### DSTL-B3-12 — Review a proposed RAG architecture before implementation.

**Round:** System design · **Depth:** Advanced

**Strong answer signals**

- Trace authenticated scope, ingestion lineage, retrieval, authorization, reranking, context assembly, generation, citations, and feedback end to end.
- Challenge hidden coupling, unbounded fan-out, silent fallbacks, provider lock-in, sensitive logging, and missing deletion or rollback paths.
- Require measurable contracts for quality, latency, cost, safety, ownership, and failure behavior at each boundary.

**Model answer**

I'd trace one authenticated request end to end and, at every boundary, ask for a contract and a defined failure behaviour. The path runs from user identity and scope, through ingestion lineage, retrieval, authorization filtering, reranking, context assembly, generation and citations, to feedback capture.

Then I challenge the usual weak spots. Hidden coupling, such as a reranker tuned to one chunk size. Unbounded fan-out, like query expansion that can fire twenty sub-queries. Silent fallbacks, for example answering without context when the vector store times out. Provider lock-in, prompts and documents logged in plain text, and missing paths for deletion or index rollback.

Each boundary needs measurable contracts for quality, latency, cost, safety, ownership and failure behaviour. As an example, retrieval returns at most 50 candidates within 150 ms at p95, context assembly stays under 4,000 tokens, citation precision stays above an agreed target, and any timeout leads to an abstention rather than an unsupported answer. I'd verify the design with a load test and failure injection before launch. The trade-off is slower initial delivery, but it is much cheaper to fix these on a whiteboard than after an incident.

**Follow-up probe:** Which architecture gap is most likely to appear only after the first production incident?

**Follow-up answer:** Silent fallbacks: when retrieval fails, the model quietly answers from its own memory, and happy-path testing never shows it; it surfaces during an outage. Missing deletion paths are the runner-up, surfacing at the first legal deletion request.

**Revision links:** [RAG architecture]({{ '/interview-prep/cheat-sheets/rag-architecture-retrieval-generation/' | relative_url }})

### DSTL-B3-13 — Set stage-level budgets and contracts across retrieval, reranking, and generation teams.

**Round:** RAG and retrieval · **Depth:** Leadership

**Strong answer signals**

- Translate the user SLO and quality target into bounded latency, candidate, token, cost, and error budgets for each stage.
- Define versioned request and response schemas, provenance fields, timeout behavior, degradation modes, and owner-facing dashboards.
- Use integration and replay tests to prevent one team's optimization from silently shifting cost or quality to another stage.

**Model answer**

I start from the user-level SLO and quality target and split them into budgets that each team owns. For example, a 3-second p95 might allow 300 ms for retrieval returning 100 candidates, 250 ms for reranking down to eight passages, at most 4,000 input tokens, and about two seconds for generation, plus a cost ceiling per query and an error budget for each stage.

In a previous role, the retrieval team raised candidates from 50 to 200 to improve recall, which doubled reranking latency and broke our end-to-end p95. Nobody had done anything wrong by their own metric. I introduced versioned request and response schemas with provenance fields, explicit timeouts and degradation modes, so if reranking timed out we passed the top 20 by retrieval score. Every owner got a dashboard showing their stage against budget. We also added replay tests on a fixed query set that measured cross-stage effects before merge. Within two sprints p95 was back under target, and we had no further silent cost or quality shifts over the next two quarters.

The risk is that rigid budgets block good changes, so any team can renegotiate a budget with replay evidence.

**Follow-up probe:** How would you resolve a dispute between retrieval recall and generation latency owners?

**Follow-up answer:** Turn it into a shared trade-off curve: replay a fixed query set at several candidate counts and plot end-to-end quality against p95 latency and cost. Pick the point that meets the user SLO with the best quality; if they still disagree, I decide and record why.

**Revision links:** [RAG architecture]({{ '/interview-prep/cheat-sheets/rag-architecture-retrieval-generation/' | relative_url }})

### DSTL-B3-14 — Define product behavior for answerability, abstention, and citations.

**Round:** RAG and retrieval · **Depth:** Leadership

**Strong answer signals**

- Agree on which tasks require evidence, which sources are authoritative, and what insufficient or conflicting evidence should look like to users.
- Set separate costs and thresholds for false answers and false abstentions by risk tier.
- Validate citation support and usability with domain reviewers, and provide escalation or search-result alternatives where needed.

**Model answer**

I define this with product, domain and risk owners as explicit policy, because a wrong answer and an unnecessary abstention are both failures, with different costs. We agree which tasks require evidence, which sources are authoritative, and what users see when evidence is insufficient or conflicting, for example: I found two policies that disagree, here are both.

Thresholds are set by risk tier. For a high-risk task like benefits eligibility, a false answer might cost ten times a false abstention, so the confidence bar is high; for low-risk how-to questions we lean toward answering. In a previous role, our HR assistant abstained on about 25% of questions and usage dropped. After we introduced tiers, low-risk abstention fell to around 8%, while the wrong-answer rate in the high-risk tier stayed under 1% in reviewer samples.

Citations were checked with domain reviewers for support, meaning the passage really backs the claim, and for usability, meaning a deep link to the exact section. Where the assistant abstains, users get escalation to a person or the relevant search results instead of a dead end. We kept sampling after launch to verify both rates held.

**Follow-up probe:** When should the system return sources without synthesizing an answer?

**Follow-up answer:** When the task is high-risk and the evidence is partial or conflicting, when users need the exact authoritative wording such as a legal clause, or when retrieval is solid but faithful synthesis cannot be guaranteed. Ranked sources with snippets are safer there.

**Revision links:** [RAG architecture]({{ '/interview-prep/cheat-sheets/rag-architecture-retrieval-generation/' | relative_url }}) · [RAG evaluation]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### DSTL-B3-15 — Govern conversation memory and personalization in a RAG product.

**Round:** RAG and retrieval · **Depth:** Leadership

**Strong answer signals**

- Define which data is session-only, durable, user-editable, derived, or prohibited, with explicit consent and retention rules.
- Keep memory separate from authoritative retrieved evidence and reapply tenant and permission checks on every request.
- Evaluate topic shifts, stale preferences, shared accounts, deletion, correction, and personalization harms across user slices.

**Model answer**

I govern memory with a clear classification: session-only, durable, user-editable, derived, or prohibited, each with its own consent and retention rule. Conversation context is session-only; stated preferences like language are durable and editable; inferred traits need explicit consent; and sensitive inferences such as health are prohibited.

Memory must stay separate from authoritative evidence. It can shape a query or the tone of an answer, but it is never cited as a source, and tenant and permission checks run again on every request. In a previous role, our memory feature resurfaced a summary of a document the user had since lost access to. I changed the design to store references instead of content and recheck access on each use; follow-up red-team tests found no further leaks.

We also evaluated topic shifts, stale preferences, shared accounts, deletion and correction, and personalization harms by user slice, for example whether new users got worse results than established ones. The trade-off is that tighter rules mean less personalization, so we measured whether each memory type actually improved outcomes before keeping it.

**Follow-up probe:** Who owns the decision to retain a derived user preference, and what evidence is required?

**Follow-up answer:** The product owner, with privacy or legal sign-off, not the engineer who built the inference. Evidence: measured user benefit, a consent mechanism, a retention period, user ability to view and delete it, and a check that it does not harm any user slice.

**Revision links:** [RAG architecture]({{ '/interview-prep/cheat-sheets/rag-architecture-retrieval-generation/' | relative_url }}) · [RAG security and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})


## Batch 3 · RAG evaluation, security, and production

### DSTL-B3-16 — Build a sustainable RAG evaluation program rather than a one-time benchmark.

**Round:** RAG and retrieval · **Depth:** Leadership

**Strong answer signals**

- Create governed datasets from real tasks with representative, long-tail, unanswerable, adversarial, permission, and regression cases.
- Assign owners for labels, metric definitions, judge calibration, slice coverage, dataset versioning, and release thresholds.
- Connect offline component metrics, human review, online feedback, incidents, and drift monitoring without treating any one signal as truth.

**Model answer**

I run evaluation as a product with owners, versioned datasets and release thresholds, not a spreadsheet someone built once. The datasets come from real tasks and deliberately include representative, long-tail, unanswerable, adversarial and permission cases, plus regression cases taken from incidents.

In a previous role, we had a 300-question benchmark built at launch. Six months later its scores kept rising while user complaints also rose, which told me the benchmark had drifted from reality. I assigned owners: domain leads for labels, data scientists for metric definitions and for calibrating the LLM judge against human labels, with a target agreement such as kappa of 0.7, and the platform team for dataset versioning and slice coverage. Release thresholds were set per slice. We refreshed part of the set monthly from production logs and incidents. Within two quarters, offline scores tracked online thumbs-down rates, which they had not done before.

We connected offline component metrics, human review, online feedback, incidents and drift monitoring, and treated disagreement between them as a signal to investigate, never trusting one number. The trade-off is ongoing labelling cost, which we budgeted like any other platform cost.

**Follow-up probe:** How do you prevent the benchmark from becoming overfitted and unrepresentative?

**Follow-up answer:** Keep a sealed held-out set that only release owners run, refresh a share of cases each cycle from fresh, traffic-weighted production samples, retire saturated items, and treat divergence between offline gains and online outcomes as an overfitting alarm.

**Revision links:** [RAG evaluation and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### DSTL-B3-17 — Define a release gate for a major RAG change.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Require versioned candidate identity, reproducible component and end-to-end evaluation, security tests, capacity evidence, and rollback readiness.
- Set non-compensating thresholds for critical permissions, safety, and high-risk slices alongside aggregate quality, latency, and cost targets.
- Use ablations, shadow traffic, or canaries where safe, and record acceptance, known limitations, and post-release monitoring owners.

**Model answer**

A major RAG change ships only when an exactly versioned candidate passes reproducible evaluations and non-negotiable gates, with rollback ready. Candidate identity means pinned versions of the embedding model, index, chunker, prompts, reranker and LLM, so the thing we tested is the thing we release.

The gate requires reproducible component metrics like retrieval recall, end-to-end quality, security tests for prompt injection and permission leakage, capacity evidence at peak load, and a rehearsed rollback. Critical thresholds are non-compensating: zero cross-permission leaks, and no regression beyond an agreed margin on safety or high-risk slices, regardless of the aggregate. For example, a change that gains four points overall but loses six on a regulated slice is blocked.

Where it is safe, I use ablations to understand what drove the change, shadow traffic to compare outputs, and a canary at about 5% with stop conditions. The record captures the acceptance decision, known limitations, and who owns post-release monitoring. The trade-off is slower releases, but it stops one team's good news from hiding another slice's damage.

**Follow-up probe:** Which regression should block release even if business-success metrics improve?

**Follow-up answer:** Any permission or tenant-isolation leak, meaning a user retrieving content they are not authorized to see, and any meaningful regression on a regulated or safety-critical slice. Business gains cannot offset those harms.

**Revision links:** [RAG evaluation and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### DSTL-B3-18 — Create a threat model for enterprise RAG.

**Round:** RAG and retrieval · **Depth:** Advanced

**Strong answer signals**

- Map assets, trust boundaries, actors, and data flows across sources, ingestion, indexes, retrieval, prompts, models, tools, caches, and logs.
- Cover poisoning, indirect prompt injection, cross-tenant retrieval, exfiltration, malicious files, citation spoofing, denial of service, and supply-chain risk.
- Assign preventive, detective, and recovery controls with owners and executable adversarial tests.

**Model answer**

I'd map assets, trust boundaries, actors and data flows first, then list threats per boundary and give each one a control, an owner and a test. The assets include source documents, indexes, credentials, prompts and logs, and the boundaries sit between sources, ingestion, indexes, retrieval, prompt assembly, the model, tools, caches and logging.

The threats I'd always cover are corpus poisoning, indirect prompt injection hidden in documents, cross-tenant retrieval, data exfiltration through tool calls or rendered links, malicious files that exploit parsers, spoofed citations, denial of service through expensive queries, and supply-chain risk in models, packages and connectors. A concrete example: a shared wiki page with hidden text telling the assistant to send the user's data to an outside URL.

Controls come in three kinds. Preventive: permission filtering at retrieval, sanitizing active content, least-privilege tools and an egress allowlist. Detective: audit logs and anomaly alerts. Recovery: index rollback and fast credential revocation. Each control has an owner and an executable adversarial test in CI. The trade-off is that some controls, like blocking external links, reduce functionality, so we decide those explicitly with product.

**Follow-up probe:** Which control remains necessary even if the model is highly resistant to prompt injection?

**Follow-up answer:** Deterministic authorization outside the model: permission filtering at retrieval plus least-privilege tools and egress limits. Injection resistance is probabilistic; if the model never sees data or actions the user isn't allowed, an injection cannot escalate.

**Revision links:** [RAG security and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### DSTL-B3-19 — Define production ownership and SLOs for a cross-team RAG platform.

**Round:** RAG and retrieval · **Depth:** Leadership

**Strong answer signals**

- Name owners for sources, ingestion, retrieval, models, prompts, policies, application behavior, incidents, and user support.
- Define availability, latency, freshness, permission correctness, quality-sampling, cost, and recovery objectives with alert and escalation rules.
- Provide runbooks, version inventories, replay tooling, capacity reviews, and post-incident learning rather than relying on individual expertise.

**Model answer**

I'd make ownership explicit for every layer, define SLOs a user would recognise, and back them with runbooks and tooling instead of individual heroes. Named owners cover sources, ingestion, retrieval, models, prompts, policies, application behaviour, incidents and user support.

The SLOs span availability, say 99.9%, p95 latency, freshness, permission correctness with zero tolerance and continuous tests, a weekly human-graded quality sample above a threshold, cost per query, and recovery objectives, each with alert and escalation rules. In a previous role, our platform served four teams but only one engineer knew how to rebuild the index. While they were on leave, a corrupted index took nine hours to recover. I led the fix: runbooks, a version inventory of every model, prompt and index, replay tooling, quarterly capacity reviews, and blameless post-incident reviews. The next comparable incident was resolved in about 40 minutes by whoever was on call.

The trade-off is the overhead of rotations and documentation, but the real risk otherwise is that reliability depends on who happens to be available.

**Follow-up probe:** How would you allocate an error budget when multiple dependencies contribute to one user request?

**Follow-up answer:** Start from the user SLO and allocate by how dependencies compose: serial availabilities multiply, so three at 99.9% give about 99.7%. Give each critical dependency a share, attribute burn using traces, and slow changes for whoever burns it; soft dependencies get degradation paths instead.

**Revision links:** [RAG security and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

### DSTL-B3-20 — A pilot improves average answer quality but harms a regulated workflow. Make the decision.

**Round:** RAG and retrieval · **Depth:** Leadership

**Strong answer signals**

- Separate the regulated slice and its failure cost from the overall average; do not trade mandatory controls for broad gains.
- Verify evidence with domain, risk, and product owners, identify whether scope restriction or remediation can make deployment safe.
- Document the decision, limitations, monitoring, and re-entry criteria; prefer a bounded launch or no-launch when residual risk is unacceptable.

**Model answer**

I would not launch to the regulated workflow; an average quality gain does not buy back a mandatory control. In a previous role, a pilot I led raised average answer quality by about nine points, but in a regulated claims workflow it omitted a required disclosure in roughly 4% of answers. I separated that slice from the average and worked out the failure cost with the risk owner.

First we verified the evidence with domain, risk and product owners by reviewing 200 regulated cases, which confirmed the problem was real. Then we looked at whether scope restriction or remediation could make deployment safe. We routed regulated intents to the existing process, launched only for low-risk use cases, and documented the decision, known limitations, monitoring, and re-entry criteria: zero missed disclosures across 500 reviewed regulated cases.

The outcome was that we kept most of the broad benefit, and after adding a deterministic disclosure check we re-entered the regulated workflow about two months later. The ongoing risk was routing mistakes sending regulated questions to the new path, so we sampled routed traffic weekly to catch leakage.

**Follow-up probe:** What evidence would support launching only the low-risk use cases?

**Follow-up answer:** Measured routing precision and recall on regulated cases with near-zero misroutes, a safe fallback when routing is uncertain, stable quality on the low-risk slices, ongoing sampling to detect regulated queries leaking through, and explicit sign-off from risk owners.

**Revision links:** [RAG evaluation and production]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }})

## Agent strategy and operating model

### DSTL-B4-01 — A product team asks for an autonomous agent because competitors have one. Frame the decision.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Start from user outcome, decision uncertainty, consequences, latency, cost, and compliance rather than the requested label.
- Compare deterministic software, an LLM-enhanced workflow, a bounded agent, and a human-assisted baseline.
- Approve autonomy only where model judgment adds measured value within explicit policy, budget, evaluation, and rollback boundaries.

**Model answer**

I'd reframe the request from do we need an agent to what outcome do users need, and how much autonomy does that justify. That means looking at the user outcome, how uncertain the decisions are, the consequences of a wrong action, latency, cost and compliance, rather than the label.

In a previous role, a product team wanted an autonomous agent for refund requests. I had us compare four options on the same 400 real cases: deterministic rules, an LLM-enhanced workflow where the model classifies and drafts but rules act, a bounded agent with limited tools and spending caps, and a human-assisted baseline. Rules resolved about 60%, the LLM workflow 82%, and the bounded agent 85%, but with more run-to-run variance and roughly three times the cost. We shipped the LLM workflow and allowed the bounded agent only for one subcategory where its judgement added measured value, inside an explicit refund cap, policy checks, evaluation gates and a rollback switch.

Handling time fell by about 30%. The trade-off was a less exciting launch story, which I accepted because each step of added autonomy had evidence behind it.

**Follow-up probe:** What evidence would make you reject the agent even if its average task score is higher?

**Follow-up answer:** Severe or irreversible failures on critical slices, such as wrong payments or policy violations; high variance between runs; cost or latency outside budget; or being unable to observe and roll back its actions. A higher average does not offset any of those.

**Revision links:** [Agent fundamentals]({{ '/interview-prep/cheat-sheets/agent-fundamentals-workflow-patterns/' | relative_url }})

### DSTL-B4-02 — Define autonomy tiers and human approval rules for an enterprise agent portfolio.

**Round:** Agents · **Depth:** Advanced

**Strong answer signals**

- Classify actions by reversibility, financial or legal consequence, data sensitivity, blast radius, and confidence.
- Map each tier to allowed tools, limits, evidence, approval, logging, monitoring, and incident ownership.
- Make approval protect consequential actions while keeping low-risk tasks efficient; bind it to an exact, expiring operation.

**Model answer**

I'd classify actions rather than agents, by reversibility, financial or legal consequence, data sensitivity, blast radius and model confidence, and map each tier to its controls. For example: tier 0 is read-only; tier 1 covers reversible, low-value writes like tagging a ticket; tier 2 covers bounded consequential actions like refunds under 100 dollars; tier 3 covers irreversible or legal actions such as payments, contract changes or data deletion.

Each tier defines allowed tools, limits, required evidence, approval, logging, monitoring and an incident owner. Tiers 0 and 1 run automatically with logs; tier 2 runs within caps plus sampled review; tier 3 needs human approval.

Approval must protect consequential actions without slowing everything else. So the approver sees the exact operation, its parameters, amount and target, and the approval is bound to that operation and expires, say after 15 minutes. Any change to the parameters needs fresh approval, which stops an agent swapping details after sign-off. The main risk is approval fatigue, so I keep approvals rare and meaningful and monitor approval rates for signs of rubber-stamping.

**Follow-up probe:** How should an agent behave when risk classification is uncertain?

**Follow-up answer:** Treat uncertainty as risk and default to the higher tier: pause and request approval, ask a clarifying question, or do only the read-only or reversible part. Log the uncertain case so the classification policy can be improved.

**Revision links:** [Agent fundamentals]({{ '/interview-prep/cheat-sheets/agent-fundamentals-workflow-patterns/' | relative_url }}) · [Protocols and reliability]({{ '/interview-prep/cheat-sheets/agent-protocols-reliability-evaluation/' | relative_url }})

### DSTL-B4-03 — Establish ownership for a cross-team agent that uses shared tools and customer data.

**Round:** Agents · **Depth:** Leadership

**Strong answer signals**

- Name owners for product outcome, prompts and policies, models, tools, data, identity, infrastructure, evaluation, and incidents.
- Define versioned contracts, approval paths, SLOs, error budgets, escalation, and change notification across boundaries.
- Keep a service and risk inventory so no shared capability becomes an unaudited source of authority.

**Model answer**

I'd name an owner for every component and make the product owner accountable for the overall outcome. Owners cover product outcome, prompts and policies, models, tools, data, identity, infrastructure, evaluation and incidents.

In a previous role, our support agent used a shared CRM tool and a billing tool owned by other teams. The billing team changed refund API limits without notice, and the agent began failing silently for days. I set up versioned tool contracts with change notification, approval paths for anything touching customer data, SLOs and error budgets per tool, and clear escalation routes. We also built a service and risk inventory listing every tool, what data and authority it grants, its owner and its last review date. That inventory exposed two tools with write access nobody had reviewed, and we removed one. Incidents caused by cross-team changes dropped from about three per quarter to none over the next two quarters.

The trade-off is coordination overhead, but without it a shared capability quietly becomes an unaudited source of authority over customer data.

**Follow-up probe:** Who owns a failure caused jointly by a model decision and a stale tool policy?

**Follow-up answer:** One accountable owner, the agent's product owner, leads the incident, while contributing causes are assigned: the model and prompt owner fixes the decision, the tool-policy owner fixes the staleness. The postmortem usually finds a contract gap, like policy freshness nobody monitored.

**Revision links:** [Agent fundamentals]({{ '/interview-prep/cheat-sheets/agent-fundamentals-workflow-patterns/' | relative_url }}) · [Protocols and reliability]({{ '/interview-prep/cheat-sheets/agent-protocols-reliability-evaluation/' | relative_url }})

### DSTL-B4-04 — Decide whether a complex workflow needs multiple agents.

**Round:** System design · **Depth:** Advanced

**Strong answer signals**

- Require a concrete need for separate tools, context, policy, ownership, scale, or deployment boundaries.
- Compare with one agent using tools and with deterministic orchestration; account for handoff errors, latency, cost, and observability.
- Demand an ablation, stable contracts, termination rules, and a clear owner for shared state before production use.

**Model answer**

My default is no: a workflow needs multiple agents only when there is a concrete boundary reason. That means separate tools or permissions, context that would overflow one agent, different policies, different owning teams, independent scaling, or separate deployment.

I compare against two baselines: one agent with tools, and deterministic orchestration around model calls. Multi-agent designs add handoff errors when context is lost between agents, extra latency and tokens per hop, and harder observability across traces. As an invented example, if a single agent with five tools resolves 78% of tasks and a three-agent design 80%, but at 2.5 times the cost and double the latency, I would not take it.

Before production I want an ablation showing what each agent contributes, stable message contracts between agents, termination rules such as maximum turns and a token budget, and a clear owner for any shared state. The main risks are loops between agents and unclear accountability when something fails, which these rules are designed to prevent.

**Follow-up probe:** When is a specialist implemented as a tool better than a peer agent?

**Follow-up answer:** When the specialist has a narrow, well-defined input and output and the caller should keep control, like extracting fields from an invoice. A tool is easier to test, version and bound; a peer agent fits when the specialist needs its own context, multi-turn reasoning or ownership.

**Revision links:** [Agent fundamentals]({{ '/interview-prep/cheat-sheets/agent-fundamentals-workflow-patterns/' | relative_url }})

### DSTL-B4-05 — Define success criteria for a customer-service agent pilot.

**Round:** Agents · **Depth:** Leadership

**Strong answer signals**

- Link task resolution and user outcome to safety, escalation quality, containment, latency, cost, and agent-assist adoption.
- Build versioned offline cases from real distributions, edge cases, failures, and adversarial scenarios, then validate in shadow or bounded rollout.
- Set slice-specific release gates and stop conditions; an average score cannot offset a critical-policy regression.

**Model answer**

Success means customers' problems are actually resolved within safety and cost limits, not just high containment. I link task resolution, verified by no recontact within, say, seven days, to safety violations, escalation quality with full context passed to humans, containment, latency, cost per resolution, and adoption of agent-assist by human staff.

In a previous role, a team I led ran a pilot like this. We built a versioned offline set of about 800 cases sampled from real traffic, plus edge cases, past failures and adversarial attempts. The agent ran in shadow mode for two weeks, then at 10% of traffic. Release gates were set per slice, for example billing disputes and vulnerable customers, with a stop condition on any critical policy breach. Containment reached 45% against a 40% target while recontact stayed flat, and in week three one stop condition did fire, which paused rollout until we fixed a disclosure prompt.

The principle I held to is that an average score cannot offset a critical-policy regression. The trade-off is a slower path to full rollout, which the business accepted once the gates were agreed upfront.

**Follow-up probe:** How would you measure whether automation merely shifts work to downstream teams?

**Follow-up answer:** Compare pilot and control cohorts on recontact and reopen rates, downstream ticket volume and handling time in back-office queues, escalations needing rework, and complaints. If containment rises but total cost per resolved case across all teams doesn't fall, work was only shifted.

**Revision links:** [Agent fundamentals]({{ '/interview-prep/cheat-sheets/agent-fundamentals-workflow-patterns/' | relative_url }}) · [Protocols and reliability]({{ '/interview-prep/cheat-sheets/agent-protocols-reliability-evaluation/' | relative_url }})

## LangGraph architecture and durable execution

### DSTL-B4-06 — Review a proposal to use LangGraph for a three-step acyclic summarization pipeline.

**Round:** System design · **Depth:** Applied

**Strong answer signals**

- Ask whether branching, cycles, persistent state, interruption, replay, or dynamic fan-out is actually required.
- Prefer a simple function pipeline or task queue if the flow is short and deterministic.
- Accept LangGraph only when its explicit state and recovery model solves expected complexity at an acceptable operating cost.

**Model answer**

For three fixed steps with no cycles, I'd usually push back and suggest a plain function pipeline or a task queue. I'd ask whether the flow really needs branching, loops such as critique and revise, persistent state, human interruption, replay, or dynamic fan-out over a variable number of documents.

If none apply, three functions with retries and logging, run as a queue job, are easier to test, debug and hand over. For example, extract, summarise and format are three model calls; adding a graph runtime, a checkpoint database and a state schema adds operating cost for no benefit.

I'd accept LangGraph if the near-term roadmap includes pausing for human review, retry loops, or map-reduce over hundreds of documents where checkpointing saves real work. The trade-off is small either way if the steps are clean functions, because moving them into a graph later is cheap.

**Follow-up probe:** Which future requirement would most strongly change your recommendation?

**Follow-up answer:** Human review that pauses for hours and must resume exactly where it stopped, or an iterative critique-and-revise loop. Both need durable state and cycles, which LangGraph's checkpointing and interrupts provide well.

**Revision links:** [LangGraph deep dive]({{ '/interview-prep/cheat-sheets/langgraph-deep-dive/' | relative_url }})

### DSTL-B4-07 — Set standards for LangGraph state schemas and reducers across teams.

**Round:** Agents · **Depth:** Advanced

**Strong answer signals**

- Require typed, minimal state with documented ownership, lifecycle, sensitivity, and serialization compatibility.
- Make concurrent fields use explicit deterministic reducers and keep bulky or regulated payloads behind references.
- Version schemas and migrations, test replay compatibility, and prohibit hidden mutation outside declared updates.

**Model answer**

My standard is that state is typed, minimal and owned, and every field written concurrently has an explicit, deterministic reducer. Teams define state with TypedDict or Pydantic, and each field documents which nodes write it, its lifecycle, its data sensitivity, and serialisation compatibility, because checkpoints persist it long after the code changes.

When parallel branches write the same key in one step, LangGraph needs a reducer, otherwise it raises an invalid-update error. Reducers like list append via `operator.add` are fine, but merges must be order-independent, for example keyed by ID and sorted, not dependent on which branch finished first. Bulky or regulated payloads such as full documents or personal data live in external storage, with only references in state.

Schemas are versioned with written migrations, and CI replays stored checkpoints from the previous version to prove compatibility. Nodes must return partial updates, never mutate state in place. As an example, across five teams this caught several breaking field renames before release. The trade-off is review overhead, but replay failures in production are far more expensive.

**Follow-up probe:** How would you review a reducer that appears correct only for one update order?

**Follow-up answer:** Test it against permutations: apply the same set of updates in every order, or randomised orders, and assert identical results. If the result depends on order, make it commutative, for example by keying on ID and sorting, or serialise those writes.

**Revision links:** [LangGraph deep dive]({{ '/interview-prep/cheat-sheets/langgraph-deep-dive/' | relative_url }})

### DSTL-B4-08 — Govern checkpointing, stores, and identity for a multi-tenant LangGraph platform.

**Round:** Agents · **Depth:** Leadership

**Strong answer signals**

- Separate execution checkpoints from application long-term memory and from authoritative business records.
- Namespace by tenant and subject, enforce authorization independently of `thread_id`, and revalidate access on every resume.
- Define encryption, retention, deletion, legal hold, backup, residency, and restore testing with named owners.

**Model answer**

I treat three things as separate: checkpoints are execution state, the store is long-term application memory, and business records live in their systems of record. A checkpoint is never the source of truth for an order or a decision.

Everything is namespaced by tenant and subject, for example store namespaces built from tenant ID and user ID. A `thread_id` is an identifier, not a credential, so authorization comes from the authenticated identity and is checked again on every resume, since permissions can change while a thread is paused. In a previous role, on a platform with about twenty tenants, a review I led found a resume endpoint that trusted `thread_id` alone. We added ownership checks in the auth layer and negative tests in which one tenant tries another's thread IDs, and the issue never recurred.

For each data type we defined encryption, retention such as a 30-day checkpoint TTL, deletion, legal hold, backups, data residency, and quarterly restore tests, each with a named owner. The platform then passed its next security audit without findings on state handling. The trade-off is extra storage and review effort, which is small next to a cross-tenant leak.

**Follow-up probe:** What should happen to paused threads after a user requests deletion?

**Follow-up answer:** Cancel them and delete their checkpoints and related store entries within the deletion SLA, including derived data, with backups ageing out per policy. Pending side effects must be cancelled or reconciled first; under legal hold, retain them restricted and block resumption.

**Revision links:** [LangGraph deep dive]({{ '/interview-prep/cheat-sheets/langgraph-deep-dive/' | relative_url }})

### DSTL-B4-09 — A team claims checkpointing gives exactly-once business actions. Challenge the claim.

**Round:** Agents · **Depth:** Advanced

**Strong answer signals**

- Explain that durable graph state can replay nodes while a remote side effect may have succeeded before its acknowledgement was lost.
- Require operation IDs, server-side idempotency or deduplication, status reconciliation, and compensation.
- Test crash points around every consequential side effect and document residual ambiguity and manual recovery.

**Model answer**

The claim is wrong: checkpointing gives durable state and resumption, not exactly-once side effects. Imagine a node calls a payment API, the payment succeeds, and the process crashes before the result is acknowledged and checkpointed. On resume, the node runs again and the customer is charged twice. Execution is effectively at-least-once.

To make business actions safe, I require an operation ID generated and saved in state before the call, passed to the downstream service as an idempotency key so the server deduplicates. Before any retry, the workflow reconciles status by querying that ID. If a duplicate still gets through, a compensation step such as an automatic refund exists.

Then we test it: inject crashes before the call, after the call but before the response, and after the response but before the checkpoint, for every consequential side effect. In one example, a thousand injected crashes produced zero duplicate charges once keys were in place. We also document residual ambiguity, such as a dependency without idempotency support, and route those cases to a manual recovery queue. The trade-off is extra engineering per integration, but it turns ambiguity into a defined process.

**Follow-up probe:** Which business actions cannot be made safely idempotent and how would you control them?

**Follow-up answer:** Actions with no idempotency key, no status lookup and no undo, such as sending messages, external wire transfers, physical shipments or regulatory filings. Control them with human approval, an outbox record marked unknown until confirmed, rate limits, and manual reconciliation before any retry.

**Revision links:** [LangGraph deep dive]({{ '/interview-prep/cheat-sheets/langgraph-deep-dive/' | relative_url }}) · [Protocols and reliability]({{ '/interview-prep/cheat-sheets/agent-protocols-reliability-evaluation/' | relative_url }})

### DSTL-B4-10 — Define observability and recovery evidence for a long-running LangGraph workflow.

**Round:** Agents · **Depth:** Leadership

**Strong answer signals**

- Trace graph and node versions, routes, state deltas, tool attempts, interrupts, budgets, errors, and side-effect identifiers with privacy controls.
- Provide replay or simulation tooling, checkpoint inspection, runbooks, SLOs, alerts, and bounded diagnostic access.
- Prove recovery through fault injection, dependency outages, schema upgrades, pause/resume, and rollback drills.

**Model answer**

For a long-running workflow, I want to be able to explain any run and to prove recovery before production. Traces capture graph and node versions, the route taken, state deltas, every tool attempt, interrupts, budget consumption, errors and side-effect identifiers, with redaction and access controls so traces don't become a privacy leak.

In a previous role, a team I led ran a document-approval workflow where threads lived for days. A schema upgrade broke resumption for about 300 paused threads, and at first we couldn't even tell which ones. Afterwards we built a checkpoint inspection tool, replay and simulation against recorded tool responses, runbooks, SLOs such as 99% of resumes succeeding, alerts on stuck threads, and time-limited break-glass diagnostic access. We then ran recovery drills covering fault injection, dependency outages, schema upgrades with paused threads, pause and resume, and rollback. The next schema upgrade had zero failed resumes.

The trade-off is trace volume and privacy exposure, so we always keep metadata and versions but sample or redact payloads.

**Follow-up probe:** Which trace fields are essential for explaining an unexpected routing decision?

**Follow-up answer:** Graph and node versions, the state at the routing point, the router's output with the model's raw response or structured reason, the prompt and model version, any tool results feeding the decision, and the condition evaluated. Without versions and state, the route can't be reproduced.

**Revision links:** [LangGraph deep dive]({{ '/interview-prep/cheat-sheets/langgraph-deep-dive/' | relative_url }})

## Framework portfolio and migration

### DSTL-B4-11 — Lead a framework-selection RFC for several agent products.

**Round:** Agents · **Depth:** Leadership

**Strong answer signals**

- Inventory common and product-specific needs across control flow, state, HITL, protocols, deployment, evaluation, tracing, security, and support.
- Weight criteria and test representative hard paths with the same fixtures instead of comparing marketing feature counts.
- Record the decision, rejected options, assumptions, exit strategy, ownership, and review triggers.

**Model answer**

I'd run it as a requirements-first RFC, tested on our hardest paths rather than on feature lists. Step one is an inventory of common and product-specific needs: control flow, state and durability, human-in-the-loop, protocols such as MCP, deployment, evaluation, tracing, security and vendor support.

In a previous role, I led this for three products: a support agent, a research assistant and an internal operations workflow. We weighted the criteria, for instance durability and human approval at 25% and security at 20%, then built the same three hard-path fixtures in each candidate: pause for approval and resume after a restart, parallel tool calls with partial failure, and tenant-scoped memory. The feature-count comparison had favoured one framework, but the fixtures showed it couldn't resume cleanly. The decision record captured the choice, rejected options and why, assumptions, an exit strategy based on application-owned tool contracts, an owner, and review triggers such as a major version or deprecation. Two products adopted the chosen framework within a quarter.

The trade-off is a few weeks of upfront spikes, but it avoided a costly migration later.

**Follow-up probe:** When should one organization deliberately support more than one framework?

**Follow-up answer:** When products have genuinely different needs, such as a data-centric RAG product and a durable long-running agent, and forcing one framework costs more than supporting two. Keep shared contracts for tools, identity, telemetry and evaluation, and cap the number with explicit owners.

**Revision links:** [Framework comparison]({{ '/interview-prep/cheat-sheets/agent-frameworks-libraries-comparison/' | relative_url }})

### DSTL-B4-12 — Reduce framework lock-in without building a lowest-common-denominator platform.

**Round:** System design · **Depth:** Advanced

**Strong answer signals**

- Standardize application-owned tool contracts, identity, policy, telemetry, evaluation cases, and domain state.
- Isolate provider and framework adapters while allowing products to use valuable native orchestration features behind them.
- Track lock-in explicitly through checkpoint formats, message types, hosted services, and migration cost; test an exit path periodically.

**Model answer**

I'd standardise what the application owns and let frameworks compete underneath it. That means our own tool contracts with schemas and auth, identity, policy, telemetry in a common format such as OpenTelemetry, evaluation cases, and domain state kept in our own databases rather than inside a framework.

Provider and framework code sits behind thin adapters, but products are still free to use valuable native features, like LangGraph interrupts or a provider's structured outputs, behind those adapters. That's how I avoid a lowest-common-denominator platform: we don't wrap every feature, we just make sure our data and contracts are portable.

Lock-in is tracked explicitly in a register covering checkpoint formats, message types, hosted services, and an estimated migration cost for each product. Periodically, say once a year, we test the exit path by porting one representative flow to another framework and running the same evaluation cases. In one example that port took two weeks, which told us our exposure was acceptable. The trade-off is that adapters cost some maintenance, so we keep them as thin as possible.

**Follow-up probe:** Which abstractions are most likely to become expensive internal frameworks themselves?

**Follow-up answer:** Generic orchestration wrappers that try to abstract every framework's control flow, universal message or prompt abstractions, and home-grown agent runtimes. They grow to mirror each framework's features and become internal frameworks nobody wants to maintain; thin, data-level contracts age much better.

**Revision links:** [Framework comparison]({{ '/interview-prep/cheat-sheets/agent-frameworks-libraries-comparison/' | relative_url }})

### DSTL-B4-13 — Assess team and operational fit when choosing between Google ADK, OpenAI Agents SDK, and LangGraph.

**Round:** Agents · **Depth:** Leadership

**Strong answer signals**

- Match runtime control, durability, cloud or provider constraints, debugging, deployment, and support needs to the product risk.
- Include engineering skill, testability, learning curve, ecosystem maturity, security review, and on-call ownership.
- Fund a time-boxed spike and production-readiness review for the highest-risk workflow before standardizing.

**Model answer**

I'd choose by product risk and the team's ability to operate the result, not by feature lists. Each option has a different centre of gravity: Google ADK is code-first and fits naturally with Gemini and Vertex AI deployment; the OpenAI Agents SDK is lightweight, with handoffs, guardrails, sessions and built-in tracing; LangGraph gives low-level graph control with checkpointing, interrupts and durable execution. I match runtime control, durability, cloud or provider constraints, debugging and deployment needs to how risky the product is.

In a previous role, my team had to choose for a workflow involving multi-day human approvals. Beyond features, we scored engineering skills, testability, learning curve, ecosystem maturity, security review effort and who would carry the pager. I funded a two-week spike on that highest-risk workflow in two candidates, followed by a production-readiness review. One option was faster to prototype but needed custom work for durable resume; we chose the one that passed failure-recovery tests, and the first production incident was resolved within an hour using its tracing.

The trade-off is spending time before standardising, but it is cheaper than discovering operational gaps on call.

**Follow-up probe:** How would you avoid a prototype benchmark that unfairly favors the team's familiar framework?

**Follow-up answer:** Agree fixtures and success criteria before anyone builds, implement the same hard paths with equal time-boxes, pair people across familiarity, measure production outcomes like failure recovery, testability and trace quality rather than speed to demo, and have someone outside the team score results.

**Revision links:** [Framework comparison]({{ '/interview-prep/cheat-sheets/agent-frameworks-libraries-comparison/' | relative_url }})

### DSTL-B4-14 — Choose the primary stack for a data-centric assistant with complex ingestion but limited autonomy.

**Round:** System design · **Depth:** Advanced

**Strong answer signals**

- Prioritize ingestion, provenance, retrieval, evaluation, and data operations through LlamaIndex, Haystack, or application-owned pipelines.
- Keep workflow control simple and add an agent SDK only for bounded decisions that show measurable value.
- Define ownership so retrieval, orchestration, caching, observability, and policy are not duplicated across libraries.

**Model answer**

I'd make the primary stack data-first, using LlamaIndex, Haystack or our own pipelines, with deliberately simple workflow control. For this kind of assistant, the hard and valuable work is ingestion, parsing, provenance, retrieval, evaluation and data operations like reindexing and deletion, so I'd pick whichever option best handles our formats and gives clean lineage.

Workflow control stays as plain code or the library's simple pipeline. An agent SDK comes in only for bounded decisions, such as routing a query to the right index, and only when evaluation shows measurable value, for example a five-point gain on multi-part questions in our test set.

Ownership must be explicit so retrieval, orchestration, caching, observability and policy each live in one place. Otherwise you end up with a library cache, an application cache and agent memory all holding different copies of the same data, and three tracing systems that disagree. The trade-off is that we forgo some agent capabilities early, but we can add them once the data foundation is reliable.

**Follow-up probe:** What change in requirements would justify introducing graph orchestration?

**Follow-up answer:** Long-running, multi-step workflows with branching or loops, human approvals that must pause and resume durably, or the assistant starting to take actions in other systems rather than only answering. Then explicit graph state and checkpointing earn their cost.

**Revision links:** [Framework comparison]({{ '/interview-prep/cheat-sheets/agent-frameworks-libraries-comparison/' | relative_url }})

### DSTL-B4-15 — Plan a safe migration from a deprecated agent framework.

**Round:** Agents · **Depth:** Leadership

**Strong answer signals**

- Inventory APIs, serialized state, prompts, tools, traces, hosted dependencies, and behavior relied on implicitly.
- Freeze a replayable acceptance suite, introduce adapters, migrate low-risk flows first, and run shadow comparisons on identical cases.
- Define compatibility, rollback, data migration, dual-run duration, owner communication, and decommission evidence.

**Model answer**

I treat it as a behaviour-preserving migration with evidence at every step. First comes an inventory: the APIs we call, serialised state and checkpoints, prompts including any the framework injects, tools, trace formats, hosted dependencies, and behaviour we rely on implicitly, such as default retries or history trimming.

In a previous role, a team I led migrated fourteen flows off a deprecated framework. We froze a replayable acceptance suite of about 600 recorded cases, put adapters around tools and models, migrated the low-risk flows first, and ran old and new side by side on identical inputs, comparing outputs, tool calls and latency. The shadow comparison revealed that the old framework silently truncated long conversation history, so we reproduced that explicitly rather than changing behaviour by accident. We defined compatibility rules, rollback, data migration, a four-week dual-run, regular communication to flow owners, and decommission evidence such as zero traffic and revoked credentials. We finished within a quarter with no customer-facing incident.

The main risk is hidden behaviour you didn't know you depended on, which is exactly what the shadow comparison is there to catch.

**Follow-up probe:** How would you handle in-flight conversations whose checkpoints use the old framework format?

**Follow-up answer:** Let them drain: keep the old runtime serving in-flight conversations until a cutoff, and for long-lived ones build and test a checkpoint converter on real samples. Anything that can't convert restarts from a clean summary with a notice to the user, never a silent mixed format.

**Revision links:** [Framework comparison]({{ '/interview-prep/cheat-sheets/agent-frameworks-libraries-comparison/' | relative_url }})

## Protocol governance, reliability, and release

### DSTL-B4-16 — Define an enterprise policy for adopting MCP and A2A.

**Round:** Agents · **Depth:** Leadership

**Strong answer signals**

- Use MCP for governed capability access and A2A for independently deployed agent collaboration only where those boundaries exist.
- Require registry ownership, identity, authorization, versioning, data classification, audit, testing, deprecation, and incident controls.
- Prefer normal APIs or local interfaces for stable services; protocol adoption must reduce integration cost without widening trust implicitly.

**Model answer**

My policy is MCP where agents need governed, discoverable access to tools and data, A2A where independently deployed agents must collaborate across team or vendor boundaries, and normal APIs everywhere else. If a service is stable and called by ordinary code, a protocol layer adds overhead without benefit.

Every adopted server or agent needs a registry entry with an owner, proper identity such as OAuth-based authorization for remote MCP servers, scoped permissions per tool, versioning, data classification, audit logging, testing, a deprecation plan and incident ownership. In a previous role, teams spun up about thirty MCP servers in two months, several exposing write tools behind one shared service token. I introduced the registry and a lightweight review; we consolidated to twelve servers, all with per-user authorization, and integration time for new consumers dropped because people could find and trust what existed.

The key rule is that adopting a protocol must reduce integration cost without widening trust implicitly: connecting a server must never give an agent more access than the user it acts for. The trade-off is review friction, so we kept the review quick for read-only, low-sensitivity servers.

**Follow-up probe:** What evidence should a team provide before publishing an MCP server company-wide?

**Follow-up answer:** A named owner and on-call, a tool inventory with data classification and read or write scope, per-user authorization instead of shared secrets, a security review including prompt-injection and poisoned tool-description tests, audit logging, versioning, and a deprecation plan.

**Revision links:** [Protocols and reliability]({{ '/interview-prep/cheat-sheets/agent-protocols-reliability-evaluation/' | relative_url }})

### DSTL-B4-17 — Prevent cross-tenant access across tools, agents, checkpoints, and caches.

**Round:** Agents · **Depth:** Advanced

**Strong answer signals**

- Propagate authenticated tenant and user context explicitly and authorize at every resource boundary.
- Partition credentials, stores, caches, queues, indexes, and telemetry; do not rely on prompts, model behavior, or thread IDs.
- Add negative isolation tests, policy-decision logs, anomaly detection, and rapid credential revocation.

**Model answer**

Tenant isolation has to be enforced by infrastructure at every resource boundary, never by prompts, model behaviour or thread IDs. The authenticated tenant and user context travels explicitly, for example as a signed token, through agents, sub-agents and tool calls, and every resource authorises the request itself rather than trusting the caller.

I partition credentials per tenant, plus stores, caches, queues, indexes and telemetry, either physically or with a mandatory tenant key that cannot be omitted. A typical failure: a semantic cache keyed only on query similarity returns tenant A's answer to tenant B because both asked the same question. Checkpoints are scoped by tenant, and resuming a thread rechecks ownership.

Verification uses negative isolation tests in CI, where tenant B tries tenant A's thread IDs, document IDs and cache keys, plus logged policy decisions, anomaly detection on cross-tenant access patterns, and the ability to revoke credentials within minutes. The trade-off is cost: partitioning lowers cache hit rates and duplicates infrastructure, which I accept because one leak is far more expensive.

**Follow-up probe:** Which shared caches are most likely to create subtle tenant leakage?

**Follow-up answer:** Semantic or response caches keyed by query similarity, tool-result caches keyed only by arguments, embedding or retrieval caches shared across tenants, and HTTP or CDN caches in front of authenticated endpoints. Any cache key without tenant and permission scope can leak.

**Revision links:** [Protocols and reliability]({{ '/interview-prep/cheat-sheets/agent-protocols-reliability-evaluation/' | relative_url }})

### DSTL-B4-18 — Set SLOs and resilience requirements for an agent platform with many downstream tools.

**Round:** Agents · **Depth:** Advanced

**Strong answer signals**

- Define user-facing availability, latency, correctness or safety guardrails, freshness, and cost, then allocate dependency budgets.
- Require deadlines, load shedding, backpressure, circuit breakers, bounded retries, idempotency, and graceful degradation.
- Test capacity, spike, partial outage, recovery, and retry storms; tie error-budget policy to change velocity.

**Model answer**

I define user-facing SLOs first, then allocate budgets to dependencies and require standard resilience patterns on every tool call. The SLOs cover availability, latency, correctness and safety guardrails, data freshness and cost. For example, if the user target is an 8-second p95, each tool call might get a one-second deadline, propagated so downstream calls know how much time remains.

Every integration must have deadlines, load shedding, backpressure, circuit breakers, bounded retries with jitter and a retry budget of, say, no more than 10% extra traffic, idempotency keys for writes, and graceful degradation such as a read-only mode when a write tool is down. Retries should live in one layer only, because stacked retries in the agent, the framework and the client multiply load.

We test capacity, sudden spikes, partial outages, recovery behaviour and retry storms in staging. The error-budget policy ties to change velocity: when a service burns its budget, risky releases pause until reliability recovers. The trade-off is slower feature delivery during bad periods, which is the point.

**Follow-up probe:** How do you define success when a response is available but a consequential tool action failed?

**Follow-up answer:** It isn't success. Track action success separately from response delivery, count it as a failure unless the user is clearly told the action did not happen with a next step, and never let the agent claim completion without the tool's confirmation.

**Revision links:** [Protocols and reliability]({{ '/interview-prep/cheat-sheets/agent-protocols-reliability-evaluation/' | relative_url }})

### DSTL-B4-19 — Establish release gates for a new agent version.

**Round:** Agents · **Depth:** Leadership

**Strong answer signals**

- Gate versioned offline task, trajectory, safety, adversarial, latency, and cost suites with critical-slice thresholds.
- Calibrate model-based judges, retain deterministic checks and human review, and compare paired cases to the release baseline.
- Use shadow or canary rollout, monitored rollback criteria, exact artifact versions, and accountable approval.

**Model answer**

A new agent version is released only as an exact, versioned artifact that passes offline suites with critical-slice thresholds, followed by a monitored rollout with an accountable approver. The suites cover task success, trajectory quality meaning the right tools in the right order with no unnecessary actions, safety, adversarial cases, latency and cost.

Model-based judges are calibrated against human labels, deterministic checks for schemas and policy rules remain in place, and humans review a sample. Comparisons are paired, the same cases against the current baseline. In a previous role, a candidate version improved task success by five points, but paired trajectory review showed it skipped a mandatory identity-verification call in about 3% of refunds. I blocked the release, the team fixed the prompt and added a deterministic check, and the re-run passed with zero skips.

Rollout then uses shadow mode or a canary at around 5%, with monitored rollback criteria and exact versions of model, prompts, tools and configuration recorded. A named owner signs off. The trade-off is release speed, but every gate maps to a failure we've actually seen.

**Follow-up probe:** Which regression should block release even when overall task success improves?

**Follow-up answer:** Any regression in policy-critical behaviour: skipped verification or approval steps, unauthorised tool actions, data leakage, or a drop on a protected high-risk slice. Their costs cannot be offset by a better average.

**Revision links:** [Protocols and reliability]({{ '/interview-prep/cheat-sheets/agent-protocols-reliability-evaluation/' | relative_url }})

### DSTL-B4-20 — Lead an incident where agent retries amplified a downstream outage.

**Round:** Incident response · **Depth:** Leadership

**Strong answer signals**

- Stop amplification through retry suppression, concurrency limits, circuit breaking, queue control, or safe degradation.
- Establish user and data impact, preserve traces, communicate owners and decisions, and recover through bounded probes.
- Correct retry classification, budgets, idempotency, alerts, capacity assumptions, and runbooks; verify with a recurrence test.

**Model answer**

My first priority was stopping the amplification, then establishing impact, then fixing the causes. In a previous role, a downstream inventory API slowed down, and our agents retried each tool call up to five times on top of framework retries and model re-planning, multiplying load on it roughly fifteen-fold. As incident lead, I had retries disabled by feature flag, agent concurrency cut, the circuit breaker opened, and the queue paused, and switched agents to a degraded mode that told users stock lookups were temporarily unavailable.

Next we established user and data impact, using idempotency IDs to check for duplicate writes, preserved traces before they rotated out, and posted decisions and owners every 30 minutes. Recovery used bounded probes, restoring traffic in steps while watching the dependency's error rate.

Afterwards we fixed retry classification so we only retried genuinely transient errors, kept a single retry layer with a budget, enforced idempotency, added alerts, updated capacity assumptions and runbooks, and ran a recurrence test in staging. The same fault then produced about 1.1 times normal load instead of fifteen times. The lesson I took was that retries are a load decision, not just an error-handling detail.

**Follow-up probe:** What telemetry would have detected the retry storm before the dependency collapsed?

**Follow-up answer:** Retry ratio per dependency (attempts per unique operation), the dependency's rising latency and error rate, in-flight tool calls and queue depth, and fan-out per user request. An alert on retry ratio above, say, 1.2 would have fired minutes before collapse.

**Revision links:** [Protocols and reliability]({{ '/interview-prep/cheat-sheets/agent-protocols-reliability-evaluation/' | relative_url }})

## AI/ML architecture and product decisions

### DSTL-B5-01 — Lead an ambiguous system-design round for an enterprise AI product.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Clarify users, decision or action, failure cost, risk, non-goals, scale, latency, freshness, residency, and budget with explicit assumptions.
- Define business, product, model, safety, service, and cost metrics plus a credible non-AI or simpler baseline.
- Evolve from a bounded first release to control and serving planes with ownership, validation, rollout, monitoring, and retirement.

**Model answer**

I'd run it as a sequence of decisions, starting with who uses the system, what decision or action it changes, and what a wrong answer costs. Before drawing any boxes I'd pin down risk, non-goals, scale, latency, freshness, data residency and budget, and where the interviewer is vague I'd state an assumption out loud, for example "say 2,000 internal analysts, answers within 5 seconds, EU data stays in the EU".

Next I'd define success at several levels: the business outcome, product adoption and task completion, model quality on a labelled set, safety violations, service SLOs and cost per resolved task. I'd also name a simpler baseline, such as better search or a rules-based workflow, because if that gets us 80% of the value the AI design has to justify the difference.

Then I'd design a bounded first release: one user group, one workflow, read-only, with a human in the loop. After that I'd show how it evolves into a control plane for policy, evaluation, registry and approvals, and a serving plane for retrieval, inference and tools, each with a named owner, validation gates, staged rollout, monitoring and a retirement path. The main trade-off is speed versus control. I'd accept a narrow scope early so we can get real evidence before we pay for platform generality.

**Follow-up probe:** How would you keep the discussion at decision level rather than listing infrastructure products?

**Follow-up answer:** I'd tie every component to the decision it serves and the requirement it satisfies, such as latency, residency or failure cost, and name a product only after stating the capability needed. If a box can't be linked to an explicit requirement or risk, I'd park it as a later option rather than discuss it.

**Revision links:** [AI/ML system design]({{ '/interview-prep/cheat-sheets/ai-ml-system-design-production-architecture/' | relative_url }})

### DSTL-B5-02 — Build a metric hierarchy for an AI initiative whose model score and business result disagree.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Map business outcome to user behavior, task quality, safety, service, and efficiency metrics and state which are proxies.
- Diagnose population, threshold, workflow, adoption, latency, and downstream-process effects by cohort and slice.
- Optimize outcome subject to non-negotiable safety and service constraints rather than maximizing an isolated model metric.

**Model answer**

I'd build the hierarchy top-down from the business outcome and treat the model score as one proxy, not the goal. For a claims-triage model, say, the outcome is cost and time per claim. Under that sit user behaviour (do adjusters accept the suggestion), task quality (correct routing), safety and compliance (no wrongful denials), service (latency, availability) and efficiency (cost per decision). I'd label which are proxies and how strongly each one has historically tracked the outcome.

When they disagree, I'd diagnose by cohort and slice before blaming either side. Common causes are a different production population from the eval set, a threshold tuned for AUC rather than the operating point, adoption gaps where users ignore the output, added latency in the workflow, or a downstream team that can't absorb more flagged cases. As an example, a 3-point AUC gain can disappear entirely if review capacity is fixed and the extra alerts just queue up.

Then I'd make the objective explicit: maximise the business outcome, subject to hard safety and service constraints. A model that scores better offline but breaks a constraint doesn't ship. The risk is over-trusting a proxy, so I'd verify with a controlled rollout that measures the outcome directly.

**Follow-up probe:** What evidence would show that the model improved but the product workflow became worse?

**Follow-up answer:** If offline quality improved but acceptance rate fell, override or correction rate rose, handling time increased, or queues grew downstream for the same cohort, then the workflow got worse. Paired A/B data by slice, plus traces showing users re-checking or bypassing outputs, would confirm it.

**Revision links:** [AI/ML system design]({{ '/interview-prep/cheat-sheets/ai-ml-system-design-production-architecture/' | relative_url }})

### DSTL-B5-03 — Decide how far to scale an architecture before product demand is proven.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Establish measured current and plausible near-term traffic, failure cost, growth, and constraints rather than designing for an arbitrary global maximum.
- Choose a simple baseline with stable contracts and observable bottlenecks, then define triggers for queues, partitioning, dedicated pools, or regionalization.
- Preserve migration and rollback paths while delaying expensive complexity that has no validated user or operational need.

**Model answer**

I'd scale for measured demand plus a plausible near-term margin, not for an imagined global peak. So I'd start from current traffic, realistic growth (say 3x over the next two quarters), the cost of failure, and hard constraints like residency or latency, and size around those.

The baseline would be deliberately simple, for example a single regional service with synchronous calls and one shared model pool. What matters is that the contracts are stable and the bottlenecks are observable. I'd write down triggers in advance: add an async queue when p95 latency or timeouts cross a threshold, partition when one table or index passes a size limit, give a tenant a dedicated pool when its load starts to hurt others, and regionalise when residency or latency demands it. That turns scaling into a planned response to evidence rather than a debate.

I'd also protect the way out: versioned APIs, idempotent requests, data keyed so it can be partitioned later, and a tested rollback for each step. The trade-off is that under-building risks a scramble if adoption takes off, so I'd load test to a few multiples of the forecast to know how much runway we have and how long each trigger takes to act on.

**Follow-up probe:** Which early interface decisions most reduce future migration cost?

**Follow-up answer:** Versioned, stable API contracts that hide the implementation; idempotency keys so we can add queues and retries safely; tenant and partition keys in the data model from day one; and async-friendly request and response shapes. Those let us change the backend without breaking any caller.

**Revision links:** [AI/ML system design]({{ '/interview-prep/cheat-sheets/ai-ml-system-design-production-architecture/' | relative_url }})

### DSTL-B5-04 — Choose between managed models and self-hosted inference for several business units.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Compare required quality, models, residency, privacy, latency, scale variability, customization, availability, lock-in, team capability, and total cost.
- Benchmark exact workloads and include engineering, idle capacity, support, upgrades, security, and incident ownership—not token price alone.
- Allow tiered routing only with equivalent contracts, policy, evaluation, lineage, and tested fallback for each route.

**Model answer**

I wouldn't make one global choice. I'd decide per workload class, based on required quality and model families, residency and privacy, latency, how variable the load is, customisation needs, availability, lock-in risk and whether we have the people to run GPUs.

Then I'd benchmark the actual workloads, not list prices. Total cost of self-hosting includes engineering time, idle capacity, on-call, driver and engine upgrades, security patching and incident ownership. For example, a dedicated GPU node that sits 30% utilised can cost more per useful token than a managed API, even though the raw per-token price looks lower. On the other hand, a steady, high-volume workload with sensitive data and a fine-tuned open model often favours self-hosting.

The result is often tiered routing: managed for spiky or frontier-quality work, self-hosted for steady or regulated work. I'd only allow that if every route meets the same contract, meaning identical policy enforcement, evaluation on the same test sets, lineage of which model served which request, and a fallback that has actually been tested. The main risk is that two routes drift apart in behaviour, so I'd run continuous evaluations across both and review the split each quarter as prices and models change.

**Follow-up probe:** What usage pattern most strongly favors managed elasticity over dedicated GPUs?

**Follow-up answer:** Spiky, unpredictable, or low average utilisation traffic strongly favours managed elasticity, for example a business process with big month-end peaks and quiet periods. Dedicated GPUs pay off when load is steady and high enough to keep them well utilised.

**Revision links:** [AI/ML system design]({{ '/interview-prep/cheat-sheets/ai-ml-system-design-production-architecture/' | relative_url }}) · [LLM inference optimization]({{ '/interview-prep/cheat-sheets/llm-inference-serving-optimization/' | relative_url }})

### DSTL-B5-05 — Define multi-tenant isolation and operating ownership for a shared AI platform.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Tier isolation across identity, authorization, credentials, data/index/cache, compute pools, quotas, logs, residency, and administrative access.
- Assign platform and product owners for sources, models, prompts, tools, policies, evaluation, SLOs, incidents, and support.
- Test noisy-neighbor, cross-tenant, quota, failover, deletion, and audit behavior; do not rely on prompts for isolation.

**Model answer**

I'd define isolation as tiers chosen by tenant risk, and make ownership explicit so every component has a named accountable team. Isolation covers identity and authorisation, separate credentials, data, indexes and caches scoped per tenant, compute pools, quotas, logs, residency, and who can get admin access. Low-risk internal tenants might share pools with logical isolation, while regulated tenants get dedicated indexes, keys and compute.

On ownership, the platform team owns the shared runtime, identity integration, quotas, SLOs for the service and incident response for platform faults. Product teams own their sources, model choice within the approved list, prompts, tools, policies, task evaluation and user support. Writing this down as a RACI with escalation paths avoids the classic gap where an incident sits between two teams.

The key point is that isolation has to be enforced by infrastructure and access controls, never by a prompt telling the model not to reveal other tenants' data. I'd test it continuously with cross-tenant canary queries, noisy-neighbour load tests, quota exhaustion, failover, deletion propagation and audit log checks. For example, I'd plant a canary document in tenant A and alert if it ever appears in tenant B's retrieval. The trade-off is cost: stronger isolation means less sharing and lower utilisation.

**Follow-up probe:** When does a high-risk tenant justify a separate account or cluster rather than logical isolation?

**Follow-up answer:** When regulation, contracts or residency demand it, when the blast radius of a cross-tenant leak is unacceptable, or when the tenant needs its own keys, admin boundary or audit scope. A separate account or cluster gives a hard boundary that logical controls can't fully prove.

**Revision links:** [AI/ML system design]({{ '/interview-prep/cheat-sheets/ai-ml-system-design-production-architecture/' | relative_url }})

## Inference platform and performance governance

### DSTL-B5-06 — Review a capacity proposal based only on theoretical GPU FLOPS and average requests.

**Round:** System design · **Depth:** Advanced

**Strong answer signals**

- Reject theoretical compute as capacity evidence; require exact model/runtime/hardware and production-like arrival, input, output, concurrency, and quality distributions.
- Size from safe goodput within TTFT/TPOT/E2E SLOs with peak, burst, failure, maintenance, and scale-delay headroom.
- Include queue policy, rejection, warm capacity, downstream quotas, cost, and repeatable spike, soak, and recovery tests.

**Model answer**

I'd reject it as capacity evidence. Peak FLOPS and average request rate don't tell you what the system can serve within its latency targets, because LLM decode is usually memory-bandwidth bound and real traffic is bursty and skewed. I'd ask for the exact model, precision, inference engine and hardware, plus production-like distributions of arrival rate, input and output length, concurrency, and a quality check that the configuration still meets accuracy targets.

Then I'd size from goodput, meaning requests per second that meet the TTFT, time-per-output-token and end-to-end SLOs, measured by sweeping load until the tail breaks. For example, if a node sustains 12 requests per second at p95 TTFT under 800 ms but collapses at 15, the safe figure is 12, not whatever FLOPS implies. On top of that I'd add headroom for peak and burst, losing a node, maintenance windows, and the minutes it takes autoscaling to bring up a new GPU.

Finally I'd want the operational design: queue limits and priority, a rejection policy instead of unbounded queues, warm spare capacity, quotas on downstream dependencies, cost per successful request, and repeatable spike, soak and recovery tests. The main risk in the original proposal is a system that looks fine on average and fails every peak.

**Follow-up probe:** Which percentile and request classes should determine capacity rather than the average?

**Follow-up answer:** Capacity should be set by tail latency, typically p95 or p99 TTFT and TPOT at peak load, for the heaviest classes: long prompts, long outputs and premium or latency-critical traffic. Averages hide exactly the requests that break SLOs.

**Revision links:** [LLM inference optimization]({{ '/interview-prep/cheat-sheets/llm-inference-serving-optimization/' | relative_url }})

### DSTL-B5-07 — Decide whether to adopt quantization, speculative decoding, or more GPUs.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Start from the measured bottleneck—memory fit, bandwidth-bound decode, compute-heavy prefill, latency, or capacity—and define quality and SLO gates.
- Compare memory, TTFT, TPOT, goodput, stability, scaling efficiency, cost, and task or slice quality on the exact workload.
- Prefer the smallest reversible change with clear rollback; extra GPUs may lose efficiency through communication and speculative methods may have low acceptance.

**Model answer**

I'd let the measured bottleneck decide, not preference. So first I'd profile the workload: does the model fail to fit in memory, is decode memory-bandwidth bound, is prefill compute heavy because of long prompts, are we missing a latency target, or do we simply lack capacity at peak? And before trying anything I'd set the quality gates and SLOs that any option must pass.

Each option addresses a different problem. Quantization helps with memory fit and bandwidth-bound decode, but can cost accuracy on specific slices like maths or non-English text. Speculative decoding cuts per-token latency when the draft model's guesses are accepted often, but if acceptance is low on our traffic it just adds work. More GPUs add capacity, but tensor parallelism across them brings communication overhead, so scaling efficiency is often well below linear. I'd compare all three on the exact workload across memory, TTFT, TPOT, goodput, stability, cost and quality by slice. For example, INT8 weights might give 1.6x goodput with no measurable quality loss, which beats buying 50% more hardware.

I'd pick the smallest reversible change that clears the gates and ship it behind a flag with a clear rollback. The risk is a hidden quality regression, so I'd keep slice-level evaluations running after rollout.

**Follow-up probe:** When can INT4 make a model fit but fail to improve throughput?

**Follow-up answer:** When the model is compute-bound in prefill or at large batch sizes, or when the engine lacks efficient INT4 kernels, so dequantization overhead cancels the bandwidth savings. It fits in memory, but tokens per second don't improve and quality may still drop.

**Revision links:** [LLM inference optimization]({{ '/interview-prep/cheat-sheets/llm-inference-serving-optimization/' | relative_url }})

### DSTL-B5-08 — Set an organization-wide inference benchmark standard.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Require immutable model, tokenizer/template, precision, engine, driver, hardware, generation, dataset, and client identity.
- Reproduce traffic and token distributions, warm and cold states, concurrency and request-rate sweeps, errors, quality, tail latency, goodput, and cost.
- Retain raw results, variability, failures, and workload classes; prohibit cross-team comparisons lacking equivalent contracts.

**Model answer**

I'd define a standard that makes every benchmark reproducible and comparable, or explicitly marks it as not comparable. Every run would record an immutable identity: model and weights hash, tokenizer and chat template, precision, inference engine and version, driver, hardware, generation parameters, dataset version and client harness.

The workload has to look like production. That means replaying realistic arrival patterns and token length distributions, testing both warm and cold starts, and sweeping concurrency and request rate rather than reporting one point. Outputs would include errors, quality on a task set, TTFT and TPOT tail latency, goodput at the SLO, and cost per successful request. For example, a team claiming 3,000 tokens per second at batch size 256 with fixed 128-token prompts tells us nothing about a chat workload with 4,000-token prompts.

I'd require raw results to be retained along with run-to-run variability, failures, and the workload class, so others can re-analyse rather than trust a summary chart. And I'd prohibit cross-team comparisons unless the contracts match. The trade-off is overhead: a strict standard slows quick experiments, so I'd provide a shared harness that makes compliance the easy path and allow informal runs that are clearly labelled as such.

**Follow-up probe:** Why should timed-out and rejected requests remain in benchmark results?

**Follow-up answer:** Dropping them makes a system look faster and more capable than it is, because the hardest requests disappear from the statistics. They are real failures to users, so they must count against goodput and success rate.

**Revision links:** [LLM inference optimization]({{ '/interview-prep/cheat-sheets/llm-inference-serving-optimization/' | relative_url }})

### DSTL-B5-09 — Select an inference engine and serving platform for a multi-model Kubernetes estate.

**Round:** System design · **Depth:** Advanced

**Strong answer signals**

- Separate engine concerns such as batching, kernels, KV cache, and parallelism from platform concerns such as routing, rollout, autoscaling, tenancy, and lifecycle.
- Evaluate model and hardware support, distributed topology, API contracts, observability, upgrades, security, operational skill, and support.
- Prove the choice with representative failure, drain, scale, rollback, and compatibility tests rather than a feature matrix.

**Model answer**

I'd treat it as two separate decisions: the inference engine and the serving platform. The engine is about batching, kernels, KV-cache management, quantization and parallelism, which decide per-GPU efficiency. The platform is about routing, rollout, autoscaling, multi-tenancy, model lifecycle and governance across many models. Mixing the two leads to picking an engine for a platform feature or vice versa.

For each, I'd evaluate support for our model families and hardware, multi-node topology for large models, API compatibility (for example an OpenAI-style API), metrics and tracing, how painful upgrades are, security posture, and whether our team can actually operate it and get support. A typical outcome is a high-performance engine like vLLM or SGLang underneath a Kubernetes serving layer that handles routing, scaling and rollouts, but I'd let the tests decide.

I wouldn't decide from a feature matrix. I'd run representative tests: kill a pod mid-stream, drain a node, scale from zero under load, roll back a bad model version, and upgrade the engine with existing clients. As an example, if scale-up takes 6 minutes because of model loading, that might matter more than a 10% throughput gap. The main risk is lock-in to one engine, so I'd keep a stable API in front of it.

**Follow-up probe:** Why might vLLM plus Kubernetes primitives be enough for one team but not an enterprise platform?

**Follow-up answer:** For one team, vLLM with Deployments, Services and an autoscaler is simple and effective. An enterprise needs multi-tenant quotas, model routing, canary rollouts, cache-aware load balancing, governance, cost attribution and standard lifecycle across many models, which raw primitives leave every team to rebuild.

**Revision links:** [LLM inference optimization]({{ '/interview-prep/cheat-sheets/llm-inference-serving-optimization/' | relative_url }}) · [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

### DSTL-B5-10 — A new server configuration raises throughput but worsens p95 TTFT for premium users. Make the release decision.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Evaluate goodput and contractual slices, not aggregate throughput; a premium SLO regression can block release.
- Identify scheduler, batching, queue, long-prompt interference, and capacity causes through paired traffic classes and traces.
- Consider isolated pools or priority controls, canary the exact configuration, and define abort, rollback, and re-entry evidence.

**Model answer**

My default would be not to release it to premium traffic as it stands. Aggregate throughput is the wrong headline; what matters is goodput within each contractual SLO, and a p95 TTFT regression for premium users can block the release even if total throughput is better.

Next I'd find out why. Higher throughput with worse TTFT usually means the scheduler is batching more aggressively, longer queues before prefill, long prompts interfering with short ones, or simply less spare capacity. I'd compare the old and new configs on paired traffic classes and look at traces for queue time versus prefill time. For example, if premium p95 TTFT moved from 600 to 1,100 ms against an 800 ms SLO, and the extra time is all queueing, that points to scheduling rather than the model.

Then I'd look at options that keep the gain: a separate pool for premium, priority scheduling, chunked prefill, or caps on batch size for latency-sensitive classes. Whatever we choose, I'd canary the exact configuration with clear abort criteria tied to premium p95 TTFT and error rate, a rehearsed rollback, and defined evidence for re-entry. The trade-off is some lost throughput or extra cost in exchange for honouring the contract.

**Follow-up probe:** What evidence would justify releasing the configuration only for batch traffic?

**Follow-up answer:** Batch traffic would need no tight TTFT SLO, measurable goodput or cost gains on that class, and proof from routing tests that it runs on isolated capacity, so premium and interactive latency stays unchanged under peak load.

**Revision links:** [LLM inference optimization]({{ '/interview-prep/cheat-sheets/llm-inference-serving-optimization/' | relative_url }})

## MLOps/LLMOps operating model and delivery

### DSTL-B5-11 — Define platform and product-team responsibilities across the AI lifecycle.

**Round:** MLOps and production · **Depth:** Leadership

**Strong answer signals**

- The platform owns paved paths for identity, lineage, registries, CI/CD, serving, telemetry, security controls, and reusable evaluation infrastructure.
- Product teams own use-case requirements, data semantics, task evaluation, prompts/workflows, risk decisions, user outcomes, and domain support.
- Establish contracts, escalation, exception review, SLOs, costs, lifecycle ownership, and evidence required for promotion.

**Model answer**

I'd split it so the platform team owns the paved path and product teams own the use case and its outcomes. The platform provides identity and access, lineage, model and prompt registries, CI/CD, serving, telemetry, security controls, and reusable evaluation infrastructure such as harnesses, judges and dashboards. If a product team follows the paved path, they get those for free.

Product teams own what only they can know: the requirements, what the data means, task-specific evaluation sets and pass criteria, prompts and workflows, risk decisions for their use case, user outcomes and domain support. For example, the platform can run an evaluation service, but the claims team decides what a correct claims answer is and what error rate is acceptable.

To make this work in practice I'd write the interfaces down as contracts: platform SLOs, cost allocation, an escalation path, an exception review for teams that need to leave the paved path, and lifecycle ownership through retirement. Promotion to production would need defined evidence from both sides, such as platform checks passed plus product evaluation signed off. I'd measure success by how many teams ship without bespoke platform help and by incidents with unclear ownership. The risk is the platform becoming a bottleneck, so exceptions need a time-bounded review rather than a queue.

**Follow-up probe:** Which responsibility must remain with the product team even when the platform supplies an evaluation service?

**Follow-up answer:** The product team must keep ownership of task-specific evaluation criteria and the acceptance decision: what counts as correct for their users and what risk is acceptable. The platform supplies tooling, not the judgement of fitness for purpose.

**Revision links:** [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

### DSTL-B5-12 — Govern experiment tracking, registry approval, and production aliases.

**Round:** MLOps and production · **Depth:** Advanced

**Strong answer signals**

- Keep experiments for development evidence and a registry for immutable candidate identity, lineage, gates, approval, deployment, and retirement.
- Make aliases resolve to immutable artifacts in traces and restrict mutation through authorized, audited promotion workflows.
- Define owners, segregation of duties where needed, revalidation triggers, rollback references, and retention.

**Model answer**

I'd keep a clear line between experimentation and release. Experiment tracking is the record of development evidence, with runs, parameters, metrics and artifacts, and it can be messy. The registry holds candidates with an immutable identity: a version tied to an artifact hash, its training data and code lineage, the gates it passed, who approved it, where it's deployed, and when it was retired.

Aliases like `champion` or `production` are useful for deployment, but they're mutable pointers, so two rules matter. First, every production trace records the immutable version or digest the alias resolved to at request time, not just the alias. Second, moving an alias happens only through an authorised promotion workflow that checks gates and writes an audit record, never by someone editing it in the UI. For example, a promotion job could require passed evaluations and an approver from outside the training team for high-risk models, which gives segregation of duties where regulation needs it.

I'd also define owners per model, revalidation triggers such as a data source change or a dependency upgrade, a recorded rollback target for each promotion, and retention for artifacts and audit logs. The trade-off is some friction for teams, which I'd keep small by automating the workflow.

**Follow-up probe:** What audit gap appears if production traces record only the alias `champion`?

**Follow-up answer:** You can't tell which exact model version produced a given prediction, because `champion` may have pointed to different versions over time. Incident analysis, reproduction and regulatory audit all break; traces must log the resolved immutable version.

**Revision links:** [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

### DSTL-B5-13 — Introduce continuous training without allowing silent production replacement.

**Round:** MLOps and production · **Depth:** Leadership

**Strong answer signals**

- Define approved triggers, data and label maturation, reproducible pipelines, candidate lineage, and failure handling.
- Treat training output as a candidate subject to data, quality, safety, performance, fairness where applicable, and operational gates.
- Require accountable promotion, progressive rollout, rollback, and feedback controls that prevent poisoning and train/eval leakage.

**Model answer**

I'd let training run continuously but never let it deploy by itself. Retraining should start only from approved triggers, such as a schedule, a validated drift signal or enough newly matured labels. Labels need maturity rules, for example only using fraud labels older than 60 days so chargebacks have arrived. The pipeline must be reproducible, record candidate lineage, and fail loudly instead of quietly skipping steps.

Every output is just a candidate. It goes through data validation, quality against the current champion on fixed and recent test sets, safety checks, latency and cost, fairness checks where they apply, and operational readiness. Promotion is an accountable decision, automated for low-risk models within strict bounds, but always logged with an owner, and followed by progressive rollout with automatic rollback if live metrics degrade.

The subtle risk is the feedback loop. Production outcomes feed training, so I'd control which feedback is eligible, guard against poisoning from manipulated inputs, and keep evaluation data strictly separate from training windows to avoid leakage. For example, if the evaluation window overlaps the new training window, the candidate will look better than it really is. I'd verify the process by tracking how often candidates are rejected and why, since a gate that never rejects anything isn't doing its job.

**Follow-up probe:** Which data change should invalidate a previously accepted evaluation result?

**Follow-up answer:** Any change to the data that defined the evaluation: a label definition or labelling policy change, a schema or feature semantics change, a population shift, or overlap between the evaluation set and new training data. Each makes the old result non-comparable.

**Revision links:** [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

### DSTL-B5-14 — Choose shadow, canary, blue-green, rolling, or A/B for an AI release.

**Round:** MLOps and production · **Depth:** Advanced

**Strong answer signals**

- Match shadow to behavior comparison without user impact, canary to release risk, blue-green to fast environment switching, rolling to ordinary replacement, and A/B to product experiments.
- Account for duplicate cost, state and schema compatibility, cohort comparability, side-effect fencing, capacity, and rollback speed.
- Define exact candidate, exposure, success and abort gates, owner, duration, and post-release verification.

**Model answer**

I'd choose the strategy based on the question the release has to answer. Shadow fits when I want to compare behaviour on real traffic without users seeing it. Canary fits when the main concern is release risk and I want to limit blast radius. Blue-green fits when I need near-instant switching between whole environments. Rolling is fine for ordinary replacements with low behavioural risk. A/B is for product questions, where I need a controlled comparison of user or business outcomes.

Each has costs. Shadow doubles inference cost and needs side effects fenced off. Blue-green needs two full environments and compatible state and schemas, otherwise switching back isn't really possible. A/B needs comparable cohorts and enough traffic and time for statistical power. Canary needs capacity planning and fast rollback. For example, a new LLM prompt version might go to shadow for a week for quality comparison, then a 5% canary with abort gates, then an A/B to measure task completion.

Whatever I pick, I'd write down the exact candidate version, exposure percentage and cohorts, success and abort criteria, owner, duration and post-release checks. The main risk is mixing purposes, for example treating a canary as proof of business value when it was never powered to show that.

**Follow-up probe:** Why must a shadow agent have write tools disabled or fenced?

**Follow-up answer:** Shadow traffic is real input, so an agent with live write tools would send emails, update records or trigger payments twice, causing real side effects for a candidate nobody approved. Tools must be disabled, stubbed or routed to a sandbox and their intended calls logged for comparison.

**Revision links:** [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

### DSTL-B5-15 — Approve a release with a database migration that may make rollback unsafe.

**Round:** MLOps and production · **Depth:** Leadership

**Strong answer signals**

- Require expand-contract or backward-compatible migration where possible, tested backups, active-job strategy, and explicit point-of-no-return.
- Compare rollback with forward recovery, including data integrity, irreversible side effects, downtime, and operator capability.
- Stage the change, validate old and new versions, rehearse recovery, assign authority, and document residual risk before exposure.

**Model answer**

I'd approve it only once the migration is reshaped so that rollback is either safe or clearly replaced by a tested forward-recovery plan. My first ask would be an expand-contract approach: add new columns or tables alongside the old ones, have the application work with both, backfill, and only drop old structures in a later release. I'd also want tested backups with a known restore time, a plan for in-flight jobs, and an explicit point of no return written into the runbook.

If some step is truly irreversible, I'd compare rollback with forward recovery honestly: what happens to data integrity, which side effects can't be undone, how much downtime each takes, and whether the on-call engineers can actually run it. For example, if a restore takes 4 hours but a forward fix takes 30 minutes and has been rehearsed, forward recovery may be the safer plan.

Then I'd stage it: run the migration in a production-like environment, check that both the old and new application versions work against the new schema, rehearse recovery, name who has authority to call go or no-go at the point of no return, and document the remaining risk with an owner. I'd verify success with data reconciliation checks before contracting.

**Follow-up probe:** When should the application release be separated from the irreversible migration?

**Follow-up answer:** Whenever the migration can't be undone, separate them. Ship the application so it works with both old and new schemas first, prove it in production, then run the irreversible step as its own change with its own approval, so an app rollback never depends on reversing the data.

**Revision links:** [MLOps and LLMOps]({{ '/interview-prep/cheat-sheets/mlops-llmops-deployment-lifecycle/' | relative_url }})

## Production quality, SLOs, capacity, and FinOps

### DSTL-B5-16 — Define SLOs for a shared RAG and agent platform.

**Round:** MLOps and production · **Depth:** Leadership

**Strong answer signals**

- Separate availability, latency, task quality, permission correctness, safety, freshness, side-effect integrity, and cost by risk and tenant class.
- Define SLIs, windows, sample and label coverage, no-data behavior, threshold authority, error budgets, and dependency allocation.
- Tie burn alerts and release policy to actionable runbooks, degraded modes, rollback, and accountable owners.

**Model answer**

I'd define a small set of SLOs per tenant and risk class rather than one platform-wide uptime number. For a RAG and agent platform, an HTTP 200 doesn't mean success, so I'd separate availability, latency, task quality, permission correctness, safety, data freshness, side-effect integrity for agent actions, and cost. A low-risk internal search tenant might get 99.5% availability and sampled quality checks, while a finance agent tenant gets stricter permission and side-effect objectives.

For each SLO I'd specify the SLI and how it's measured, the window, how much traffic is sampled or labelled, what happens when there's no data, who has authority to set the threshold, the error budget, and how the budget is split across dependencies like the model provider and vector store. For example, a quality SLI might be "share of sampled answers rated supported and correct, at least 95% over 28 days, with at least 400 labels".

Then I'd connect budget burn to action. Fast burn pages the owner with a runbook; slow burn opens a ticket. When budget is exhausted, releases freeze for that tenant, and degraded modes like retrieval-only answers or disabling write tools are ready. The trade-off is labelling cost for quality SLIs, which I'd balance by sampling according to risk.

**Follow-up probe:** How do you represent an HTTP-successful response with an invalid or unauthorized answer in the SLI?

**Follow-up answer:** I'd count it as a bad event in the good-request SLI: a request is good only if it is available, on time, authorised and valid. Unauthorized content is also tracked separately as a severity-one security event, not just a budget deduction.

**Revision links:** [AI production operations]({{ '/interview-prep/cheat-sheets/ai-production-monitoring-cost-capacity/' | relative_url }})

### DSTL-B5-17 — Decide whether production drift warrants retraining.

**Round:** MLOps and production · **Depth:** Advanced

**Strong answer signals**

- Distinguish covariate, prior, concept, output, traffic, and instrumentation changes using versioned baselines and slices.
- Verify telemetry, sample size, seasonality, label coverage, and actual outcome degradation; drift alone is not correctness evidence.
- Choose investigation, threshold review, data repair, retraining, rollback, or no action based on validated cause and business impact.

**Model answer**

Drift on its own doesn't justify retraining; I'd retrain only when I can show a cause that retraining actually fixes and a real impact on outcomes. First I'd classify the change against a versioned baseline and by slice. Is it covariate shift in the inputs, prior shift in the class mix, concept drift in the relationship between inputs and labels, a change in output distribution, a traffic mix change such as a new customer segment, or an instrumentation problem like a broken feature pipeline?

Then I'd check whether it's real and whether it matters. I'd verify telemetry, check the sample size, compare with the same season last year, look at label coverage, and most importantly look for degradation in actual outcomes. For example, a population stability index jump on one feature could just be a logging change shipped last Tuesday, and the outcome metrics could be flat.

The response depends on the cause. A pipeline bug needs data repair, not retraining. Prior shift may only need threshold recalibration. A new segment might need investigation and targeted data collection. Genuine concept drift with degrading outcomes justifies retraining or rolling back to a model that's more robust. Sometimes the right answer is no action. The risk with retraining by reflex is learning from corrupted data and making things worse.

**Follow-up probe:** Which type of drift cannot be established without labels or outcome evidence?

**Follow-up answer:** Concept drift, and prior or label shift in P(y), need labels or outcome evidence; concept drift, a change in P(y|x), is the clearest case, because the inputs may look identical while the correct answer has changed. Input statistics alone only reveal covariate or traffic shifts.

**Revision links:** [AI production operations]({{ '/interview-prep/cheat-sheets/ai-production-monitoring-cost-capacity/' | relative_url }})

### DSTL-B5-18 — Establish cost governance for teams sharing GPUs and managed providers.

**Round:** MLOps and production · **Depth:** Leadership

**Strong answer signals**

- Attribute dedicated and provider compute, tokens, idle capacity, retrieval, tools, storage, telemetry, evaluation, and human review to teams and successful outcomes.
- Set budgets, quotas, service tiers, showback or chargeback, anomaly alerts, and exception governance while preserving minimum quality and safety.
- Use measured cost-quality-latency frontiers for routing and capacity decisions and revisit them after workload or price changes.

**Model answer**

I'd make cost visible per team and per successful outcome first, then add controls, while making sure cost pressure never drops a product below its minimum quality and safety bar. Attribution covers dedicated GPU hours including idle capacity, provider tokens, retrieval and vector storage, tool calls, telemetry, evaluation runs and human review. The useful unit is cost per accepted outcome, not cost per token, since a cheaper model that doubles corrections isn't cheaper.

On controls, each team gets a budget and quotas tied to a service tier, starting with showback and moving to chargeback once the numbers are trusted. I'd add anomaly alerts, for example spend jumping 40% day over day, and an exception process with an owner and expiry for teams that need more. For shared GPUs, idle cost is allocated by reservation, so nobody hoards capacity for free.

For routing and capacity decisions, I'd keep measured cost, quality and latency frontiers per workload: which models or configurations are on the efficient curve for a given task. Those get revisited when the workload changes or provider pricing moves, which in this market happens often. The main risk is teams gaming the metric by cutting evaluation or review, which is why those minimum quality and safety bars are non-negotiable.

**Follow-up probe:** How would you prevent one team's long-context jobs from consuming shared interactive capacity?

**Follow-up answer:** Put long-context batch jobs in a separate pool or priority class with their own quota, admission control and token limits, schedule them off-peak, and let interactive traffic preempt them. I'd also alert when interactive TTFT degrades with batch load.

**Revision links:** [AI production operations]({{ '/interview-prep/cheat-sheets/ai-production-monitoring-cost-capacity/' | relative_url }})

### DSTL-B5-19 — Design an alerting and on-call model for AI quality and service failures.

**Round:** MLOps and production · **Depth:** Leadership

**Strong answer signals**

- Page only actionable immediate risks, ticket slower work, and use dashboards for observation; every signal needs owner, threshold source, and runbook.
- Include exact lineage, affected slices, evidence coverage, telemetry health, likely changes, fallback and rollback state, and business impact.
- Test delivery, escalation, no-data behavior, deduplication, and runbooks through safe synthetic failures and incident drills.

**Model answer**

I'd design it around actionability: page only for immediate, user-affecting risk that a human can act on now, open tickets for slower degradation, and leave everything else on dashboards. Every alert needs an owner, a documented reason for its threshold, and a runbook. For example, a spike in unauthorised retrieval or agent tool errors pages someone, while a gradual 2-point dip in sampled answer quality over a week becomes a ticket.

The alert itself should carry the context needed to act: the exact model, prompt, index and config versions in production, which slices are affected, how much evidence there is (sample size, label coverage), whether telemetry itself is healthy, recent changes, current fallback and rollback state, and an estimate of business impact. That saves the first 20 minutes of every incident.

Then I'd test the system, not just the model. I'd inject synthetic failures safely, such as a stalled index refresh, a provider timeout or a missing metric stream, to check delivery, escalation, deduplication and no-data alerts, and run regular drills using the runbooks. For AI quality specifically, I'd be careful with automatic actions, because quality signals are noisy and delayed. The trade-off is sensitivity versus fatigue, so I'd review page volume and false-alarm rate every month.

**Follow-up probe:** Why should a noisy LLM-judge score rarely trigger automatic rollback by itself?

**Follow-up answer:** LLM-judge scores are noisy, biased and can shift with judge version or traffic mix, so a dip may be measurement error. Rolling back on that alone risks reverting good releases; I'd combine it with corroborating signals or human review before acting.

**Revision links:** [AI production operations]({{ '/interview-prep/cheat-sheets/ai-production-monitoring-cost-capacity/' | relative_url }})

### DSTL-B5-20 — Lead a platform incident involving queue growth, fallback traffic, and rising cost.

**Round:** Incident response · **Depth:** Leadership

**Strong answer signals**

- Verify telemetry, declare impact, stop amplification through admission, load shedding, retry control, quotas, circuit breaking, or reduced capability.
- Preserve exact release and routing evidence, coordinate model, platform, provider, product, and security owners, and communicate user impact.
- Reconcile incomplete work, restore gradually, then correct capacity, fallback, alert, cost, and change-management gaps with recurrence tests.

**Model answer**

My first move would be to confirm the signals are real, declare an incident with a clear impact statement, and stop the amplification. Queue growth plus fallback traffic plus rising cost usually means a feedback loop: slow primary, retries, more fallback calls. So I'd tighten admission control, shed low-priority load, cap retries, apply quotas, open circuit breakers on the failing path, or temporarily reduce capability, for example disabling long-context features.

Alongside that, I'd preserve evidence: the exact release, model and routing configuration in place, and recent changes, before anyone "fixes" things and destroys the trail. I'd coordinate the model, platform, provider, product and security owners with one incident lead, and send regular user-facing updates on impact and expected recovery.

For recovery, I'd reconcile incomplete or duplicated work, such as half-finished agent actions, then restore traffic gradually while watching queue depth and error rates. For example, if fallback traffic reached 60% and cost tripled in an hour, capping retries would cut load enough to recover within about 30 minutes. Afterwards, the blameless review would address capacity, fallback design, alert thresholds, cost guardrails and change management, with recurrence tests proving each fix. The risk to manage is restoring too fast and triggering the same loop.

**Follow-up probe:** Which signals show that the fallback is protecting availability but violating quality or budget?

**Follow-up answer:** Rising fallback share with flat availability but falling quality scores, more corrections or escalations, lower citation support, or cost per successful request and token spend rising beyond budget. That means fallback is masking an outage at an unacceptable price.

**Revision links:** [AI production operations]({{ '/interview-prep/cheat-sheets/ai-production-monitoring-cost-capacity/' | relative_url }})

## Data and distributed compute engineering

### DSTL-B6-01 — Define a workload contract before standardizing a data-processing engine.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Capture volume and growth, file shape, arrival and skew distributions, freshness, latency, replay, correctness, security, retention, cost, and operating ownership by workload class.
- Compare database, warehouse, single-node, batch-distributed, and streaming options on representative work, including coordination and operational overhead.
- Establish a paved road with evidence-based escape criteria, portability and migration expectations, telemetry, support ownership, and periodic review triggers.

**Model answer**

I'd write the workload contract first and let the engine choice follow from it, because "standardise on Spark" or "standardise on DuckDB" without that is just preference. For each workload class I'd capture data volume and growth, file sizes and formats, arrival patterns and key skew, freshness and latency needs, replay requirements, correctness guarantees, security and retention, cost limits, and who operates it.

Then I'd compare the realistic options on representative jobs rather than benchmarks: the existing database or warehouse, a single-node engine like DuckDB or Polars, distributed batch like Spark, and streaming like Flink. I'd include coordination and operational overhead, not just runtime. For example, a 20 GB daily aggregation might take 3 minutes on one node and 6 on a cluster once startup and shuffle are counted, with far more to operate.

The outcome is a paved road with clear escape criteria: the default for each class, the evidence a team needs to go elsewhere, portability expectations such as open table formats so migration stays possible, standard telemetry, who supports what, and triggers for reviewing the standard, such as a volume threshold or a new workload type. The risk is that the standard becomes a mandate that outlives its reasons, so I'd review it at least yearly against actual usage and cost.

**Follow-up probe:** How would you prevent the platform standard from forcing small teams onto unnecessary clusters?

**Follow-up answer:** Make the default for small workloads the warehouse or a single-node engine, with clusters only above defined thresholds of volume, latency or concurrency. Teams then justify moving up, not down, and the platform measures overprovisioned or mostly idle cluster jobs.

**Revision links:** [Data and distributed compute]({{ '/interview-prep/cheat-sheets/data-distributed-compute-engineering/' | relative_url }})

### DSTL-B6-02 — Govern reproducible backfills across live feature, RAG, and analytics pipelines.

**Round:** Data and features · **Depth:** Advanced

**Strong answer signals**

- Require bounded intervals, immutable source snapshot or offsets, code and config identity, output manifest, owner, capacity quota, downstream impact, and rollback plan.
- Keep raw evidence reproducible and derived products rebuildable; use deterministic keys, staged publication, idempotent sinks, and reconciliation rather than silent overwrites.
- Isolate live SLOs, validate counts and distributions plus point-in-time correctness and permissions, notify consumers, and retain an auditable run record.

**Model answer**

I'd treat every backfill as a governed change with a run record, not an ad hoc script. Before it runs, it needs a bounded time interval, an immutable source snapshot or stream offsets, the exact code and config versions, an expected output manifest, an owner, a compute quota, a list of affected consumers and a rollback plan.

The design principle is that raw evidence stays reproducible and everything derived can be rebuilt. So writes use deterministic keys and idempotent sinks, results are staged and published atomically, and reconciliation replaces silent overwrites. For example, a feature backfill writes to a new partition or table version, we compare row counts and distributions against the old one, and only then switch the pointer. For a RAG index, that means building a new index version and swapping the alias.

While it runs, it must not hurt live SLOs, so it gets its own capacity or a low priority. Validation covers counts and distributions, point-in-time correctness so features don't leak future data, and permissions, so documents that were deleted or restricted don't reappear in the index. Consumers get notified before and after, and the run record is retained for audit. The trade-off is extra storage for versions, which is cheap compared with a corrupted training set.

**Follow-up probe:** When should a backfill create a new version instead of replacing the current table or index?

**Follow-up answer:** Create a new version whenever results could change semantics, when consumers need to compare old and new, when rollback must be instant, or when models or audits reference the old data. Replace in place only for idempotent repairs of known-bad partitions with no downstream dependencies.

**Revision links:** [Data and distributed compute]({{ '/interview-prep/cheat-sheets/data-distributed-compute-engineering/' | relative_url }})

### DSTL-B6-03 — Lead the design of a real-time fraud-feature platform with online/offline parity.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Align event definitions, event time, keys, ordering, duplicates, corrections, watermark, label delay, freshness, availability, and acceptable fallback with domain owners.
- Separate immutable events, curated snapshots, versioned stream processing, online features, and point-in-time offline history with ownership and access contracts.
- Gate rollout on replay, parity, late-data, failure, capacity, and reconciliation tests; monitor lag, state, skew, checkpoints, feature quality, cost, and business outcomes.

**Model answer**

I'd start by aligning definitions with the fraud, payments and risk owners before writing any pipeline, because parity problems are usually definition problems. We'd agree on event definitions, event time versus processing time, entity keys, ordering and duplicates, how corrections arrive, watermark and allowed lateness, label delay (chargebacks can take 60 to 90 days), freshness and availability targets, and what the model does if a feature is missing.

The architecture separates layers with clear owners and access contracts: an immutable event log, curated snapshots, versioned stream processing that computes features, an online store for low-latency serving, and a point-in-time offline history for training. Ideally the same feature definition generates both online and offline values, so they can't silently diverge.

Rollout is gated on evidence: replaying historical events and checking the online values match offline within tolerance, late-data and out-of-order tests, failure and restart from checkpoints, capacity at peak transaction rates, and reconciliation against source systems. For example, I'd require 99.9% of replayed feature values to match exactly and investigate the rest. In production, I'd monitor consumer lag, state size, key skew, checkpoint health, feature distributions, cost and the fraud outcomes themselves. The main trade-off is latency against correctness, so the allowed-lateness window is a business decision, not just an engineering one.

**Follow-up probe:** Who should own a late-event correction that changes both a served feature and a historical label?

**Follow-up answer:** The source domain team owns the correction itself; the feature platform owns propagating it consistently to online and offline stores; and the fraud data science owner decides how relabelled history affects training and evaluation. All of it is recorded under one correction ticket with lineage.

**Revision links:** [Data and distributed compute]({{ '/interview-prep/cheat-sheets/data-distributed-compute-engineering/' | relative_url }})

### DSTL-B6-04 — Establish data contracts and quality gates for ML and GenAI products.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Define owner, schema and semantics, keys, units, event time, freshness, allowed evolution, privacy, retention, compatibility, and downstream decision consequences.
- Layer deterministic schema, uniqueness, invariant, volume, freshness, distribution, point-in-time, deletion, and access checks with quarantine and recovery behavior.
- Assign thresholds and response owners, version contracts with consumers, test breaking evolution, and measure incidents and rebuild success rather than tool adoption.

**Model answer**

I'd define contracts at the boundaries where data changes hands, and judge them by fewer incidents, not by how many tools we've adopted. Each contract names an owner, the schema and the meaning of each field, keys, units, event time, freshness, which changes are allowed, privacy classification, retention, compatibility rules, and what downstream decisions depend on the data. That last part tells the producer why a change matters.

Quality gates come in layers. Deterministic checks first: schema, uniqueness, invariants such as amount never negative, volume and freshness. Then distribution checks, point-in-time correctness for training data, deletion propagation, and access checks. For GenAI, the same applies to documents feeding a RAG index, including permissions and source freshness. Failures route data to quarantine with a defined recovery path instead of either blocking everything or passing it silently.

Every threshold has an owner who responds when it fires. Contracts are versioned with their consumers, and breaking changes are tested in CI against consumer expectations before release. For example, a producer renaming a status value from "closed" to "resolved" would fail a contract test rather than silently zeroing a feature. I'd measure success by data incidents, time to detect, and how reliably we can rebuild a dataset. The risk is alert fatigue, so I'd start with the few contracts behind the most important decisions.

**Follow-up probe:** Which type-compatible schema change can still break model behavior?

**Follow-up answer:** A change in units or semantics that keeps the type, such as amounts switching from cents to dollars, a timestamp moving from UTC to local time, or a category code being reused with a new meaning. The schema still validates but the model receives silently wrong inputs.

**Revision links:** [Data and distributed compute]({{ '/interview-prep/cheat-sheets/data-distributed-compute-engineering/' | relative_url }})

### DSTL-B6-05 — Decide how far to scale a distributed-training platform.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Segment actual model size, data volume, run frequency, time-to-result, reliability, topology, utilization, checkpoint, and team-skill needs before funding complexity.
- Standardize DDP first where models fit, add sharding or other parallelism for demonstrated memory and throughput limits, and preserve global-batch and reproducibility controls.
- Track useful training throughput, scaling efficiency, queue time, failure recovery, idle capacity, cost per accepted model, adoption, exceptions, and platform exit criteria.

**Model answer**

I'd scale it only as far as the demand we can actually see. So I'd first segment the real workloads: model sizes, data volumes, how often teams train, how fast they need results, reliability needs, network topology, current GPU utilisation, checkpointing and team skills. Often most jobs fit on a single node, and a few large ones drive the push for complexity.

The default would be standard data-parallel training with PyTorch DDP wherever the model fits on one GPU. When we see real memory limits, we'd add sharding such as FSDP or ZeRO, and only add tensor or pipeline parallelism for models that need it. Throughout, the platform should keep global batch size, learning-rate scaling, seeds and checkpoints consistent so results stay reproducible when the number of GPUs changes.

Then I'd measure it as a product: useful training throughput, scaling efficiency (for example, if going from 8 to 32 GPUs gives only 2x speed, that's 50% efficiency and worth examining), queue wait, recovery time after failures, idle capacity, cost per accepted model, adoption, and how many exceptions teams request. I'd also set exit criteria, such as moving to a managed service if it becomes cheaper. The main risk is building a sophisticated platform that a handful of jobs use.

**Follow-up probe:** What evidence would tell you that a managed service is cheaper than operating the internal platform?

**Follow-up answer:** A like-for-like comparison of fully loaded internal cost, including GPUs, idle capacity, engineers, on-call and upgrades, against managed pricing for the same jobs, together with comparable or better queue time, reliability and time-to-result. Low utilisation and rising support toil are strong signals.

**Revision links:** [Data and distributed compute]({{ '/interview-prep/cheat-sheets/data-distributed-compute-engineering/' | relative_url }})

## AI security, privacy, and governance

### DSTL-B6-06 — Create an AI-governance operating model that supports delivery rather than a one-time checklist.

**Round:** Responsible AI and governance · **Depth:** Leadership

**Strong answer signals**

- Maintain an inventory with accountable owner, intended and excluded use, users, system boundary, risk tier, data and release lineage, and applicable policy or jurisdiction.
- Define decision rights for data, product, DS, engineering, security, privacy, legal, model risk, operations, release approval, exceptions, incidents, and retirement.
- Require proportional evaluation, threat modeling, human oversight, rollout, monitoring, evidence retention, review triggers, and time-bounded residual-risk acceptance.

**Model answer**

I'd make governance a lightweight, continuous operating rhythm built into delivery, rather than a document signed once before launch. It starts with an inventory: every AI system with an accountable owner, intended and excluded uses, users, system boundary, risk tier, data and release lineage, and the policies or jurisdictions that apply. Without that inventory, nobody knows what to govern.

Next come clear decision rights. Product owns the use case and outcomes, data owners own data use, data science owns evaluation design, engineering owns operations, and security, privacy, legal and model risk each own their specific approvals. I'd also define who approves releases and exceptions, who leads incidents, and who decides retirement. For a low-risk internal summariser, approvals might be self-service; for a credit decision model, they involve model risk and legal.

The controls scale with risk: proportional evaluation, threat modelling, human oversight where it matters, staged rollout, monitoring, and retained evidence. Residual risk is accepted by a named owner for a fixed period, say 6 months, then reviewed. Review triggers include model changes, new data, new users or jurisdictions. I'd measure success by review cycle time and by how many incidents the process caught early. The risk is bureaucracy, so low-tier systems should get through in days, not months.

**Follow-up probe:** Which material change should automatically reopen a previously approved assessment?

**Follow-up answer:** A change in intended use or user population, a new data source or sensitive data class, a model or provider swap, added autonomy or write tools, a new jurisdiction, or a material incident. Each changes the risk the original assessment evaluated.

**Revision links:** [AI security, privacy, and governance]({{ '/interview-prep/cheat-sheets/ai-security-privacy-governance/' | relative_url }})

### DSTL-B6-07 — Lead security and privacy design for a cross-domain enterprise RAG service.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Map identities, tenants, corpora, permissions, data classes, providers, indexes, caches, traces, regions, tools, and trust boundaries with data owners.
- Enforce current authorization before retrieval, lineage and revocation through derived stores, minimization and retention, tenant-scoped caching, safe provider settings, and auditable access.
- Gate each domain independently with cross-tenant canaries, poisoned/revoked content, citation support, deletion, incident, and recovery cases; prohibit shared rollout when evidence is incomplete.

**Model answer**

I'd start by mapping the system with the data owners: identities, tenants, corpora, permission models, data classes, model providers, indexes, caches, traces, regions, tools and every trust boundary between them. Cross-domain RAG mostly fails where data moves into a derived store that has lost its original permissions.

The key controls follow from that. Authorisation is checked against the source's current permissions before retrieval, not just at indexing time. Lineage connects every chunk and embedding to its source, so revocation and deletion propagate through indexes, caches and logs. We minimise what's stored and set retention limits, scope caches by tenant and user permissions, use provider settings that disable training on our data and limit retention, and keep auditable access logs.

Then each domain is gated independently, because HR data and engineering docs carry very different risks. Tests include cross-tenant canary documents, poisoned or prompt-injected content, revoked documents that must disappear within an agreed window, citation support checks, deletion, incident response and recovery. For example, revoking a user's access to a folder should remove those chunks from their results within, say, 15 minutes, verified by an automated test. If a domain's evidence is incomplete, it doesn't join the shared rollout. The trade-off is slower onboarding per domain in exchange for containing blast radius.

**Follow-up probe:** How would you handle one business unit requesting a weaker retention policy for faster delivery?

**Follow-up answer:** I'd quantify the risk, check it against policy and legal obligations with the privacy owner, and offer faster compliant options. If an exception is still requested, a named accountable owner signs a time-bounded risk acceptance, isolated to that unit with its own storage and review date.

**Revision links:** [AI security, privacy, and governance]({{ '/interview-prep/cheat-sheets/ai-security-privacy-governance/' | relative_url }})

### DSTL-B6-08 — Define impact-based security release gates for an agent platform.

**Round:** Responsible AI and governance · **Depth:** Leadership

**Strong answer signals**

- Prioritize unauthorized data access and effects, cross-tenant isolation, tool permission, approval, injection, supply chain, replay, resource abuse, and recovery from the exact threat model.
- Combine ordinary application tests, deterministic state assertions, bounded adversarial scenarios, scanners, calibrated content evaluation, load caps, and rollback rehearsal.
- Set severity and acceptance criteria, evidence identity, exception owner and expiry, remediation and retest workflow, plus kill-switch and incident ownership.

**Model answer**

I'd base the gates on impact from the platform's actual threat model, not a generic checklist. The highest priorities are unauthorised data access, unauthorised actions, cross-tenant leakage, tool permissions and approval bypass, prompt injection through retrieved content, supply chain issues in tools and models, replayed requests, resource abuse, and the ability to recover. An agent that can only read public docs needs far lighter gates than one that can issue refunds.

Evidence comes from several kinds of test, since no single one is sufficient. That includes normal application security testing, deterministic assertions on state such as "no write happened without an approval token", bounded adversarial scenarios for injection and escalation, dependency and secret scanners, calibrated content evaluations, load caps, and a rehearsed rollback. For example, a release might require zero successful unauthorised tool calls across a set of 500 injection scenarios.

Each finding gets a severity with acceptance criteria: critical issues block, others need a fix date. Evidence is tied to the exact build tested. Exceptions have a named owner and an expiry, followed by remediation and a retest. And before release, there's a tested kill switch that disables tools or the whole agent, plus clear incident ownership. The risk is gates becoming a box-ticking exercise, so I'd review them after each incident.

**Follow-up probe:** Why should a scanner pass never be the sole release criterion?

**Follow-up answer:** Scanners only detect known patterns in what they cover; they don't prove authorisation logic, tool permissions, business-level abuse or novel injection paths are safe. A pass shows absence of detected issues, not absence of risk, so it must be combined with scenario tests and threat-model coverage.

**Revision links:** [AI security, privacy, and governance]({{ '/interview-prep/cheat-sheets/ai-security-privacy-governance/' | relative_url }})

### DSTL-B6-09 — Govern sensitive data across prompts, traces, evaluation, fine-tuning, and feedback.

**Round:** Responsible AI and governance · **Depth:** Leadership

**Strong answer signals**

- Build a purpose and data inventory across inputs, retrieval, embeddings, memory, output, caches, telemetry, evaluation, feedback, provider retention, and training.
- Apply minimization, classification, access, encryption, pseudonymization or redaction, residency, retention, deletion propagation, privacy-safe test data, and field-level logging controls.
- Assign data and privacy owners, validate provider contracts and workflows for access/export/correction/deletion, test incidents, and avoid claiming anonymity without a threat model.

**Model answer**

I'd start with a purpose-based inventory of where sensitive data goes, because in GenAI systems it spreads quickly. That covers user inputs, retrieved content, embeddings, agent memory, outputs, caches, logs and traces, evaluation sets, feedback, what the provider retains, and any fine-tuning data. Each flow gets a purpose and a legal basis.

Then I'd apply controls at each point: collect the minimum, classify data, restrict access, encrypt, pseudonymise or redact where we can, respect residency, set retention, and propagate deletion into derived stores. For testing, I'd use synthetic or properly de-identified data. Logging gets field-level controls, so a trace keeps the request ID and model version but redacts the prompt body for sensitive tenants. For example, support transcripts going into an evaluation set would be redacted and expire after 90 days unless renewed.

Ownership matters as much as tooling. Data and privacy owners sign off on each use, provider contracts are checked for retention and training terms, and we test the workflows for access, export, correction and deletion requests end to end, plus a data incident drill. I'd also be careful with language: redacted or pseudonymised data isn't anonymous unless a threat model shows re-identification is impractical. The main risk is derived copies we forgot about, so the inventory must be kept current.

**Follow-up probe:** Which derived artifact is most likely to survive after the source record is deleted?

**Follow-up answer:** Fine-tuned model weights are the most likely survivor, since the data's influence can't be selectively removed without retraining. Embeddings, evaluation sets, caches and backups are also common leftovers, so deletion propagation must cover all of them.

**Revision links:** [AI security, privacy, and governance]({{ '/interview-prep/cheat-sheets/ai-security-privacy-governance/' | relative_url }})

### DSTL-B6-10 — Respond to a request to claim NIST, OWASP, or EU AI Act compliance.

**Round:** Responsible AI and governance · **Depth:** Leadership

**Strong answer signals**

- Clarify that catalogs and frameworks organize risk evidence while legal applicability and formal conformity depend on jurisdiction, actor role, use, dates, and accountable qualified owners.
- Map the exact system to applicable lifecycle, security, privacy, transparency, oversight, documentation, monitoring, and incident obligations without inventing certification.
- Present implemented, tested, missing, excepted, and owner-accepted controls separately; define evidence, deadlines, change triggers, and external review where required.

**Model answer**

I'd decline to make a blanket compliance claim and offer an evidence-based statement instead. NIST's AI Risk Management Framework is voluntary guidance, and OWASP's LLM Top 10 is a list of security risks; neither certifies anything. The EU AI Act is law, but whether and how it applies depends on jurisdiction, our role as provider or deployer, the use case and risk category, which obligations are in force on which dates, and determinations by qualified legal owners, not by the data science team.

What I'd do is map our specific system to the obligations and controls that actually apply: lifecycle risk management, security, privacy, transparency to users, human oversight, technical documentation, monitoring and incident reporting. For example, a customer chatbot may mainly have transparency obligations, while a hiring screening tool would likely be high-risk with much heavier requirements. We wouldn't invent a certification that doesn't exist.

The output is a status report that keeps controls separate: implemented and tested, implemented but untested, missing, covered by an exception, and risks accepted by a named owner. Each gap gets evidence requirements, a deadline and an owner, plus triggers for re-review when the system changes. Where formal conformity assessment or external audit is required, we'd plan for it. The risk of overclaiming is legal and reputational, so precise wording matters.

**Follow-up probe:** How would you explain residual risk to an executive without hiding uncertainty or making a legal conclusion?

**Follow-up answer:** I'd describe the main risk scenarios, how likely and severe we believe each is, how confident we are and why, what controls are in place and untested, and who must decide. I'd state clearly that legal applicability is for counsel to judge, not something I can conclude.

**Revision links:** [AI security, privacy, and governance]({{ '/interview-prep/cheat-sheets/ai-security-privacy-governance/' | relative_url }})

## Technical leadership and product thinking

### DSTL-B6-11 — Turn an ambiguous “use GenAI” request into an outcome-based roadmap.

**Round:** Leadership and strategy · **Depth:** Leadership

**Strong answer signals**

- Define user and decision, current workflow and baseline, value, error cost, constraints, guardrails, adoption path, and explicit non-goals.
- Compare process change, rules, dashboard, search, classical ML, RAG, agent, vendor, and human service using the smallest evidence that can change a decision.
- Sequence now/next/later around one vertical slice, uncertainty and dependencies, with owners, stop or pivot criteria, accepted risk, and decision dates.

**Model answer**

I'd turn "use GenAI" into a specific problem before talking about solutions. That means naming the user and the decision they make, mapping the current workflow and its baseline numbers, estimating the value of improving it and the cost of errors, and listing constraints, guardrails, how adoption would happen, and what we're explicitly not doing. For example, "reduce time for procurement analysts to answer supplier policy questions from 20 minutes to under 5, with no wrong policy citations" is something we can plan against.

Then I'd compare the full range of options, not just GenAI: a process change, rules, a dashboard, better search, classical ML, RAG, an agent, a vendor product, or a human service. For each, I'd ask what's the smallest piece of evidence that would change our decision, such as a two-week prototype on 50 real questions, or simply measuring how often the answer is already in a findable document.

The roadmap becomes now, next and later around one vertical slice that delivers value end to end, ordered by uncertainty and dependencies. Each stage has an owner, stop or pivot criteria, the risk we're accepting, and a date when we decide. The trade-off is that this feels slower than a big launch, but it avoids funding a solution looking for a problem.

**Follow-up probe:** What would make you stop the initiative after the first experiment?

**Follow-up answer:** If the experiment shows a simpler option like better search delivers most of the value, if quality on real cases can't reach the error threshold with a plausible path, or if users don't adopt it even when it works. Any of those means the value case fails.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

### DSTL-B6-12 — Build a metric tree for an AI decision-support product.

**Round:** Leadership and strategy · **Depth:** Leadership

**Strong answer signals**

- Connect business outcome, user workflow, adoption and correction, model or retrieval quality, safety and fairness, service reliability, and cost per accepted outcome.
- Define unit, direction, population and slices, window, source, owner, uncertainty, threshold, and action for each metric; distinguish leading proxies from actual outcomes.
- Establish baseline and experiment or rollout attribution, guardrails and capacity limits, delayed-label handling, and a review that can stop or narrow the product.

**Model answer**

I'd build the tree from the business outcome down to the things we can change, and be explicit about which metrics are leading proxies and which are real outcomes. For a credit-analyst decision-support tool, say, the top is decision quality and time per case. Below that sit workflow metrics like time to decision, then adoption and correction rates, then model or retrieval quality, safety and fairness by segment, service reliability, and finally cost per accepted recommendation.

Every metric gets a definition card: unit, which direction is good, population and slices, time window, data source, owner, uncertainty, the threshold that matters, and what action we take when it crosses. That last part keeps it a decision tool rather than a dashboard. For example, if the correction rate rises above 15% in any region, the owner reviews that slice within a week.

Attribution needs a baseline and a controlled rollout or experiment, otherwise seasonal effects get credited to the model. I'd add guardrails like fairness gaps and capacity limits for reviewers, handle delayed labels by tracking early proxies while waiting for real outcomes, and hold a regular review that has authority to narrow or stop the product. The risk is optimising a proxy that drifts away from the outcome, so I'd periodically recheck that link.

**Follow-up probe:** Which strong offline metric could coexist with poor user or business value?

**Follow-up answer:** High offline accuracy or retrieval recall on a benchmark that doesn't reflect real cases, or accuracy on easy cases users didn't need help with. It can coexist with low adoption, slower workflows or no change in decision outcomes.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

### DSTL-B6-13 — Prioritize model quality, platform reuse, technical debt, and a new feature under limited capacity.

**Round:** Leadership and strategy · **Depth:** Leadership

**Strong answer signals**

- Compare outcome, urgency, evidence confidence, effort and opportunity cost, risk reduction, dependency unlock, reversibility, learning value, and compliance deadlines.
- Quantify technical debt through incidents, toil, blocked releases, cost, security exposure, or user impact and avoid treating every platform idea as strategic reuse.
- Present options and consequences, choose the smallest work that reduces the largest uncertainty or risk, assign owners, and define triggers for the deferred items.

**Model answer**

I'd compare the four on the same explicit criteria and then pick the smallest piece of work that removes the biggest risk or uncertainty, rather than splitting capacity evenly. The criteria are outcome value, urgency, confidence in the evidence, effort and opportunity cost, risk reduction, what each unlocks for other work, reversibility, learning value, and any hard compliance deadline.

Technical debt only competes fairly if it's quantified. So I'd ask for evidence: incidents it caused, hours of toil per week, releases it blocked, cost, security exposure or user impact. For example, if a fragile feature pipeline caused 3 incidents last quarter and eats a day per week of on-call time, that's a concrete case. The same applies to platform reuse: it's strategic only if at least two teams actually need it soon, not because it sounds elegant.

Then I'd present options with their consequences to stakeholders, for instance "fix the pipeline and ship a narrower feature now, delay the model upgrade a quarter, and accept the quality gap in one segment". I'd make the call, assign owners, and set triggers for revisiting deferred items, such as the model upgrade coming back if accuracy in that segment drops below a threshold. The risk is that deferred items get forgotten, which the triggers address.

**Follow-up probe:** How would you resist a stakeholder who treats a scoring framework as an objective answer?

**Follow-up answer:** I'd show the scores depend on judgement-based inputs and weights, run a sensitivity check showing how rankings change with reasonable assumptions, and refocus on the underlying evidence and trade-offs. The framework structures discussion; accountable people still make the decision.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

### DSTL-B6-14 — Define cross-functional ownership for an AI product without becoming the final approver for everything.

**Round:** Leadership and strategy · **Depth:** Leadership

**Strong answer signals**

- Clarify decision rights across Product, domain, data, DS, ML/AI engineering, platform, security, privacy/legal/risk, and operations for outcomes and interfaces.
- Delegate real outcomes and reversible decisions with context, access, evidence bars, checkpoints, and escalation triggers while retaining only consequential boundary decisions.
- Publish standards and paved roads with exception paths, use decision records for costly ambiguity, and measure independent ownership, delivery, reliability, and reduced toil.

**Model answer**

I'd make decision rights explicit so that most decisions are made by the people closest to them, and I keep only the few that cross boundaries or carry serious consequences. I'd map rights across Product for outcomes and priorities, domain experts for correctness, data owners for access and use, data science for evaluation, ML and AI engineering for implementation, the platform team, security, privacy, legal and risk, and operations.

Then I'd delegate real outcomes, not tasks. A team owning retrieval quality gets the context, access, the evidence bar for shipping, checkpoints and clear escalation triggers, for example anything touching a new sensitive data class comes to me. Reversible decisions like prompt changes behind evaluation gates are theirs entirely. I keep irreversible or boundary-setting ones, such as architecture that locks in a vendor.

To scale this, I'd publish standards and paved roads with an exception path, and write short decision records when ambiguity is costly. In a previous role, a team I led went from me approving every release to me reviewing roughly one in ten, and release frequency doubled without more incidents. I'd measure success by how often teams decide independently, delivery speed, reliability and my own review load dropping. The risk is unclear boundaries, which the decision records resolve over time.

**Follow-up probe:** Which decision should remain with a data owner rather than the technical lead?

**Follow-up answer:** Whether a data set may be used for a given purpose, who gets access, and its retention or sharing terms. That's a data owner's accountability, tied to legal basis and consent, even when the technical lead could implement it easily.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

### DSTL-B6-15 — Lead a postmortem after an AI release causes silent quality degradation.

**Round:** Incident response · **Depth:** Leadership

**Strong answer signals**

- Contain user harm, preserve model, data, prompt, index, tool, config and cohort identity, bound affected slices and delayed-label windows, and communicate uncertainty.
- Trace the mechanism across upstream data, evaluation representativeness, release gates, telemetry, feedback, and human workflow without blaming an individual.
- Assign systemic actions with owners and verification for monitoring, acceptance sets, shadow or canary rollout, rollback, ownership, and later evidence of effectiveness.

**Model answer**

I'd run it in two phases: contain the harm and secure the evidence first, then do a blameless analysis of how the system let the degradation through. Containment could mean rolling back or routing affected users to the previous version. At the same time, I'd preserve the exact model, data snapshot, prompt, index, tool and config versions, and which cohorts were exposed, then bound the affected slices and time window, keeping in mind that delayed labels mean some harm may not be visible yet. Communication to stakeholders states what we know and what we don't.

The analysis traces the mechanism across the whole chain: what changed upstream in the data, whether the evaluation sets represented the slice that failed, why release gates passed, why telemetry didn't alert, whether user feedback was being collected, and how the human workflow absorbed the errors. For example, we might find the eval set had only 2% of the affected document type, while it made up 15% of production traffic. The focus stays on systems, not individuals.

Actions get owners and a way to verify them: slice-level monitoring, refreshed acceptance sets, mandatory shadow or canary rollout, tested rollback, clearer ownership. A month or two later, I'd check whether those actions actually worked, for example by re-running a similar failure scenario.

**Follow-up probe:** What would you do if the aggregate metric remained stable while one high-impact slice failed?

**Follow-up answer:** I'd treat it as a release failure, not noise: contain the slice by rollback, routing or disabling the feature for it, add slice-level gates and alerts weighted by impact, and fix why the evaluation underrepresented that slice. Aggregate stability is no evidence that a high-impact slice is safe.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

## Project deep dives, behavioral answers, and mock interviews

### DSTL-B6-16 — Present a lead-level project deep dive without taking sole credit.

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- Structure the answer around user decision, baseline, scale, constraints, alternatives, architecture, validation, rollout, outcome, operating state, and remaining risk.
- Separate what you owned, implemented, influenced, reviewed, and delegated from the team's work, naming one decision artifact or mechanism you personally created.
- Quantify quality, product, business, safety, reliability, and cost evidence with attribution limits and explain one trade-off, failure, or changed decision.

**Model answer**

In a previous role, I led a team of five building a model to prioritise customer support tickets, so I'll walk through it with clear lines on who did what. The situation was that agents triaged tickets manually and urgent issues waited around 6 hours on average. The constraints were about 40,000 tickets a day, multiple languages, and no auto-closing of tickets. We considered rules, a vendor tool and a fine-tuned classifier, and chose the classifier with a human override.

My personal contribution was the evaluation and rollout design. I wrote the decision record that set the operating threshold based on the cost of missing an urgent ticket, and I designed the staged rollout by region. Two engineers built the pipeline and serving, a data scientist owned the model, and I reviewed their designs. Product owned the agent workflow changes, which I influenced but didn't own.

Results, with caveats: urgent tickets waited about 1.5 hours instead of 6, measured over a staggered regional rollout, though a staffing change in one region muddies attribution there. Cost per ticket barely moved. One thing went wrong: the first threshold over-flagged in one language, and we changed the decision by adding per-language thresholds. It's still running, and the remaining risk is drift as products change.

**Follow-up probe:** Which outcome would not have happened without your specific leadership contribution?

**Follow-up answer:** The per-language threshold policy and staged regional rollout I designed. Without it, the over-flagging in one language would have reached all regions at once and likely led to the project being pulled rather than fixed.

**Revision links:** [Project deep dive and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }})

### DSTL-B6-17 — Defend a GenAI pilot that had strong demos but low adoption and high corrections.

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- Admit the demo and production-decision mismatch; reconstruct baseline, workflow, cohort, adoption funnel, correction, escalation, source support, latency, permissions, and cost.
- Segment failures across product fit, data freshness and coverage, retrieval, generation, policy, UX, and evaluation selection; contain unsupported tasks.
- Run discriminating tests, re-estimate value, and decide to fix, narrow, pivot to search or workflow, or stop; explain how later discovery and release gates changed.

**Model answer**

I'd start by owning it: the demos were real, but they answered a different question from whether people would rely on it in their daily decisions. In a previous role, I led a pilot of an assistant for contract reviewers where exactly this happened. Only about 20% of the pilot group used it weekly, and reviewers corrected around a third of its answers. I rebuilt the picture from data: the baseline review time, the actual workflow, which cohorts tried it, the adoption funnel, correction and escalation rates, whether answers were supported by sources, latency, permission errors and cost.

Then we split the failures by cause. Some were product fit, because reviewers needed clause comparison rather than Q&A. Some were stale and incomplete documents, some retrieval misses, some generation errors, and our evaluation set had been chosen from demo-friendly questions. We immediately stopped serving the tasks it handled worst.

We ran discriminating tests, for example comparing plain search with citations against the assistant on 100 real questions. Search did nearly as well on half the task types, so we narrowed the product to clause comparison and moved the rest to improved search. Adoption in the narrowed scope rose to about 60%. Afterwards, we changed discovery to start with workflow observation, and added release gates based on real tasks.

**Follow-up probe:** Which result would convince you to stop rather than improve the model?

**Follow-up answer:** If a simpler alternative like search matches the outcome at lower cost, or if failures come from workflow fit or missing data rather than the model, so better models wouldn't change adoption or value. That says stop or pivot, not tune.

**Revision links:** [Project deep dive and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }})

### DSTL-B6-18 — Describe a disagreement with an executive about scope or delivery date.

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- Restate the shared outcome, expose capacity, evidence, dependency, and risk assumptions, and separate mandatory controls from optional scope.
- Present concrete options with user value, date, quality, safety, operational, and debt consequences; offer a narrower reversible release and escalation path.
- State the accountable decision, your influence and commitment, result, relationship outcome, and what planning or communication behavior changed later.

**Model answer**

In a previous role, an executive wanted a GenAI customer assistant launched for a trade show in 8 weeks, with full scope. My estimate was closer to 14 weeks. I opened by restating what we both wanted: a credible launch that customers would trust. Then I laid out the assumptions behind my estimate, covering team capacity, how ready the evaluation data was, a dependency on the CRM integration, and the risks. I also separated the controls we couldn't skip, such as security review and permission checks on customer data, from scope that was optional.

I presented three options with their consequences for user value, date, quality, safety, operations and technical debt. The full scope in 8 weeks meant skipping evaluation. A narrower version answering only product questions with no account access could hit the date and be extended later. The third option was the full scope at 14 weeks. I recommended the narrower release and offered to escalate jointly if we still disagreed.

The executive chose the narrow version and I committed fully to it. We launched on time, with deflection of about 25% in its scope and no incidents, and the account features shipped 6 weeks later. Our relationship improved, and I started sharing capacity assumptions at the start of planning rather than in response to dates.

**Follow-up probe:** What would you do if the executive knowingly accepted a risk outside their authority?

**Follow-up answer:** I'd say clearly, in writing, that the decision belongs to a specific other owner such as security, legal or risk, escalate to that owner promptly, and not proceed until they decide. I'd do it respectfully, but accepting a risk without the authority to do so isn't a valid decision.

**Revision links:** [Project deep dive and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }})

### DSTL-B6-19 — Tell a mentoring story that proves another engineer gained independent ownership.

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- Define the capability gap and desired ownership, diagnose it through observed work, and provide context, guardrails, access, and progressively larger decisions.
- Use specific artifact and reasoning feedback, proportional checkpoints, and an escalation contract while leaving room for a different valid approach.
- Show the person's later independent result and team throughput or quality benefit, plus what you changed in your own coaching practice.

**Model answer**

In a previous role, I mentored a mid-level engineer who wrote solid code but avoided owning production decisions, so every release came to me. The goal was for her to own the inference service for one product end to end. I watched her design reviews and incident handling, and the gap was clear: she was strong technically but uncomfortable making trade-off calls without approval.

I gave her context on the business stakes, access to the dashboards and cost data, and guardrails, such as no change to the SLOs without a review, and then progressively bigger decisions, starting with autoscaling settings and later a model upgrade. My feedback was specific to her artifacts and reasoning, for example "your rollout plan has no abort criteria". Checkpoints were weekly at first, then only at milestones. We agreed she'd escalate anything affecting customers or other teams. When she chose a different batching approach than I would have, I let it stand, because it was valid.

Six months later, she led a model migration without me in the loop, cut latency by about 30%, and ran the incident review when a canary was aborted. My review load there fell to near zero. What I changed in my own coaching was setting the escalation contract explicitly at the start instead of relying on informal check-ins.

**Follow-up probe:** Which mistake did you allow safely because correcting it yourself would have reduced learning?

**Follow-up answer:** She scheduled a canary without a rollback rehearsal. I noticed but let it run, because the canary limited exposure to under 5% and the abort gate was solid. When it aborted and the rollback took longer than expected, she added rehearsal to the runbook herself, which stuck far better than my correction would have.

**Revision links:** [Project deep dive and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }})

### DSTL-B6-20 — Lead a mock enterprise-agent roadmap across HR, procurement, and finance.

**Round:** Behavioral · **Depth:** Leadership

**Strong answer signals**

- Reject “multi-agent everywhere” as a requirement; select one high-value journey from baseline, risk, data and permission readiness, adoption, and measurable outcome.
- Design shared identity, policy, release lineage, observability and operations with domain-owned corpora and tools, bounded autonomy, approvals, audit, and kill switches.
- Deliver one vertical slice, gate a second domain on acceptance evidence, assign cross-functional decisions, show capacity trade-offs, and state what cannot fit the quarter.

**Model answer**

I'd start by rejecting "multi-agent across HR, procurement and finance" as the requirement and pick one high-value journey to prove first. I'd score candidates on baseline pain, risk, data and permission readiness, likely adoption and how measurable the outcome is. For example, supplier onboarding in procurement might take 9 days today, have clean document sources and clear approval rules, which makes it a better first slice than payroll queries in HR, where data sensitivity and permissions are harder.

The design separates shared and domain-owned pieces. Shared: identity, policy enforcement, release lineage, observability and operations. Owned by each domain: its documents, its tools, and its approval rules. The agent gets bounded autonomy, so it drafts and checks but needs human approval for anything that commits money or changes records, with full audit and a kill switch per tool and per domain.

For the quarter, we deliver one vertical slice end to end, and a second domain only begins once the first meets acceptance evidence, such as cycle time and correction rate targets. Decision rights are written down across the domain owners, security, finance controls and the platform team. I'd also be explicit about capacity: the finance domain and any cross-domain orchestration won't fit this quarter, and saying so early is better than half-delivering three domains.

**Follow-up probe:** Which reusable platform component should wait until the second domain proves repeated need?

**Follow-up answer:** Generalised multi-agent orchestration, plus any cross-domain tool marketplace or shared memory layer. Identity, policy, audit and observability are needed from day one, but orchestration abstractions should wait until a second domain shows the same patterns.

**Revision links:** [Project deep dive and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }})

## Mathematical foundations and optimization

### DSTL-B7-01 — Review the mathematical correctness of a proposed attention-based architecture.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Require named tensor axes, mask semantics, normalization, objective, parameter and activation memory, numerical precision and complexity estimates before discussing libraries.
- Use shape checks, invariance/property tests, tiny synthetic cases and a simple baseline to expose broadcast, padding, reduction and loss-contract mistakes.
- Separate mathematical validity, optimization evidence and business value; assign owners and acceptance gates for each rather than approving from a diagram.

**Model answer**

Before anyone mentions a library, I ask the author to write the architecture as maths with named axes: batch, heads, query length, key length and head dimension. For each step I want the mask semantics stated, for example whether `True` means keep or drop and whether masking happens before the softmax, plus where normalization sits, the exact loss contract, and estimates of parameter memory, activation memory, precision and the O(n²·d) attention cost at the target sequence length. As an example, at 8k tokens the score matrix alone can dominate memory unless a fused kernel is used, and that changes the design.

Then I want evidence, not a diagram. Shape assertions on every op catch silent broadcasts. Property tests check invariants, such as changing the values or count of padded tokens leaving real outputs unchanged, and attention rows summing to one over valid keys. A tiny synthetic task with a known answer, plus a simple baseline like mean pooling, exposes reduction and loss mistakes quickly.

Finally I separate three questions: is it mathematically valid, does it optimize stably, and does it create business value. Each gets a named owner and an acceptance gate. The risk of skipping this is approving something that trains and looks fine while quietly attending to padding or leaking future tokens.

**Follow-up probe:** Which invariant would you test to catch attention paid to padded positions?

**Follow-up answer:** I'd randomize the values and the amount of padding and assert that outputs at real positions don't change, and that attention weights on padded keys are exactly zero so each row sums to one over valid keys only. If outputs move when padding changes, the mask is wrong.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### DSTL-B7-02 — Standardize embedding similarity across several product teams.

**Round:** Math and optimization · **Depth:** Leadership

**Strong answer signals**

- Define model-specific representation, normalization, metric, index capability, filtering and labeled retrieval benchmarks; reject one universal metric without evidence.
- Publish a versioned vector contract covering dimensions, dtype, norm expectations, distance semantics, score calibration caveats and migration/reindex behavior.
- Gate changes on slice quality, latency, memory and cost, monitor norm/score drift, and preserve dual-read or rollback during model and index transitions.

**Model answer**

I wouldn't impose one universal similarity metric; I'd standardize the contract and the evidence instead. Each embedding model has its own geometry: some are trained for cosine on unit-normalized vectors, others for dot product where the norm carries signal. So the metric is model-specific and has to be proven on labeled retrieval benchmarks for each team's task, including filtered queries, because index filtering capability matters as much as the metric.

So I'd publish a versioned vector contract: model ID, dimensions, dtype, whether vectors are normalized, distance semantics, and an explicit caveat that raw scores aren't calibrated probabilities and aren't comparable across versions. It also covers migration: a new model version means a full reindex, never mixing vectors from two models in one index.

Changes are gated on recall at k by slice, p95 latency, memory and cost. For example, moving from 1024-dimension float32 to 768-dimension int8 cuts raw vector memory by about 80%, but it must hold recall within an agreed margin, say one point. In production I'd monitor norm distributions and score drift, and run dual-read or shadow indexes during transitions with a rollback path. The trade-off is some local flexibility for teams in exchange for comparable, safe migrations.

**Follow-up probe:** Why is a raw similarity threshold not portable across embedding model versions?

**Follow-up answer:** Each model version learns a different embedding space with different norm and score distributions, so a cosine of 0.8 under one version can mean very different precision under another. Thresholds must be re-derived from labeled data for each version, ideally by targeting a precision or recall level.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### DSTL-B7-03 — Govern optimizer and training-scale experiments for a costly foundation-model adaptation.

**Round:** Math and optimization · **Depth:** Leadership

**Strong answer signals**

- Fix model/data identity, token budget, global batch, schedule, precision, evaluation cadence and compute ceiling so SGD/AdamW or schedule comparisons are meaningful.
- Require learning curves, throughput, stability, held-out task/safety quality and uncertainty across seeds/checkpoints rather than choosing the lowest observed training loss.
- Use staged low-cost screens, explicit stop rules, reproducible manifests and promotion gates; retain checkpoint compatibility and rollback evidence.

**Model answer**

My first move is to fix everything that isn't being compared, because otherwise an optimizer comparison is meaningless. That means pinning the base checkpoint and data snapshot, token budget, global batch size, learning-rate schedule shape, precision, evaluation cadence and a hard compute ceiling. If AdamW gets 20% more tokens than SGD, we're measuring budget, not optimizer.

Second, I don't pick the run with the lowest training loss. I want full learning curves, throughput, loss spikes or divergences, and held-out task and safety evaluations at matching checkpoints, with variance across several seeds. Each optimizer gets its own learning-rate sweep within an equal tuning budget, otherwise the comparison favours whichever one suits the defaults.

Third, it's staged. For example, on an adaptation costing roughly 2,000 GPU-hours, I'd screen candidates on short runs or a smaller model at maybe 5% of that cost, kill anything that hits a stop rule, then promote only two or three to full scale. Every run has a reproducible manifest, and promotion requires that checkpoints load into the serving stack and that we can roll back to the previous version. The trade-off is slower iteration, but it stops us spending the budget on a noisy winner.

**Follow-up probe:** What must remain constant when comparing two optimizers under a fixed compute budget?

**Follow-up answer:** The model and data snapshot, total tokens or FLOPs, global batch, schedule shape, precision and evaluation protocol must be identical, and each optimizer needs an equal tuning budget, especially its own learning-rate sweep. Then compare held-out quality at equal compute, with seed variance.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### DSTL-B7-04 — Decide whether PCA belongs in a regulated tabular-model pipeline.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Frame the need—conditioning, compression, latency or multicollinearity (PCA is not a privacy control)—and compare with regularization, feature removal and simpler models.
- Evaluate downstream quality, stability, slice effects, reproducibility and explanation obligations; explained variance alone does not establish predictive or regulatory value.
- Fit within folds, version the transform, preserve lineage back to source features, validate serving parity and document the loss of direct feature interpretability.

**Model answer**

I'd only include PCA if it solves a named problem better than simpler options, and in a regulated setting the bar is high because it costs direct interpretability. Legitimate reasons are numerical conditioning, compression or latency, or severe multicollinearity, and I'd compare it against ridge or elastic-net regularization, dropping redundant features, or a simpler model. Privacy isn't a good reason on its own: components are linear mixes of raw features and give no formal protection.

Explained variance doesn't justify it either, because components keeping 95% of variance can discard a low-variance direction that actually predicts default. So I'd evaluate downstream discrimination and calibration, stability across time periods, slice performance, reproducibility, and whether we can still meet explanation and adverse-action obligations.

If it goes in, PCA is fitted inside each cross-validation fold, versioned as a model artifact with its loadings and scaling, and serving must reproduce training outputs to a tight tolerance, say 1e-6. I'd keep lineage so every component maps back to source-feature contributions, and document the interpretability loss in the model risk file. The trade-off is that a small stability gain may not be worth a harder explanation story, and regularization often wins.

**Follow-up probe:** How would you explain a principal-component model decision to a reviewer who needs source-feature evidence?

**Follow-up answer:** For a linear model on components, I multiply each component's coefficient by its loadings to get an equivalent weight on each standardized source feature. That gives per-feature contributions and reason codes for the specific decision, which I'd show alongside evidence that those contributions are stable.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### DSTL-B7-05 — Lead a constrained optimization design for production scheduling.

**Round:** Math and optimization · **Depth:** Leadership

**Strong answer signals**

- Define objective units, hard/soft constraints, uncertainty, time horizon, decision cadence, feasibility, data latency and accountable business owner.
- Separate predictive inputs from the solver, compare baseline heuristics, test sensitivity and shadow prices, and avoid claiming a local or relaxed result is globally optimal.
- Require solver status/tolerance, infeasibility diagnosis, safe fallback, human override, replayable inputs, realized-outcome attribution and rollback.

**Model answer**

I'd start by getting the problem definition signed by an accountable operations owner before choosing a solver. That means the objective in real units, like cost or late orders, which constraints are hard, such as machine capacity and labour rules, versus soft and penalised, like preferred shift patterns, plus the horizon, how often we re-plan, uncertainty in inputs and how stale data can be.

Second, I keep prediction and optimization separate. Demand or processing-time forecasts feed the solver as versioned inputs with uncertainty, so we can test sensitivity rather than treat point forecasts as truth. I'd benchmark against the current heuristic or planners' schedule, and use shadow prices from the LP relaxation to see which constraints bind. For example, if an extra machine-hour is worth, say, 400 in reduced lateness, that's a capacity conversation. And I'd be honest that a MIP stopped at a 2% optimality gap, or a relaxed solution, isn't proven globally optimal.

Operationally, every run logs solver status, gap and tolerance with replayable inputs. Infeasibility triggers diagnosis, for example an irreducible infeasible subset, plus a safe fallback schedule and human override. I'd verify value by attributing realized outcomes against the baseline, with rollback if it underperforms.

**Follow-up probe:** What should the system do when the mathematical model is infeasible but operations must continue?

**Follow-up answer:** It should never block operations: fall back to the last feasible plan or a heuristic, or re-solve with hard constraints relaxed into penalised soft ones, report which constraints conflict, for example via an IIS, and escalate to a human who approves the override, with everything logged for replay.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

## Experimentation and causal inference

### DSTL-B7-06 — Establish an experimentation standard for AI product releases.

**Round:** Experimentation · **Depth:** Leadership

**Strong answer signals**

- Require decision, estimand, unit, eligibility, assignment, treatment version, primary metric, guardrails, power, duration and stop/launch rule before exposure.
- Standardize immutable assignment, A/A and SRM monitoring, design-consistent uncertainty, multiple-testing policy, analysis review and reproducible result artifacts.
- Tier requirements by impact, preserve emergency safety stops, assign metric and decision owners, and audit whether launches achieved durable downstream value.

**Model answer**

I'd require a short pre-registration before any user sees a treatment: the decision it informs, the estimand, randomization unit, eligibility, assignment mechanism, exact treatment version such as model and prompt hash, one primary metric, guardrails, a power calculation, duration, and the stop and launch rule. For AI features, pinning the treatment version matters, because a model update mid-test silently changes what we're measuring.

Then the platform enforces the mechanics: immutable assignment, A/A tests when instrumentation changes, automatic sample-ratio-mismatch checks, uncertainty that matches the design, like clustered errors when we randomize by account, a multiple-testing policy, and an analysis review that produces a reproducible result artifact.

To stop this becoming bureaucracy, I'd tier it by impact. A copy change gets a lightweight template; a model change affecting pricing or safety gets full review. Emergency safety stops are always allowed without waiting for significance, and each metric and decision has a named owner. I'd also audit the standard itself: for example, if 30% of shipped wins show no effect in a long-term holdout, the bar needs tightening. The trade-off is speed versus false launches, and tiering is how I balance them.

**Follow-up probe:** Which controls should be mandatory even for a low-traffic experiment?

**Follow-up answer:** Even small tests need a pre-declared primary metric and decision rule, immutable randomized assignment with exposure logging, SRM checks, guardrails with a safety stop, and a recorded result. With low traffic I'd also require an honest power statement, accepting the test may only rule out large harms.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### DSTL-B7-07 — Select a design for a marketplace ranking change with seller and buyer interference.

**Round:** Experimentation · **Depth:** Leadership

**Strong answer signals**

- Define whether the target is buyer utility, seller welfare, transactions or ecosystem value and map inventory/competition spillovers that invalidate simple user randomization.
- Compare cluster, geo, switchback and marketplace-specific designs using contamination, power, carryover, operational risk and representativeness.
- Measure both sides, concentration/fairness, latency, cancellations and long-term equilibrium; use staged ramp and sensitivity analysis before scaling.

**Model answer**

I'd start by agreeing what we're optimizing: buyer utility, seller welfare, completed transactions or overall ecosystem value, because a ranking change can move these in different directions. Then I'd map spillovers. Treatment and control buyers compete for the same inventory, so if treatment buyers are steered toward certain sellers, control buyers see less of that stock. Simple user randomization then misstates the effect, often overstating it.

Next I compare designs. Cluster randomization by category or region contains spillover but cuts effective sample size. Geo experiments are cleaner for local markets but have few units. Switchbacks, alternating treatment by time window, work when carryover is short. For example, with two-hour windows and a 30-minute washout, I might need two weeks to get enough periods. I'd weigh contamination, power, carryover, operational risk and whether the clusters represent the whole market.

I'd measure both sides: buyer conversion and satisfaction, seller exposure and sales, concentration such as the top 10% of sellers' share, cancellations and latency. Equilibrium effects like sellers changing prices take weeks, so I'd ramp gradually, keep a holdout, and run sensitivity analysis, such as comparing user-level and cluster-level estimates to gauge bias, before scaling.

**Follow-up probe:** Why might buyer-level randomization change outcomes for control-group sellers?

**Follow-up answer:** Because they share inventory and attention. If treated buyers are steered to certain sellers, those sellers sell out or gain ranking signals, so control buyers see different stock and other sellers lose sales. Control sellers' outcomes then depend on treatment, violating the no-interference assumption and biasing the comparison.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### DSTL-B7-08 — Make a launch decision when the primary effect interval crosses zero.

**Round:** Experimentation · **Depth:** Leadership

**Strong answer signals**

- Compare the full confidence/credible interval with the minimum practical effect, downside tolerance, guardrails, cost and reversibility rather than labeling the test simply failed.
- Check power assumptions, SRM, metric maturity, heterogeneity, novelty and implementation fidelity without fishing for a favorable segment or extended horizon.
- Choose stop, iterate, gather more data or bounded rollout using a pre-agreed decision owner and record uncertainty, opportunity cost and next evidence.

**Model answer**

I wouldn't call it a failed test; I'd ask what the whole interval says relative to the effect we actually care about. If the minimum meaningful lift is 1% and the interval is −0.3% to +2.5%, that's inconclusive but mostly in plausibly useful territory. If it's −2% to +0.4%, I'm fairly confident the effect isn't worth having. Then I weigh guardrails, running cost and reversibility: a cheap, easily reverted change carries a different bar from an expensive, sticky one.

Before deciding, I'd check the test was trustworthy: was it powered for a realistic effect, is there sample ratio mismatch, are metrics mature or still waiting on delayed conversions, are there novelty effects or meaningful pre-specified heterogeneity, and did the treatment actually ship as designed. What I won't do is hunt for a favourable segment or extend the run until it crosses significance, because that inflates false positives.

The decision belongs to the pre-agreed owner and is one of four: stop, iterate on the design, gather more data to a pre-specified horizon, or a bounded rollout with guardrails and a holdout. I'd record the uncertainty, the opportunity cost of traffic, and what evidence would change the call, so it can be audited later.

**Follow-up probe:** When is gathering more data worse than stopping and reallocating traffic?

**Follow-up answer:** When even the optimistic end of the interval is too small to matter, when reaching adequate power would take long relative to the decision window, or when that traffic could test a higher-value idea. If it needs, say, three more months for a marginal feature, stop and reallocate.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### DSTL-B7-09 — Review an observational claim that AI-tool adoption improved employee productivity.

**Round:** Experimentation · **Depth:** Leadership

**Strong answer signals**

- Demand a precise adoption policy, productivity outcome, population, horizon and DAG including motivation, skill, workload, manager support and post-treatment behavior.
- Challenge self-selection, overlap, missing outcomes and policy feedback; require balance, sensitivity, negative controls and transparent residual-confounding limits.
- Prefer randomized encouragement or phased rollout when feasible and prevent an associational estimate from being presented as company-wide causal ROI.

**Model answer**

My first response is that this is associational until shown otherwise, and I'd ask for a precise question: which adoption policy, say licensing everyone versus current opt-in, which productivity outcome, for which population, over what horizon. Then I'd want a causal diagram with the obvious confounders, motivation, skill, workload, manager support and team type, and with post-treatment behaviour flagged so nobody adjusts for it.

The biggest threat is self-selection. Early adopters are often already strong performers, so a 15% productivity gap, for example, could mostly reflect who adopted rather than what the tool did. I'd check overlap and balance after weighting or matching, missing outcomes for people who left or changed roles, and feedback such as managers giving adopters more work. I'd also want negative controls, like an outcome the tool can't plausibly affect, pre-adoption trends, and a sensitivity analysis showing how strong unmeasured confounding would need to be to erase the effect, with the residual limits stated plainly.

Where feasible I'd recommend a stronger design: randomized encouragement, like offering training to random teams, or a phased rollout across groups. Until then, the estimate is labelled directional and must not be presented as company-wide causal ROI.

**Follow-up probe:** Which variable might look like a useful control but actually mediate adoption's effect?

**Follow-up answer:** Post-adoption measures like time spent on certain task types, or workload assigned after adoption, look like sensible controls but are caused by adoption, so adjusting for them blocks part of the effect. Control only for pre-adoption values.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### DSTL-B7-10 — Design an experimentation platform roadmap rather than only an analysis notebook.

**Round:** Experimentation · **Depth:** Leadership

**Strong answer signals**

- Prioritize identity, eligibility, deterministic assignment, configuration/versioning, exposure, metric definitions, power planning, SRM and analysis reproducibility as product contracts.
- Separate control and data planes, secure permissions, preserve audit lineage, support cluster/holdout designs and prevent mutually contaminating experiments.
- Define SLOs, ownership, migration, cost, self-service guardrails and adoption metrics; deliver a vertical slice before a general framework.

**Model answer**

I'd treat the platform as a product whose core contracts make results trustworthy, and build those before dashboards. The first layer is identity resolution, eligibility, deterministic hash-based assignment, versioned configuration, exposure logging at the point the user actually sees the treatment, central metric definitions, power planning, automatic SRM checks and reproducible analysis. If those are right, a simple, design-consistent estimator is trustworthy; if they're wrong, no advanced statistics will save it.

Architecturally, I'd separate the control plane, which configures and assigns, from the data plane, which logs and computes metrics, so analysis failures can't break the product. That includes permissions on who can launch, audit lineage, support for cluster randomization and long-term holdouts, and layering rules so experiments on the same surface don't contaminate each other.

For delivery, I'd ship one vertical slice end to end for a single high-traffic team first, for example a checkout page, and measure adoption: experiments run per week, time from idea to readout, and share passing SRM. I'd set SLOs, like assignment latency under 10 ms, own migration from existing notebooks, track cost, and add self-service guardrails. The risk is building a general framework nobody uses, so the slice proves value before we generalize.

**Follow-up probe:** What is the minimum platform capability needed to trust an experiment result?

**Follow-up answer:** Deterministic, immutable assignment with logged exposure, a single trusted metric definition joined to that exposure, an automatic SRM check, and a reproducible analysis record. Without those, even a perfect statistical method gives an untrustworthy answer.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

## Data preparation, EDA, and feature engineering

### DSTL-B7-11 — Define a cross-team data and label contract for a high-impact ML use case.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Specify entity/grain, keys, event/available times, schema, units, label horizon, adjudication, population, privacy, retention and allowed evolution with owners.
- Turn correctness into executable uniqueness, referential, freshness, range, distribution, point-in-time and deletion tests with quarantine, recovery and escalation.
- Version definitions and lineage, measure quality by slice, negotiate backward-compatible changes and tie contract failures to model fallback and release decisions.

**Model answer**

I'd write the contract as an executable agreement with named owners, not a wiki page. It specifies entity and grain, keys, both event time and when data becomes available to us, schema and units, the label definition and horizon, how disputed labels are adjudicated, the covered population, privacy class, retention, and which changes are allowed without a new version. For example, "a claim is fraudulent if confirmed by investigation within 90 days of submission" is a label definition, and changing 90 to 60 is a breaking change.

Then every clause becomes a test: key uniqueness, referential integrity, freshness SLAs, value ranges, distribution checks, point-in-time correctness so training only sees data available at decision time, and deletion propagation. Failures quarantine the batch rather than letting it flow into training, with a recovery path and escalation to the owning team.

Definitions and lineage are versioned, and quality is reported by slice, because a contract can pass on average while one region's labels are broken. Changes are negotiated to be backward compatible, with dual publishing during migration. Crucially, failures connect to the model: a stale feed triggers a fallback, and an open violation blocks release. The trade-off is upfront friction, which I'd keep proportional to the use case's impact.

**Follow-up probe:** Which label change requires a new dataset/model version even if the column type remains the same?

**Follow-up answer:** Any change to the label's meaning: outcome horizon, adjudication rule, included population, or what counts as positive. Moving fraud confirmation from 90 to 60 days keeps a boolean column but changes base rates and semantics, so it needs a new dataset and model version.

**Revision links:** [Data preparation, EDA, and feature engineering]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### DSTL-B7-12 — Build a label strategy when outcomes are delayed, selective, and expensive to review.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Map label source, maturity, censoring, intervention-created selective labels, annotator rubric, disagreement and the decision's false-error costs.
- Combine a randomly sampled adjudicated gold set with weak supervision or active learning, retaining provenance and correcting evaluation selection bias.
- Plan delayed-outcome monitoring, exploration or holdouts where ethical, uncertainty and feedback SLAs; do not optimize only the currently observable policy outcomes.

**Model answer**

I'd start by mapping where labels come from and why they're missing. For each outcome I want the source, how long it takes to mature, censoring for cases still open, and selective labels created by our own interventions: if we block a transaction or approve only some loans, we never see what would have happened to the rest. Alongside that, the annotator rubric, disagreement rates, and the real cost of false positives versus false negatives, so we know where label quality matters most.

Then I'd build a layered set. The foundation is a gold set sampled randomly from the full population, not just flagged cases, and adjudicated by experts. For example, about 600 random cases a month gives roughly ±4 points at 95% confidence on a key rate near 50%; at 30 minutes each that's about 300 reviewer-hours, nearly two full-time reviewers, so I'd budget for that unbiased baseline explicitly. Around that, weak supervision or active learning scales labels cheaply, with provenance recorded, and evaluation is corrected for selection, for example with inverse-propensity weights.

Finally I'd plan for delay: monitor early proxies and matured outcomes separately, agree feedback SLAs with reviewers, and keep a small exploration or holdout group where ethical, with uncertainty reported. The risk I'm guarding against is optimizing only for the outcomes our current policy lets us observe.

**Follow-up probe:** How can a successful intervention make future training labels systematically missing?

**Follow-up answer:** If we intervene on predicted positives, say blocking fraud or contacting at-risk customers, the outcome is prevented or never observed for exactly those cases. Future training data then lacks labels for the highest-risk group, or records them as negatives, so the model learns the old policy rather than the risk.

**Revision links:** [Data preparation, EDA, and feature engineering]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### DSTL-B7-13 — Decide whether the organization needs a feature store.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Start from reuse, online latency, point-in-time correctness, parity, freshness, governance and duplicated-computation pain rather than adopting a platform category.
- Compare warehouse pipelines, shared transformation libraries and managed/self-hosted feature stores across scale, ownership, migration, lock-in, cost and recovery.
- Require entity/time semantics, lineage, backfills, TTL, materialization, deletion and reconciliation contracts; pilot one valuable feature family with adoption evidence.

**Model answer**

I'd decide from the pain we actually have, not from whether feature stores are fashionable. I'd quantify how many features are duplicated across teams, whether we need low-latency online serving, how often training-serving skew or point-in-time leakage has caused incidents, freshness needs and governance gaps. If most models are batch-scored from the warehouse, we may not need one.

Then I'd compare options honestly: well-governed warehouse pipelines with point-in-time join utilities, a shared transformation library, a managed feature store, or a self-hosted one, across scale, operational ownership, migration effort, lock-in, cost and recovery. For example, if only two of twelve models need sub-50-millisecond online features, a lightweight online cache over warehouse features might cover it at a fraction of the cost.

Whatever we pick must provide clear contracts: entity and timestamp semantics, lineage, backfills, TTLs, materialization schedules, deletion for privacy requests, and reconciliation between offline and online values. I'd pilot one valuable feature family shared by at least two teams and measure adoption, skew incidents and time to ship a feature. The trade-off is platform cost and lock-in against reduced duplication and skew, and the pilot tells us which side wins.

**Follow-up probe:** Which correctness problem remains a team responsibility even after buying a feature store?

**Follow-up answer:** The feature's meaning and true availability time: whether the definition is right, whether timestamps reflect when data was really available, and whether it leaks the label. A feature store enforces point-in-time joins mechanically, but it can't know a source table was backfilled or a field is updated after the outcome.

**Revision links:** [Data preparation, EDA, and feature engineering]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### DSTL-B7-14 — Run a leakage review before approving a model release.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Reconstruct real decision time, unit, label horizon and source produced/available timestamps; review target, temporal, entity, preprocessing, evaluation and feedback leakage.
- Require group/time backtests, pipeline-in-fold fitting, duplicate/similarity tests, metadata-only baselines and point-in-time feature reconstruction.
- Record reviewer, evidence, residual risks and blocked features; add reusable availability metadata and regression tests rather than relying on a one-time checklist.

**Model answer**

I'd run the review by reconstructing the real decision moment and checking every input against it. That means the actual decision time, the unit being scored, the label horizon, and for every source both when a value was produced and when it became available to us, since late-arriving data is a classic trap. Then I walk through the leakage types: target, temporal, entity overlap between train and test, preprocessing fitted on all data, evaluation leakage from tuning on the test set, and feedback leakage where a past model's decisions shaped the label.

The evidence I'd require is group- and time-based backtests, preprocessing fitted inside each fold, near-duplicate checks across splits, and point-in-time feature reconstruction. A useful trick is a metadata-only baseline, using only IDs, timestamps and source flags; if it reaches an AUC of, say, 0.80, something is leaking.

The outcome is recorded: reviewer, evidence, blocked features and accepted residual risks. To avoid a one-off checklist, I'd add availability metadata to the feature registry and regression tests that fail if a feature's availability time falls after the decision time. The trade-off is review effort, so depth scales with model impact.

**Follow-up probe:** Which leakage can remain even when every feature timestamp precedes the label timestamp?

**Follow-up answer:** Timestamps preceding the label doesn't mean available at decision time. Late-arriving or later-revised values, the same entity in train and test, preprocessing fitted on all data, or process proxies such as a case-escalated flag triggered by early suspicion can all leak.

**Revision links:** [Data preparation, EDA, and feature engineering]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### DSTL-B7-15 — Govern feature ownership and change across multiple production models.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Assign source, semantic-definition, pipeline and consuming-model owners; version schema, units, time semantics, default, privacy class and deprecation policy.
- Map dependencies, require compatibility and point-in-time tests, canary changes, dual computation and consumer sign-off proportional to risk.
- Monitor freshness, parity, drift, cost and downstream impact; support rollback/backfill and retire unused or sensitive features with deletion propagation.

**Model answer**

I'd make ownership explicit at four levels: the source system, the semantic definition, the pipeline, and each consuming model. Each feature then has a versioned record covering schema, units, time semantics, the default for missing data, privacy class and deprecation policy. Without that, everyone assumes someone else validated a change.

Changes follow a risk-proportional process. We map dependencies so we know every consuming model, and run compatibility and point-in-time tests. For high-risk changes, we canary or dual-compute old and new versions side by side and get consumer sign-off. For example, if a feature feeds five models, two of them in credit decisions, those two owners approve after seeing score shifts on dual-computed data.

In production I'd monitor freshness, online-offline parity, drift, compute cost and downstream metrics per feature. Every change needs a rollback and backfill plan. I'd also actively retire unused or sensitive features, with deletion propagated to caches and training snapshots, because an unowned registry becomes a liability. The trade-off is friction for producers, so low-risk additive changes get a fast lane while semantic changes get full review.

**Follow-up probe:** How would you prevent a harmless-looking unit change from silently corrupting five models?

**Follow-up answer:** Treat units as part of the contract, so seconds to milliseconds is a new version, never an in-place edit. Add range and distribution checks that fail on a 1000× shift, dual-compute both versions, and require all five consumers to sign off before cutover.

**Revision links:** [Data preparation, EDA, and feature engineering]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

## Unsupervised learning and anomaly detection

### DSTL-B7-16 — Decide whether customer clustering should become a product capability.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Start from the decision and compare rules, supervised uplift and continuous scores with clustering; define who acts and what reversible treatment changes.
- Require point-in-time representation, stability, interpretability, support, fairness and prospective treatment-value evidence rather than silhouette or a colorful projection.
- Establish segment versioning, migration, monitoring, ownership and retirement because customer labels can become stale or self-fulfilling.

**Model answer**

I'd only productize clustering if it beats simpler options for a specific decision. So I start with who will act and what reversible treatment they'll change, say a marketing team choosing journeys. Then I compare against business rules, a supervised uplift model, or a continuous propensity score. If the action is who gets a discount, uplift modelling usually answers that more directly than segments.

If clustering still wins, for example because people need a few named personas to design different journeys, I'd require evidence beyond a silhouette score or a colourful projection: point-in-time features, stability across samples and months, interpretability experts confirm, enough customers per segment to act on, fairness checks, and above all prospective evidence that treating segments differently creates value. For example, a randomized test where tailored journeys beat one journey by a meaningful margin, say two points of retention.

Once live, segments need versioning, rules for reassigning customers, monitoring of sizes and migration, an owner and a retirement plan. Labels go stale as behaviour changes, and they can become self-fulfilling: a "low value" segment that gets less investment starts behaving like low value. That feedback loop is the main risk I'd watch.

**Follow-up probe:** When is a continuous propensity score preferable to discrete segments?

**Follow-up answer:** When the action can be ranked or tuned continuously, like picking the top 5% for an offer within capacity, when customers sit on a gradient rather than distinct groups, or when there's a clear target outcome. A score keeps information that segment boundaries discard and avoids arbitrary cut-offs.

**Revision links:** [Unsupervised learning and anomaly detection]({{ '/interview-prep/cheat-sheets/unsupervised-learning-anomaly-detection/' | relative_url }})

### DSTL-B7-17 — Design an enterprise anomaly-detection operating model.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Separate domain-specific reference populations and actions from shared ingestion, scoring, threshold, case-management, feedback, lineage and monitoring capabilities.
- Define severity, alert capacity, random audit, adjudication, escalation, retraining, rollback and incident ownership; do not optimize a central model score alone.
- Track prevented loss, precision at capacity, delay, workload and missed-event estimates with site/slice governance and cost allocation.

**Model answer**

I'd separate what should be shared from what must stay domain-owned. Shared platform capabilities are ingestion, scoring infrastructure, threshold management, case management, feedback capture, lineage and monitoring. Domain teams own their reference populations, meaning what normal looks like for payments versus factory sensors, and the actions taken. One central model tuned to a single score will be wrong for everyone.

Then I'd define the operating process. Every alert has a severity, and thresholds are set against the real capacity of the responding team, say 200 investigations a day. A random audit of below-threshold cases estimates what we're missing, adjudication feeds labels back, and there are clear escalation, retraining and rollback paths with an incident owner per domain.

Success metrics are operational, not model-centric: loss prevented, precision at capacity, time to detection, analyst workload and estimated missed events from the audit sample. I'd report these by site and slice, because a system can look great overall while one region drowns in false alerts, and allocate platform cost to the domains using it so demand stays honest. The trade-off is some duplicated tuning effort, but it keeps accountability with the people who understand the data and bear the consequences.

**Follow-up probe:** Which components should be shared while thresholds remain domain-owned?

**Follow-up answer:** Share ingestion, scoring infrastructure, case management, feedback capture, lineage and monitoring tooling. Keep thresholds, reference populations, severity definitions and response actions domain-owned, because they depend on local error costs, capacity and what normal looks like.

**Revision links:** [Unsupervised learning and anomaly detection]({{ '/interview-prep/cheat-sheets/unsupervised-learning-anomaly-detection/' | relative_url }})

### DSTL-B7-18 — Set the evidence bar for choosing among clustering algorithms.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Predefine decision, representation, distance, constraints and baselines; compare k-means, mixtures, hierarchical or density methods only where their assumptions fit.
- Require stability across seeds/samples/time, cluster support and migration, expert interpretability, slice/fairness analysis and downstream prospective value.
- Treat internal scores and 2D plots as diagnostics, retain reproducible artifacts, and reject solutions whose operational assignment or monitoring is undefined.

**Model answer**

I'd require the team to define the decision, representation, distance and constraints before running any algorithm, along with simple baselines like rule-based segments or quantile bins. The algorithm then follows from assumptions: k-means suits roughly spherical, similar-sized groups in a meaningful Euclidean space; Gaussian mixtures allow elliptical clusters and soft membership; hierarchical methods help when nested structure matters; density methods like HDBSCAN handle irregular shapes and noise. Ranking them all on one internal score ignores whether those assumptions fit.

The evidence bar is stability across seeds, bootstrap samples and time windows, for example an adjusted Rand index above an agreed level, say 0.8, between monthly refits. Clusters need enough support to act on, tracked migration between refits, membership experts can explain, slice and fairness checks, and ideally prospective proof that acting on them improves an outcome.

Silhouette scores and 2D projections like UMAP are diagnostics, not proof; projections can invent visual separation. I'd require reproducible artifacts, meaning data snapshot, preprocessing, seed and parameters, and reject any solution where we can't say how a new customer is assigned in production or how we'd monitor drift. The tidiest statistical solution often loses to a simpler, more stable one operations can use.

**Follow-up probe:** Why can the algorithm with the best silhouette be the worst product choice?

**Follow-up answer:** Silhouette rewards compact, well-separated clusters in the chosen feature space, not usefulness. The top-scoring solution may split on an irrelevant feature, be unstable over time, produce tiny unactionable groups, or lack a clean rule for assigning new customers, so it fails the actual decision.

**Revision links:** [Unsupervised learning and anomaly detection]({{ '/interview-prep/cheat-sheets/unsupervised-learning-anomaly-detection/' | relative_url }})

### DSTL-B7-19 — Approve risk-based anomaly thresholds under limited investigation capacity.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Translate scores into severity tiers using error costs, daily capacity, time-to-harm, prevalence and slice obligations; separate model from policy versions.
- Evaluate precision and captured value at capacity, delay and random below-threshold audit rather than relying on ROC-AUC or a guessed contamination rate.
- Define override, escalation, capacity overload, drift response and accountable acceptance of residual risk; monitor whether investigations produce beneficial action.

**Model answer**

I'd approve thresholds as a policy decision, separate from the model. Scores are translated into severity tiers using the cost of each error type, daily investigation capacity, how fast harm occurs, prevalence and any slice obligations. The model version and threshold policy version are tracked separately, so we can change one without retraining.

For evidence, I want precision and captured value at the capacity cut-off, not ROC-AUC, which averages over thresholds we'll never use. For example, if the team can investigate 150 cases a day, what matters is how many of the top 150 are real, how much loss they represent, and detection delay. I'd also require a random audit of a small sample below the threshold, maybe 1–2% of volume, so we estimate what we're missing rather than trusting a guessed contamination rate.

Then the operating rules: who can override, escalation for high-severity alerts, what happens when volume exceeds capacity, such as prioritising by severity rather than first-in-first-out, and how drift triggers review. A named business owner formally accepts the residual risk. Afterwards I'd monitor whether investigations lead to beneficial action; if most alerts close with no action, the threshold isn't earning its workload.

**Follow-up probe:** Who should own the trade-off when raising recall doubles analyst workload?

**Follow-up answer:** The business risk owner who is accountable for the losses and funds the analyst team, not data science. I'd present the trade-off curve, extra captured loss versus added workload and cost, so they choose explicitly and record the residual-risk acceptance.

**Revision links:** [Unsupervised learning and anomaly detection]({{ '/interview-prep/cheat-sheets/unsupervised-learning-anomaly-detection/' | relative_url }})

### DSTL-B7-20 — Lead an anomaly-system incident after onboarding a new region.

**Round:** Incident response · **Depth:** Leadership

**Strong answer signals**

- Contain alert overload without losing evidence, establish incident command, identify exact data/model/threshold versions and protect high-severity response.
- Distinguish source/unit/schema failure, legitimate population shift and real incident through region comparisons, domain owners and sampled adjudication.
- Recover with correction or bounded shadow model, reconcile missed/suppressed alerts, communicate uncertainty and add onboarding gates, reference ownership and effectiveness checks.

**Model answer**

My first priority is containment without destroying evidence. I'd set up incident command with a clear lead, route the new region's alerts to a separate queue or temporarily raise its threshold so existing regions' high-severity cases still get handled, and keep every suppressed alert logged. Then I'd pin down the exact data pipeline, model, threshold and reference-population versions involved.

Next is diagnosis: is the flood a data defect such as currency units, timezones or schema, a legitimate population difference where the region simply behaves differently, or a real surge of incidents? I'd compare feature distributions with existing regions, bring in local domain owners, and adjudicate a random sample, say 100 alerts. If 95 are false because amounts arrived in a minor currency unit, it's a data issue.

Recovery depends on the cause: fix the input, or run a region-specific model in shadow with bounded alerting until validated. Before closing, I'd reconcile every suppressed or missed alert, communicate uncertainty honestly to stakeholders, and add onboarding gates: a shadow period, distribution checks and a named owner for each region's reference data. A few weeks later I'd check those gates actually catch problems.

**Follow-up probe:** What must be reconciled before declaring the incident resolved?

**Follow-up answer:** Every alert suppressed, delayed or misrouted during the incident must be re-scored or reviewed with corrected data, high-severity first, and we must confirm existing regions weren't starved of capacity. Resolution also needs a confirmed root cause, version records and domain-owner sign-off.

**Revision links:** [Unsupervised learning and anomaly detection]({{ '/interview-prep/cheat-sheets/unsupervised-learning-anomaly-detection/' | relative_url }})

## Experimentation and causal inference — advanced practice

### DSTL-B8-01 — Define the minimum experimentation standard for all AI product teams.

**Round:** Experimentation · **Depth:** Leadership

**Strong answer signals**

- Require decision, population, treatment, unit, estimand, primary metric, guardrails, MDE/power, duration, stopping rule, assignment/exposure and accountable owner before launch.
- Standardize immutable configuration, A/A and SRM checks, design-consistent analysis, multiplicity policy, reproducible result records and safety stop paths.
- Tier review by user/business impact, train teams through templates and examples, and audit whether shipped decisions created durable value rather than counting experiments.

**Model answer**

The minimum standard is that no AI experiment launches without a short, reviewed plan: the decision it informs, population, treatment including model and prompt versions, randomization unit, estimand, one primary metric, guardrails, minimum detectable effect and power, duration, stopping rule, how assignment and exposure are logged, and an accountable owner. It fits on one page, and a template makes it fast.

The platform then handles the mechanics consistently: immutable configuration once the test starts, A/A tests for new instrumentation, automatic SRM alerts, analysis consistent with the design, a multiplicity policy so twelve metrics don't produce a lucky win, a reproducible result record, and a safety stop anyone on call can trigger.

Review effort is tiered by user and business impact. A UI tweak needs the template and automated checks; a model change affecting pricing or safety needs statistician and product-owner sign-off. I'd train teams with worked examples rather than policy documents. And I'd judge the standard by outcomes, not experiment counts: for example, tracking whether launched winners still show value in a six-month holdout. If many don't, we're shipping false positives. The trade-off is a few hours of planning per test against costly wrong launches.

**Follow-up probe:** Which controls remain mandatory for a low-risk experiment with little traffic?

**Follow-up answer:** Randomized, immutable assignment with exposure logging, SRM checks, a pre-declared primary metric and decision rule, guardrails with a safety stop, and a stored result record. With little traffic I'd also require an explicit statement of the detectable effect size, so nobody over-reads a null.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### DSTL-B8-02 — Establish a multiple-testing and sequential-monitoring policy.

**Round:** Experimentation · **Depth:** Leadership

**Strong answer signals**

- Classify one primary outcome, guardrails, confirmatory families and exploratory diagnostics; choose family-wise, false-discovery, hierarchical or confirmation rules from decision cost.
- Permit continuous safety monitoring while requiring supported sequential inference or predeclared looks for efficacy; prohibit optional stopping with ordinary fixed-horizon p-values.
- Encode policy in the platform, simulate error/power trade-offs, require transparent reporting of all variants/segments and retain an independent confirmation path.

**Model answer**

I'd structure the policy around the cost of a wrong decision. Each experiment declares one primary outcome, its guardrails and any confirmatory families, and everything else is labelled exploratory. The correction follows the stakes: family-wise control like Holm for confirmatory claims where one false positive is expensive, false-discovery-rate control like Benjamini–Hochberg when screening many variants or metrics, hierarchical gatekeeping when secondary claims only count if the primary wins, and an independent confirmation test for surprising segment findings.

For monitoring, safety guardrails can be watched continuously and trigger a stop at any time. Efficacy decisions must use a supported sequential method, such as always-valid confidence sequences or group-sequential designs with pre-declared looks and alpha spending. What's prohibited is checking an ordinary fixed-horizon p-value daily and stopping when it dips below 0.05; with daily looks over a month, the false-positive rate can exceed 20% instead of 5%.

The policy lives in the platform, not a wiki: the analysis engine applies declared corrections, reports every variant and segment tested, and simulations show teams the error and power trade-off before launch. The cost is some lost power, which I'd accept in exchange for decisions we can trust.

**Follow-up probe:** When is false-discovery-rate control more appropriate than family-wise error control?

**Follow-up answer:** When you're screening many hypotheses and can tolerate a few false leads because they'll be confirmed or are cheap to reverse, like ranking twenty candidate variants. Family-wise control fits when any single false claim is costly, such as a confirmatory launch or safety claim.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### DSTL-B8-03 — Decide whether an observational study is sufficient for an executive ROI claim.

**Round:** Experimentation · **Depth:** Leadership

**Strong answer signals**

- Demand a precise policy contrast, population, horizon and outcome plus a causal graph covering selection, opportunity, prior performance, management and post-treatment behavior.
- Review identification, overlap, balance, missing outcomes, negative/placebo controls and sensitivity; make residual unmeasured-confounding and external-validity limits visible.
- Prefer randomized encouragement, phased rollout or natural experiment when feasible, and label estimates as directional rather than realized causal ROI when assumptions are weak.

**Model answer**

Usually an observational study is enough for a directional estimate, but not for a confident realized-ROI claim unless identification is strong. I'd first demand a precise contrast: which policy versus which alternative, for which population, over what horizon, on which outcome. Then a causal graph covering why some units were treated, their opportunity, prior performance, management influence, and which variables are post-treatment and must not be adjusted for.

Next I review identification: is there a credible strategy, such as adjustment, difference-in-differences or a discontinuity? Is there overlap, so treated and untreated units are comparable? Is balance achieved, how are missing outcomes handled, and do negative or placebo controls come out null? I'd require a sensitivity analysis, for instance showing how strongly an unmeasured confounder would need to drive treatment and outcome to erase the effect, plus an explicit statement of external validity.

If the claim is that a sales-tool rollout generated, say, 5 million in revenue and the assumptions are fragile, I'd recommend randomized encouragement, a phased rollout or a natural experiment where feasible, and label the current number as directional with its uncertainty. The trade-off is executive timing versus credibility, and a retracted ROI claim costs more than a delayed one.

**Follow-up probe:** What evidence would justify delaying the executive claim for a stronger design?

**Follow-up answer:** Weak overlap, failing placebo or negative-control tests, sensitivity showing a modest confounder would erase the effect, or estimates that swing across reasonable specifications, combined with a large, hard-to-reverse decision riding on the number. Then a short phased rollout or encouragement design is worth the delay.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### DSTL-B8-04 — Govern heterogeneous-effect models used to target treatment.

**Round:** Experimentation · **Depth:** Leadership

**Strong answer signals**

- Require randomized or credibly identified data, overlap, honest sample splitting, sufficient support and a targeting decision with capacity, fairness and safety constraints.
- Compare treat-all, treat-none, simple segments and uplift models using out-of-sample policy value, uncertainty and sensitivity rather than response-model accuracy.
- Confirm discovered segments prospectively, version the policy and threshold, monitor distribution and treatment allocation, and prevent self-reinforcing exclusion.

**Model answer**

I'd only let heterogeneous-effect models drive targeting if they're built on randomized or credibly identified data with good overlap; otherwise we're estimating who was selected, not who benefits. I'd require honest sample splitting or cross-fitting, enough support in each group, and a clearly defined targeting decision with capacity, fairness and safety constraints written down.

Evaluation is about policy value, not response-model accuracy. I'd compare treat-all, treat-none, simple pre-specified segments, and uplift models like causal forests or meta-learners, using out-of-sample policy value with uncertainty, for example Qini curves or inverse-propensity-weighted value on a held-out randomized sample, plus sensitivity checks. If an uplift model beats treat-all by, say, 3% with an interval crossing zero, simple segments may be the better choice.

Any segment discovered in exploration must be confirmed prospectively before it shapes policy. The policy and threshold are versioned, and I'd monitor score distributions and who actually receives treatment over time. Crucially, I'd keep a small randomized holdout so groups estimated as low-benefit still sometimes get treated; otherwise we never learn if the estimate was wrong, and exclusion becomes self-reinforcing. The trade-off is some short-term efficiency for continued learning and fairness.

**Follow-up probe:** Who owns the risk when an estimated low-benefit group receives less service?

**Follow-up answer:** A named business owner accountable for that service, informed by fairness and legal review, should formally accept the risk. Data science owns presenting the evidence and uncertainty, and the policy should keep a holdout and monitor the excluded group's outcomes.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### DSTL-B8-05 — Select a causal design for a shared-capacity marketplace change.

**Round:** Experimentation · **Depth:** Leadership

**Strong answer signals**

- Define buyer, seller, transaction and ecosystem estimands; map inventory, competition, queue and geographic spillovers that invalidate simple user assignment.
- Compare cluster, geo, switchback, saturation and staged designs by contamination, effective sample, carryover, operational risk and representativeness.
- Measure welfare on both sides, concentration, safety, cost and long-term equilibrium; require staged ramp, washout and sensitivity before scaling.

**Model answer**

I'd start by defining which estimand matters: buyer outcomes, seller outcomes, transactions or total ecosystem value, because with shared capacity they can conflict. Then I map spillovers: treated and control users draw from the same inventory, couriers or queue, and effects travel across nearby geographies. Any of these breaks simple user randomization, because control units are affected by treatment.

The designs I'd compare are cluster randomization, geo experiments, time-based switchbacks, saturation designs that vary the share treated across markets to measure spillover directly, and staged rollouts. For example, in a delivery marketplace with roughly 40 cities, I might run switchbacks within cities using one-hour windows with a short washout, because supply rebalances quickly. I'd score each design on contamination, effective sample size, carryover, operational risk and how representative the units are.

Measurement covers both sides: buyer wait times and conversion, seller or courier earnings and utilisation, concentration, safety incidents and cost. Long-term equilibrium matters too, since supply responds over weeks. So I'd scale in stages, use washout periods between switches, and run sensitivity checks such as comparing results under different window lengths. The trade-off is lower statistical power in exchange for much less bias.

**Follow-up probe:** Why can a treatment assigned only to buyers change control sellers' outcomes?

**Follow-up answer:** Buyers compete for the same inventory and capacity. If treated buyers are steered toward some sellers, those sellers' stock, queues and ranking signals change, so control buyers face a different market and other sellers lose demand. Control sellers' outcomes are then contaminated by treatment.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

## Feature engineering and ML data validation

### DSTL-B8-06 — Create an organization-wide feature ownership and change policy.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Assign source, semantic, pipeline and consuming-model owners; define entity/time, unit, default, privacy, retention, freshness, allowed use and deprecation in a versioned contract.
- Map consumers and require compatibility, point-in-time, parity and downstream acceptance tests with canary/dual computation for high-risk changes.
- Monitor quality and cost, support rollback/backfill/deletion propagation, and retire unused features rather than growing an unowned registry.

**Model answer**

I'd set a policy where every production feature has named owners for source data, semantic definition, pipeline and each consuming model, plus a versioned contract defining entity and time semantics, units, default for missing values, privacy class, retention, freshness SLA, allowed uses and deprecation terms. Allowed use matters because a feature approved for marketing may not be acceptable in a credit model.

Changes are handled by impact. The registry maps every consumer, and changes must pass compatibility, point-in-time, online-offline parity and downstream acceptance tests. High-risk changes, for example redefining "active customer" from 30 to 60 days of activity, are canaried or dual-computed so consumers can compare model scores under both versions before signing off. Low-risk additive changes take a fast path.

Operationally, I'd monitor quality, freshness, parity and compute cost per feature, and every change has a rollback, backfill and deletion-propagation plan so privacy requests reach caches and training snapshots. I'd also prune: features with no consumers for, say, 90 days are flagged for retirement. The goal is a registry that stays trustworthy rather than growing into thousands of unowned columns, and the tiered process keeps the overhead for producers manageable.

**Follow-up probe:** Which semantic change requires a new feature version even when name and type remain unchanged?

**Follow-up answer:** Any change in meaning: units, time window, aggregation, entity, null or default handling, or the population included. Changing "active in last 30 days" to 60 days keeps the name and boolean type but shifts distributions and model behaviour, so it needs a new version.

**Revision links:** [Feature engineering and ML data validation]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### DSTL-B8-07 — Design a label strategy for delayed and selectively observed outcomes.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Map label source, maturation, censoring, policy-created missingness, adjudication, disagreement, revisions and the action's false-error costs.
- Maintain a randomly sampled independent gold set, combine weak supervision or active learning with provenance, and preserve exploration/holdouts where ethical.
- Define feedback SLAs, delayed-outcome monitoring and evaluation-selection corrections; prevent current interventions from defining all future “ground truth.”

**Model answer**

I'd begin by mapping how labels are produced and why they go missing. For each outcome: the source, how long it takes to mature, censoring for open cases, missingness created by our own policy, how adjudication works and how often reviewers disagree, whether labels get revised later, for example reversed chargebacks, and the cost of each error type.

The core of the strategy is an independent gold set sampled randomly from all traffic, not just flagged cases, and labelled through careful adjudication. Around that I'd scale with weak supervision or active learning, recording provenance so every label says where it came from and how reliable it is. Where ethical, I'd preserve exploration or a holdout, for example letting a random 0.5% of medium-risk transactions through with monitoring, so we see outcomes the policy would otherwise hide.

Then operations: feedback SLAs with reviewers, monitoring delayed outcomes as they mature, and evaluation that corrects for selection using the known propensities from the exploration sample. The principle is that current interventions must not define all future ground truth, otherwise the model learns to reproduce its own policy. The trade-off is the cost of exploration and gold labelling, which I'd size against the cost of a biased model.

**Follow-up probe:** How can a successful fraud block remove the label needed to learn whether the transaction was truly fraudulent?

**Follow-up answer:** A blocked transaction never completes, so no chargeback or confirmation arrives and its true label is unobserved. If those cases are dropped or assumed fraudulent, training learns the old policy. A small randomized pass-through or manual-review sample recovers the missing outcome.

**Revision links:** [Feature engineering and ML data validation]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### DSTL-B8-08 — Build a reusable ML data-validation standard without hiding domain rules.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Provide shared schema, uniqueness, freshness, distribution, lineage, point-in-time and parity primitives while keeping domain semantics and thresholds owned by the producing/consuming teams.
- Define block, quarantine, warn and scoped-exception behavior with expiry, evidence and recovery; never silently learn a new baseline from failing production data.
- Integrate checks at ingestion, transformation, training and serving, measure false alarms and incidents caught, and version rules with datasets and models.

**Model answer**

I'd build a shared library of validation primitives while keeping domain rules with the teams who understand them. The platform provides schema, uniqueness, freshness, distribution, lineage, point-in-time and training-serving parity checks as reusable components. But semantics and thresholds, like "claim amount must not exceed the policy limit" or how much daily volume variation is normal, are owned by the producing and consuming teams and declared in their configuration.

Every check has a defined severity behaviour: block, quarantine, warn, or a scoped exception with an owner, evidence, an expiry date and a recovery plan. One rule is non-negotiable: baselines are never re-learned automatically from data that is currently failing, otherwise a broken feed becomes the new normal.

Checks run at ingestion, transformation, training and serving, and rules are versioned alongside datasets and models so we can reproduce what was validated for any release. I'd measure the standard itself: false-alarm rate, incidents caught before versus after production, and time to resolve. For example, if a check fires 40 times a month and nobody acts, it's noise that trains people to ignore alerts, so it gets fixed or removed. The trade-off is central consistency versus local flexibility.

**Follow-up probe:** Which data failure should block publication even if the model's aggregate score still passes?

**Follow-up answer:** Failures that break meaning or legality rather than averages: point-in-time leakage, duplicated or mismatched entity keys, unit or schema changes, label-definition changes, or data violating privacy or deletion obligations. A missing slice, such as one region entirely absent, should also block even if the aggregate score passes.

**Revision links:** [Feature engineering and ML data validation]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### DSTL-B8-09 — Lead a feature-store decision and adoption roadmap.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Quantify reuse, online latency, point-in-time, parity, governance, backfill and duplicated-pipeline pain before treating a feature store as the solution.
- Compare warehouse/shared-library/managed/self-hosted options across semantics, migration, ownership, scale, availability, cost, lock-in, deletion and disaster recovery.
- Pilot one valuable cross-team feature family, publish adoption and correctness metrics, preserve an exit path, and require teams to own meaning despite platform support.

**Model answer**

I'd lead it as an evidence-based decision rather than a platform purchase. First I'd quantify the pain: how many features are reused across teams, how many models need low-latency online features, how many incidents came from point-in-time leakage or training-serving skew, governance gaps, backfill effort and duplicated pipelines. For example, if an audit finds the same customer-tenure feature implemented six different ways, that's concrete reuse and consistency value.

Then I compare warehouse-native pipelines, a shared feature library, a managed feature store and a self-hosted option across point-in-time semantics, migration effort, who operates it, scale, availability, cost, lock-in, deletion support and disaster recovery.

The roadmap starts with a pilot on one valuable feature family used by at least two teams, with published adoption and correctness metrics: skew incidents, freshness, time to ship a feature and cost. I'd preserve an exit path by keeping feature definitions in our own repository as code rather than in a vendor-only format. And I'd be explicit that the platform supports meaning but doesn't own it; teams stay accountable for what their features represent. The risk is complexity without benefit, so the pilot has clear success criteria before wider rollout.

**Follow-up probe:** What evidence would show the platform adds complexity without reducing training-serving skew?

**Follow-up answer:** If after the pilot the measured online-offline mismatch rate and skew-related incidents are unchanged, while feature lead time, on-call load and cost rise, or teams keep shadow pipelines alongside it, the platform is adding complexity without fixing skew.

**Revision links:** [Feature engineering and ML data validation]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

### DSTL-B8-10 — Set an operating response for feature and label drift.

**Round:** Data and features · **Depth:** Leadership

**Strong answer signals**

- Separate schema/source defects, seasonality, population/policy shifts, label-definition change and target-concept drift with source and outcome evidence by slice.
- Define owners, severity, containment, fallback, repair, recalibration, retraining and risk-acceptance decisions; do not make drift score an automatic retraining trigger.
- Retain incident lineage, validate recovery and measure whether changed thresholds/models improved downstream outcomes without hiding affected groups.

**Model answer**

I'd stop treating drift as one thing. The first step is to classify it with source and outcome evidence by slice: a schema or source defect, normal seasonality, a population or policy change such as a new acquisition channel, a change in how labels are defined, or genuine concept drift where the relationship between features and target has changed. Each has a different fix, and only some call for retraining.

So the operating response defines owners and severity, then a ladder of actions: contain, for example by falling back to a previous model or rules; repair the data; recalibrate; retrain; or formally accept the risk. A drift score crossing a threshold never retrains anything automatically. If a feature shifted because a pipeline broke, retraining would teach the model the bug. For instance, a population stability index jump on income might simply be a currency-conversion error.

Every drift incident keeps lineage of what changed and what we did. Recovery is validated on fresh labelled data, and we measure whether new thresholds or models actually improved downstream outcomes, broken out by affected groups so an overall gain doesn't hide a group that got worse. The trade-off is a slower reaction in exchange for safer, explainable responses.

**Follow-up probe:** When should the team freeze retraining even though feature drift is large?

**Follow-up answer:** Freeze when the drift comes from a data defect, an unresolved label-definition change, a temporary shock or adversarial manipulation, or when performance on matured labels hasn't degraded. Retraining then would bake the error into the model; fix the source or contain with a fallback first.

**Revision links:** [Feature engineering and ML data validation]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }})

## Time series and forecasting

### DSTL-B8-11 — Define a forecasting strategy across hundreds of heterogeneous series.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Segment series by volume, intermittency, history, hierarchy, decision value and lead time; define common origins, horizons, information sets and business loss.
- Establish seasonal-naive and domain baselines, then compare local statistical, global ML/deep and foundation models with portfolio-aware backtests.
- Choose tiered models and fallbacks from value, uncertainty, latency, maintainability and data support rather than forcing one model family everywhere.

**Model answer**

I'd avoid choosing one model for everything. First I segment the series by volume, intermittency, length of history, position in the hierarchy, decision value and lead time. Then I set a common evaluation frame: forecast origins, horizons, the information available at each origin, and a business loss such as cost-weighted error rather than plain MAPE, which breaks on near-zero intermittent series.

Next I establish baselines: seasonal-naive plus whatever planners currently use. Then I compare local statistical models like ETS or ARIMA, global machine-learning or deep models trained across series, and time-series foundation models, using rolling-origin backtests reported across the portfolio, weighted by value and broken out by segment rather than as one average.

The final strategy is usually tiered. For example, the 20% of series that drive 80% of revenue might use a global gradient-boosting model with promotion covariates, while sparse, slow-moving items use Croston-style or simple methods, and new items fall back to hierarchy-based or analogue forecasts. Each tier has a fallback if a run fails, and the choice weighs value, uncertainty, latency, maintainability and data support. The trade-off is maintaining several model families against one model that's quietly poor on important segments.

**Follow-up probe:** Which series should remain on a simple baseline even if a global model wins on average?

**Follow-up answer:** Series with very short or broken history, intermittent low-volume items, recently disrupted series, or low-value ones where the global model's gain is within noise. If seasonal-naive matches it on those slices and is cheaper and more stable, keep it there.

**Revision links:** [Time series and forecasting]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }})

### DSTL-B8-12 — Decide whether to adopt a time-series foundation model.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Compare with seasonal-naive, ETS/ARIMA, boosting and existing global models on representative origins, horizons, intermittent/shifted slices and probabilistic calibration.
- Evaluate context/horizon limits, covariates, adaptation, latency, memory, throughput, license, privacy, observability, reproducibility and vendor/model lifecycle.
- Run a bounded benchmark with stop criteria, total cost and rollback; adopt only where incremental forecast value justifies operational complexity.

**Model answer**

I'd decide through a bounded, representative benchmark rather than on general excitement. The foundation model must be compared against seasonal-naive, ETS or ARIMA, gradient boosting and our existing global model, using realistic forecast origins and horizons, separate results for intermittent series and periods after shifts, and checks on probabilistic calibration, not just point accuracy.

Beyond accuracy, I'd evaluate practical fit: context-length and horizon limits, whether it can use our covariates such as promotions, adaptation or fine-tuning options, latency, memory and throughput at our volume, licence terms, data privacy if it's an external API, observability, reproducibility across model updates, and the vendor's lifecycle and versioning commitments.

The benchmark has fixed scope and stop criteria. For example, if over six weeks on 2,000 representative series it doesn't beat the current model by at least, say, 3% in cost-weighted error on the series that matter, we stop. I'd count total cost including compute, integration and on-call, and keep the existing pipeline as rollback. Adoption would probably be selective, such as cold-start or short-history series where pretrained priors help, with cheaper models elsewhere. The risk is taking on operational complexity for marginal, average-only gains.

**Follow-up probe:** What result would favor a classical model despite lower average accuracy?

**Follow-up answer:** If the classical model is better calibrated, more stable across origins, wins on the high-value or intermittent slices that drive decisions, or uses covariates like promotions the foundation model can't, it can give lower decision cost despite worse average accuracy, while being cheaper and easier to explain.

**Revision links:** [Time series and forecasting]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }})

### DSTL-B8-13 — Govern hierarchical and probabilistic forecasts used for planning.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Define hierarchy, aggregation constraints, decision levels, quantiles/scenarios, asymmetric costs and which totals must reconcile.
- Compare bottom-up, top-down and reconciliation methods with coherent uncertainty, horizon/segment coverage and downstream optimization value.
- Assign override authority, record versions and assumptions, monitor bias/coverage and reconcile actual decisions rather than accepting mathematically coherent but unusable forecasts.

**Model answer**

I'd govern these forecasts backwards from the planning decisions. First I define the hierarchy, such as product by store by region, which totals must reconcile, the levels where decisions are actually made, what form of uncertainty planners need, quantiles or scenarios, and the asymmetric costs, since a stockout may cost several times an overstock.

Then I compare bottom-up, top-down and optimal reconciliation methods like MinT. Point forecasts reconcile linearly, but uncertainty needs care: quantiles don't add across levels, so I'd reconcile sample paths or full distributions, then check coverage, for example whether 90% intervals cover about 90% of outcomes at each level, horizon and segment. The final test is downstream: does the forecast improve the replenishment or capacity plan it feeds?

Governance covers people as well as models. I'd define who can override at which level, record every forecast version, override and assumption, and monitor bias and coverage over time. For example, if planners consistently push regional totals up by 8%, either the model is missing something or there's an incentive problem. And I won't accept a mathematically coherent forecast planners can't use; coherence and usability both need checks, and actual decisions get reconciled against the plan.

**Follow-up probe:** Why does reconciling only the point forecasts leave hierarchical prediction intervals miscalibrated?

**Follow-up answer:** Quantiles don't add: the 90th percentile of a total isn't the sum of component 90th percentiles and depends on correlations between series. Reconciling only the means shifts centres without fixing widths, so aggregate intervals end up miscalibrated; reconcile sample paths or full distributions instead.

**Revision links:** [Time series and forecasting]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }})

### DSTL-B8-14 — Measure forecast value rather than only forecast error.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Link horizon/series error and uncertainty to inventory, capacity, service, waste, margin or regret through an explicit decision baseline.
- Track forecast value add against naive and prior process, adoption/overrides, constraint feasibility and realized outcomes with attribution limits.
- Prevent metric gaming through weighted slice reporting, guardrails and a holdout or phased decision test when forecast improvements do not guarantee operational benefit.

**Model answer**

I'd measure value by linking forecast quality to the decision it drives. For each horizon and series, I connect error and uncertainty to holding cost, stockouts, capacity, service level, waste or margin, using an explicit decision baseline. Concretely, I'd replay the replenishment policy with the old and new forecasts and compare total cost, or regret against a perfect-foresight benchmark.

Then I'd track forecast value added over a naive forecast and the prior process, including planner overrides: do overrides improve or worsen outcomes, how often are forecasts adopted, and are resulting plans feasible under real constraints. Attribution has limits, since outcomes also depend on suppliers and demand shocks, so I'd state them openly.

To prevent gaming, I'd report value-weighted results by slice rather than a single average, keep guardrails like service level and waste, and use a holdout or phased rollout across stores when stakes are high, because better accuracy doesn't guarantee better operations. For example, a model that cuts MAPE by 5% mostly on cheap, slow-moving items could leave total cost unchanged while looking like a big win. The trade-off is that value measurement takes more work than error metrics, but it's what the business actually pays for.

**Follow-up probe:** How can lower RMSE increase inventory cost?

**Follow-up answer:** RMSE is symmetric and targets the mean, while inventory costs are asymmetric and depend on quantiles. A lower-RMSE model can be biased low on high-margin items, causing costly stockouts, or improve mostly on irrelevant series while worsening the ones that drive safety stock.

**Revision links:** [Time series and forecasting]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }})

### DSTL-B8-15 — Lead a forecasting incident during a structural break.

**Round:** Incident response · **Depth:** Leadership

**Strong answer signals**

- Protect decisions with baseline/manual/scenario fallbacks, establish exact data/model/calendar/override versions and bound affected series, horizons and business exposure.
- Distinguish corrupted pipeline, stockout censoring, one-time shock and persistent regime change using source, residual, bias and external-event evidence.
- Recover through corrected inputs or shadow challenger, communicate uncertainty, reconcile decisions and add break detection, runbooks and later effectiveness checks.

**Model answer**

My first priority is protecting decisions. I'd switch affected plans to a fallback, whether a baseline, manual planner forecasts or explicit scenarios, then pin down exact data, model, calendar and override versions, and bound which series, horizons and how much business exposure are affected. For example, if a supplier disruption hits 300 of 5,000 SKUs, planners need to know today that those 300 forecasts are unreliable.

Diagnosis separates four causes. A corrupted pipeline shows up as source-data anomalies. Stockout censoring means sales dropped because there was nothing to sell, not because demand fell, which inventory data reveals. A one-time shock, like a storm, should be flagged and excluded or modelled as an event. A persistent regime change shows sustained residual bias across many series plus external evidence. Each needs a different response.

Recovery means corrected inputs, or a challenger model run in shadow that handles the break, switched in only when it proves better on recent origins. I'd communicate uncertainty openly to planners, reconcile decisions already made on bad forecasts, and close with break detection on residual bias, a runbook, and an effectiveness check after a few cycles. The trade-off is reacting fast without overfitting to a temporary shock.

**Follow-up probe:** What must be reconciled after the model recovers but planners already acted on bad forecasts?

**Follow-up answer:** The orders, inventory positions, staffing and commitments made on bad forecasts: quantify over- and under-supply, decide corrective actions like cancelling or expediting orders, and correct the training data so the incident period, overrides and censored demand don't distort future models.

**Revision links:** [Time series and forecasting]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }})

## Recommendation, search, and ranking

### DSTL-B8-16 — Define the objective and architecture for a recommendation product.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Define user decision, candidate universe, eligibility/safety, exposure, short- and long-term value, business constraints, feedback window and failure cost.
- Compare popularity/content/collaborative baselines with candidate-generation, ranking and policy re-ranking stages under latency, freshness, scale and explainability.
- Create a metric tree spanning product outcome, retrieval/ranking quality, coverage/diversity/fairness, service reliability, cost and responsible exploration.

**Model answer**

I'd define the objective around the user's decision and long-term value, not clicks. That means the choice we're helping with, the candidate universe, eligibility and safety rules, how exposure is logged, short-term signals like clicks and purchases alongside long-term value like retention or satisfaction, business constraints, the feedback window and the cost of a bad recommendation.

On architecture, I'd start with baselines: popularity, content similarity and collaborative filtering. Then I'd build a multi-stage system only as needed: candidate generation for recall, a ranking model for precision, and a policy re-ranking stage that enforces diversity, business rules and safety. Each stage is chosen under latency, freshness, scale and explainability constraints; for example, a 100-millisecond budget might give 20 milliseconds to retrieval over millions of items and 50 to ranking a few hundred candidates.

I'd tie it together with a metric tree: a top product outcome such as 30-day retention, then retrieval recall and ranking quality, then coverage, diversity and fairness across items and creators, then reliability and cost, plus a small, responsible exploration budget so new items get a fair chance. The risk is a system that optimizes engagement proxies and slowly degrades the experience, so long-term holdouts are part of the design.

**Follow-up probe:** Which objective prevents optimizing clicks at the expense of long-term user value?

**Follow-up answer:** A long-term objective such as retention or satisfaction-weighted value, measured with long-term holdouts and return-visit or survey signals, with clicks as inputs rather than the target. Penalising negative signals like quick bounces, hides and complaints keeps clickbait from winning.

**Revision links:** [Recommendation, search, and ranking]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }})

### DSTL-B8-17 — Set evidence gates from offline ranking metrics to online launch.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Require time/user-aware evaluation, candidate recall, ranking metrics and slice diagnostics with exact data/policy identity and exposure-bias limitations.
- Gate on relevance plus coverage, diversity, novelty, calibration, safety, fairness, latency, availability and cost; compare current and simple baselines.
- Use guarded online experiments for causal product impact, staged ramp and long-term holdouts where feedback loops or novelty can hide harm.

**Model answer**

I'd set staged gates where offline evidence earns an online test, and only online evidence earns a launch. Offline, I'd require time- and user-aware splits, candidate recall, ranking metrics like NDCG, slice diagnostics, and the exact identity of data and current policy, with a clear statement that logged data reflects the old policy's exposure, so evaluation is biased toward what the old system showed.

The offline gate isn't relevance alone. The candidate must also hold up on coverage, diversity, novelty, calibration, safety and fairness, and meet latency, availability and cost budgets, compared with both the production model and a simple baseline like popularity. For example, a 2% NDCG gain that halves catalogue coverage or adds 40 milliseconds of latency doesn't pass.

Online, a guarded A/B test establishes causal product impact with guardrails and an automatic stop, followed by a staged ramp. Where feedback loops or novelty could hide harm, I'd keep a long-term holdout, say 1–2% of users on the old ranker for a few months. The trade-off is slower launches, but offline gains often fail to translate online, so this avoids shipping regressions dressed up as improvements.

**Follow-up probe:** Which offline result is necessary but insufficient before an online ranking test?

**Follow-up answer:** Candidate recall and ranking quality on time-split data versus the current model are necessary, because if relevant items aren't retrieved no ranker can help. They're insufficient because logged data is biased by the old policy's exposure and can't show how users respond to new rankings.

**Revision links:** [Recommendation, search, and ranking]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }})

### DSTL-B8-18 — Govern popularity bias, fairness, and feedback loops.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Map who receives exposure and benefit, historical policy bias, cold-start/long-tail effects and protected or contractual constraints at user, creator and item levels.
- Combine calibrated relevance with diversity/coverage constraints and bounded exploration; log propensities and audit outcomes rather than forcing demographic parity blindly.
- Monitor concentration, opportunity, complaints, safety and long-term retention, assign risk ownership and test policy changes prospectively.

**Model answer**

I'd start by mapping exposure and benefit: which users, creators and items get shown, who benefits, how the historical policy biased the logs, how cold-start and long-tail items fare, and whether protected-group or contractual commitments apply, such as minimum exposure guarantees for partners. That analysis comes before choosing any fairness metric.

The approach combines calibrated relevance with explicit diversity or coverage constraints in re-ranking, plus a bounded exploration budget, say 5% of slots, where new or under-exposed items are shown. Crucially, we log the propensity of every impression so future models can correct exposure bias with inverse-propensity methods. I'd audit outcomes, such as whether exposed long-tail items earn satisfied engagement, rather than forcing demographic parity blindly, which can hurt both users and the creators it's meant to help.

Then I'd monitor concentration, for instance the share of impressions going to the top 1% of items, opportunity for new creators, complaints, safety and long-term retention. A named owner holds the risk for exposure policy, and policy changes are tested prospectively, ideally with a randomized experiment that tracks both user and creator outcomes. The trade-off is a small short-term relevance cost for a healthier, less brittle ecosystem.

**Follow-up probe:** How can optimizing only historical clicks make the long tail permanently invisible?

**Follow-up answer:** Items only earn clicks if shown, and the model only shows items with click history. Long-tail and new items get few impressions, so few clicks, so low scores, so even fewer impressions: a closed loop. Without exploration and propensity correction, their true appeal is never observed.

**Revision links:** [Recommendation, search, and ranking]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }})

### DSTL-B8-19 — Make a build-versus-buy decision for search and ranking infrastructure.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Define catalog/index scale, query volume, latency, freshness, filters, personalization, multilingual relevance, experimentation, tenancy, security and availability needs.
- Compare managed search/vector/ranking services and custom stacks across relevance control, integrations, operations, skills, migration, lock-in, total cost and provider failure.
- Benchmark representative queries and failure modes, preserve an interface/data export path, and assign lifecycle, evaluation and incident ownership.

**Model answer**

I'd decide from requirements, not preference. First I define catalogue and index size, query volume and peaks, latency targets, freshness, filtering, personalisation, multilingual relevance, built-in experimentation needs, multi-tenancy, security and availability. For example, 50 million items with near-real-time freshness and strict tenant isolation is a very different problem from a few hundred thousand mostly static documents.

Then I'd compare managed search, vector and ranking services against a custom stack on relevance control, integration with our feature and experiment systems, operational burden, team skills, migration effort, lock-in, three-year total cost, and what happens if the provider has an outage or changes pricing. Often the answer is hybrid: buy the commodity retrieval and indexing layer and build ranking where our differentiation lies.

Before committing, I'd benchmark candidates on representative queries, including hard ones like long-tail, misspelled and multilingual searches, and test failure modes such as index rebuilds and traffic spikes. I'd preserve an internal interface and a data export path so we can switch later, and assign clear owners for lifecycle, relevance evaluation and incident response. The main risk of buying is losing relevance control; the main risk of building is underestimating operational cost.

**Follow-up probe:** Which requirement can justify custom ranking while retaining a managed retrieval layer?

**Follow-up answer:** Needing learning-to-rank on proprietary features, business constraints or rapid experimentation on ranking logic. A managed engine handles indexing and candidate retrieval, while a custom re-ranker on top uses user history, margin or marketplace rules the vendor can't access or express.

**Revision links:** [Recommendation, search, and ranking]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }})

### DSTL-B8-20 — Lead a ranking incident that harms conversion and seller exposure.

**Round:** Incident response · **Depth:** Leadership

**Strong answer signals**

- Stop or narrow the release, establish exact candidate/model/feature/policy identities, bound user/seller impact and preserve exposure, ordering and action evidence.
- Separate service latency/availability, inventory/filter, candidate recall, model, re-ranking and telemetry failures with segment and marketplace analysis.
- Reconcile missed/incorrect exposure, communicate knowns and uncertainty, restore safely and add end-to-end gates, concentration monitors, rollback and post-incident effectiveness checks.

**Model answer**

I'd first stop the harm: roll back or narrow the release to a small percentage, then establish exactly which candidate generator, model, feature versions and re-ranking policy were live. I'd bound the impact on both users and sellers, and preserve evidence, meaning impression logs, ordering and user actions, before anything is overwritten.

Then diagnosis, layer by layer: service latency or availability, inventory or filter problems, candidate recall, the model itself, re-ranking rules, or a telemetry fault that makes things look worse than they are. I'd break it down by segment and look at marketplace effects. For example, if conversion fell 4% and the top 50 sellers' share of impressions jumped from 20% to 35%, a re-ranking or feature bug concentrating exposure is more likely than a pure latency issue.

Recovery includes reconciling harm: identifying sellers who lost exposure and deciding remediation, communicating what we know and what's still uncertain, and restoring with a staged re-ramp. Afterwards I'd add end-to-end gates on exposure distribution as well as conversion, concentration monitors, faster rollback, and a check a few weeks later that the fixes work. During the incident, the tension is rollback speed versus preserving enough evidence to find the root cause.

**Follow-up probe:** Why must recovery verify both user conversion and seller exposure distribution?

**Follow-up answer:** A fix can restore conversion while still concentrating exposure on a few sellers, harming supply and fairness commitments, or vice versa. Both must return to normal ranges by segment to show the root cause is fixed rather than one symptom masked.

**Revision links:** [Recommendation, search, and ranking]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }})

## Linear algebra, calculus, and optimization

### DSTL-B9-01 — Establish mathematical and numerical review standards for production ML teams.

**Round:** Math and optimization · **Depth:** Leadership

**Strong answer signals**

- Require explicit tensor shapes, units, objective/loss, constraints, dtypes and tolerances plus stable implementations for exponentials, logarithms, norms and linear solves.
- Gate releases with invariant, gradient, conditioning, perturbation and non-finite tests on representative extremes, and assign owners for model and runtime assumptions.
- Scale review depth by impact and novelty, keep reusable reference implementations, and track incidents caused by shape, precision, optimization or solver failures.

**Model answer**

I'd set a written standard that every production model change makes its maths explicit and testable, with review depth scaled by risk. In a previous role, a team I led adopted this after a silent overflow cost us a week of bad scores.

The floor every change must state: tensor shapes, units, the objective and constraints, dtypes and tolerances. Implementations have to use stable forms: log-sum-exp instead of raw `exp`, `log1p`, scaled norms, and factorizations like Cholesky or QR rather than explicit inverses. Releases are gated on automated tests: invariants such as probabilities summing to one, finite-difference gradient checks, condition-number warnings, small perturbation tests, and non-finite checks on representative extremes like empty segments or very large inputs. Every model-side and runtime-side assumption has a named owner.

Above that floor, depth scales with impact and novelty: a new custom loss or solver gets a second numerical reviewer and a comparison against a shared reference implementation, while a routine retrain gets only the automated gates. We also tagged incidents by cause, and as an example, shape, precision and solver incidents fell from about one a month to one a quarter. The trade-off is review latency, so I kept the mandatory set small and automated.

**Follow-up probe:** Which numerical checks belong in every pipeline, and which should be risk-based?

**Follow-up answer:** Every pipeline: shape and dtype assertions, non-finite checks on inputs, losses and outputs, invariant tests, and gradient checks for custom ops. Risk-based: conditioning and perturbation studies, mixed-precision sweeps, independent reference reimplementations and solver tolerance analysis, reserved for novel maths, high-impact decisions or changed runtimes.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### DSTL-B9-02 — Review a constrained scheduling proposal before it becomes an operational decision service.

**Round:** System design · **Depth:** Leadership

**Strong answer signals**

- Validate decision variables, units, objective hierarchy, hard versus soft constraints, planning horizon and data availability with operators; establish a feasible baseline.
- Choose LP/MILP/constraint or heuristic methods from structure and latency, and require status, incumbent, gap, violations, sensitivity/scenario and deterministic fallback evidence.
- Define ownership for business-rule changes, solver/runtime versions, acceptance tests, overrides, audit, rollback and post-decision outcome monitoring.

**Model answer**

Before this becomes a decision service, I'd want proof that the model describes the real operation, that the solver fits the structure and latency, and that someone owns every rule and failure path. In a previous role, a team I led reviewed a shift-scheduling optimizer this way.

First I sat with operators to validate decision variables, units, the objective hierarchy, which constraints are truly hard versus soft penalties, the planning horizon, and whether the data actually exists at decision time. We built a feasible baseline, the current manual roster, to beat. Then the method: the problem was integer with a modest size and minutes of allowed latency, so a MILP with a time limit fit; a heuristic or constraint solver would have made sense for sub-second needs. Every run had to log solver status, incumbent objective, optimality gap, constraint violations and scenario sensitivity, with a deterministic fallback for timeouts or infeasibility.

Finally, ownership: who changes business rules, pinned solver and runtime versions, acceptance tests, logged overrides, audit and rollback. As an example outcome, overtime fell around 8% in the pilot with zero hard-rule violations. The main risk is optimizing a proxy, so we monitored post-decision outcomes, not just objective value.

**Follow-up probe:** How would you detect that the optimization objective is improving while the real operational outcome worsens?

**Follow-up answer:** I'd track the operational KPIs the objective is meant to proxy, such as missed SLAs, overtime and override rates, next to objective value. If the objective improves while overrides, complaints or real outcomes worsen, the model is missing a constraint or mis-weighting a goal; comparing against a shadow or manually planned holdout confirms it.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### DSTL-B9-03 — Lead an incident after distributed training starts diverging only at the larger rollout scale.

**Round:** Incident response · **Depth:** Leadership

**Strong answer signals**

- Contain spend and preserve checkpoints/configuration; compare effective batch, learning-rate schedule, optimizer/scaler state, reduction semantics, data order and hardware/runtime changes with the last good run.
- Use loss, gradient/update norms, overflow/non-finite counters and small deterministic reproductions to separate optimization, data, communication and precision causes.
- Roll back or repair one factor at a time, define resume equivalence, and add scale-specific warmup, precision, checkpoint and divergence gates before re-expansion.

**Model answer**

My first move is containment: stop the scaled run to cap spend, preserve checkpoints, configs and logs, and diff everything against the last good run. In a previous role, a team I led hit this when going from 64 to 512 accelerators.

The diff covers effective global batch, learning-rate schedule and warmup, optimizer and loss-scaler state, gradient reduction semantics such as sum versus mean across workers, data order and sharding, and hardware, library or precision changes. Then I separate causes with evidence: loss curves, per-layer gradient and update norms, overflow and non-finite counters, and a small deterministic reproduction that simulates the larger batch with gradient accumulation. That splits optimization, data, communication and precision problems. In our case, as an example, the learning rate had been scaled linearly with batch but warmup stayed short, and update norms spiked in the first few hundred steps.

We repaired one factor at a time, warmup first, and defined resume equivalence so a restored checkpoint reproduced the loss within tolerance. Before re-expanding we added scale-specific gates: warmup length, precision settings, checkpoint frequency and automatic halt on divergence. The trade-off is a slower ramp-up, which is cheap compared with burned compute.

**Follow-up probe:** Why can keeping the same nominal learning rate still change optimization when global batch and update frequency change?

**Follow-up answer:** A larger global batch lowers gradient noise and gives fewer updates per epoch, so the same nominal rate means a different effective step size and noise scale. Warmup counted in steps, adaptive optimizer moment estimates and mean-versus-sum gradient reduction also shift, so the trajectory changes even though the configured number did not.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### DSTL-B9-04 — Decide whether a team should adopt a second-order optimizer for an expensive model.

**Round:** Math and optimization · **Depth:** Advanced

**Strong answer signals**

- Start from the actual bottleneck and baseline: iterations, wall time, memory, conditioning, stochastic noise, quality and reproducibility—not theoretical convergence alone.
- Compare first-order tuning, preconditioning or approximate curvature with second-order cost, Hessian/vector-product support, damping, distributed communication and failure behavior.
- Approve a bounded benchmark with equal data/compute and quality gates, instrument curvature/step acceptance, and retain a simpler fallback if operational complexity lacks measured value.

**Model answer**

I'd only adopt it if a fair benchmark shows it beats a well-tuned first-order baseline on wall time or quality at acceptable operational cost; theoretical convergence rates aren't the decision.

I'd start from the actual bottleneck. Are we iteration-bound, wall-clock-bound or memory-bound? Is the problem badly conditioned, or is stochastic gradient noise dominating? What are the quality and reproducibility requirements? Often a better learning-rate schedule, normalization, or cheap diagonal preconditioning like Adam fixes most of it. Then I'd compare that with approximate curvature methods such as K-FAC, Shampoo or L-BFGS, counting the extra memory, Hessian-vector-product support in our framework, damping tuning, distributed communication of curvature statistics, and how it fails when curvature estimates go bad.

I'd approve a bounded benchmark with equal data and compute, say two weeks of GPU time, and quality gates fixed up front, instrumenting curvature statistics, damping and step acceptance. If, for example, it reaches target loss 30% faster in wall time at matched quality, it's worth it. The main risk is operational complexity, so we keep the simpler optimizer as a fallback and drop the new one if the gain isn't measured.

**Follow-up probe:** Why may Newton-style curvature information be less useful with noisy mini-batch objectives?

**Follow-up answer:** Mini-batch curvature estimates are noisy and can be badly wrong, especially in low-curvature directions, so inverting them amplifies noise into huge or misdirected steps. When gradient noise rather than conditioning limits progress, curvature helps little, and you need heavy damping or large batches to keep it stable.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

### DSTL-B9-05 — Govern a shared feature transform built from a changing low-rank basis.

**Round:** Math and optimization · **Depth:** Leadership

**Strong answer signals**

- Define the fitted population, scaling, rank-selection objective, sign/order conventions and downstream contracts; version the mean, basis, singular values and transform code together.
- Require reconstruction, retained-variance, perturbation and downstream-utility evidence across important slices plus compatibility analysis for consumers of old coordinates.
- Publish atomically with lineage and rollback, treat basis refresh as a model change, and monitor drift, conditioning and consumer impact rather than only matrix dimensions.

**Model answer**

I'd treat the low-rank basis as a versioned model with a contract, not a utility function. In a previous role, a team I led owned a PCA embedding of product features used by about a dozen downstream models.

First, define it: which population it's fitted on, centering and scaling, how rank is chosen, for example 95% retained variance or downstream utility, and conventions for sign and component order. The mean vector, basis, singular values and transform code are versioned together as one artifact, so nobody pairs a new basis with an old mean.

Before any refresh we required evidence: reconstruction error and retained variance, perturbation stability via bootstrap subspace angles, and downstream utility across important slices, plus a compatibility analysis for consumers of old coordinates, because coordinates from a new basis aren't comparable even at the same rank. Refreshes were published atomically with lineage and rollback, and treated as a model change needing consumer sign-off or a mapped migration. As an example outcome, unplanned downstream breakages dropped to zero over a year. We monitored input drift, conditioning and consumer metrics, not just matrix dimensions. The cost was slower refreshes, which I accepted.

**Follow-up probe:** Why can two valid PCA fits expose different coordinate signs without representing different subspaces?

**Follow-up answer:** Singular vectors are only defined up to sign: if v is a valid component, so is −v, spanning the same subspace. Different solvers, initialisation or tiny data changes can flip signs, and near-equal singular values can even rotate components within a subspace. Compare fits with principal angles, and fix signs by a convention such as largest loading positive.

**Revision links:** [Linear algebra, calculus, and optimization]({{ '/interview-prep/cheat-sheets/linear-algebra-calculus-optimization/' | relative_url }})

## Unsupervised learning and dimensionality reduction

### DSTL-B9-06 — Set organization-wide standards for representation, distance, and clustering claims.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Require a decision/user, unit of analysis, feature availability, preprocessing and geometry rationale; prohibit treating algorithmic clusters as discovered truth without validation.
- Compare simple baselines and algorithms under multiple seeds/windows using stability, internal geometry, external evidence and downstream decision utility.
- Document excluded populations, naming/interpretation limits, ownership, refresh triggers and failure/appeal paths when segments affect users or operations.

**Model answer**

My standard is that a clustering or embedding is a modeling choice that must earn its place through validation; it's never discovered truth. In a previous role, a team I led wrote this standard after two teams presented contradictory customer segments to the same executive.

Every proposal had to state the decision and user it serves, the unit of analysis, which features are available at decision time, the preprocessing, and why the geometry fits, for example cosine distance on embeddings versus Euclidean on scaled numeric features. Then the evidence bar: compare against simple baselines like quantile or rule-based segments, run multiple seeds and time windows, and report stability, internal geometry metrics, external evidence such as alignment with known outcomes, and above all downstream decision utility.

Finally, documentation: excluded populations, limits on naming and interpretation, an owner, refresh triggers, and a failure and appeal path whenever segments affect customers or operations. As an example outcome, about a third of proposed segmentations were dropped or replaced by simpler rules in the first year, saving build effort. The trade-off is slower exploration, so the full standard applied only to productionised segments.

**Follow-up probe:** When is a supervised model for a defined action preferable to discovering customer clusters?

**Follow-up answer:** When there's a defined action and a labelable outcome, such as who will respond to an offer or who will churn, a supervised or uplift model targets that directly and is easier to validate. Clusters optimize geometry, not the decision outcome, so they suit exploration or settings without labels.

**Revision links:** [Unsupervised learning and dimensionality reduction]({{ '/interview-prep/cheat-sheets/unsupervised-learning-dimensionality-reduction/' | relative_url }})

### DSTL-B9-07 — Approve a segmentation product when different algorithms produce different but plausible clusters.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Re-anchor on the intervention and success metric, then compare clusterability, stability, interpretability, coverage and incremental downstream value against no-segmentation and rule baselines.
- Use resampling, time/site holdouts and sensitivity to scaling, distance and cluster count; inspect small groups and prevent post-hoc naming from replacing evidence.
- Select the simplest stable solution that changes a decision beneficially, or stop the project if none survives the acceptance criteria.

**Model answer**

I'd approve the simplest stable segmentation that changes a decision for the better, and I'd be willing to stop if none does. In a previous role, a team I led had k-means, a Gaussian mixture and HDBSCAN giving three plausible customer segmentations.

I re-anchored on the intervention, differentiated retention offers, and the success metric, incremental retention per unit of offer cost. Each candidate was compared against no segmentation and a simple rule baseline on clusterability, stability, interpretability, coverage and incremental downstream value. For stability we used bootstrap resampling, time and region holdouts, and sensitivity to scaling, distance choice and cluster count, measuring agreement with adjusted Rand index. We inspected small groups explicitly and banned naming segments until they passed, because a catchy persona name can quietly replace evidence.

As an example outcome, HDBSCAN looked richest but left 20% of customers as noise and was unstable across months, while five-cluster k-means was stable and gave about a 3-point retention lift in a pilot, beating the rule baseline. We shipped that. The risk is choosing on convenience, so the acceptance criteria were written before we compared results.

**Follow-up probe:** Why is the highest silhouette score not sufficient to choose the production segmentation?

**Follow-up answer:** Silhouette measures geometric separation in the chosen features and distance, and it favours compact, convex clusters. It says nothing about stability over time, coverage, interpretability, or whether segments improve a decision. A high score can come from an artifact like one isolated outlier group or a scaling choice.

**Revision links:** [Unsupervised learning and dimensionality reduction]({{ '/interview-prep/cheat-sheets/unsupervised-learning-dimensionality-reduction/' | relative_url }})

### DSTL-B9-08 — Decide how dimensionality reduction may be used in a regulated modeling workflow.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Separate exploratory visualization, compression and predictive preprocessing; require training-only fitting, versioned transforms and an interpretable mapping to governed source features.
- Evaluate retained information, stability, reconstruction and downstream performance/fairness by slice, while recognizing that t-SNE/UMAP plots do not establish clusters or causality.
- Define audit, explanation and compatibility requirements, preserve the original features where needed, and require re-review when the fitted population or basis changes.

**Model answer**

I'd permit dimensionality reduction in a regulated workflow, but with different rules for each use. In a previous role, a team I led wrote this policy for a credit-risk group.

We separated three uses. Exploratory visualization is allowed freely but can't be cited as evidence, because t-SNE and UMAP layouts depend heavily on perplexity or neighbour settings and don't establish clusters or causality. Compression and predictive preprocessing are governed: the transform is fitted on training data only, versioned, and must map interpretably back to governed source features, for example through published PCA loadings.

For predictive use, the evidence bar was retained information, stability across resamples, reconstruction error, and downstream performance and fairness by slice compared with a model on the original features. We defined audit and explanation requirements, kept original features available where reason codes needed them, and required re-review whenever the fitted population or basis changed. As an example outcome, one proposal using 40 latent components was rejected because it added only 0.3 AUC points while making adverse-action reasons unexplainable; a sparser model on source features was approved instead. The trade-off is sometimes giving up small accuracy gains for auditability.

**Follow-up probe:** What governance risk appears when explanations are expressed only in latent components?

**Follow-up answer:** If reasons are stated only as "component 3 was high", affected people and auditors can't tell which real attributes drove the decision. A component can blend in proxies for protected attributes and hide discrimination, and after a refit the same component number means something different, breaking audit trails and reason codes.

**Revision links:** [Unsupervised learning and dimensionality reduction]({{ '/interview-prep/cheat-sheets/unsupervised-learning-dimensionality-reduction/' | relative_url }})

### DSTL-B9-09 — Build a cross-team platform for clustering experiments without standardizing on one algorithm.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Standardize data snapshots, transforms, metrics, seed/repeat protocol, lineage, artifact schemas and report templates while keeping algorithm choice problem-dependent.
- Provide scalable k-means/mixture/hierarchical/density baselines, stability and downstream-utility evaluation, cluster alignment/versioning, and safe publication/rollback.
- Track adoption, reproducibility, review time and real decision impact; avoid a platform that optimizes only experiment count or internal scores.

**Model answer**

I'd standardize everything around the algorithm, not the algorithm itself. In a previous role, a team I led built this for about six teams doing segmentation and grouping work.

The platform standardized data snapshots, transform pipelines, a metrics library, a seed and repeat protocol, lineage, artifact schemas and a report template, while algorithm choice stayed problem-dependent. We provided scalable baselines for k-means, Gaussian mixtures, hierarchical and density-based methods, stability evaluation across seeds and resamples, downstream-utility hooks, cluster alignment across versions using label matching, and safe publication with rollback. Teams could plug in custom algorithms as long as they emitted the standard artifacts.

We measured success by adoption, reproducibility, review time and real decision impact, not experiment count or silhouette scores, because a platform that rewards volume just produces more clusters nobody uses. As an example outcome, within two quarters about 80% of production segmentations ran through it, and reproducing a historical result went from days to under an hour. The main risk is the platform becoming a bottleneck or a scoreboard, so I reviewed decision-impact metrics with team leads every quarter and cut features that didn't move them.

**Follow-up probe:** Which artifact is necessary to reproduce a historical cluster assignment after three retrains?

**Follow-up answer:** The frozen, versioned fitted artifact for that release: the exact data snapshot, the fitted preprocessing transform, the fitted cluster parameters or centroids, code and library versions, the seed, and the label-alignment mapping. Retraining with the same seed isn't enough once data or libraries change; you need the persisted assignments or the frozen fitted model.

**Revision links:** [Unsupervised learning and dimensionality reduction]({{ '/interview-prep/cheat-sheets/unsupervised-learning-dimensionality-reduction/' | relative_url }})

### DSTL-B9-10 — Lead a response when a segment refresh changes half the customer labels overnight.

**Round:** Incident response · **Depth:** Leadership

**Strong answer signals**

- Pause downstream actions, preserve both snapshots, and compare population window, schema, preprocessing, distance, seeds, cluster count and alignment logic with the prior release.
- Quantify membership churn, split/merge structure and business-policy impact; determine whether semantics changed, labels permuted or the population genuinely shifted.
- Roll back or stage a mapped migration, notify consumers and affected process owners, and add stability, compatibility and downstream-impact gates plus refresh runbooks.

**Model answer**

I'd treat it as an incident: pause downstream actions driven by the new labels, preserve both snapshots, and establish whether anything real changed. In a previous role, a team I led saw about half of customers change segment after a monthly refresh.

First I paused campaigns keyed on segments and restored the old labels for consumers. Then we diffed the refresh against the prior release: population window, schema, preprocessing, distance metric, seeds, cluster count and alignment logic. Next we quantified membership churn with a contingency table of old versus new assignments, looked at split and merge structure, and estimated policy impact, such as how many customers would get a different offer. That told us whether labels had merely permuted, semantics had changed, or the population had genuinely shifted. In our case, as an example, a scaler had been refitted on a window including a promotion spike, which changed the geometry.

We rolled back, fixed the window, and staged a mapped migration with consumers and process owners notified. We then added gates: a maximum churn threshold, compatibility checks, downstream-impact review and a refresh runbook. The trade-off is slower refreshes, but no more surprise policy changes.

**Follow-up probe:** How would you distinguish label permutation from a substantive change in cluster membership?

**Follow-up answer:** Build the old-versus-new contingency table and find the best one-to-one matching, for example Hungarian assignment on overlap counts. If after relabeling nearly every cluster maps to one partner with high overlap, it's a permutation; if many members still move, or clusters split and merge, membership changed substantively.

**Revision links:** [Unsupervised learning and dimensionality reduction]({{ '/interview-prep/cheat-sheets/unsupervised-learning-dimensionality-reduction/' | relative_url }})

## Anomaly detection and rare-event modeling

### DSTL-B9-11 — Choose between robust rules, classical detectors, and deep models for a new rare-event program.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Define the event, action, detection horizon, prevalence, label process, false-positive/miss costs, capacity and data structure before choosing a method.
- Establish robust statistical/rule baselines, then justify isolation, density, supervised or representation models only through incremental event-level value and operational fit.
- Plan leakage-safe temporal/entity backtests, label maturation, shadow deployment, threshold ownership, monitoring and fallback before funding complexity.

**Model answer**

I'd start with robust rules and statistical baselines, and fund classical or deep detectors only when they show incremental event-level value and operational fit. In a previous role, a team I led made this call for a payment-failure detection program.

Before choosing anything, we defined the event, the action taken, the detection horizon, expected prevalence, how labels arrive, the costs of false positives versus misses, investigation capacity, and the data structure, whether tabular, sequential or graph. Then baselines: seasonal residual rules with robust thresholds such as median absolute deviation. Isolation forest, density, supervised or representation models had to beat these on event-level recall at fixed alert capacity, not just point-level AUC.

We planned leakage-safe backtests split by time and entity, waited for label maturation, ran a shadow deployment, assigned threshold ownership, and set monitoring with a rules fallback before funding complexity. As an example outcome, a gradient-boosted supervised model caught about 15% more events at equal alert volume and was adopted, while an autoencoder added nothing beyond the rules and was dropped. The trade-off is slower initial delivery, but we avoided maintaining complexity that didn't pay.

**Follow-up probe:** What evidence would justify an autoencoder over a seasonal residual rule?

**Follow-up answer:** Out-of-time, event-level backtests where the autoencoder catches materially more confirmed events, or catches them earlier, at the same alert volume, especially multivariate patterns the rule can't express, holding up across seasons, then confirmed in shadow mode with reviewed samples. Lower reconstruction loss alone isn't evidence.

**Revision links:** [Anomaly detection and rare-event modeling]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }})

### DSTL-B9-12 — Design a label and review strategy when only flagged cases receive investigation.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Map exposure, alert, review, outcome and maturity states, preserve propensities and reasons, and distinguish unknown from confirmed negative.
- Reserve random or risk-stratified exploration/audits to estimate missed events, budget expert adjudication, and measure reviewer agreement and turnaround.
- Govern retraining/evaluation for selection bias, delayed labels and policy changes, with transparent limitations and safety constraints on exploration.

**Model answer**

I'd design labels so we never confuse "not investigated" with "confirmed fine", and reserve budget to learn what we're missing. In a previous role, a team I led built this for a fraud-review queue where only alerted cases were investigated.

First, we mapped every case through states: exposed, alerted, reviewed, outcome and label maturity, storing the alert propensity and the reason it was flagged. Unreviewed cases were labelled unknown, not negative. Second, we reserved a small exploration budget, as an example about 3% of review capacity, for random and risk-stratified audits of unflagged cases, which let us estimate missed events. We budgeted expert adjudication for ambiguous cases and tracked reviewer agreement and turnaround.

Third, retraining and evaluation were governed for selection bias, using propensity weights from the audit sample and handling delayed labels and policy changes explicitly. Exploration had safety constraints, so high-risk cases were never deprioritised for the sake of learning. As an example outcome, audits surfaced a fraud pattern the model had never flagged, and our recall estimates became defensible. The trade-off is spending review time on mostly clean cases, which I justified as the price of knowing our recall.

**Follow-up probe:** Why can improving precision on reviewed alerts make the detector's unseen recall impossible to estimate?

**Follow-up answer:** Reviewing only flagged cases means misses among unflagged cases are never labelled. Tightening the threshold raises precision but shrinks what you observe, and with no random audit of unflagged cases there's no estimate of total events, so recall has no denominator and can't be estimated.

**Revision links:** [Anomaly detection and rare-event modeling]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }})

### DSTL-B9-13 — Decide whether an operational problem needs point anomalies, change-point detection, or forecasting residuals.

**Round:** Machine learning · **Depth:** Advanced

**Strong answer signals**

- Match the signal to the action: isolated deviations, persistent regime shifts, or deviations from expected seasonal/contextual behavior; define event aggregation and reset semantics.
- Compare simple baselines under representative late/missing data using event recall, false alarms, detection delay and operational duration rather than sample accuracy alone.
- Make ownership and response playbooks type-specific so a sustained shift does not generate endless duplicate point alerts.

**Model answer**

I'd choose by the action we'll take: isolated spikes call for point anomalies, persistent shifts call for change-point detection, and deviations from expected seasonal or contextual behaviour call for forecasting residuals.

For example, a single failed batch job is a point anomaly; a provider's success rate stepping down 2% and staying there is a regime shift; a Monday traffic dip that's only abnormal given seasonality needs a forecast residual. I'd define event aggregation and reset semantics up front, so consecutive anomalous points become one event that closes when the signal recovers.

Then I'd compare simple baselines for each type, such as rolling robust z-scores, CUSUM, and a seasonal forecast with residual bands, on representative data that includes late and missing points. The metrics are event-level recall, false alarms per week, detection delay and how long alerts stay open, not per-sample accuracy. Finally, ownership and playbooks should be type-specific: a sustained shift should open one incident with an owner, not page someone every five minutes with duplicate point alerts. To verify, I'd replay labelled past incidents through each detector.

**Follow-up probe:** When could a forecasting residual detector hide a real regime change by adapting too quickly?

**Follow-up answer:** If the forecaster updates its level quickly, through a short training window or fast exponential smoothing, it absorbs a step change into its baseline within a few points, so residuals shrink and the new regime looks normal. Pairing it with a change-point test on residuals, or freezing updates during suspected shifts, prevents that.

**Revision links:** [Anomaly detection and rare-event modeling]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }})

### DSTL-B9-14 — Approve thresholds for multiple regions with different prevalence and investigation capacity.

**Round:** Machine learning · **Depth:** Leadership

**Strong answer signals**

- Make costs, capacity, SLA, group/region policy and minimum safety constraints explicit; separate score model, calibration and decision threshold ownership.
- Use out-of-time event-level PR, recall-at-capacity, delay, calibration and uncertainty with minimum-support rules rather than equalizing a metric automatically.
- Stage and monitor alert volume/yield and missed-event audits, record accountable trade-offs, and re-review when prevalence, score scale, capacity or policy changes.

**Model answer**

I'd approve region-specific thresholds only when they follow from explicit costs, capacity and policy, with separate owners for the score model, calibration and the decision threshold. In a previous role, a team I led did this for fraud-review operations across four regions.

We first wrote down each region's costs, investigation capacity, review SLA, regional policy and minimum safety constraints, such as a recall floor for severe events everywhere. Separate ownership meant threshold changes couldn't silently change modeling, or the reverse.

Then evidence: out-of-time, event-level precision-recall curves, recall at each region's capacity, detection delay, calibration with uncertainty intervals, and a minimum-support rule, as an example at least 50 confirmed events before trusting a regional threshold, otherwise falling back to a pooled one. We didn't automatically equalise any metric. We staged the rollout, monitored alert volume, yield and missed-event audits, recorded the accountable trade-offs, and set re-review triggers for changes in prevalence, score scale, capacity or policy. As an example outcome, confirmed catches rose about 10% with no extra headcount. The risk is differences that encode unfair policy, which is why the safety floor and documented rationale mattered.

**Follow-up probe:** When are region-specific thresholds appropriate, and when could they encode an unacceptable policy difference?

**Follow-up answer:** They're appropriate when differences reflect legitimate factors such as prevalence, capacity or cost, and every region still meets the safety floor. They become unacceptable when one population gets much weaker protection or heavier burden without justification, especially if region proxies for a protected group; that needs documented legal and policy review.

**Revision links:** [Anomaly detection and rare-event modeling]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }})

### DSTL-B9-15 — Lead an incident where alerts triple after a new data source is onboarded.

**Round:** Incident response · **Depth:** Leadership

**Strong answer signals**

- Contain alert routing and inspect schema, units, timing, missingness, entity mix, baseline contamination, score/calibrator/threshold and deduplication changes with preserved evidence.
- Quantify affected operations and true yield from sampled review, compare a shadow baseline, and separate genuine risk increase from data or policy failure.
- Roll back or quarantine the source, manage the queue and stakeholder communication, then add source acceptance, volume/yield and replay gates before re-entry.

**Model answer**

I'd contain first, then establish whether this is real risk or a data failure. In a previous role, a team I led saw alerts triple the day a new vendor feed went live.

Containment meant routing new-source alerts to a holding queue rather than investigators, while preserving raw inputs, scores and configs. Then we checked the usual failure points: schema, units, timestamps and time zones, missingness, entity mix, whether the new data contaminated baselines, and whether the score, calibrator, threshold or deduplication logic had changed.

Next we quantified impact: affected operations, queue size, and true yield from a sampled review, compared with a shadow run of the previous pipeline. As an example, sampled yield fell from 30% to 6%, pointing to a data failure rather than more genuine events, and the cause was amounts sent in cents instead of currency units. We quarantined the source, worked the backlog with stakeholders kept informed, and fixed the conversion. Before re-entry we added source acceptance tests, volume and yield alarms, and a replay gate on historical data. The trade-off was a few days' delay in using the new source, which was acceptable.

**Follow-up probe:** What sample would you review first to distinguish real new events from a unit-conversion error?

**Follow-up answer:** I'd first review new-source alerts for entities that also appear in existing sources, comparing the triggering values against their own history. If values sit at round multiples like 100 or 1,000 and reviewers find nothing wrong, it's a unit error; real new events look varied and are confirmable.

**Revision links:** [Anomaly detection and rare-event modeling]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }})

## Explainability, fairness, uncertainty, and model governance

### DSTL-B9-16 — Select explanation methods for developers, validators, operators, and affected users.

**Round:** Responsible AI and governance · **Depth:** Leadership

**Strong answer signals**

- Start with each audience's question and decision, then choose global behavior, local attribution, counterfactual/reason-code or debugging evidence with explicit non-causal limits.
- Require fidelity, stability, sensitivity, correlation and privacy tests plus plain-language review; compare post-hoc methods with intrinsically interpretable alternatives where impact is high.
- Define who may see what, version the explanation context, and provide human review/appeal rather than presenting an attribution as a complete justification.

**Model answer**

I'd pick explanation methods per audience, starting from the question each one needs answered and the decision they make. In a previous role, a team I led set this up for a lending model.

Developers need debugging evidence, such as global importance, partial dependence and local attributions like SHAP, to find leakage or bugs. Validators need global behaviour, stability and documented limits. Operators need case-level reason codes they can act on. Affected users need plain-language reasons and actionable counterfactuals, like "reducing utilisation below 30% would change the outcome". Every artifact stated that attributions describe the model, not causes in the world.

We required fidelity, stability and sensitivity tests, checks for correlated features that make attributions unreliable, privacy review so explanations didn't leak other people's data, and plain-language review for user text. For high-impact decisions we compared post-hoc methods with an intrinsically interpretable model; as an example, a monotonic boosted model lost only 0.5 AUC points and was chosen. We defined who may see what, versioned explanations with the model, and kept human review and appeal, so an attribution was never presented as the complete justification.

**Follow-up probe:** Why can one explanation artifact be inappropriate for both a model developer and an affected applicant?

**Follow-up answer:** A developer needs detailed attributions, interactions and internals to debug, which would confuse an applicant, could read as a false justification, and might leak data. An applicant needs a few faithful, plain-language reasons and actionable steps, which is far too coarse for debugging. Different questions need different fidelity, detail and access controls.

**Revision links:** [Explainability, fairness, uncertainty, and model governance]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }})

### DSTL-B9-17 — Choose fairness metrics for a capacity-constrained review system.

**Round:** Responsible AI and governance · **Depth:** Leadership

**Strong answer signals**

- Identify affected people, harms, eligibility and intervention; map errors, selection and delay to the decision rather than selecting a familiar parity metric first.
- Compare selection, error, calibration and utility by meaningful groups/intersections with denominators and uncertainty, acknowledging incompatible goals under differing base rates.
- Make a documented policy trade-off with legal/domain review, capacity and safety constraints, then monitor outcomes, overrides and appeals instead of optimizing a dashboard gap alone.

**Model answer**

I'd choose fairness metrics from the harms and the decision, not start from a familiar parity metric. In a previous role, a team I led did this for a benefits-review system with fixed caseworker capacity.

First we identified who's affected, which harms matter, the eligibility rules and the intervention. Here the harms were eligible people being delayed or missed, and ineligible people facing unnecessary scrutiny, so we mapped errors, selection and delay onto those harms.

Then we compared selection rates, miss rates among eligible people, calibration and utility across meaningful groups and intersections, always with denominators and confidence intervals, because small groups produce noisy gaps. We acknowledged that with differing base rates you can't equalise calibration and error rates simultaneously. As an example, matching selection rates would have cut recall for one higher-need group by about 8 points. So we made a documented policy trade-off with legal and domain review, prioritising similar miss rates among eligible people within capacity and safety constraints. Afterwards we monitored real outcomes, overrides and appeals rather than optimizing a dashboard gap. The main risk is unstable estimates for small intersections, so we set minimum-support rules.

**Follow-up probe:** Why might equal selection rates be harmful when need or eligibility differs across groups?

**Follow-up answer:** If one group has more genuine need or eligibility, equal selection rates force you to under-select it, missing eligible people, or over-select low-need people elsewhere, wasting capacity. The result can look fair on a dashboard while producing unequal miss rates, which is often the harm that matters most.

**Revision links:** [Explainability, fairness, uncertainty, and model governance]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }})

### DSTL-B9-18 — Govern calibration, uncertainty, conformal prediction, and abstention for a high-impact model.

**Round:** Responsible AI and governance · **Depth:** Leadership

**Strong answer signals**

- Define which uncertainty affects which action, separate epistemic/data/operational uncertainty, and require calibrated probabilities or intervals on deployment-like data.
- Validate reliability, Brier/log loss, coverage/set size and selective risk by time and relevant groups; state exchangeability and other assumptions without turning marginal coverage into individual certainty.
- Align abstention with review capacity, user communication and fallback, and trigger revalidation on population, label, threshold or model changes.

**Model answer**

I'd govern uncertainty by tying each kind to the action it changes and validating it on deployment-like data. In a previous role, a team I led did this for a clinical triage model.

First we defined which uncertainty affects which action: calibrated probabilities drove prioritisation, prediction sets decided whether a case could be auto-routed, and abstention sent cases to clinicians. We separated epistemic uncertainty from limited data or novel inputs, irreducible noise in the data, and operational uncertainty such as missing fields.

Validation centred on two checks: selective risk at each abstention rate, which showed what error we avoided for each point of deferral, and conformal coverage and set size split by time period and relevant groups, with reliability diagrams and Brier score covering calibration. We stated assumptions plainly: split conformal gives marginal coverage under exchangeability, say 90% on average, not 90% for each individual or subgroup, and drift can break it. Abstention rates were sized to review capacity, with clear user-facing wording and a fallback when the queue overflowed. Revalidation triggered on population, label, threshold or model changes. As an example outcome, coverage stayed within two points of target for a year. The risk is coverage silently degrading under drift, so we monitored it continuously.

**Follow-up probe:** What business harm occurs if abstention grows during drift but human review capacity stays fixed?

**Follow-up answer:** Abstained cases pile up in a fixed queue, so delays grow, SLAs are missed and reviewers rush or rubber-stamp. Teams then loosen thresholds to clear the backlog, quietly auto-deciding uncertain cases exactly when the model is least reliable, which raises errors and harm while dashboards still look fine.

**Revision links:** [Explainability, fairness, uncertainty, and model governance]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }})

### DSTL-B9-19 — Establish a lifecycle model-assurance and release process across teams.

**Round:** Responsible AI and governance · **Depth:** Leadership

**Strong answer signals**

- Create a risk-tiered evidence chain linking intended use, data/model/runtime identity, performance/slices, explanation limits, uncertainty, fairness harms, security/privacy and accountable approvals.
- Define machine-verifiable artifacts and human decisions, independent review for high impact, exception ownership, monitoring/appeal/rollback and re-review triggers.
- Measure control effectiveness through prevented escapes, evidence freshness, time to decision and incident/appeal outcomes rather than document completion alone.

**Model answer**

I'd build a risk-tiered evidence chain that follows each model from intended use to retirement, automating checks where possible and reserving human judgement for what matters. In a previous role, a team I led rolled this out across about ten modeling teams.

Tiering was decided by impact: whether a model makes or materially shapes decisions about people, money or safety, and how reversible those decisions are. For high-tier models, three pieces of evidence blocked release: slice performance against agreed thresholds on affected groups, an independent review of the validation, and a tested monitoring and rollback plan with a named owner. Low-risk models went through mostly machine-verifiable artifacts: lineage hashes, test results and metric thresholds checked in CI. Exceptions had owners and expiry dates, and every model had monitoring, an appeal path, rollback and re-review triggers.

We measured whether the controls worked rather than whether documents existed: escapes prevented before production, freshness of evidence, time to decision, and incident and appeal outcomes. As an example outcome, median approval time for low-risk models dropped from three weeks to four days, while review caught two high-impact issues before release. The main risk is a box-ticking culture, so we audited a sample of approvals each quarter for real evidence quality.

**Follow-up probe:** Which change types should automatically invalidate an earlier approval?

**Follow-up answer:** Changes in intended use or affected population, training data or label definitions, features or architecture, decision thresholds or policy, and runtime or dependency changes that alter outputs should invalidate approval automatically. So should stale or breached evidence, such as monitored drift, calibration or fairness metrics moving outside agreed limits.

**Revision links:** [Explainability, fairness, uncertainty, and model governance]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }})

### DSTL-B9-20 — Respond when a fairness mitigation improves parity but worsens calibration and business utility.

**Round:** Responsible AI and governance · **Depth:** Leadership

**Strong answer signals**

- Pause broad rollout, verify data, denominators, confidence intervals and affected-user outcomes, and restate the harm and decision constraints rather than treating parity as the only objective.
- Compare alternatives such as data/label repair, model or threshold changes, process redesign and human review across error, calibration, utility, capacity and group impacts.
- Make and record an accountable cross-functional decision with residual risks, staged monitoring and appeal/rollback; do not hide the trade-off behind one aggregate score.

**Model answer**

I'd pause broad rollout and reframe this as a harm-reduction decision rather than parity versus accuracy. In a previous role, a team I led faced this when a reweighting mitigation halved a selection-rate gap but worsened calibration and cut utility.

First we verified the result: data, denominators, confidence intervals, and what actually happened to affected users. Was the gap closing because eligible people in the disadvantaged group were selected more, or because others were selected less? Then we restated the harm and the decision constraints, since parity wasn't the only objective.

Next we compared alternatives: data and label repair, model changes, threshold changes where lawful, process redesign and added human review, scoring each on error rates, calibration, utility, capacity and group impact. As an example, fixing a label bias in historical outcomes recovered most of the calibration loss and closed about 60% of the gap. We then made and recorded an accountable decision with legal, product and operations, documenting residual risks, a staged rollout, monitoring, and appeal and rollback paths. The key principle was never hiding the trade-off behind one aggregate score.

**Follow-up probe:** When would preserving calibration be more important than closing a selection-rate gap?

**Follow-up answer:** When scores are used directly as probabilities, for pricing, resource allocation or telling people their risk, miscalibration by group means systematically wrong decisions for that group. And if the selection gap reflects genuine differences in need or eligibility, closing it could harm the very people the policy is meant to protect.

**Revision links:** [Explainability, fairness, uncertainty, and model governance]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }})

## Completion evidence

- You can answer at least 16 of 20 questions in each batch without reading the signals first.
- Every answer includes one relevant metric, constraint, failure mode, or project example.
- You can compress an applied answer from two minutes to 45 seconds without losing the decision.
- You have recorded weak areas against the stable question IDs for later re-testing.

## Batch 10 · Fundamentals and hands-on practice

### DSTL-B10-01 — Write a SQL query that deduplicates `events(event_id, user_id, event_name, event_ts, ingested_at)`, where pipeline retries loaded some events more than once, keeping only the most recently ingested copy of each `event_id`.

**Round:** SQL · **Depth:** Foundation

**Strong answer signals**

- Uses ROW_NUMBER() partitioned by event_id, ordered by ingested_at descending, and keeps only rn = 1.
- States the output grain explicitly and adds a deterministic tie-breaker when ingested_at values can tie.
- Verifies output rows equal COUNT(DISTINCT event_id) and explains why DISTINCT or GROUP BY with MAX is weaker.

**Model answer**

I'd use a window function: number the copies of each `event_id` from newest ingestion to oldest and keep the first.

```sql
WITH ranked AS (
  SELECT e.*,
         ROW_NUMBER() OVER (PARTITION BY event_id
                            ORDER BY ingested_at DESC) AS rn
  FROM events e
)
SELECT event_id, user_id, event_name, event_ts, ingested_at
FROM ranked
WHERE rn = 1;
```

The point is to be explicit about grain: after this the table is one row per `event_id`. `SELECT DISTINCT` only works if the copies are identical in every column, and `GROUP BY event_id` with `MAX()` on each column can stitch values from different copies into a row that never existed. If two copies can share the same `ingested_at`, I'd add a load-batch id as a second sort key so reruns give the same answer.

To verify, I check that the output row count equals `COUNT(DISTINCT event_id)` on the raw table, and I track duplicates removed per day; a spike, say from 0.1% to 5% of rows, usually means a retry bug worth fixing upstream. Cost is a sort within each partition, so on large tables I'd dedupe incrementally by day.

**Follow-up probe:** What changes if the same real event can arrive with two different event_ids from client retries?

**Follow-up answer:** Then `event_id` isn't a real key. I'd ask engineering for a client-generated idempotency key, and meanwhile build a natural key from user, event name and a short time window, measuring how many rows it merges, because genuine repeat clicks can look identical.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### DSTL-B10-02 — Given `users(user_id, signup_week)` and `activity(user_id, activity_week)`, with weeks stored as integers since launch, write a SQL query that returns a weekly cohort retention table: cohort, weeks since signup, retained users, and percent retained.

**Round:** SQL · **Depth:** Applied

**Strong answer signals**

- Counts distinct active users per cohort and week offset, so repeated activity in a week cannot inflate retention.
- Computes the offset as activity_week minus signup_week, excludes pre-signup activity, and divides by the original cohort size.
- Handles edge cases: missing rows for zero-retention weeks and immature recent cohorts whose later weeks have not happened yet.

**Model answer**

I'd build it in two steps: cohort sizes from `users`, then distinct active users per cohort and week offset, and divide one by the other.

```sql
WITH sizes AS (SELECT signup_week, COUNT(*) AS n FROM users GROUP BY signup_week),
active AS (
  SELECT DISTINCT u.user_id, u.signup_week, a.activity_week - u.signup_week AS week_n
  FROM users u JOIN activity a ON a.user_id = u.user_id
  WHERE a.activity_week >= u.signup_week)
SELECT a.signup_week, a.week_n, COUNT(*) AS retained,
       ROUND(100.0 * COUNT(*) / s.n, 1) AS pct_retained
FROM active a JOIN sizes s ON s.signup_week = a.signup_week
GROUP BY a.signup_week, a.week_n, s.n
ORDER BY a.signup_week, a.week_n;
```

The `DISTINCT` matters because a user active three times in a week should count once; without it, retention can exceed 100%. The denominator is always the original cohort size, so a cell reads as the share of that week's signups still active n weeks later, not week-over-week survival. I also drop activity before signup, which usually points to a bad key or a reused account.

For example, in a test cohort of three users where one returns in week 1, the query shows 33.3%. Two edge cases: a week where nobody returns has no row, so for charts I'd cross-join cohorts with a series of offsets and left-join; and the newest cohorts haven't reached week 8 yet, so I'd blank those cells rather than show a misleading zero. It's one join plus a distinct, so roughly linear in activity rows.

**Follow-up probe:** How would you change this to rolling retention, meaning active in week n or any later week?

**Follow-up answer:** I'd compute each user's maximum week offset, then for each n count users whose maximum is at least n. The curve never increases, which reads nicely, but it revises history as users return and flatters engagement, so I'd label it clearly.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### DSTL-B10-03 — Write a SQL query on `events(user_id, event_name, event_ts)` that counts users reaching each step of a view → add_to_cart → purchase funnel, where each step must happen after the previous one.

**Round:** SQL · **Depth:** Foundation

**Strong answer signals**

- Works at user grain, taking each user's first timestamp per step with conditional aggregation in one pass.
- Enforces step order so a purchase without an earlier cart is excluded, then computes step and end-to-end conversion.
- Names limits: first-touch timestamps can miss later valid sequences, and conversion windows and bot filtering need defining.

**Model answer**

I'd collapse events to one row per user with the first time they hit each step, then count users whose steps happen in order.

```sql
WITH firsts AS (
  SELECT user_id,
    MIN(CASE WHEN event_name = 'view' THEN event_ts END) AS v,
    MIN(CASE WHEN event_name = 'add_to_cart' THEN event_ts END) AS c,
    MIN(CASE WHEN event_name = 'purchase' THEN event_ts END) AS p
  FROM events GROUP BY user_id
)
SELECT COUNT(v) AS viewed,
       SUM(CASE WHEN c >= v THEN 1 ELSE 0 END) AS carted,
       SUM(CASE WHEN c >= v AND p >= c THEN 1 ELSE 0 END) AS purchased
FROM firsts;
```

Comparisons with NULL aren't true, so users missing a step drop out automatically. Step conversion is then carted over viewed and purchased over carted; for example, 1,000 viewers, 300 carts and 90 purchases give 30% at each step and 9% end to end.

The limitation I'd call out is that first timestamps are a simplification: a user whose first cart came before their first view, but who later viewed and carted again, is excluded. If that matters, I'd find the first cart after the first view with a join or window function. I'd also add a conversion window and filter bot traffic first. It's a single group-by pass over events.

**Follow-up probe:** How would you add a 7-day conversion window, and should this funnel be per user or per session?

**Follow-up answer:** In PostgreSQL I'd add `p <= v + INTERVAL '7 days'`; date arithmetic differs by engine. Per-user funnels suit considered purchases, per-session funnels suit single-visit UX changes. They can move in opposite directions, so I'd pick the one matching the decision and say which it is.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### DSTL-B10-04 — A junior's query joins `users` to both `orders(order_id, user_id, amount)` and `sessions(session_id, user_id)`, then reports `SUM(amount)` and `COUNT(session_id)` per user. Revenue looks too high. Find the bug and rewrite it.

**Round:** SQL · **Depth:** Applied

**Strong answer signals**

- Identifies join fan-out: each order row repeats once per session of that user, multiplying revenue and session counts.
- Fixes by aggregating each child table to user grain before joining, with COALESCE for users lacking orders or sessions.
- Adds a reconciliation check against the orders table total and coaches the grain habit rather than silently patching.

**Model answer**

The bug is a fan-out: joining two one-to-many tables to `users` pairs every order with every session, so each amount is summed once per session. For example, a user with orders of 100 and 50 and three sessions shows revenue 450 instead of 150, and 6 sessions instead of 3.

The fix is to aggregate each child table to user grain first, then join one-to-one:

```sql
WITH o AS (SELECT user_id, SUM(amount) AS revenue
           FROM orders GROUP BY user_id),
     s AS (SELECT user_id, COUNT(*) AS sessions
           FROM sessions GROUP BY user_id)
SELECT u.user_id,
       COALESCE(o.revenue, 0)  AS revenue,
       COALESCE(s.sessions, 0) AS sessions
FROM users u
LEFT JOIN o ON o.user_id = u.user_id
LEFT JOIN s ON s.user_id = u.user_id;
```

In the review I'd walk the junior through that toy example rather than just push the fix, because the habit I want is stating the grain of every CTE and checking that each join preserves it. `COUNT(DISTINCT session_id)` would patch the session count, but there's no equivalent for the sum, since two orders can legitimately share an amount. To verify, the output's total revenue must equal `SUM(amount)` in `orders` exactly. Cost is two group-bys and two hash joins, linear in table sizes.

**Follow-up probe:** How would you catch this class of bug automatically in a shared SQL or dbt codebase?

**Follow-up answer:** I'd declare each model's grain and add uniqueness tests on it, plus reconciliation tests comparing totals to the source table. Running those in CI catches most fan-outs before a dashboard does.

**Revision links:** [SQL]({{ '/interview-prep/cheat-sheets/sql/' | relative_url }})

### DSTL-B10-05 — Write a pandas function that takes `orders(user_id, order_ts, amount)` and returns one row per user with first and last order time, order count, total revenue, and days between first and last order.

**Round:** Coding · **Depth:** Foundation

**Strong answer signals**

- Uses one groupby with named aggregation rather than loops or several separate merges.
- Parses timestamps before aggregating and derives days from the datetime difference, not from strings.
- Covers edge cases: missing amounts, single-order users giving zero days, empty input, and time zones.

**Model answer**

I'd parse the timestamps, then do one `groupby` with named aggregation so the output is one row per user with readable column names.

```python
import pandas as pd

def customer_summary(orders: pd.DataFrame) -> pd.DataFrame:
    orders = orders.assign(order_ts=pd.to_datetime(orders["order_ts"]))
    out = orders.groupby("user_id").agg(
        first_order=("order_ts", "min"),
        last_order=("order_ts", "max"),
        n_orders=("order_ts", "size"),
        revenue=("amount", "sum"),
    )
    out["active_days"] = (out["last_order"] - out["first_order"]).dt.days
    return out.reset_index()
```

On a small test, a user with orders on 1 and 11 January gets `active_days` of 10, a single-order user gets 0, and an empty frame returns an empty result with the right columns. A few deliberate choices: `size` counts rows even when `amount` is missing, while `sum` skips missing amounts, which I'd flag rather than hide; `.dt.days` floors partial days; and `assign` avoids mutating the caller's frame. If timestamps come in mixed time zones, I'd convert to UTC first. It's a hash group-by, so roughly linear in the number of orders.

**Follow-up probe:** How would you add each user's average number of days between consecutive orders?

**Follow-up answer:** Sort by user and time, take `groupby('user_id')['order_ts'].diff()`, convert to days and average per user. Single-order users get NaN, which I'd keep rather than fill with zero, because zero would mean instant repeat purchases.

**Revision links:** [Python]({{ '/interview-prep/cheat-sheets/python/' | relative_url }})

### DSTL-B10-06 — Review this junior's pandas code for campaign click-through rate: `df['ctr'] = df.clicks / df.impressions; df.groupby('campaign').ctr.mean()`. What is wrong, and how would you fix it?

**Round:** Coding · **Depth:** Applied

**Strong answer signals**

- Spots mean of ratios: small rows weigh as much as large ones; campaign CTR should be total clicks over total impressions.
- Catches division by zero producing inf or NaN, which distorts the mean or silently drops rows.
- Rewrites with grouped sums and safe division, and tests on a small example with a known answer.

**Model answer**

There are two bugs, and the bigger one is statistical: it averages per-row ratios, so a row with 1 click on 2 impressions counts as much as a row with 90 clicks on 1,000. Campaign CTR should be total clicks over total impressions.

In my test, campaign A has rows of 1/2 and 90/1,000: the junior's code reports 29.5%, while the pooled CTR is 91/1,002, about 9.1%. The second bug is division by zero: a row with 0 impressions gives `inf` or NaN, and one `inf` makes the campaign's mean `inf`. My rewrite aggregates first and divides safely:

```python
import numpy as np
import pandas as pd

def campaign_ctr(df: pd.DataFrame) -> pd.DataFrame:
    agg = df.groupby("campaign")[["clicks", "impressions"]].sum()
    agg["ctr"] = agg["clicks"] / agg["impressions"].replace(0, np.nan)
    return agg.reset_index()
```

A campaign with no impressions gets NaN, which I'd rather surface than fill with zero. In the review I'd explain ratio of sums versus mean of ratios with the toy numbers, because it applies to conversion rate, order value and most rate metrics they'll build. The mean of ratios is only right when the question is about the typical row, such as average daily CTR, and then the column name should say so.

**Follow-up probe:** When would you report a per-user average of a rate instead of the pooled rate?

**Follow-up answer:** When the question is about the typical user rather than total traffic, because heavy users dominate the pooled rate. In user-randomised tests, if I keep the pooled rate I estimate its variance with the delta method or a bootstrap, since impressions within a user are correlated.

**Revision links:** [Python]({{ '/interview-prep/cheat-sheets/python/' | relative_url }})

### DSTL-B10-07 — Write a Python function that takes one user's sorted event timestamps and returns session numbers, starting a new session whenever the gap since the previous event exceeds 30 minutes.

**Round:** Coding · **Depth:** Foundation

**Strong answer signals**

- Makes a single linear pass, comparing each timestamp with the previous one and incrementing a counter when the gap exceeds the threshold.
- Handles empty input, a single event, and a gap exactly equal to the threshold, stating the chosen boundary rule.
- Tests on hand-built inputs and mentions the vectorised pandas version using diff and cumsum per user.

**Model answer**

I'd walk through the timestamps once, compare each with the previous one, and bump a session counter when the gap is longer than 30 minutes.

```python
from datetime import datetime

def sessionize(ts: list[datetime], gap_minutes: int = 30) -> list[int]:
    ids, current = [], 0
    for i, t in enumerate(ts):
        if i > 0 and (t - ts[i - 1]).total_seconds() > gap_minutes * 60:
            current += 1
        ids.append(current)
    return ids
```

Testing it, events at 10:00, 10:20, 10:51 and 11:21 give `[0, 0, 1, 1]`: 10:20 to 10:51 is a 31-minute gap, while 10:51 to 11:21 is exactly 30, which I treat as the same session, a boundary I'd confirm with whoever owns the metric. An empty list returns `[]` and one event returns `[0]`. It's O(n) and assumes sorted input, so I'd sort or assert that. At scale I wouldn't loop in Python; on a frame sorted by user and time it's `df.groupby('user_id')['ts'].diff().gt(pd.Timedelta('30min')).groupby(df['user_id']).cumsum()`.

**Follow-up probe:** How would you sessionize events in SQL instead?

**Follow-up answer:** Use `LAG(event_ts) OVER (PARTITION BY user_id ORDER BY event_ts)` to get the previous timestamp, flag a new session when the gap exceeds 30 minutes, then take a running `SUM` of that flag over the same window to number sessions.

**Revision links:** [Python]({{ '/interview-prep/cheat-sheets/python/' | relative_url }})

### DSTL-B10-08 — Compute the sample size per arm needed to detect a lift in checkout conversion from 10% to 11%, with a two-sided α of 0.05 and 80% power.

**Round:** Experimentation · **Depth:** Foundation

**Strong answer signals**

- Uses n = (z₀.₉₇₅ + z₀.₈₀)² × [p₁(1−p₁) + p₂(1−p₂)] / (p₂ − p₁)², with z values 1.96 and 0.84.
- Gets about 14,750 users per arm, roughly 29,500 total, and converts it into run time using daily traffic.
- Explains that n scales with 1/effect², so halving the effect quadruples n, and the effect should be business-meaningful.

**Model answer**

I need about 14,750 users per arm, so roughly 29,500 in total.

The arithmetic: for a two-sided 5% test z is 1.96, and for 80% power z is 0.84, so (1.96 + 0.84)² ≈ 7.85. The variance term is 0.10 × 0.90 + 0.11 × 0.89 = 0.09 + 0.0979 = 0.1879. The effect is 0.01, which squared is 0.0001. So n = 7.85 × 0.1879 / 0.0001 ≈ 14,748, rounded up to about 14,750 per arm.

Then I turn it into calendar time: with, say, 4,000 eligible checkout users a day, that's about 7.4 days, so I'd run two full weeks to cover weekly patterns. The main sensitivity is the effect size, because n scales with 1/d², so a 0.5-point lift needs roughly four times as many users. I'd ask the business what lift is worth shipping rather than picking whatever effect fits our traffic.

**Follow-up probe:** How would the calculation change if you randomised by store rather than by user?

**Follow-up answer:** I'd multiply n by the design effect, 1 + (m − 1) × ICC, where m is users per store. With 200 users per store and an ICC of just 0.01, that's 2.99, nearly tripling the sample, and the number of stores becomes the real constraint.

**Revision links:** [Experimentation and causal inference]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }})

### DSTL-B10-09 — In a survey, 400 of 2,000 users said they would pay for a premium tier. Compute a 95% confidence interval for the true proportion by hand and interpret it.

**Round:** Statistics · **Depth:** Foundation

**Strong answer signals**

- Computes p̂ = 0.20, SE = √(0.2 × 0.8 / 2000) ≈ 0.0089, and margin ≈ 1.96 × 0.0089 ≈ 0.0175.
- Reports about 18.2% to 21.8% and interprets it as a procedure covering the true rate 95% of the time.
- Notes the normal approximation holds here, and that self-selection and stated intent matter more than sampling error.

**Model answer**

The 95% interval is about 18.2% to 21.8%.

Working it through: p̂ = 400 / 2,000 = 0.20. The standard error is √(0.20 × 0.80 / 2,000) = √0.00008 ≈ 0.0089. The margin is 1.96 × 0.0089 ≈ 0.0175, so the interval is 0.20 ± 0.0175. The normal approximation is fine because we have 400 yeses and 1,600 noes, both far above 10; with small counts or rates near zero I'd use a Wilson interval.

For a stakeholder: if we repeated this survey many times, intervals built this way would contain the true rate 95% of the time, so plausible values are roughly 18% to 22%. The bigger risk isn't the ±1.8 points, though. Respondents self-select and 'would pay' overstates real purchasing, so I'd treat 20% as an upper bound and confirm with a pricing test.

**Follow-up probe:** How many respondents would you need to get the margin down to ±1 percentage point?

**Follow-up answer:** Using p = 0.2, n = 1.96² × 0.16 / 0.01² ≈ 6,147, about three times the current sample, because the margin shrinks with √n. With no prior estimate I'd plan conservatively with p = 0.5, which gives 9,604.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### DSTL-B10-10 — A fraud model catches 95% of fraudulent transactions and flags 2% of legitimate ones. If 0.5% of transactions are fraud, compute the probability that a flagged transaction is actually fraud.

**Round:** Statistics · **Depth:** Foundation

**Strong answer signals**

- Applies Bayes: 0.95 × 0.005 / (0.95 × 0.005 + 0.02 × 0.995) ≈ 0.193, about 19%.
- Explains with natural frequencies, e.g. per 100,000 transactions: 475 true flags versus 1,990 false flags.
- Draws the operational point: the low base rate means most flags are false, so review capacity and customer treatment must reflect that.

**Model answer**

It's only about 19%, so roughly four out of five flags are false alarms.

By Bayes' rule, P(fraud | flag) = 0.95 × 0.005 / (0.95 × 0.005 + 0.02 × 0.995). The numerator is 0.00475 and the false-alarm term is 0.0199, so it's 0.00475 / 0.02465 ≈ 0.193. Counts make it easier to explain: out of 100,000 transactions, 500 are fraud and the model catches 475; of the 99,500 legitimate ones, 2%, or 1,990, are flagged. So only 475 of 2,465 flags are real.

The lesson is that a low base rate swamps a good-sounding detection rate. Operationally, we shouldn't auto-decline on a flag; we'd route flags to review or step-up verification, staff for about 2,465 cases per 100,000 transactions, and set the threshold by comparing the cost of missed fraud with the cost of blocking good customers.

**Follow-up probe:** If fraud prevalence doubled to 1%, what would that probability become?

**Follow-up answer:** It rises to about 32%: 0.0095 / (0.0095 + 0.0198) ≈ 0.324. Same model, very different precision, which is why precision measured in one market or month doesn't transfer to another with a different base rate.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### DSTL-B10-11 — Variant B converts better than A on mobile (6% vs 5%) and on desktop (52% vs 50%), yet worse overall (15.2% vs 32%). Show with counts how this can happen and say which result you would trust.

**Round:** Statistics · **Depth:** Applied

**Strong answer signals**

- Shows the mix mechanism with counts: B received mostly low-converting mobile traffic, A mostly high-converting desktop traffic.
- Treats unequal mix in a randomised test as a red flag: checks sample-ratio mismatch by segment and looks for an assignment bug.
- Uses a stratified estimate if the imbalance is an artefact, but the pooled result if the variant caused it.

**Model answer**

This is Simpson's paradox. Say A had 400 mobile users with 20 conversions, 5%, and 600 desktop users with 300, 50%: 320 of 1,000, or 32%. B had 800 mobile users with 48 conversions, 6%, and 200 desktop with 104, 52%: 152 of 1,000, or 15.2%. B wins in each segment, but 80% of its traffic is mobile, which converts at a tenth of desktop's rate, so its pooled number is dragged down by mix.

Which result I trust depends on why the mix differs. In a randomised test, device mix should be nearly identical across arms, so 40/60 versus 80/20 is a red flag. I'd run a sample-ratio check per segment and look for a bug, such as B failing to load on some desktop browsers. If the variant itself drove desktop users away, the pooled number is the honest one.

If it's an assignment artefact, I'd report a stratified estimate on a common mix: with 60% mobile and 40% desktop, B is ahead by about 1.4 points. Then I'd fix assignment and rerun before shipping.

**Follow-up probe:** How would you decide whether device should be a stratification variable in future tests?

**Follow-up answer:** If device strongly predicts conversion, I'd stratify assignment on it or at least regression-adjust for it. That reduces variance without changing what we estimate, and per-segment sample-ratio checks then flag imbalance like this on day one.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### DSTL-B10-12 — Last quarter the team coached the 100 lowest-selling stores, and their sales rose 12% this quarter. A director credits the coaching. What would you check before agreeing?

**Round:** Statistics · **Depth:** Foundation

**Strong answer signals**

- Names regression to the mean: units selected for an unusually bad period tend to move back toward their average anyway.
- Asks for a comparison group, such as similar uncoached low performers, and estimates the effect as the difference in changes.
- Checks chain-wide seasonality and trend, and proposes randomising future coaching among eligible stores.

**Model answer**

I'd suspect regression to the mean first, because the stores were chosen precisely for having a bad quarter.

Sales are part persistent and part noise. A store with a bad quarter was partly unlucky, and luck doesn't repeat, so it tends to drift back toward its usual level with no coaching at all. The question isn't whether these stores improved, but whether they improved more than comparable stores that weren't coached. For example, if the next 100 lowest-selling stores, uncoached, rose 9%, the coaching effect is closer to 3 points than 12, and I'd want an interval on that gap. I'd also net out the chain-wide change to remove seasonality.

Going forward, I'd suggest coaching a random half of the bottom 200 stores. It costs nothing extra and gives a defensible answer, and the risk of skipping it is scaling a programme that does nothing.

**Follow-up probe:** How could you estimate the effect retrospectively if no comparison group was kept?

**Follow-up answer:** I'd compare stores just inside and just outside the bottom-100 cutoff, a regression-discontinuity design, or run difference-in-differences against stores matched on several prior quarters of sales. Both rely on stronger assumptions than randomisation, so I'd present a range, not a single number.

**Revision links:** [Probability and statistics]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }})

### DSTL-B10-13 — Model A has 2% training error and 15% validation error; model B has 14% training error and 15% validation error. Human-level error is about 5%. Diagnose each model and name two fixes for each.

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- Diagnoses A as high variance (13-point train–validation gap) and B as high bias (training error far above the 5% baseline).
- Variance fixes: regularisation, early stopping, simpler model, more data; bias fixes: better features, more capacity, less regularisation.
- Rules out data causes first, such as leakage or a validation set from a different distribution, and uses learning curves.

**Model answer**

Model A is overfitting, a variance problem, and model B is underfitting, a bias problem.

I read both against the 5% human-level baseline. A reaches 2% on training data, better than humans, but loses 13 points on validation, so it's memorising patterns that don't generalise. For A, I'd add regularisation or early stopping, use a simpler model such as shallower trees, or get more data. B sits at 14% even on training data, nine points worse than the baseline, so it can't represent the signal. For B, I'd add better features or interactions, use a more flexible model, or reduce regularisation.

Before tuning either, I'd rule out data explanations: a big gap can also come from a validation set drawn from a different period, and training error below human level can hint at leakage. A learning curve confirms the diagnosis: more data should shrink A's gap but won't help B.

**Follow-up probe:** What would a learning curve look like for each model?

**Follow-up answer:** For A, training error stays low while validation error starts high and keeps falling as data grows, narrowing the gap. For B, both curves flatten early at a similar high error, so more data barely helps and capacity or features must change.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### DSTL-B10-14 — Out of 10,000 transactions, 100 are fraud. At threshold 0.5 the model flags 250, of which 80 are fraud; at 0.8 it flags 100, of which 60 are fraud. Compute precision, recall and F1 at each, and choose.

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- At 0.5: precision 32%, recall 80%, F1 ≈ 0.46; at 0.8: precision 60%, recall 60%, F1 0.60.
- Chooses by the costs of missed fraud versus reviews and by review capacity, not by F1 alone.
- Notes accuracy is 98.1% and 99.2% while flagging nothing scores 99%, so accuracy is uninformative here.

**Model answer**

At 0.5, precision is 80 / 250 = 32% and recall is 80 / 100 = 80%, so F1 = 2 × 0.32 × 0.80 / 1.12 ≈ 0.46. At 0.8, precision and recall are both 60 / 100 = 60%, so F1 is 0.60.

F1 prefers 0.8, but I wouldn't decide on F1, because it treats a missed fraud and a false alarm as equally bad. Going from 0.8 down to 0.5 catches 20 more frauds at the cost of 150 more reviews. For example, if an average fraud costs 500 and a review costs 10, that's 10,000 saved for 1,500 spent, so 0.5 wins, provided the team can handle 250 reviews per 10,000 transactions.

Accuracy is 98.1% and 99.2%, while flagging nothing scores 99%, so accuracy is useless here. I'd confirm the choice on a later time period, since precision moves with the fraud rate.

**Follow-up probe:** How would you present this trade-off to an operations manager?

**Follow-up answer:** I'd show a table of thresholds against flags per day, frauds caught, frauds missed and the money each represents, not precision and recall. They pick the row that fits their staffing, and we agree to revisit it monthly as fraud patterns change.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### DSTL-B10-15 — Write scikit-learn code to cross-validate a churn classifier on `df`, which has several monthly rows per `customer_id`, features `f1` to `f3` and a binary target `churned`, and explain why plain shuffled KFold would give a misleading score.

**Round:** Machine learning · **Depth:** Applied

**Strong answer signals**

- Uses GroupKFold or StratifiedGroupKFold with customer_id as groups, so no customer appears in both training and test folds.
- Explains the leak: the model recognises customers rather than learning churn, inflating scores that won't hold for new customers.
- Considers time: if scoring future months, uses time-ordered splits, and asserts that folds are disjoint.

**Model answer**

I'd use `GroupKFold` with `customer_id` as the group, so all of a customer's rows land in the same fold.

```python
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.ensemble import RandomForestClassifier

X, y = df[["f1", "f2", "f3"]], df["churned"]
groups = df["customer_id"]
cv = GroupKFold(n_splits=5)
scores = cross_val_score(RandomForestClassifier(random_state=0), X, y,
                         groups=groups, cv=cv, scoring="roc_auc")
for tr, te in cv.split(X, y, groups):
    assert set(groups.iloc[tr]).isdisjoint(groups.iloc[te])
print(scores.mean(), scores.std())
```

With shuffled KFold, a customer's March row can sit in training while their April row is in the test fold. Their features and label barely change month to month, so the model scores well by recognising the customer, not by learning churn. I checked this on a synthetic set where features had no real link to churn: row-level KFold gave a random forest an AUC of about 0.88, while GroupKFold gave about 0.53, the honest answer. The assert proves no customer crosses folds, and with an imbalanced target I'd switch to `StratifiedGroupKFold`.

The remaining question is time. If the model will score future months, grouping isn't enough; I'd train on earlier months and test on later ones, because seasonality and product changes also leak through random splits. Cost is one fit per fold.

**Follow-up probe:** When would grouping by customer be the wrong choice?

**Follow-up answer:** When the model only ever scores existing customers whose history it has already seen, such as next-month churn for the current base. Then a time-based split that lets the same customers appear in earlier and later periods mimics deployment better. The split should match how predictions are used.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### DSTL-B10-16 — A junior reports 97% accuracy for a churn model where 3% of customers churn. What do you tell them, and which numbers would you ask for instead?

**Round:** Machine learning · **Depth:** Foundation

**Strong answer signals**

- Points out that predicting 'no churn' for everyone also scores 97%, so accuracy shows nothing about finding churners.
- Asks for the confusion matrix, precision and recall at the operating threshold, and PR-AUC or lift in the top-k.
- Ties the metric to the action, such as how many customers retention can contact, and coaches rather than dismisses.

**Model answer**

I'd tell them 97% is exactly what a model that predicts 'nobody churns' would get, so it doesn't yet show the model finds any churners.

I'd frame it as a quick check, not a telling-off, and ask for the confusion matrix at the threshold we'd actually use, with precision and recall for the churn class. For example, if the model flags 1,000 of 100,000 customers and 400 really churn, precision is 40% and recall is 400 of 3,000, about 13%. Since the retention team can only contact a fixed number of customers, the most useful view is precision or lift in the top-k: 40% against a 3% base rate is about 13 times better than random. To compare models without a threshold, I'd use PR-AUC.

Finally, I'd check calibration if the scores feed expected-value decisions, and agree a team metric standard so this doesn't recur.

**Follow-up probe:** Why can ROC-AUC look good while the model is still not useful to the retention team?

**Follow-up answer:** ROC-AUC uses the false-positive rate, whose denominator is the huge non-churner group, so thousands of false alarms barely move it. The retention team cares about precision among the few hundred customers they can contact, which ROC-AUC doesn't show.

**Revision links:** [Machine learning]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }})

### DSTL-B10-17 — Propose a north-star metric for a meal-kit subscription app, two guardrail metrics, and explain why you would not use revenue as the north star.

**Round:** Behavioral · **Depth:** Foundation

**Strong answer signals**

- Proposes a metric of delivered customer value that leads revenue, such as weekly subscribers who cook at least one kit.
- Adds guardrails such as cancellation or skip rate and contribution margin per box.
- Explains revenue lags and is easy to inflate with price or discounts, and validates that the north star predicts retention.

**Model answer**

I'd pick weekly active cooking subscribers: subscribers who received a box and marked at least one meal as cooked that week.

It captures the value customers get, not just a delivery, and it leads revenue: people who cook keep subscribing, while people whose kits go uneaten cancel. Revenue is a poor north star because it lags and is easy to inflate with price rises or discounts that attract quick churners. As guardrails, I'd use cancellation and skip rate, so we don't grow the metric by making pausing hard, and contribution margin per box, so we don't buy engagement with giveaways.

Before adopting it, I'd validate it historically: for example, if subscribers who cook in three of their first four weeks are twice as likely to still subscribe at six months, that supports it. The risk is that 'cooked' relies on in-app logging, so I'd check its coverage.

**Follow-up probe:** How would you know if teams start gaming the north-star metric?

**Follow-up answer:** I'd watch for the north star rising while six-month retention stays flat, and for measurement shifts such as a spike in one-tap 'cooked' confirmations after a prompt change. Guardrails moving the wrong way are the other early warning.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

### DSTL-B10-18 — A data scientist on your team has delivered two analyses late and with errors. How would you structure your next 1:1 with them?

**Round:** Behavioral · **Depth:** Applied

**Strong answer signals**

- Prepares specific, factual examples and asks for their view first, looking for causes such as scope, skills, workload or personal issues.
- Agrees concrete changes with dates, such as early scoping checkpoints, peer review and a checklist, and owns any part the lead played.
- Follows up on measurable outcomes, documents agreements, and escalates to a formal plan only if support does not help.

**Model answer**

I'd run it as a problem-solving conversation, not a verdict: specific facts, their view first, then a plan we both own.

In a previous role I had exactly this with a data scientist whose two analyses were late, one with a join that double-counted revenue. I opened by naming both examples factually and asking what had happened. It turned out three stakeholders were sending them requests directly, nobody reviewed their SQL, and they'd been reluctant to say they were stuck. Part of that was on me, because I hadn't protected their priorities.

We agreed three things with dates: all requests come through weekly planning, every analysis gets a 30-minute scoping check with me on day one and a peer review before release, and they use a short checklist covering grain, joins and reconciliation totals. I wrote it up afterwards. Their next six analyses shipped on time with no corrections, and they later ran our peer-review rota. Had nothing improved, I'd have moved to a formal plan, with clear evidence and no surprises.

**Follow-up probe:** What would you do if they told you the real issue was a personal situation?

**Follow-up answer:** I'd thank them, keep the details private, and focus on what helps: lighter or less time-critical work for a while, flexible hours, and pointing them to HR or employee-support options. I'd still agree what good looks like for now, so expectations stay clear and fair.

**Revision links:** [Project deep dive and mock interviews]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }})

### DSTL-B10-19 — Design a 90-minute live exercise for hiring mid-level data scientists. What would it test, and how would you score it consistently across interviewers?

**Round:** Behavioral · **Depth:** Applied

**Strong answer signals**

- Uses a realistic, job-relevant task, such as a messy dataset and a business question, covering SQL or pandas, statistics and communication.
- Defines a written rubric with anchored levels, calibrates interviewers on sample answers, and collects scores independently before the debrief.
- Considers fairness and validity: no trick questions, accommodations, and checking scores against later job performance.

**Model answer**

I'd build it around a small, realistic case, a messy dataset and a vague business question, scored against a fixed rubric.

For example, the candidate gets a 20,000-row orders and events extract with a planted duplicate-event problem and a question like 'did the new onboarding flow improve first-month retention?'. In 90 minutes they write some SQL or pandas, spot the data issue, choose a sensible comparison, and spend the last 15 minutes explaining the result and caveats to me playing a product manager. That tests what a mid-level hire does every week: data hygiene, statistical judgement and communication.

For consistency, the rubric has four dimensions scored 1 to 4 with anchored descriptions, such as '3 = finds the duplicates and quantifies their effect'. Interviewers calibrate on two recorded mock answers and submit scores before the debrief, so the loudest voice doesn't anchor everyone. It's open-book, with no trivia and with accommodations offered. The risk is measuring speed under pressure rather than skill, so after a year I'd check scores against performance reviews and adjust.

**Follow-up probe:** How would you stop the exercise from leaking or being gamed over time?

**Follow-up answer:** I'd keep three or four variants with different datasets and planted issues but the same rubric, rotate them, and refresh one every six months. Because the rubric rewards reasoning explained live, a candidate who has seen the dataset gains little.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})

### DSTL-B10-20 — You have 12 weeks of team capacity. Requests: lead scoring (value $150k/yr, 2 weeks, 80% success odds), churn model ($400k, 8 weeks, 50%), demand forecast ($600k, 20 weeks, 40%). Compute expected value and expected value per week for each, rank them, and decide.

**Round:** Behavioral · **Depth:** Applied

**Strong answer signals**

- Computes expected value and value per week: lead $120k ($60k/week), churn $200k ($25k/week), forecast $240k ($12k/week).
- Chooses lead scoring then churn (10 weeks) and does not start the unscoped 20-week forecast, using slack to de-risk it.
- Challenges the inputs with stakeholders, considers dependencies and cheaper baselines, and revisits the ranking as odds update.

**Model answer**

I'd do lead scoring first, then the churn model, and not start the forecast this quarter.

Expected value is value times success odds: lead scoring is $150k × 0.8 = $120k, churn is $400k × 0.5 = $200k, and the forecast is $600k × 0.4 = $240k. The forecast has the largest expected value but the worst return per week of effort: $12k a week, against $25k for churn and $60k for lead scoring. Lead scoring plus churn uses 10 of the 12 weeks for about $320k of expected value, while the forecast wouldn't even finish this quarter.

I wouldn't just publish the spreadsheet, though. These inputs are estimates, so I'd test them with the requesters, for instance whether the $400k churn value assumes a retention team that can actually act on the scores. I'd spend the spare two weeks de-risking the forecast, checking whether a simple seasonal baseline captures most of its value, which could shrink the project considerably. Then I'd revisit the ranking at mid-quarter as the odds become clearer.

**Follow-up probe:** A senior executive insists the forecast goes first. What do you do?

**Follow-up answer:** I'd show the same numbers and ask what I'm missing, since there may be a strategic dependency, such as a supplier contract, that isn't in the value estimate. If it really is the priority, I'd make the trade-off explicit, what slips and when, and get it agreed in writing.

**Revision links:** [AI technical leadership and product thinking]({{ '/interview-prep/cheat-sheets/ai-technical-leadership-product-thinking/' | relative_url }})
