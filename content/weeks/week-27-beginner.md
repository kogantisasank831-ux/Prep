---
layout: week
week: 27
phase: 7
status: approved
version: 1.1.0
last_reviewed: 2026-12-04
estimated_hours: 8
permalink: /weeks/week-27/beginner/
title: "Adapt a model with small LoRA matrices"
description: Compare full fine-tuning, LoRA and QLoRA in plain language, then watch a frozen base learn through an adapter and fine-tune a real small model.
summary: LoRA keeps the base fixed and learns a smaller update that can be stored separately.
kicker_primary: Beginner path
kicker_secondary: Adaptation without changing every base weight
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-27/
---

## What fine-tuning means

A pre-trained model already knows a lot of language. **Fine-tuning** gives it
extra practice on your own examples so it gets better at one job.

Our job for Weeks 27–30: read a contract clause and reply with exactly this
kind of answer:

~~~json
{"supplier": "Harbor Chemicals", "payment_days": 45, "notice_days": 90, "auto_renews": true}
~~~

A small model with a good prompt gets some of these right but sometimes mixes up
the payment days and the notice days. Fine-tuning might fix that.

## Decide whether training is needed

Use prompting for clearer instructions and RAG for changing facts first. Fine-
tuning is useful when a model repeatedly misses a task pattern, terminology or
format that good examples can teach. The [production route]({{ '/weeks/week-27/' | relative_url }})
adds equations, target modules and stability controls. The [assessment]({{ '/assessments/week-27/' | relative_url }})
tests the differences.

A simple guide:

| Problem | Try first |
| --- | --- |
| The answer is in the wrong format | Clearer instructions and a few examples in the prompt |
| The model does not know recent facts | RAG: look the facts up and put them in the prompt |
| The model keeps making the same kind of mistake on a fixed task, even with good examples | Fine-tuning |

Always measure the prompted model first. That score is what fine-tuning must
beat.

## Compare the choices

- **Full fine-tuning:** update all weights. Flexible but expensive.
- **LoRA:** freeze the model and learn small low-rank matrices.
- **QLoRA:** keep the frozen base quantised and train adapters in higher
  precision to reduce memory.

An everyday comparison: the base model is a printed textbook.

- Full fine-tuning rewrites the whole book.
- LoRA leaves the book as it is and adds a slim booklet of corrections that is
  read alongside it.
- QLoRA does the same, but first shrinks the textbook to a pocket edition so it
  fits on a smaller desk (a smaller GPU).

## What “low-rank” means, without equations

Inside the model are large tables of numbers. One table in our small model has
about 2 million numbers. Changing all of them is expensive.

LoRA replaces “change 2 million numbers” with “learn two thin tables whose
product is the change.” With the usual setting (rank 16), those two thin tables
have about 49,000 numbers—roughly 2% of the original. Across the whole model,
LoRA trains about 10 million numbers instead of 600 million.

That works because teaching one narrow skill usually needs only a small, simple
change.

## Rank, alpha and target modules

Rank is the adapter's capacity. Alpha scales its effect. Target modules are the
model layers that receive adapters. These are experiment choices, not magic
defaults.

- **Rank (r):** how thick the thin tables are. Higher rank can learn more but
  trains more numbers. 8, 16 and 32 are common starting values.
- **Alpha (α):** a volume knob. What matters is alpha divided by rank; a common
  habit is alpha = 2 × rank.
- **Target modules:** which tables get an adapter. “All linear layers” is a
  simple default for small models.

**Check yourself:** You double the rank but leave alpha the same. What else
changed without you meaning it to? The volume (alpha ÷ rank) halved, so you
changed two things at once.

## Why memory decides the method

Training needs memory for the model, for its gradients and for the optimiser's
running notes. Full fine-tuning needs all three for every number.

Rough memory needs, before counting the text being processed:

| Method | 0.6 billion numbers | 8 billion numbers |
| --- | --- | --- |
| Full fine-tuning | about 10 GB | about 128 GB |
| LoRA | about 1.2 GB | about 16 GB |
| QLoRA | about 0.3 GB | about 4 GB |

For a small model LoRA is enough. QLoRA becomes useful for big models on small
graphics cards.

## Protect what the model already knows

An adapted model can improve on domain examples and get worse elsewhere. This
is catastrophic forgetting or capability regression. Keep separate test sets
for domain tasks, general behavior and safety. Compare the same cases before and
after tuning.

A real example: if every training answer is JSON, the tuned model may start
answering *everything* in JSON, even “What is the capital of France?” A small
general test set catches this early.

## Run the numerical example

~~~shell
python -m labs.week_27.demo smoke
python -m labs.week_27.demo smoke --qlora
python -m pytest tests/test_week27_lora.py -q
~~~

Check that the original base matrix stays unchanged while final loss falls.
Change rank or alpha and observe the parameter count and scale. The `--qlora`
case simulates 4-bit base storage; it is not a real GPU fine-tune.

## Try a real fine-tune

If you have a GPU (a cloud notebook is fine), you can tune a real small model.
The default is `Qwen/Qwen3-0.6B`, an open model with a permissive Apache-2.0
licence.

~~~shell
pip install -r labs/real_training/requirements.txt
python labs/real_training/make_dataset.py --out data/procurement

# score the model before training
python labs/real_training/evaluate_extraction.py --model Qwen/Qwen3-0.6B --prompt fewshot --out runs/eval/prompted.jsonl

# train a LoRA adapter
python labs/real_training/sft_lora.py --model Qwen/Qwen3-0.6B --data data/procurement --out runs/sft-lora

# score it again on the same test
python labs/real_training/evaluate_extraction.py --model runs/sft-lora/final --prompt trained --out runs/eval/sft.jsonl
~~~

Before training, the script prints how many numbers it will train and the exact
text that counts toward the loss. Make sure that text is only the JSON answer.

No GPU? Add `--max-steps 30` to check the script runs on your computer; the
result will not be useful, but you will see every step happen.

## Completion checklist

- Explain why prompting or RAG may be enough.
- Measure the prompted model before fine-tuning.
- Distinguish LoRA from QLoRA.
- Describe rank, alpha and target modules.
- Explain why memory decides between the methods.
- Confirm only adapter values change.
- Evaluate held-out domain, general and safety cases.
- Report model, data, adapter configuration and hardware.
