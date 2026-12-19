---
layout: week
week: 33
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-19
estimated_hours: 10
permalink: /weeks/week-33/beginner/
title: "Run a busy help desk for an LLM app"
description: Learn how to serve many users quickly and cheaply, one idea at a time, with a help-desk picture and a lab that measures every change.
summary: Answer repeated questions from a checked notebook, send easy questions to the junior and hard ones to the senior, keep the queue short, and prove every change with the same day's traffic.
kicker_primary: Beginner path
kicker_secondary: Latency, queues, caching, routing, streaming, budgets and gates
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-33/
---

## Before you start

This route is for someone who has built and evaluated a small LLM app but has
not served it to many people at once. You should be comfortable running Python
commands and reading JSON. You do not need a GPU; the lab runs on a laptop.
If tokens, caching or model routing are new, read the beginner route for
[Week 21]({{ '/weeks/week-21/beginner/' | relative_url }}) first. If noisy
metrics and gates are new, skim the beginner route for
[Week 32]({{ '/weeks/week-32/beginner/' | relative_url }}).

On your first pass, focus on the idea in each section and run the lab
commands. Treat vLLM, quantised models and the self-hosting maths as stretch
reading you can come back to.

| Time | Work | A small success to show |
| --- | --- | --- |
| Hour 1 | Learn the latency words | Explain TTFT and p95 to a friend |
| Hour 2 | Understand queues | Say why a busy system gets slow suddenly |
| Hour 3 | Meet the serving engine | Explain batching in one sentence |
| Hour 4 | Smaller models and self-hosting | Say when renting a GPU is cheaper |
| Hour 5 | Reuse the start of the prompt | Show the cost drop from reordering |
| Hour 6 | Cache answers safely | Explain one wrong answer a cache could give |
| Hour 7 | Junior and senior models | Explain what a cascade costs |
| Hour 8 | Streaming and limits | Read a 429 and a `length` finish |
| Hour 9 | Measure before and after | Fill in a before-and-after table |
| Hour 10 | Gate changes automatically | Show one blocked and one passing change |

The [Week 33 assessment]({{ '/assessments/week-33/' | relative_url }}) checks
these ideas with ten questions.

## A busy help desk

Imagine a supplier help desk. At first, one expert answers every question.
That is fine for five questions a day. At five questions a *second*, things go
wrong:

- a **queue** forms and people wait far longer than the answer takes;
- people ask the **same questions** again and again;
- most questions are **easy**, but the expert answers all of them;
- one company sends so many questions that **everyone else waits**.

A well-run desk adds a front counter. The person at the counter:

1. checks a **notebook of answers** already given (a cache);
2. sends easy questions to a **junior** and hard ones to the **senior**
   (a router);
3. lets the junior **ask the senior** when unsure (a cascade);
4. gives each company a **fair share** of the desk's time (a budget);
5. politely says "please come back in ten seconds" when the queue is too long
   (load shedding).

For an LLM app, that front counter is called a **gateway**. It sits between
your application and the models. This week you build one and measure what
each part does.

## The example assistant

