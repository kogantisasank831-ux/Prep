---
layout: week
week: 41
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-22
estimated_hours: 6
permalink: /weeks/week-41/beginner/
title: "Pay less for model APIs: caching and batching step by step"
description: Learn two simple ways to cut the cost of calling OpenAI or Claude. Reuse the part of your prompt that never changes, and hand over work that can wait. See what goes wrong with each one, and practise on a small offline example.
summary: Each time you call a hosted model you pay for every word you send, even words you sent a moment ago. Prompt caching gives you a big discount on the repeated part. A batch API gives you half price if you can wait up to a day. Both are easy to turn on and easy to get wrong, so you also learn how to check that they work.
kicker_primary: Beginner path
kicker_secondary: Two discounts that do not change the answers
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-41/
---

## Before you start

This page is for someone who has called a model API at least once, or has
used an agent built on one. You should be able to run Python commands. You do
not need an API key, because the lab pretends to be the provider.

When you are comfortable here, the
[production version]({{ '/weeks/week-41/' | relative_url }}) goes deeper, and
the [Week 41 assessment]({{ '/assessments/week-41/' | relative_url }}) lets
you test yourself.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this page you will be able to</p>
<ul>
<li>explain what a prompt cache reuses, and why one changed line can break it;</li>
<li>put a prompt in the right order;</li>
<li>decide which work can go to a batch API;</li>
<li>say what to do when part of a batch fails; and</li>
<li>check that a discount is really being applied.</li>
</ul>
</div>

## The example: a repair company

Coppergate Appliances is a made-up company that repairs dishwashers and
washing machines. It uses a hosted model for two jobs:

- **BenchMate**, an assistant that a technician talks to during a repair. The
  technician is waiting for each answer.
- **Report labelling**, which reads 2,400 service reports every night and
  gives each one a fault type. Nobody is waiting.

You pay by the **token**, which is a piece of a word. With the model in this
lesson, a million tokens sent to it cost $2.

## Why an assistant sends the same words again and again

A model API does not remember your last call. Each call must include
everything the model needs: its instructions, the repair manual and the whole
conversation so far.

BenchMate's instructions and manual are 14,000 tokens. One repair takes about
12 calls, so it pays for the same 14,000 tokens 12 times. Most of the bill is
repetition.

## Idea 1: prompt caching

When a provider has just read your 14,000 tokens, it can keep that work for a
few minutes. If your next call starts with **exactly the same text**, it
reuses the work and charges you one twentieth of the price for that part.
This is called **prompt caching**. The answer does not change.

Think of a bookmark. If the first 200 pages of a book are the same as last
time, you open it at the bookmark and read on from there. If somebody changed
a word on page 3, you must read again from page 3.

### The order matters

Since the match starts at the beginning, put things that never change first
and things that change last.

<figure class="lesson-figure">
{% include figures/week-41/layout.svg %}
<figcaption><strong>Figure 1.</strong> Top: the good order. Bottom: a clock near the top changes on every call, so nothing after it can be reused.</figcaption>
</figure>

A **breakpoint** is the bookmark: a mark that says "keep everything up to
here". BenchMate uses two, one after the manual and one after the newest
message.

### Saving has a small price

Storing the text costs a little extra: 1.25 times the normal price. Reading it
back costs one twentieth. So caching pays off from the second call, as long as
the second call can use what the first one stored.

If every call stores something new and none can reuse it, you pay the extra
every time. This is what the clock does. In the lab:

| How BenchMate sends its prompt | Input cost for one repair |
| --- | ---: |
| No caching | $0.48 |
| Caching, with a clock near the top | $0.60 |
| Caching, in the right order | $0.09 |

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A prompt starts with "Hello, today is Tuesday 14:32", followed by a long manual that never changes. Why does caching not help?</legend>
<label class="lesson-check-option"><input type="radio" name="w41b-q1" value="0"><span>The manual is too long.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w41b-q1" value="1"><span>The time changes on every call, and nothing after a change can be reused.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41b-q1" value="2"><span>Caching works only on questions.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41b-q1" value="3"><span>The model remembers the manual already.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The match starts at the first word and stops at the first difference. Move the time to the end, and the manual can be reused.</p>
</details>
</div>

### Stored text does not last

Claude keeps a stored prompt for 5 minutes by default, and OpenAI's newest
models keep it for at least 30. Each reuse restarts that clock. If your calls
come further apart, you can pay more to store it for longer: one hour on
Claude or 12 hours on OpenAI.

<figure class="lesson-figure">
{% include figures/week-41/lifetime.svg %}
<figcaption><strong>Figure 2.</strong> Look at how far apart your calls are, then choose. The numbers with × compare the storing price with the normal price.</figcaption>
</figure>

## Idea 2: batch APIs

Nobody is waiting for the 2,400 labels. Both providers offer a **batch API**
for this. You hand over all the requests at once and collect the answers
later. It costs **half the normal price**. In return, the answers may take up
to 24 hours, although they often come much sooner.

<figure class="lesson-figure">
{% include figures/week-41/choose.svg %}
<figcaption><strong>Figure 3.</strong> Ask who is waiting. If a person or the next step of an agent is waiting, do not use a batch.</figcaption>
</figure>

| Good for a batch | Not good for a batch |
| --- | --- |
| Labelling last night's reports | A chat with a customer |
| Testing a new prompt on 1,000 examples | An agent that must look something up between steps |
| Summarising a month of calls | An answer that is needed in ten minutes |

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which job belongs in a batch?</legend>
<label class="lesson-check-option"><input type="radio" name="w41b-q2" value="0"><span>A technician asks which pump fits a CG-400.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41b-q2" value="1"><span>A customer is typing in a chat window.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w41b-q2" value="2"><span>A team wants to test a new prompt on 1,000 old questions by tomorrow afternoon.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41b-q2" value="3"><span>An agent checks stock and then writes an order.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Nobody is waiting for each separate answer, and there is a day to finish. The others need an answer before the next step can happen.</p>
</details>
</div>

