---
layout: "week"
status: "approved"
version: "1.0.0"
last_reviewed: "2026-12-22"
header_context: "Interview practice"
back_label: "Timed builds"
back_url: "/interview-prep/timed-builds/"
toc_heading: "On this page"
pagination_label: "Timed builds"
pagination_url: "/interview-prep/timed-builds/"
title: "Build a model gateway"
description: "A 60-minute async coding round without AI: concurrency limits, retries, fallback, deadlines and token budgets in one small class."
summary: "Six teams call model providers directly and take each other down. Build the one class they will call instead, and make it correct when things happen at the same time."
permalink: "/interview-prep/timed-builds/model-gateway/"
kicker_primary: "60 minutes"
kicker_secondary: "No AI"
current_label: "Build a model gateway"
---
## The brief

> "Six product teams call model providers directly. During an incident they all retry at once and make it worse. One team spent the whole month's budget in a day. And some calls just hang. Build a gateway they can all use. One class is fine."

You write `Gateway.complete` and `Gateway.remaining`. Providers are async functions that you are given.

<div class="lesson-objectives">
<p class="lesson-objectives-label">This build practises</p>
<ul>
<li>holding a scarce slot for as short a time as possible;</li>
<li>one deadline for a whole request;</li>
<li>checking and reserving in one step; and</li>
<li>cleaning up on success, failure and cancellation.</li>
</ul>
</div>

## Set up

