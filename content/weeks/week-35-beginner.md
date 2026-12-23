---
layout: week
week: 35
phase: 8
status: approved
version: 1.1.0
last_reviewed: 2026-12-23
estimated_hours: 11
permalink: /weeks/week-35/beginner/
title: "Teach a model a new habit: fine-tuning step by step"
description: Learn when fine-tuning helps, how full fine-tuning, LoRA, QLoRA and other light methods differ, how preference tuning works, and run a small QLoRA lab that turns technician notes into work orders.
summary: Prompting tells a model what to do each time; fine-tuning changes its habits. Use the lightest method that fixes a measured problem, and only keep it if it beats a well-written prompt on notes it has never seen.
kicker_primary: Beginner path
kicker_secondary: When to fine-tune, which method, and how to check it worked
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-35/
---

## Before you start

This route is for someone who has called an LLM from Python and written
prompts, but has never trained or fine-tuned a model. You should be
comfortable running Python commands and reading JSON. You do not need a GPU
for the first part of the lab; the training part runs on a free cloud GPU
such as a Colab or Kaggle notebook.

If words such as *loss*, *learning rate* or *epoch* are new, read the
[Week 25 beginner route]({{ '/weeks/week-25/beginner/' | relative_url }})
first. If you did the optional Weeks 27 and 28, this week revisits LoRA and
preference tuning and adds the other methods around them.

| Time | Work | A small success to show |
| --- | --- | --- |
| Hour 1 | Decide whether to fine-tune | Name one problem a prompt could not fix |
| Hour 2 | Meet the methods | Explain "which numbers are allowed to change" |
| Hour 3 | Full fine-tuning and LoRA | Count LoRA's extra numbers for one layer |
| Hour 4 | QLoRA | Explain why 4-bit storage saves memory |
| Hour 5 | Other light methods | Say why some methods slow down every answer |
| Hour 6 | Preference tuning | Explain "chosen" and "rejected" answers |
| Hour 7 | RLHF and cheating the score | Explain why a rising score can hide worse answers |
| Hour 8 | Prepare the data | Explain why one phrasing style is kept out of training |
| Hour 9 | Train with QLoRA | Read the line that shows which tokens are learned |
| Hour 10 | Check it worked | Read a pass or fail decision and its reasons |
| Hour 11 | Plan how to use it | Explain why the merged model is tested again |

The [Week 35 assessment]({{ '/assessments/week-35/' | relative_url }}) checks
these ideas with ten questions.

## Prompting versus fine-tuning

Imagine a new colleague who is very capable but does not know your team's
rules.

- **Prompting** is giving them written instructions every morning. It is
  quick to change, but the instructions must be repeated every time and long
  instructions cost money and time on every call.
- **RAG** (retrieval-augmented generation) is handing them the right
  documents to read before answering. It is the right tool for facts that
  change.
- **Fine-tuning** is training them until the rules become habit. It takes
  effort up front, and afterwards they follow the habit with short
  instructions.

The most important rule of this week: **fine-tuning teaches habits, not
facts.** It is good for a fixed output format, a house policy, a writing
style, or making a small model do one narrow job as well as a big one. It is
a poor way to teach facts that change, such as prices or policies, because
retraining is slow and the model cannot point to where a fact came from.

Before you fine-tune, always try a good prompt first and measure it. If a
well-written prompt with a few examples is already good enough, stop there.

## The example task

The lab invents a wind-farm company, Fenmoor Wind Cooperative. Technicians
write short notes after inspecting a turbine:

> Climbed FM-04 this morning and found visible smoke on the blade. Photos logged.

The model must turn each note into a **work order** in JSON (a text format
for structured data):

~~~json
{"turbine": "FM-04", "component": "blade", "severity": "stop", "crane": true}
~~~

The company has rules:

- **Severity comes from what was found**, not which part it was. Light wear
  is `monitor`, early problems such as a small oil leak are `schedule`,
  repeated alarms or long cracks are `urgent`, and smoke or a broken
  structural bolt is `stop`.