The lab uses the supplier-policy assistant from Week 32. Its users ask about
payment terms, bank-detail changes, invoices, receipts, disputes and contract
renewals. Some questions are easy ("Which currencies can suppliers invoice
in?"); some are hard ("Our invoice was rejected for a missing purchase order,
but we already delivered. What are our options?").

There are two pretend models:

- **strong**: accurate on everything, slower and about ten times dearer;
- **cheap**: nearly as good on easy questions, much worse on hard ones.

All prices and speeds in the lab are made up for teaching. They have the right
shape, not real vendor values.

## Learn the latency words

When a chat app streams its answer, four times matter:

- **TTFT (time to first token)**: how long until the first word appears.
- **Inter-token latency**: the gap between words as they stream.
- **End-to-end latency**: how long until the last word.
- **Queue time**: how long the request waited before any work started.

### Why "average" is not enough

Suppose ten people wait 1 second and one person waits 30 seconds. The average
is 3.6 seconds, which describes nobody. Instead we use **percentiles**:

- **p50** (the median): half of requests are faster than this.
- **p95**: 95% are faster, 5% slower. This is the "bad day" number.
- **p99**: only 1% are slower.

To find p95 by hand: sort all the times, then take the value at position
"95% of the count, rounded up". With 600 requests that is the 570th value.

**Try it:** for the times 1, 2, 2, 3, 3, 3, 4, 5, 8, 20 seconds, the p50 is the
5th value (3 seconds) and the p90 is the 9th value (8 seconds).

One trap: if a cache answers many questions in a few milliseconds, p50 might
just be "cache speed". Always look at the model-only times as well.

## Why a busy system suddenly gets slow

A shop with one till handles customers fine until the arrival rate gets close
to how fast the cashier works. Then the line grows quickly. Going from half
busy to nearly fully busy does not make waits a little longer; it makes them
many times longer.

**Little's law** connects three numbers:

```text
people inside = arrivals per second × seconds each person stays
```

If 6 requests arrive per second and each takes 8 seconds, about 48 are being
handled at once. If one server can work on 32 at a time, you need at least 2,
and with sensible spare room (using about 70% of capacity) you need 3.

The lab prints this with:

```shell
python -m labs.week_33.demo capacity
```

The big lesson: anything that makes each request shorter, or sends fewer
requests to the model, helps as much as buying another server.

## Meet the serving engine (stretch)

If you run a model on your own GPU, a **serving engine** such as vLLM does the
work. Three ideas are enough for now:

- **Batching.** A GPU can work on many requests at the same time almost as
  cheaply as on one. **Continuous batching** lets new requests join and
  finished ones leave at every step, instead of waiting for a whole group to
  finish.
- **Two phases.** First the model reads the whole prompt (**prefill**), then it
  writes one token at a time (**decode**). Long prompts slow the first word;
  long answers slow the last word.
- **Reusing the start of the prompt.** If many requests begin with the same
  instructions, the engine can remember the work for that beginning and skip
  it next time (**prefix caching**).

Other features you will hear about: **chunked prefill** stops one huge prompt
from freezing everyone else, and **speculative decoding** lets a small helper
model guess a few tokens that the big model then checks all at once.

## Smaller models and renting GPUs (stretch)

A **quantised** model stores its numbers with fewer bits, for example 4 bits
instead of 16. It needs less memory and often runs faster, and it can lose a
little quality. Common kinds:

- **AWQ** and **GPTQ**: 4-bit versions for GPU servers such as vLLM.
- **FP8**: 8-bit, usually very close in quality, on newer GPUs.
- **GGUF** (for example **Q4_K_M**): the file type used by llama.cpp and
  Ollama, popular on laptops and CPUs.

Always re-test quality on the smaller version. The lab's `capacity` command
shows a picker that chooses the fastest version that fits in memory and loses
no more than two quality points.

**Renting a GPU or paying per token?** A rented GPU costs the same every hour,
busy or idle. Paying per token costs nothing when idle. Renting wins only with
lots of steady traffic, and only if you compare models of similar quality. In
the lab's made-up numbers, one GPU breaks even against the strong API at about
430 million tokens a month, but it never breaks even against the cheap API,
because at 40% busy it cannot even produce enough tokens.

## Reuse the start of the prompt

Every request to the assistant starts with the same 2,000-token instructions,
followed by the question and retrieved passages. Providers and engines can
reuse that shared beginning, but only if it is **exactly** the same every time.

The rule: **put the parts that never change first, and the parts that change
last.** A date or request number at the very top breaks reuse for every
request.

The lab's `prefix-first` setting changes only this order. Run:

```shell
python -m labs.week_33.demo compare
```

and find the `prefix-first` row. About three quarters of input tokens are
reused, cost per request roughly halves, and the first word arrives sooner.
Nothing about the answers changes, which makes this the safest improvement of
the week.

## Cache answers safely

A **response cache** is the help desk's notebook: if the question was answered
before, give the same answer without asking the model.

### Exact cache

An **exact cache** matches the same question text after small clean-ups
(lower case, extra spaces and the final question mark removed). Its key must
include everything that could change the right answer:

- **who is asking** (two companies may have different contracts);
- **which version of the policy documents** was used;
- **which version of the prompt** produced the answer.

If any of these change, the old answer must not be reused. Putting the
versions in the key does this automatically.

Two more rules: never save an answer that was cut short, and only save an
answer once it is finished.

### Semantic cache, and how it goes wrong

A **semantic cache** matches questions that *mean* the same thing, using
embeddings: "Hello! How fast are small-business suppliers paid?" can reuse the
answer to "How fast are small-business suppliers paid?".

Here is the danger. These two questions look almost the same to an embedding
model, but need different answers:

- "Is a receipt needed for expenses **under** 25 euros?"
- "Is a receipt needed for expenses **over** 25 euros?"

In the lab they are *closer* together than two genuine rewordings of the same
question. A loose cache will happily give the "under" answer to the "over"
question. That is a **false hit**: fast, cheap and wrong.

The lab protects against this in three ways: a strict closeness limit, a check
that the cache only looks inside the same company and versions, and an
**entity guard** that refuses a match when numbers or words like *under*,
*over*, *small* or *standard* differ.

The lab's `gateway-loose-cache` setting shows what happens without them. Its
costs and speeds look wonderful, and about one request in six gets an answer
to a different question.

## Junior and senior models

A **router** decides which model answers. The lab gives each question a simple
"how hard does this look?" score from its length and words like *compare*,
*explain* or *deadline*. Easy-looking questions go to the cheap model.

How do you pick the cut-off? Not by guessing. You take a set of questions where
you know whether each model got the answer right, and choose the cut-off that
keeps quality above your floor while using the cheap model as much as
possible:

```shell
python -m labs.week_33.demo calibrate
```

### When the junior asks the senior

Some hard questions look easy ("Rejected invoice, no PO, goods delivered. What
now?"). A **cascade** lets the cheap model answer first and, if it seems
unsure, asks the strong model too. The cost: those requests pay for two
answers and the person waits for both.

The lab's `gateway-no-cascade` setting removes the cascade. It is cheaper, and
quality falls below the floor. Saving money by giving worse answers is not a
saving.

## Streaming and limits

**Streaming** sends the answer word by word, so people see something quickly.
It does not make the answer cheaper. Three details matter:

- the last message says **why** the answer ended: `stop` (finished) or
  `length` (cut off by the word limit, which counts as a failure);
- if the person closes the page, **stop generating**: nobody will read those
  tokens, but you still pay for them;
- check the text for problems **before** it reaches the screen, not after.

**Limits** keep the desk fair:

- a **maximum question size** and **maximum answer length** per request;
- a **token budget** per company per minute; when it runs out, the gateway
  answers **429 Too Many Requests** with a **Retry-After** header saying when to
  try again;
- a **queue limit**, so people get a quick "try again soon" instead of waiting
  forever.

Cache hits do not use the budget, because they do not call the model.

Try the real service:

```shell
uvicorn labs.week_33.service:app --port 8033
python -m labs.week_33.loadtest --base-url http://localhost:8033/v1 --rate 10 --requests 120
```

The load tester prints how many requests hit each cache, and the p50, p95 and
p99 for first word and full answer.

## Measure before and after

A fair comparison sends **exactly the same traffic** to the old and new
setups. The lab's traffic looks like a real help desk: arrivals come in random
bursts, a few questions are very popular, many are reworded, some include an
invoice number that makes them unique, and a few are tricky near-misses. Each
setup runs on five different random days (seeds).

One more fairness rule for real load tests: send requests on a fixed schedule,
whatever happens. If your tester waits for each answer before sending the next
question, it sends less traffic exactly when the system is slow, and hides the
problem.

Here is the lab's before-and-after table (averages over five seeds):

| Setup | p95 | First word, p95 | Cost per request | Quality |
| --- | --- | --- | --- | --- |
| everything to strong (before) | 14.0 s | 3.8 s | $0.0106 | 0.975 |
| prompt reordered | 12.9 s | 2.3 s | $0.0053 | 0.975 |
| full gateway (after) | 7.5 s | 1.6 s | $0.0013 | 0.975 |

Cost fell by almost nine tenths and the slow tail roughly halved, with the same
quality.

## Gate changes automatically

Speeds and costs wobble from run to run, just like quality scores did in Week
32. So the lab's **gate** compares a new setup with a saved **baseline** on the
same five seeds, one seed at a time, and only fails when the change is bigger
than the normal wobble. Some rules have hard lines that no wobble excuses:
quality must stay at or above 0.95, and almost no false hits are allowed.

```shell
python -m labs.week_33.demo gate --candidate gateway               # passes
python -m labs.week_33.demo gate --candidate gateway-loose-cache   # fails: wrong answers
python -m labs.week_33.demo gate --candidate gateway-no-cascade    # fails: quality
```

Each command prints every rule and whether it passed, and exits with `1` when
the gate fails. CI uses that exit code to block a pull request. Notice that the
two failing setups are *cheaper and faster*. A gate that only watched the bill
would have let both through.

## Run the whole lab

```shell
python -m labs.week_33.demo smoke
python -m pytest tests/test_week33_serving.py -q
```

The smoke command runs everything CI runs and stops with an error if any
result is not what the lesson says.

## Words to remember

| Word | Meaning |
| --- | --- |
| Gateway | The front counter between your app and the models |
| TTFT | Time until the first word appears |
| p95 | The time 95% of requests beat |
| Queue | Requests waiting for a free slot |
| Little's law | In flight = arrivals per second × seconds each |
| Continuous batching | Requests join and leave the GPU's batch at every step |
| Prefix caching | Reusing work for an identical prompt beginning |
| Quantisation | Storing model numbers with fewer bits |
| Exact cache | Reuse an answer for the same cleaned-up question |
| Semantic cache | Reuse an answer for a question with similar meaning |
| False hit | A cached answer to a different question |
| Router | Picks the cheap or strong model |
| Cascade | Cheap first, strong when the cheap answer looks unsure |
| Token budget | How many tokens a tenant may use per minute |
| 429 | "Too many requests, try again later" |
| Gate | An automatic check that blocks a change that made things worse |

## Check yourself

1. Why is p95 more useful than the average for latency?
2. A system is 85% busy. Why can 10% more traffic more than double the time requests take?
3. Why must a cache key include the prompt version?
4. Give an example of a semantic-cache false hit.
5. What does a cascade cost, in money and in time?
6. What does `finish_reason: length` tell you, and what should you do?
7. Why should a load tester send requests on a fixed schedule?
8. Name one change that would make costs fall and still fail the gate.

When you can answer these, move to the
[production version]({{ '/weeks/week-33/' | relative_url }}) or take the
[Week 33 assessment]({{ '/assessments/week-33/' | relative_url }}).