## When part of a batch fails

In a batch of 2,400, a few requests usually go wrong while the rest are fine.
Do not send everything again, because you would pay again for the ones that
worked. Follow three rules:

1. **Give each request its own id**, such as the report number. Answers come
   back in a mixed order, and the id tells you which report each belongs to.
2. **Write down what you sent.** Keep a list with each item's state. If your
   program crashes, look at the list and ask the provider whether the batch
   exists before you send it again.
3. **Look at why it failed.**

| What happened | What to do |
| --- | --- |
| It ran out of time | send it again |
| The provider had an error | send it again, up to three times |
| Your request had a mistake in it | fix it; sending it again will not help |
| An answer came back but makes no sense | have a person look at it |

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A batch of 2,400 finishes with 2,390 good answers and 10 that ran out of time. What do you do?</legend>
<label class="lesson-check-option"><input type="radio" name="w41b-q3" value="0"><span>Send all 2,400 again.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41b-q3" value="1"><span>Ignore the 10.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w41b-q3" value="2"><span>Send only the 10 again, using their ids to find them.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41b-q3" value="3"><span>Ask for a refund.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The 2,390 are done and paid for. The ids tell you which 10 are missing, and requests that never ran were not charged.</p>
</details>
</div>

## Can you use both at once?

Yes, and it can be the cheapest choice. But be careful. Inside a batch, many
requests run at the same moment, so some cannot reuse what the others stored.
If too few of them can, you pay the storing price again and again and it
costs more than no caching.

<figure class="lesson-figure">
{% include figures/week-41/lanes.svg %}
<figcaption><strong>Figure 4.</strong> The nightly job in six versions. "Sync" means sending requests the normal way. "Hits" are requests that could reuse the stored text.</figcaption>
</figure>

Notice that the normal way *with* caching ($5.82) beats a batch *without* it
($10.20). When all your requests share a long text, caching is the bigger
discount. Try a few hundred requests first and see what you get.

## How to check that it works

A broken cache gives no error. The answers look right, and only the bill is
higher. Every API reply has a `usage` section, and you should look there:

| | Claude | OpenAI |
| --- | --- | --- |
| Tokens reused | `cache_read_input_tokens` | `cached_tokens` |
| Tokens stored | `cache_creation_input_tokens` | `cache_write_tokens` |

Send the same long prompt twice with different questions. The second reply
should show a large number of reused tokens. If it shows zero, compare the two
prompts and find the first difference.

## Step 1: compare prompt layouts

From the repository folder:

```shell
python -m labs.week_41.demo agent
```

Find `clock-first` and `static-and-tail` and compare their `input_usd`. They
are the second and third rows of the table above.

## Step 2: watch the calls one by one

```shell
python -m labs.week_41.demo calls
```

The first call writes 14,120 tokens. Each later call reads everything before
it and writes only 1,040 new tokens. This is what healthy caching looks like.

## Step 3: find what broke

```shell
python -m labs.week_41.demo doctor
```

The lab breaks the prompt in five ways and names the cause of each. Look for
`edited in place` next to the clock.

## Step 4: compare ways to run the nightly job

```shell
python -m labs.week_41.demo lanes
```

## Step 5: break a batch and fix it

```shell
python -m labs.week_41.demo batch
```

The lab plants six failures in 50 reports and makes the program crash once.
It ends with 46 done and 4 for a person to look at, and
`billed_more_than_once` is 0.

## Avoid these beginner mistakes

### Putting the date or a name at the top

Move anything that changes to the end of the prompt.

### Turning caching on and never looking

Check the reused tokens on the day you turn it on, and again after every
change to the prompt.

### Sending twenty requests at once to a cold cache

None of them can reuse the others' work. Send one, wait until its answer
starts, then send the rest.

### Counting on "usually an hour"

A batch may take 24 hours. If you need it sooner, plan what you will do when
it is late.

### Matching answers by their position

They come back in a mixed order. Use the ids.

## Practice questions

1. Why does an assistant send its instructions on every call?
2. What does a prompt cache reuse, and what does it not change?
3. Why must the unchanging part come first?
4. How can caching make a bill higher?
5. What does a breakpoint do?
6. When would you pay to store a prompt for longer?
7. What do you gain and what do you give up with a batch API?
8. Why does each request in a batch need its own id?
9. Which failures should you send again, and which not?
10. Where do you look to see whether caching works?

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>You pay for every token you send on every call, including repeated ones.</li>
<li>Prompt caching makes the repeated beginning of a prompt much cheaper. Put unchanging text first and changing text last.</li>
<li>Storing costs a little extra, so caching that is never reused raises the bill.</li>
<li>A batch API is half price for work that can wait up to 24 hours.</li>
<li>Give each item an id, keep a list of what you sent, and resend only what failed for a reason that may pass.</li>
<li>Check the usage numbers. A broken cache gives no error.</li>
</ul>
</div>

## Read alongside the lab

- [`labs/week_41/README.md`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_41)
  for every command and the exercises.
- [`labs/week_41/LOGIC.md`](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_41/LOGIC.md)
  for the exact rules.
- The [production version]({{ '/weeks/week-41/' | relative_url }}) for
  lifetimes, deadlines and rate limits. Prices on both pages were checked on
  22 December 2026 and will change.