- **A crane is needed** only for blade, gearbox or generator problems that
  are urgent or stop.
- **If the note names no turbine**, the answer is
  `{"error": "missing_turbine"}`.

Following a format plus rules with many cases is exactly the kind of habit
fine-tuning is good at.

## Which numbers are allowed to change?

A language model is a huge collection of numbers called **parameters** or
**weights**. A 1.7 billion parameter model has 1.7 billion of them. Every
fine-tuning method is an answer to one question: which of those numbers may
training change?

| Method | What changes | Plain description |
| --- | --- | --- |
| Full fine-tuning | all of them | retrain the whole model |
| LoRA | small add-on matrices | clip a small adjustment onto some layers |
| QLoRA | the same add-ons | LoRA, with the big model stored in a compressed form |
| DoRA | add-ons plus a size setting per output | a refined LoRA |
| Adapters | small extra layers | insert little modules between existing layers |
| Prefix and prompt tuning | a few made-up "tokens" | learn a hidden instruction the model reads first |
| IA3 | a few scaling numbers | turn some internal signals up or down |
| BitFit | the bias numbers only | adjust only the small offset values |

The methods other than full fine-tuning are called **PEFT** methods
(parameter-efficient fine-tuning): they train a tiny fraction of the
numbers and leave the rest frozen.

## Full fine-tuning

Full fine-tuning updates every number. It can change the model the most, but
it needs a lot of memory. Training with the usual optimiser (AdamW) keeps
about 16 bytes of data for every parameter: the weights, their gradients
(which direction to move each one) and the optimiser's running averages.

For a 1.7 billion parameter model that is about 27 GiB, more than a typical
free GPU has. For an 8 billion parameter model it is over 120 GiB. Full
fine-tuning also has the highest risk of **catastrophic forgetting**: the
model gets better at your task and worse at other things it used to do well.

## LoRA: a small clip-on adjustment

LoRA keeps the original weights frozen. Next to some weight tables it adds
two thin tables, called `A` and `B`, whose product is a small correction.
`B` starts at zero, so at the start the model behaves exactly like before.
Training changes only `A` and `B`.

How small? A weight table that takes 2,048 numbers in and gives 2,048 out has
over four million values. A LoRA add-on with **rank** 16 for it has
`16 × (2,048 + 2,048) = 65,536` values, about 1.6% of the table. Across a
whole 1.7 billion parameter model, LoRA on every layer type adds about 17
million trainable numbers, roughly 1%.

Two settings you will see everywhere:

- **Rank** (`r`): how big the add-on is. 8 to 32 is common.
- **Alpha**: how strongly the add-on is applied. A common start is twice the
  rank, for example rank 16 and alpha 32.

Once trained, a LoRA add-on can be **merged** (added into the original
weights), so the model runs exactly as fast as before.

## QLoRA: LoRA with a compressed base

LoRA still keeps the frozen model in 16-bit numbers: 2 bytes per parameter.
For an 8 billion parameter model that alone is about 15 GiB. QLoRA stores
the frozen model in **4 bits** (half a byte) instead, and trains the same
LoRA add-ons on top.

Three tricks make it work:

1. **NF4 storage.** Most weights are small numbers near zero. NF4 picks 16
   possible values that are packed close together near zero and spread out
   further away, like a ruler with finer marks where most measurements
   fall. Each weight is stored as the number (0 to 15) of its nearest mark.
2. **Blocks with their own scale.** Weights are grouped in blocks of 64.
   Each block is stretched to fit the ruler using its largest value. **Double
   quantisation** then compresses those scale values too, so the total is
   about 4.13 bits per weight instead of 4.5.
3. **Paged optimisers.** If the GPU briefly runs out of memory, optimiser
   data is moved to normal computer memory instead of crashing.

When the model actually computes, each block is unpacked back to 16 bits for
a moment. So QLoRA saves memory but each training step is a bit slower.

The lab's estimates make the trade-off concrete:

