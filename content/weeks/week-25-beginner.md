---
layout: week
week: 25
phase: 7
status: approved
version: 1.1.0
last_reviewed: 2026-12-04
estimated_hours: 8
permalink: /weeks/week-25/beginner/
title: "See what happens inside a small language-model training loop"
description: Learn next-token prediction, train and validation data, loss, learning rate, accumulated gradients and checkpoints step by step, then watch a tiny real transformer learn on your own computer.
summary: Training repeatedly predicts the next token, measures error and makes a controlled update.
kicker_primary: Beginner path
kicker_secondary: From tokens to a reproducible update
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-25/
---

## What this week is for

So far you have *used* language models. This week you look inside how one is
**trained**. You will not build anything useful to customers; a model trained
on a laptop in one minute cannot answer real questions. You will build
understanding that makes interview questions about training feel familiar.

The example for Weeks 25–30 is contract clauses such as:

> Supplier: Delta Office Systems. Payment: net 15. Termination notice: 120 days.
> No auto-renewal.

This week a tiny model learns to *write* text like that.

## Before you start

You only need to be able to run a Python script. Words you will meet:

| Word | Plain meaning |
| --- | --- |
| token | A small piece of text the model reads or writes, such as a word, part of a word or one character |
| tokenizer | The tool that turns text into token numbers and back |
| model | A large set of numbers (parameters) that turn input tokens into a guess about the next token |
| training | Adjusting those numbers so the guesses get better |
| loss | A score for how wrong the guesses are; lower is better |

Special tokens have fixed jobs: a beginning token, an end token, an unknown
token for text the tokenizer cannot represent, and a padding token used to make
short examples the same length as long ones.

The [production route]({{ '/weeks/week-25/' | relative_url }}) adds optimiser
state, numerical precision and checkpoint recovery. The
[assessment]({{ '/assessments/week-25/' | relative_url }}) draws a balanced
ten-question paper.

## The model plays “guess the next token”

A causal language model does one thing: given the tokens so far, it guesses
the next one. “Causal” means it may only look backwards, never ahead.

Take the text `net 30`. If each character is a token, training creates these
practice questions:

| The model sees | It should guess |
| --- | --- |
| `n` | `e` |
| `ne` | `t` |
| `net` | space |
| `net ` | `3` |
| `net 3` | `0` |

Each question is the text shifted by one position. The answer is always just
the next token.

## Loss: how wrong was the guess?

The model does not give one answer. It gives a probability for every possible
token. Loss looks at the probability it gave to the **correct** token:

- correct token got probability 0.9 → small loss (0.11);
- correct token got probability 0.5 → medium loss (0.69);
- correct token got probability 0.01 → large loss (4.6).

A confident wrong answer costs the most. Training loss is the average over many
guesses.

Look again at “net ” → `3`. Payment terms could be 15, 30, 45, 60 or 90 days,
so even a perfect model cannot be sure. Some loss is unavoidable, and that is
correct.

**Check yourself:** Why should padding tokens be left out of the loss? Because
padding is filler, not real text. If the model were scored on guessing padding,
its loss would look better without it learning anything useful.

## Keep practice and checking data separate

- **Training data** is used to update the model.
- **Validation data** is held back to check whether learning transfers.

Split complete documents first. If two pieces from the same document appear on
both sides, the validation result can reward memory. Build vocabulary from the
training side only.

A school comparison: if the exam questions are the same as the homework
questions, a high exam score shows memory, not understanding. Validation data
is the exam.

## Understand one update

1. Encode a small batch of token sequences.
2. Ask the model for next-token probabilities.
3. Calculate loss: a confident wrong answer costs more.
4. Back-propagate to calculate gradients.
5. Let the optimiser make one bounded parameter update.
6. Repeat and periodically check held-out loss.

A **gradient** says, for each number in the model, which direction would lower
the loss. The **optimiser** decides how far to move. A common optimiser called
AdamW keeps a short memory of recent gradients to make steadier steps; that
memory must be saved with the model if you want to continue training later.

The learning rate controls update size. Warm-up starts cautiously; decay makes
later updates smaller. Gradient accumulation collects several small batches
before one update when a full batch does not fit in memory.

Think of accumulation like collecting opinions from four small groups before
making one decision, instead of asking one big group you cannot fit in the room.

Mixed precision can make supported hardware faster and use less memory, but
very small numbers can disappear. That is why real runs watch finite loss and
gradient values instead of enabling a switch blindly.

## Watch a real tiny model learn

The course includes a genuine small transformer—the same kind of design as
large language models, just thousands of times smaller (about 840,000
numbers). It reads text one byte at a time.

~~~shell
pip install -r labs/real_training/requirements.txt
python labs/real_training/make_dataset.py --out data/procurement
python labs/real_training/tiny_gpt.py --data data/procurement --out runs/tiny --steps 300
~~~

It takes under a minute on an ordinary computer. A recorded run printed these
losses (yours will be close, not identical):

| Step | Training loss | Validation loss | New-style loss |
| --- | --- | --- | --- |
| 50 | 2.41 | 2.37 | 4.08 |
| 150 | 0.54 | 0.64 | 6.46 |
| 300 | 0.08 | 0.08 | 13.76 |

and finally wrote:

> Supplier: Lumen Lighting. Payment: net 60. Termination notice: 30 days.
> Auto-renews yearly.

That sentence was not copied from the data; the model generated it byte by
byte.

### What the table teaches

- **Training and validation loss both fell.** The model got good at clauses
  written in the six styles it practised.
- **New-style loss rose.** “New style” is a seventh way of writing clauses (a
  table layout) that the model never saw. The longer it trained, the worse it
  got at that style.

The validation clauses used the same six writing styles as training, only with
different suppliers and numbers. So validation was really testing memory of the
styles. The lesson: **your check data must differ from training in the same way
real future data will differ.**

**Check yourself:** If you wanted a model that handles new writing styles,
which result matters most? The new-style loss—and it shows this small,
repetitive dataset cannot teach that skill.

## Save enough to continue

A checkpoint is more than weights. Exact continuation may also need optimiser
history, learning-rate position, random state, tokenizer, configuration and
dataset version. Test by stopping and resuming a tiny run.

Try it:

~~~shell
python labs/real_training/tiny_gpt.py --data data/procurement --out runs/tiny-resume --steps 60 --verify-resume
~~~

The script trains once without stopping, then again with a stop and restart
halfway. If the checkpoint is complete, both runs produce the same losses and it
prints `RESUME OK`. Like a video game save, a save that forgets your inventory
is not really a save.

## Run the CPU example

~~~shell
python -m labs.week_25.demo smoke
python -m pytest tests/test_week25_training.py -q
~~~

This example uses a small table of next-token scores. It is not a transformer.
Look for disjoint document IDs, the training-only vocabulary, lower training
loss, learning-rate changes and reproducible checkpoint digests.

## Common beginner mistakes

- Believing a low training loss means the model is good.
- Splitting sentences randomly so parts of one document end up in both sets.
- Saving only the model weights and expecting training to resume exactly.
- Changing several settings at once, so you cannot tell which one mattered.

## Completion checklist

- Describe next-token prediction in your own words.
- Explain why padding is left out of the loss.
- Explain why full documents are split first.
- Distinguish a micro-batch from an optimiser step.
- Explain warm-up, decay and accumulation.
- Run the tiny transformer and explain the new-style loss.
- Name the state needed to resume training.
- Avoid treating lower training loss as proof of usefulness.