You need Python 3.13 and a copy of the [Prep repository](https://github.com/kogantisasank831-ux/Prep). Nothing else to install, and no model or API key.

```shell
python -m labs.timed_builds.demo start model-gateway
python -m labs.timed_builds.demo check model-gateway
python -m labs.timed_builds.demo grade model-gateway
```

`start` copies the starter to `my-builds/model-gateway/` and starts the clock. `check` runs the visible checks as often as you like. Run `grade` once, when the time is up: it adds the hidden checks. The checks use an event loop with a fake clock, so a 60-second wait finishes at once. Use the loop's `time()` and not the `time` module.

<section class="lesson-objectives build-timer" data-build-timer data-minutes="60" aria-label="Clock plan">
<p class="lesson-objectives-label">Clock plan: 60 minutes</p>
<p class="ir-timer" data-timer-clock data-timer-controls role="timer" aria-live="off" hidden></p>
<ol>
<li data-until="8"><strong>0 to 8 min: Read and ask.</strong> Order the rules by how they nest: budget, deadline, provider, attempt, slot.</li>
<li data-until="15"><strong>8 to 15 min: Shape.</strong> Write the nesting as comments before any code.</li>
<li data-until="42"><strong>15 to 42 min: Build.</strong> One provider, then the slot, retries, the deadline, fallback and the budget.</li>
<li data-until="54"><strong>42 to 54 min: Two at once.</strong> For each <code>await</code>, ask what another request could do while you wait.</li>
<li data-until="60"><strong>54 to 60 min: Close.</strong> Say what happens in this class when a provider is down for an hour.</li>
</ol>
<div class="ir-controls" data-timer-controls hidden>
<button class="cheat-sheet-button ir-primary" type="button" data-timer-toggle>Start the clock</button>
<button class="cheat-sheet-button" type="button" data-timer-reset>Reset</button>
</div>
<p class="build-timer-status" data-timer-status aria-live="polite"></p>
</section>

## What to ask first

Decide what you would ask before you open these. In a real round the interviewer would give you the answers below.

<details class="build-hint">
<summary>Is this one process or many?</summary>
<p>One process for now. Expect a question about many.</p>
</details>
<details class="build-hint">
<summary>If a budget is short, may a request run with fewer tokens?</summary>
<p>No. Refuse it, so the team sees the problem.</p>
</details>
<details class="build-hint">
<summary>Is a request that failed after the provider did some work free?</summary>
<p>For this build, yes. In real life the provider may still charge you.</p>
</details>

## What it must do

The full rules are at the top of `build.py`. In short:

- Limit the calls that run together, and hold no slot while waiting to retry.
- Retry only what is worth retrying, then move to the next provider.
- One deadline covers the queue, the calls and the waits.
- A budget holds even when requests arrive together, and failures cost nothing.

While the clock runs you can see these checks:

- one request works and costs its real tokens (6 points)
- the limit is reached, never passed (10 points)
- retries wait for backoff or retry_after (9 points)

## Hints

Open one only when you have been stuck for five minutes. Interviewers give hints too, and taking one well costs little.

<details class="build-hint">
<summary>The slot is held during the wait. How do I let go?</summary>
<p>Put the <code>await asyncio.sleep(...)</code> outside the <code>async with semaphore</code> block. The attempt needs the slot. The wait does not.</p>
</details>
<details class="build-hint">
<summary>How do I stop a call that never returns?</summary>
<p><code>asyncio.timeout_at(deadline)</code> around everything cancels whatever is running inside it. One scope is enough, and it covers the wait for a slot too.</p>
</details>
<details class="build-hint">
<summary>Two requests both passed the budget check. Why?</summary>
<p>There was an <code>await</code> between the check and the subtraction. In asyncio nothing else runs between two lines without an <code>await</code>, so check and reserve together, then settle at the end.</p>
</details>

## After the clock stops

> Everything below gives the answers away. Grade your attempt first.

### Your automated score

| Check | Points | When you see it |
| --- | ---: | --- |
| one request works and costs its real tokens | 6 | while you work |
| the limit is reached, never passed | 10 | while you work |
| retries wait for backoff or retry_after | 9 | while you work |
| the next provider takes over, then a clear error | 7 | only in the grade |
| a bad request fails at once | 6 | only in the grade |
| waiting to retry does not hold a slot | 8 | only in the grade |
| the deadline covers queueing, calls and waits | 9 | only in the grade |
| requests together cannot pass the budget | 9 | only in the grade |
| cancelling gives back slot and tokens | 6 | only in the grade |

Add your own score out of 30 from the [scoring sheet]({{ '/interview-prep/timed-builds/' | relative_url }}#score-the-session).

<figure class="lesson-figure">
{% include figures/timed-builds/model-gateway.svg %}
<figcaption><strong>Outside to inside.</strong> Get this order right and most of the rules follow from it.</figcaption>
</figure>

### How the model solution works

The budget is reserved first and settled last. The `finally` block runs for a success, a failure and a cancellation, so there is one line to get right:

```python
    async def complete(self, tenant: str, prompt: str, max_tokens: int) -> Reply:
        # No await between the check and the reservation, so requests that arrive
        # together cannot both spend the same tokens.
        if max_tokens > self.remaining(tenant):
            raise BudgetExceeded(tenant)
        self._available[tenant] -= max_tokens
        spent = 0
        try:
            reply = await self._within_deadline(prompt, max_tokens)
            spent = reply.tokens
            return reply
        finally:
            # Runs for success, failure and cancellation alike.
            self._available[tenant] += max_tokens - spent
```

The attempt holds a slot only while the provider is working. The wait sits outside the `async with`:

```python
                    async with self._slots:
                        return await provider(prompt, max_tokens)
                except ProviderError as error:
                    if not error.retryable:
                        raise
                    last_error = error
                if attempt + 1 < self._max_attempts:
                    # The slot is free again here, so waiting blocks nobody.
                    await self._back_off(attempt, last_error.retry_after, deadline)
```

`_back_off` refuses to start a wait that would reach the deadline. A caller who gets the error now can still do something useful with the time.

### Common wrong turns

| What people do | What it costs |
| --- | --- |
| Sleeping inside the semaphore block | During an incident every slot is held by a request that is only waiting. Healthy requests queue behind them. |
| A timeout for each attempt and none for the request | Three attempts on two providers at 10 seconds each is a minute, plus the waits. |
| Subtracting tokens after the reply | Requests that arrive together all pass the check before any of them pays. |
| Releasing the budget in `except Exception` | Cancellation is not an `Exception`. Each cancelled request keeps its tokens for ever. |

### What separates the levels

| Level | What it looks like here |
| --- | --- |
| Not yet | One request works, with retries. Nothing has been said about two requests at once. |
| Solid | Meets the rules, and can point at every `await` and say what could change there. |
| Strong | Also explains the limits of this class: several processes, a provider that charges for failures, and retries on top of a client that retries too. |

### Follow-up questions

Answer aloud before you open each one.

<details class="build-hint">
<summary>You now run eight copies of this gateway. What breaks?</summary>
<p>Each copy has its own slots and budgets, so the real limits are eight times higher. Move the budget to a shared store with one atomic reserve step, such as a conditional update or a Redis script. For concurrency, give each copy a share of the limit or use a shared limiter.</p>
</details>
<details class="build-hint">
<summary>A provider is down for an hour. What does this class do to users?</summary>
<p>Every request spends its attempts and waits on the dead provider before it moves on. A circuit breaker would skip the provider after repeated failures and test it again from time to time.</p>
</details>
<details class="build-hint">
<summary>One team sends long requests and fills every slot. How do you protect the others?</summary>
<p>The budget limits tokens, not slots. Give each tenant its own smaller limit, or queue fairly so that each tenant gets a turn.</p>
</details>
<details class="build-hint">
<summary>Can you fall back from one model to another safely?</summary>
<p>Only if someone has tested the prompt on both. Run the same eval set against each provider, and record which one answered so that a drop in quality can be traced.</p>
</details>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why does the solution subtract <code>max_tokens</code> before the call and give the rest back later?</legend>
<label class="lesson-check-option"><input type="radio" name="tb-model-gateway" value="0"><span>Providers charge for <code>max_tokens</code></span></label>
<label class="lesson-check-option"><input type="radio" name="tb-model-gateway" value="1"><span>It is faster than a lock</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="tb-model-gateway" value="2"><span>So that requests in flight count against the budget</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-model-gateway" value="3"><span>To make retries cheaper</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Until a reply arrives nobody knows its real cost. Reserving the most it could cost means that requests running together can never pass the budget, whatever they turn out to use.</p>
</details>
</div>

<div class="lesson-recap">
<p class="lesson-recap-label">Take away</p>
<ul>
<li>Work out the nesting first: budget, deadline, provider, attempt, slot.</li>
<li>An <code>await</code> is a place where the world can change. Check and act on the same side of it.</li>
<li>Use <code>finally</code> for anything you must give back, because cancellation skips <code>except Exception</code>.</li>
</ul>
</div>

Revise with [Week 12]({{ '/weeks/week-12/' | relative_url }}) on async services, [Week 20]({{ '/weeks/week-20/' | relative_url }}) on reliability and [Week 33]({{ '/weeks/week-33/' | relative_url }}) on serving at scale. The model solution and the checks are in [`labs/timed_builds/model_gateway`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/timed_builds/model_gateway).