| Model size | Full fine-tuning | LoRA | QLoRA |
| --- | --- | --- | --- |
| 0.5 billion | 8.5 GiB | 2.2 GiB | 1.7 GiB |
| 1.7 billion | 27.0 GiB | 4.8 GiB | 2.9 GiB |
| 8 billion | 121.4 GiB | 17.3 GiB | 7.7 GiB |

QLoRA is what lets an 8 billion parameter model train on a 16 GB GPU. For a
tiny model the saving is small and not always worth the slower steps.

One catch: after training you usually **merge** the add-on into a normal
16-bit copy of the model. That merged model is slightly different from what
you trained against, so you must test it again.

## The other light methods

- **Adapters** insert small extra layers inside the model. They work, but
  because they sit in the path of every answer they cannot be merged and
  make every answer a little slower.
- **Prefix tuning** and **prompt tuning** learn a hidden instruction: a few
  made-up tokens the model reads before your text. They need very few
  numbers, but they take up part of the model's context window and work
  best on very large models.
- **IA3** learns a few numbers that turn internal signals up or down. Very
  small, and it can be merged, but it has less room to learn a new format.
- **BitFit** trains only bias values. Many modern models have no bias values
  at all, so on them BitFit trains nothing. Always check what a method
  touches on your model.

For most projects: start with **LoRA**, use **QLoRA** if memory is the
problem, and consider full fine-tuning only for small models with lots of
data.

## Preference tuning: teaching "better", not just "correct"

Normal fine-tuning (called **SFT**, supervised fine-tuning) shows the model
good answers to copy. It never shows a bad answer and says "not like this".
**Preference tuning** does: for each prompt you give a **chosen** answer and
a **rejected** one.

In the lab, the chosen answer is always the correct work order. The rejected
one has one mistake: the wrong severity, a friendly sentence around the JSON
("Sure! Here is the work order..."), broken JSON, or a missing field.

The common methods:

- **RLHF with PPO**: train a separate "judge" model that scores answers,
  then use reinforcement learning to chase high scores. Powerful but
  complicated. The next section walks through it.
- **DPO**: learn straight from the pairs, no judge model. It compares how
  much the model prefers the chosen answer with how much an untouched copy
  of the model (the **reference**) does. It is the usual default.
- **IPO**: like DPO, but stops pushing once the preference is clear enough,
  which helps avoid overdoing it.
- **KTO**: works with single answers marked good or bad, like thumbs-up and
  thumbs-down buttons, instead of pairs.
- **ORPO**: does normal fine-tuning and preference tuning in one step,
  without the reference copy, which saves memory.
- **SimPO**: no reference copy, and it judges answers per word so it does
  not simply favour longer answers.
- **GRPO**: when a program can check if an answer is right (does the JSON
  parse? does the test pass?), use that check as the reward. Many reasoning
  models are trained this way.

## RLHF: learning from a judge, and cheating it

**RLHF** stands for reinforcement learning from human feedback. It works like
this:

1. **Start with a model that already answers sensibly.** Keep an untouched
   copy of it.
2. **Ask people to compare.** Show two answers to the same question and ask
   which is better.
3. **Train a judge.** The judge, called a **reward model**, is a second model
   that learns to give the preferred answer a higher score. People can't read
   millions of answers, but the judge can.
4. **Practise against the judge.** The main model writes answers, the judge
   scores them, and training makes high-scoring answers more common. The
   usual method for this step is called **PPO**.
5. **Go back to people** with the new model's answers and repeat.

The weak point is the judge. It only imitates people, and it learned from the
answers it was shown. If it has a wrong idea, the main model will find it and
use it. This is called **reward hacking**. Think of a student who learns that
the teacher gives more marks for longer essays and starts padding every one.

### See it happen

~~~shell
python -m labs.week_35.demo rlhf
~~~

This takes a few seconds and needs no GPU. The lab is a small simulation in
which a model writes short replies to technicians. People like replies that
name the turbine, give the right severity and a next step, and add one or two
useful sentences. After that, extra sentences are just padding.

