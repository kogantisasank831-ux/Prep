---
layout: week
week: 28
phase: 7
status: approved
version: 1.1.0
last_reviewed: 2026-12-04
estimated_hours: 8
permalink: /weeks/week-28/beginner/
title: "Create clear instruction-and-answer training examples"
description: Learn example structure, chat roles, response-only loss, diversity, source splits and overfitting, then see how good-versus-bad answer pairs (DPO) refine a tuned model.
summary: Instruction tuning needs correct examples and masks, not only a file of conversations.
kicker_primary: Beginner path
kicker_secondary: Teach the response while keeping prompts as context
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-28/
---

## What instruction tuning is

**Instruction tuning** (also called supervised fine-tuning, or SFT) teaches a
model to respond to requests in the way you want, by showing it many examples
of a request and a good answer.

One example from our contract task:

~~~text
system:    You extract contract terms. Reply with only a JSON object ...
user:      Supplier: Delta Office Systems. Payment: net 15. Termination notice: 120 days. No auto-renewal.
assistant: {"supplier": "Delta Office Systems", "payment_days": 15, "notice_days": 120, "auto_renews": false}
~~~

The **system** message sets the rules, the **user** message is the request,
and the **assistant** message is the answer we want the model to learn.

## Start with the behavior you want

An instruction example has a request and a preferred response. Add category and
source so you can measure coverage and keep related examples together. The
[production route]({{ '/weeks/week-28/' | relative_url }}) adds schema,
provenance, packing and release evidence. The [assessment]({{ '/assessments/week-28/' | relative_url }})
draws ten questions from the full bank.

Before writing examples, write down the rules. For example:

- Always reply with exactly four fields.
- Use whole numbers for days.
- If a field is missing from the clause, use `null`; never guess.
- If the text is not a contract clause, say so in a fixed format.

Writing these rules shows you which examples are missing. Our generated dataset
has no clauses with missing fields yet, so the model will never learn to say
`null`. That is a gap to fill.

## Understand the chat template

Models use special tokens to distinguish system, user and assistant text. The
template must match the base model. During response-only training:

- system and user tokens are context, so their loss mask is 0;
- assistant answer tokens are targets, so their mask is 1; and
- padding has attention and loss 0.

For a Qwen-family model, the example turns into text with markers like
`<|im_start|>user` and `<|im_end|>`. Other model families use different
markers. Let the tokenizer's `apply_chat_template` function add them; do not
type them yourself.

Print one encoded example and inspect tokens, IDs and mask. Do not assume the
library created the intended labels.

## Why only the answer is scored

Imagine practising for a driving test by also memorising the examiner's
instructions word for word. That uses effort without making you a better
driver.

In one checked example, 156 tokens went in, but only 37 were the answer. If all
156 were scored, about three-quarters of the training effort would go into
repeating the instructions and the clause. Scoring only the answer focuses the
learning where it matters.

One more detail: the **end marker** after the answer must be scored too.
Otherwise the model never learns when to stop talking.

The training script prints the scored text before it starts:

~~~text
loss-bearing text: '{"supplier": "Granite Data Services", ... "auto_renews": true}<|im_end|>\n'
~~~

**Check yourself:** The printed text includes the system instruction. What is
wrong? The mask is not working: the model is being trained to repeat its
instructions.

## Build useful variety

Cover different tasks, lengths, difficulties and outcomes. Include unclear
requests, missing information, conflicts, safe refusals and exact output
formats. Check human- and model-generated answers; fluent text can still be
wrong.

Remove duplicates and keep all examples from one source or scenario in one
partition. Otherwise small rewrites can leak into validation.

Also keep a little general training data. If every example is “reply with
JSON”, the model may start replying in JSON to everything.

## Watch for overfitting

Training loss can fall because the model memorised examples. Test new wording
and new source groups. Compare the original model, a well-prompted original and
the tuned version. Use task metrics, not only loss.

A quick test: score the tuned model on clauses written in the training styles,
then on clauses in the new test style. If the first score is far higher, the
model learned the templates more than the task.

## Next step: teach good versus bad (DPO)

Instruction tuning shows one good answer per request. It never shows what a bad
answer looks like. **Preference tuning** fixes that by showing pairs: for the
same request, a **chosen** (good) answer and a **rejected** (bad) one.

Our dataset includes such pairs. Each bad answer has one realistic mistake:

| Mistake | Bad answer looks like |
| --- | --- |
| prose | “The supplier is Acme and payment is due in 30 days.” |
| swapped | payment days and notice days exchanged |
| wrong yes/no | auto-renewal flipped |
| extra text | “Sure! Here is the extraction:” before the JSON |

**DPO** (Direct Preference Optimization) is a popular, simple method. It nudges
the model to make the chosen answer more likely and the rejected one less
likely, while a setting called **beta** stops it from drifting too far from the
instruction-tuned model it started from.

Order matters: instruction-tune first so the model can do the task, then use
DPO to sharpen it. The best bad answers are mistakes your own tuned model really
made.

Many “reasoning” models are trained with yet another step: the model tries
several answers, a program checks which are correct, and training rewards the
correct ones. Our task is checkable by a program too, which makes it a nice
future experiment.

## Run the preparation example

~~~shell
python -m labs.week_28.demo smoke
python -m pytest tests/test_week28_instruction.py -q
~~~

Find the removed duplicate, source-level split, role tokens, loss masks and
padded batches. The lookup baseline remembers training questions exactly but
cannot answer unseen questions. The lab prepares data; it does not train an LLM.

With a GPU, try the real pipeline (see `labs/real_training/README.md`):

~~~shell
python labs/real_training/sft_lora.py --data data/procurement --out runs/sft-lora
python labs/real_training/merge_adapter.py --adapter runs/sft-lora/final --out runs/sft-merged
python labs/real_training/dpo.py --model runs/sft-merged --data data/procurement --out runs/dpo
~~~

## Completion checklist

- Write the behavior rules before the examples.
- Store category and source with every example.
- Apply the base model's exact chat template.
- Mask prompt and padding tokens from response loss, but score the end marker.
- Check diversity and correct answers.
- Split related examples together.
- Explain chosen and rejected answers and what DPO does with them.
- Compare new held-out tasks with base and prompted baselines.
- Avoid claiming that low training loss proves generalisation.
