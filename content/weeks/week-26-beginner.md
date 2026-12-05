---
layout: week
week: 26
phase: 7
status: approved
version: 1.1.0
last_reviewed: 2026-12-04
estimated_hours: 8
permalink: /weeks/week-26/beginner/
title: "Turn raw documents into safe, repeatable training data"
description: Follow a simple path through permission, cleaning, duplicates, private data, splitting, tokenisation and a manifest, with a small example at each step.
summary: Good training data is permitted, traceable, cleaned consistently and kept separate from evaluation.
kicker_primary: Beginner path
kicker_secondary: A visible decision for every accepted document
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-26/
---

## Why data gets its own week

In Week 25 a tiny model scored brilliantly on its validation data and badly on
a new writing style. The model was fine; the data was too narrow, and the
validation set was too similar to training. Most real training problems are
data problems like this.

This week you follow documents through a **pipeline**: a fixed sequence of
steps where each document is either accepted or rejected with a written reason.
At the end you have training data you are allowed to use, that is clean, that
does not leak into your tests, and that someone else can recreate exactly.

## Before you start

Words used this week:

| Word | Plain meaning |
| --- | --- |
| snapshot | A frozen copy of the source files at one moment |
| licence | The rules about how a document may be used |
| duplicate | The same (or almost the same) text appearing more than once |
| contamination | Test questions or answers sneaking into training data |
| PII | Personally identifiable information, such as names, emails and phone numbers |
| manifest | A record of exactly what went into the dataset and how |

## Ask whether the data may be used

Publicly visible does not always mean permitted for model training. Save the
source and licence or consent. If permission is unclear, keep the document out
until reviewed. The [production route]({{ '/weeks/week-26/' | relative_url }})
adds source mixing, grouped leakage controls and manifests. Use the
[assessment]({{ '/assessments/week-26/' | relative_url }}) after the lab.

Permission comes first because every later step makes a copy. If you clean and
store a document you were not allowed to use, you have already used it.

## Follow one visible pipeline

1. Load a fixed snapshot and keep document IDs.
2. Reject sources without approved rights.
3. Clean encoding, whitespace and known boilerplate carefully.
4. Check language and basic quality.
5. Remove exact and near duplicates.
6. Compare against the evaluation set for contamination.
7. Remove or replace personal and confidential information.
8. Prevent one source from overwhelming the rest.
9. Split whole document groups into train and validation.
10. Tokenise, create fixed sequences and write a manifest.

Keep a rejection reason. “The final file has 5,000 rows” is less useful than
knowing how many were rejected for rights, duplicates, private information or
quality.

## See each step on a small example

**Cleaning.** Make equal things look equal, but never change the meaning.

| Before | Too much cleaning | Good cleaning |
| --- | --- | --- |
| `2% discount if paid ≤10 days` | `2 discount if paid 10 days` | unchanged |
| `Notice: 90  days` (two spaces) | — | `Notice: 90 days` |

The “too much” version lost the percent sign and the “at most” sign. Those
were the facts.

**Duplicates.** These two lines differ by one number:

> Invoices shall be paid within **30** days of receipt.
> Invoices shall be paid within **45** days of receipt.

For web pages, almost-identical text is usually a copy. For contracts, the
number *is* the important part, so these are different documents. Duplicate
tools need settings that fit your data.

**Contamination.** If a test question appears in training data, the model can
memorise its answer and look smarter than it is. Remove it from training, keep
it in the test, and write down that you did.

**Private information.**

~~~text
raw:          Contact Anna Weber at anna.weber@example.com.
placeholder:  Contact [PERSON] at [EMAIL].
~~~

A placeholder keeps the sentence readable while hiding the person. Simple
pattern tools catch emails and phone numbers but often miss names, so a person
should review samples.

**Balance.** If 80% of your text is emails and 4% is policies, the model will
mostly learn to write emails. Decide the mix on purpose, for example by capping
the largest source.

## Know the common traps

- Splitting chunks from one document can leak content.
- Cleaning train and validation separately can miss duplicates between them.
- An email regex does not find every kind of private information.
- A language detector can be uncertain on short text.
- Removing all punctuation can damage numbers and tables.
- A random seed does not help if the source files changed.

## Split by group, not by row

Imagine 100 contracts from 10 suppliers. If you split randomly, contracts from
the same supplier end up on both sides, and they share a lot of standard
wording. Validation then rewards remembering each supplier's wording.

If the model must work for **new** suppliers, put all of one supplier's
contracts on the same side. This is called a **group split**.

**Check yourself:** In Week 25 the validation clauses used the same writing
styles as training. What group should the split have used? The writing style
(the “family”), so validation contains a style training never saw.

## Data made by an AI model

Many teams use a large AI model to write extra training examples. That can
work, but:

- check the model's terms allow it;
- record which model and prompt made each example;
- check answers, because generated text can be confident and wrong; and
- never make the test set the same way as the training set.

## Run the example

~~~shell
python -m labs.week_26.demo smoke
python -m pytest tests/test_week26_data_pipeline.py -q
~~~

Read the accepted documents, rejection reasons, redaction counts, split labels,
fixed-length sequences and two hashes. Change one configuration value and see
the configuration hash change.

Then build the dataset you will use in Weeks 27–30:

~~~shell
python labs/real_training/make_dataset.py --out data/procurement
~~~

It writes 900 training, 150 validation and 150 test examples. Each split uses
**different writing styles**, so the test measures whether a model handles a
style it never practised. Open `manifest.json` and find the style list for each
split.

## Completion checklist

- Explain why permission is checked first.
- Keep a reason for every excluded record.
- Separate duplicates from evaluation contamination.
- Explain why cleaning must not change meaning.
- Split whole related groups.
- Build vocabulary only from training data.
- State why simple redaction is incomplete.
- Save a manifest that another person can reproduce.