The judge learns from 800 comparisons. The starting model rarely writes long
replies, so the judge mostly sees that a slightly longer reply is better. It
concludes that longer is *always* better. Then the model practises against
it. "People prefer it" means how often people pick the new reply over the
starting model's, so 50% means no change:

| Practice step | Judge's score | Sentences | People prefer it |
| --- | --- | --- | --- |
| 0 | 1.40 | 2.9 | 50.0% |
| 10 | 2.24 | 5.3 | 60.6% |
| 20 | 2.94 | 10.1 | 34.0% |
| 200 | 3.13 | 11.0 | 34.5% |

The judge's score goes up all the way. People like the model more at first,
then much less, because it has learned to pad.

### How to stop it

- **Keep the model on a short lead.** Take points away when it moves too far
  from the untouched copy. This is the **KL penalty**. In the lab, people then
  prefer the new reply 60.8% of the time.
- **Show the judge the new tricks.** Ask people to compare the padded replies
  with the old ones and retrain the judge. It learns that long is not always
  better, and people prefer the new reply 73.3% of the time.
- **Check facts with a program.** The judge can see that a severity was
  given, but not whether it is right. A simple rule can check that. Together
  with the KL penalty, people prefer the new reply 74.6% of the time.

The habit to remember: **never judge a model only by the score it was trained
to raise.** Ask people, or use a test the model did not practise on, and read
some of the answers yourself.

## Step 1: prepare the data

~~~shell
python -m labs.week_35.demo data --out data/week35
~~~

This creates 600 training notes, 100 validation notes (checked during
training) and 200 test notes (only used at the end), plus 600 preference
pairs.

Two habits protect you from fooling yourself:

- **No copies across splits.** No test note is the same as, or nearly the
  same as, a training note. Otherwise a good test score might just mean the
  model remembered.
- **A writing style the model never sees.** Training notes come in three
  styles: short, story-like and checklist. Half the test notes use a fourth
  style, a shift handover message, that is never used in training. If the
  model does well on familiar styles and badly on the new one, it learned
  the wording, not the rules.

About one note in twelve names no turbine. Without those, the model would
learn to always produce a work order and might invent a turbine number.

## Step 2: learn only from the answer

Each training example has a system instruction, the technician's note and
the answer. The model should learn to *write answers*, not to write notes, so
the training only counts the answer tokens (tokens are the word pieces a
model reads). This is called **completion-only loss**. The script prints the
part that is learned before training starts:

~~~text
example 0: 153 tokens, 26 carry loss
loss-bearing text: '{"turbine": "FM-15", "component": "generator", "severity": "stop", "crane": true}<|im_end|>'
~~~

Notice the `<|im_end|>` at the end. That special token means "end of turn".
Learning it is how the model learns to stop talking after the JSON.

## Step 3: check the settings before using a GPU

All training settings live in one file, `labs/week_35/qlora.toml`. The lab
checks it before anything expensive happens:

~~~shell
python -m labs.week_35.demo config
~~~

It refuses unknown layer names, a learning rate that is far too high or too
low, and a maximum length too short for the longest example. Finding a typo
here costs nothing; finding it after an hour of GPU time costs an hour.

One setting to know: `compute_dtype`. Most modern GPUs use `bfloat16`. Older
ones, including the free T4, do not support it, so the lab ships a copy,
`labs/week_35/qlora_t4.toml`, with `float16` set.

## Step 4: train with QLoRA

The easiest way is the [step-by-step Colab guide](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_35/COLAB.md): open its
notebook, pick the free T4 GPU, and run the cells in order. It covers steps 4
and 5 below, tells you how long each part should take, and lists fixes for
common errors.

On a GPU machine of your own:

~~~shell
pip install -r requirements.txt -r labs/week_35/gpu/requirements.txt
python -m labs.week_35.gpu.qlora predict --prompt minimal --out runs/w35/base.jsonl
python -m labs.week_35.gpu.qlora predict --prompt policy  --out runs/w35/prompted.jsonl
python -m labs.week_35.gpu.qlora train   --out runs/w35/qlora
~~~

