---
layout: week
week: 29
phase: 7
status: approved
version: 1.1.0
last_reviewed: 2026-12-04
estimated_hours: 8
permalink: /weeks/week-29/beginner/
title: "Test four model approaches on the same questions"
description: Compare base, prompted, fine-tuned and RAG answers using task metrics, clean test data, simple uncertainty checks and human review.
summary: A fair evaluation changes the candidate, not the questions or scoring rules.
kicker_primary: Beginner path
kicker_secondary: One frozen test set and several kinds of evidence
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-29/
---

## Why “it looks good” is not enough

After fine-tuning, it is tempting to try ten examples, see them work and
declare success. But ten examples can hide many problems, and you do not yet
know whether the model is better than simply writing a good prompt.

This week you learn to run a **fair test**: every approach answers the same
questions, scored by the same rules, decided before you look at any results.

## Make the comparison fair

Use the same test questions for the base model, prompted base, fine-tuned model
and RAG system. Decide the expected answers and scoring rules first. Record every
failure rather than dropping it.

The [production route]({{ '/weeks/week-29/' | relative_url }}) adds segmented
metrics, paired uncertainty and judge validation. The [assessment]({{ '/assessments/week-29/' | relative_url }})
draws ten balanced questions.

The four candidates:

| Candidate | What it is |
| --- | --- |
| Base | The original model with a plain request |
| Prompted base | The original model with clear rules and two examples |
| Fine-tuned | The model after Week 27–28 training |
| RAG | A model that first looks up documents and answers from them |

The prompted base is the most important comparison. If a good prompt already
does the job, training was not needed.

**Check yourself:** A teammate tests the fine-tuned model against the base model
with a one-line prompt. Why is that unfair? The base never got a fair chance;
the gap mostly measures the bad prompt.

## Use metrics for different questions

- **Perplexity:** how surprising held-out tokens are; lower is better only for
  comparable tokenisation and text.
- **Exact match:** whether a normalised answer is exactly expected.
- **Precision:** how often a predicted positive is correct.
- **Recall:** how many real positives were found.
- **F1:** one balance of precision and recall.
- **Human pairwise preference:** which anonymous output a reviewer prefers.

No single metric proves overall quality. Exact match may reject a correct
paraphrase, and a preferred answer may still contain an unsupported fact.

### Precision and recall with real numbers

Say we care most about catching contracts that **renew automatically**,
because missing one can lock the company in for another year. Out of 150
clauses, 75 really renew. The model says “renews” for 70 clauses, and 60 of
those are right.

- **Precision** = 60 ÷ 70 = 0.86: when it says “renews”, it is usually right.
- **Recall** = 60 ÷ 75 = 0.80: it found 80% of the renewing contracts and missed
  15.

Whether 15 misses is acceptable is a business decision, not a maths one.

## Protect the test

Do not train on evaluation questions or answers. Check duplicates and close
copies. Keep related examples together. Report results by task or difficulty so
a strong average cannot hide one weak group.

Our test set uses a writing style the model never saw in training, so a high
score shows real skill rather than memory.

## Is the difference real or luck?

Suppose the fine-tuned model scores 88% and the prompted base 80% on 150
clauses. Is that a real improvement?

Look at the clauses where they **disagree**. If the fine-tune wins 18 and loses
6, the gap is fairly convincing. A technique called the **bootstrap** reshuffles
the test many times to estimate a range for the true difference; here it comes
out at roughly 2 to 14 percentage points. Because the whole range is above zero,
the improvement is probably real.

With only 30 test clauses, the same pattern would give a much wider range that
could include zero. More test questions give more trustworthy answers.

## Thinking modes need extra care

Some models can “think” before answering. Test thinking mode as a separate
candidate and report three things: accuracy, how many extra words it generated
(cost), and how long it took. Thinking answers involve randomness, so run the
test several times and report the average.

## Fine-tuning versus RAG for facts

Fine-tuning is good at teaching a **skill**, like reading a clause and writing
JSON. It is poor at keeping **facts** up to date. If a contract changes next
week, a fine-tuned model still remembers the old version and cannot show where
the answer came from. RAG looks up the current document every time.

So a common, useful result of this phase is: “Fine-tuning helped extraction;
RAG won factual questions.” Both halves are valuable findings.

## Treat judges as tools, not truth

People should use a clear rubric and see anonymous outputs in random order. An
LLM judge should also use a fixed rubric, but its scores can change with model,
prompt, answer order or verbosity. Compare it with human labels before trusting
it.

“The judge agreed with people 85% of the time” sounds great, but if most
answers are passes, a judge that always says “pass” could score well too. The
production route shows a measure (Cohen's kappa) that corrects for that.

## Run the example

~~~shell
python -m labs.week_29.demo smoke
python -m pytest tests/test_week29_evaluation.py -q
~~~

Find the five clean test IDs and one excluded contaminated ID. Compare exact
match, classification metrics, perplexity, segment results and pairwise votes.
The numbers are intentionally synthetic.

With real models (see `labs/real_training/README.md`):

~~~shell
python labs/real_training/evaluate_extraction.py --model Qwen/Qwen3-0.6B --prompt fewshot --out runs/eval/prompted.jsonl
python labs/real_training/evaluate_extraction.py --model runs/sft-lora/final --prompt trained --out runs/eval/sft.jsonl
python labs/real_training/evaluate_extraction.py --compare runs/eval/prompted.jsonl runs/eval/sft.jsonl
~~~

## Completion checklist

- Use the same questions and scoring rules for every candidate.
- Give the base model a fair, well-written prompt.
- Keep contaminated cases out of the main result.
- Explain what each metric does and does not show.
- Count timeouts and invalid answers as outcomes.
- Review results by important segment.
- Check whether a difference could be luck.
- Blind pairwise human review.
- State which approach wins each requirement and why.