The first two commands score the model *before* training: once with a short
instruction and once with all the rules written out plus three examples.
That second one is the bar the fine-tune must beat.

While training, watch two numbers: **training loss** (how wrong the model is
on training notes) and **validation loss** (on notes it is not trained on).
Both should fall. If training loss keeps falling but validation loss starts
rising, the model is memorising; the script keeps the checkpoint with the
best validation loss.

At the end, `run.json` records the settings, the losses, the time taken and
the peak GPU memory. Compare that memory with the lab's estimate.

## Step 5: check it worked

~~~shell
python -m labs.week_35.gpu.qlora predict --adapter runs/w35/qlora/final --out runs/w35/qlora.jsonl
python -m labs.week_35.gpu.qlora merge   --adapter runs/w35/qlora/final --out runs/w35/merged
python -m labs.week_35.gpu.qlora predict --model runs/w35/merged --no-4bit --out runs/w35/merged.jsonl
python -m labs.week_35.demo score --runs runs/w35
~~~

The scoring is strict: the whole answer must be valid JSON. A friendly
sentence around it counts as wrong, because a program reading the answer
would fail too.

The fine-tune passes only if:

1. it clearly beats the prompted model, not just by luck;
2. at least 98% of answers are valid JSON;
3. it does nearly as well on the unseen handover style as on familiar styles;
4. it still answers a few general questions (like "What is 12 times 7?")
   about as well as before, a quick check for forgetting;
5. the merged model gives the same answers as the model you tested.

Before you have a GPU, you can see how the decision works with made-up
predictions:

~~~shell
python -m labs.week_35.demo gate
~~~

These numbers come from a simulator, not a real model. In that example, a
good adapter passes, and an over-trained one fails even though it is perfect
on familiar styles: it does much worse on the handover style and has
forgotten general answers.

## Step 6: use the result

- **Merge it** into one model file and serve that, or
- **keep the add-on separate** and load it on top of the base model. Servers
  such as vLLM can share one base model between many add-ons.

If you later compress the merged model again to make it smaller or faster,
that is a new model: test it again.

## Avoid these beginner mistakes

### Fine-tuning to add facts

Facts belong in documents and retrieval. Fine-tune for habits.

### Skipping the prompted baseline

If you never measured a good prompt, you cannot know whether fine-tuning
helped.

### Testing on notes that look like the training notes

Keep a writing style out of training and check copies across splits.

### Using a different chat format at test time

The model learned a specific layout of system, user and assistant turns.
Use the same one when you ask it questions, or the habit does not show.

### Training too long

More epochs is not better. Watch validation loss and the unseen style.

### Shipping the adapter but serving the merged model

Test exactly what you will serve.

### Trusting the score the model was trained on

A rising reward can mean better answers or better cheating. Check with people
or a separate test.

## Practice questions

1. Name one problem that fine-tuning fixes well and one it fixes badly.
2. Why does `B` start at zero in LoRA?
3. A LoRA add-on has rank 8 on a layer with 1,024 inputs and 4,096 outputs.
   How many numbers does it add?
4. What are the three tricks that make QLoRA work?
5. Why can adapters not be merged into the model, while LoRA can?
6. What is the difference between DPO and ORPO?
7. Why does the test set include a writing style that is never used in
   training?
8. The over-trained adapter beats the prompted model on average. Why does
   the gate still block it?
9. In the RLHF lab, why does the judge think longer replies are always
   better, even though the people comparing them made no systematic mistake?

## Read alongside the lab

- [Week 35 production version]({{ '/weeks/week-35/' | relative_url }}) for
  the formulas, memory arithmetic and method trade-offs.
- [Week 35 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_35)
  for the code, tests and GPU script.
- [PEFT documentation](https://huggingface.co/docs/peft) and
  [TRL documentation](https://huggingface.co/docs/trl) for the libraries.
