---
layout: week
week: 41
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-22
estimated_hours: 8
permalink: /weeks/week-41/
title: "Live model APIs: prompt caching and batching"
description: Cut the cost of agents and bulk jobs on hosted model APIs. Place cache breakpoints, choose a lifetime, find out why a request missed, run work through the OpenAI and Claude batch APIs, and recover from partial failure without paying twice.
summary: Hosted APIs offer two large discounts that change no answers. Prompt caching charges a fraction of the price for a prefix the provider has already processed, and batch APIs charge half for work that can wait. Both fail silently when used carelessly. A changed line at the top of a prompt can make caching dearer than no caching, and a batch job that crashes at the wrong moment can be paid for twice.
kicker_primary: Live model APIs
kicker_secondary: Prompt caching, batch APIs, and the bill
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-41/beginner/
---

## One agent, two very different bills

Coppergate Appliances, a fictional repair company, runs an agent called
BenchMate on a hosted model API. A technician describes a fault, and the
agent looks up parts, reads error logs and suggests a repair. Every model
call carries the tool definitions, the repair policy and the service manual:
14,000 tokens before the conversation starts.

A typical run makes 12 model calls. Because the API is stateless, each call
sends everything again, so one run sends 238,080 input tokens. At $2 per
million that is $0.48. The team turned on prompt caching and expected most of
it to disappear. The bill went *up*, to $0.60.

The cause was one line near the top of the system prompt: `Now: 14:32:07`. It
changed on every call, so nothing after it could be reused, and the team paid
the surcharge for writing a new cache entry every time. With the clock
removed and two breakpoints in the right places, the same run costs $0.09.

This week is about that difference. You already know how to build an agent, so
the agent stays fixed. What changes is how you send its requests.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>order a prompt and place breakpoints so that an agent loop reads its history from the cache;</li>
<li>choose a cache lifetime from the gap between requests and work out its break-even point;</li>
<li>read cache usage from the OpenAI and Claude APIs without double counting;</li>
<li>find the cause of a cache miss by comparing two consecutive requests;</li>
<li>decide between the synchronous and batch lanes, with and without caching;</li>
<li>run a batch job that survives partial failure, shuffled results and a crash; and</li>
<li>meet a deadline with a batch API that promises only 24 hours.</li>
</ul>
</div>

## Before you start

This week builds on two earlier ones and does not repeat them.
[Week 21]({{ '/weeks/week-21/' | relative_url }}) introduced prefix caching
and the rule *stable content first*.
[Week 33]({{ '/weeks/week-33/' | relative_url }}) covered response caches,
routing, and how a serving engine reuses prefixes inside your own GPU. Here
the provider runs the cache and the queue, and you control them only through
request parameters. If the terms are new, start with the
[beginner version]({{ '/weeks/week-41/beginner/' | relative_url }}).

Four similar names are easy to mix up:

| Name | What it does | Where you met it |
| --- | --- | --- |
| Response cache | Returns a stored answer and skips the model | Week 33 |
| Prompt cache | Still runs the model, but reuses the processed prefix | this week |
| Continuous batching | The engine runs many live requests in one GPU step | Week 33 |
| Batch API | You hand over a file of requests and collect results later | this week |

The [Week 41 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_41)
simulates both providers' documented rules, so it runs offline and costs
nothing. Two optional scripts call the real APIs with your own key. The
[Week 41 assessment]({{ '/assessments/week-41/' | relative_url }}) draws ten
balanced questions from a bank of 100.

Prices, limits and parameters in this lesson were read from the providers'
documentation on **22 December 2026**. They change often. Learn the shape of
the arithmetic, and look up the numbers again before you use them.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | Layout and breakpoints | your own prompt sorted from stable to changing |
| Hour 2 | Lifetimes and break-even | the gap between requests for one real route |
| Hour 3 | Usage and the bill | one function that prices both providers' payloads |
| Hour 4 | Finding misses | a diff of two consecutive requests |
| Hour 5 | Batch or not | a lane table for one of your jobs |
| Hour 6 | A batch that survives failure | the ledger states after a simulated crash |
| Hour 7 | Deadlines and rate limits | a cut-over time with its cost |
| Hour 8 | Monitoring and review | two alerts and a written decision |

## How a provider's prompt cache works

A model processes a prompt from left to right. The work done for the first
10,000 tokens depends only on those tokens, so the provider can keep it and
reuse it for the next request that starts with exactly the same ones. Five
rules follow, and nearly every caching bug breaks one of them.

1. **The match is an exact prefix.** One changed character stops the match at
   that point. Everything after it is processed again.
2. **Order matters.** On Claude the order is tools, then system prompt, then
   messages. Changing a tool description invalidates all three.
3. **Entries are written at breakpoints.** A breakpoint marks the end of a
   prefix worth keeping. No breakpoint there, no entry there.
4. **Short prefixes are ignored silently.** The minimum is 512 tokens on
   Claude Sonnet 5.6 and 1,024 on GPT-5.6 and later. Below it you get no
   error and no caching.
5. **Entries expire.** Reads are cheap only while the entry is alive.

Caching does not change the answer. The model sees the same prompt, and only
the price and the time to the first token change.

### What it costs

| | Claude Sonnet 5.6 | GPT-6.2 Sol |
| --- | --- | --- |
| Normal input, per million tokens | $2.00 | $2.00 |
| Cache read | $0.10 (0.05×) | $0.10 (0.05×) |
| Short write | $2.50 for 5 minutes (1.25×) | $2.50 for 30 minutes (1.25×) |
| Long write | $4.00 for 1 hour (2×) | $5.00 for 12 hours (2.5×) |
| How you mark a prefix | `cache_control` on a block, or once at the top level | automatic, or `prompt_cache_breakpoint` on a block |
| Most writes per request | 4 | 4 |

Both list the same base price, which makes the rules easy to compare. Other
models differ: reads cost 0.1× on Claude Haiku 5.5 and GPT-6 Luna, and OpenAI
models before GPT-5.6 have no write charge and different controls.

The write surcharge is the part people forget. Caching is a bet that somebody
will read the entry before it expires. Lose the bet every time and you pay
25% more than if you had never cached.

## Lay out the prompt and place breakpoints

Sort everything you send by how often it changes, and put the most stable
part first:

1. tool definitions, in a fixed order;
2. system policy and long reference documents;
3. the conversation so far, only ever added to; and
4. the newest message, with any clock, user name or request id.

Then mark two places: the end of the static part, and the end of the
conversation.

<figure class="lesson-figure">
{% include figures/week-41/layout.svg %}
<figcaption><strong>Figure 1.</strong> Breakpoint 1 protects the part that all sessions share. Breakpoint 2 moves forward each turn. A clock above the policy makes everything after it new.</figcaption>
</figure>

On Claude, an explicit marker covers the static part, and a top-level
`cache_control` marks the newest block for you:

```python
response = client.messages.create(
    model="claude-sonnet-5-6",
    max_tokens=4_000,
    cache_control={"type": "ephemeral"},            # breakpoint 2: moves with the tail
    tools=TOOLS,                                    # fixed order, fixed text
    system=[
        {"type": "text", "text": POLICY},
        {"type": "text", "text": MANUAL,
         "cache_control": {"type": "ephemeral"}},   # breakpoint 1: tools + system
    ],
    messages=history,                               # append only
)
```

OpenAI does the tail for you. By default it places one implicit breakpoint at
the end of the latest eligible message, and you add an explicit one after the
static part. Top-level `instructions` cannot carry a breakpoint, so put the
shared text in a developer message:

```python
response = client.responses.create(
    model="gpt-6.2-sol",
    tools=TOOLS,
    prompt_cache_options={"mode": "implicit", "ttl": "30m"},
    input=[
        {"role": "developer", "content": [
            {"type": "input_text", "text": POLICY + MANUAL,
             "prompt_cache_breakpoint": {"mode": "explicit"}},
        ]},
        *history,
    ],
)
```

### What each layout costs

The lab sends the same 12-call run through six layouts:

| Layout | Input tokens | Read from cache | Input cost |
| --- | ---: | ---: | ---: |
| No caching | 238,080 | 0% | $0.476 |
| Clock near the top | 238,320 | 0% | $0.596 |
| Breakpoint after the static part only | 238,080 | 65% | $0.191 |
| **Static part and tail** | 238,080 | 89% | **$0.085** |
| Same, but old tool results dropped | 208,960 | 77% | $0.135 |
| Same, but 40 small blocks added per turn | 238,080 | 65% | $0.226 |

Three rows deserve a closer look.

**Static part only** leaves money behind. An agent's history grows on every
call and is sent again on every call. By the last call it is 11,560 tokens,
nearly as large as the manual.

**Dropping old results** sends 12% fewer tokens and costs 58% more. Once the
window starts to slide, the history no longer begins the same way, so only
the static part can be read. Trimming is still right when the context is
nearly full or old results distract the model. Do it rarely and in one large
step, so that you pay for one rewrite and not for one on every call.

**Forty small blocks** hits a Claude rule. Each breakpoint looks back at most
20 positions, counting itself, for an earlier entry. A turn that adds more
than that puts the last entry out of reach. A run of consecutive tool calls
counts as one position, and so does a run of tool results, so ordinary
parallel tool use is safe. If one turn really adds dozens of blocks, place an
extra breakpoint part-way. OpenAI's guide describes comparing earlier
breakpoints and message endings instead, so this row costs $0.085 there.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An agent puts the current time in the first line of its system prompt and has a breakpoint after the manual. What does caching do to its input bill?</legend>
<label class="lesson-check-option"><input type="radio" name="w41-q1" value="0"><span>It cuts it by about 80%.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41-q1" value="1"><span>It leaves it unchanged, because a miss is free.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w41-q1" value="2"><span>It raises it by about 25%, because every call writes a new entry that nothing reads.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41-q1" value="3"><span>It causes an error on the second call.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> A miss is not free once a breakpoint is present. Each call pays the 1.25× write price for a prefix that no later call will match. Move the time into the newest message.</p>
</details>
</div>

### Keep the history append-only

Most accidental edits to history come from helpful code:

- rebuilding the tool list from a dictionary or a set, in a different order;
- writing JSON without a fixed key order;
- adding a reminder to an old message and removing it on the next call;
- summarising after every turn; or
- choosing a cheaper model for one step, since caches belong to one model.

If instructions must change in the middle of a conversation, add them at the
end. Recent Claude models accept a `system` message inside `messages` for this
purpose, which leaves everything before it cached. Send model output back
exactly as you received it, including any thinking blocks. Settings count as
well: changing the reasoning effort between calls invalidates cached messages
on Claude and reduces reuse on OpenAI, so fix it per route.

## Choose a lifetime

A read restarts the clock on Claude's entries and on OpenAI's 30-minute ones.
Steady traffic therefore keeps the short lifetime alive for as long as it
lasts, and the only question is the longest normal **gap** between requests
that share the prefix.

<figure class="lesson-figure">
{% include figures/week-41/lifetime.svg %}
<figcaption><strong>Figure 2.</strong> Measure the gap from the start of one request to the start of the next. A four-minute answer uses up four of the five minutes.</figcaption>
</figure>

Twelve requests that share a 14,000-token prefix cost this much on Claude:

| Gap | No cache | 5-minute | 1-hour | Best |
| --- | ---: | ---: | ---: | --- |
| 2 min | $0.341 | $0.055 | $0.076 | 5-minute |
| 10 min | $0.341 | $0.425 | $0.076 | 1-hour |
| 45 min | $0.341 | $0.425 | $0.076 | 1-hour |
| 90 min | $0.341 | $0.425 | $0.677 | no cache |

Look at the last row. A one-hour cache on traffic that arrives every 90
minutes doubles the bill.

**Break-even** is quick to work out. With a write price `w`, a read price `r`
and a normal price of 1, `n` requests inside one lifetime cost `w + (n − 1)r`
with caching and `n` without. For the short lifetime the second request
already pays it back: 1.25 + 0.05 is less than 2. The long lifetimes need
three: 2 + 0.05 is more than 2, but 2 + 0.10 is less than 3.

You can also mix them. Give the shared manual the long lifetime and the
conversation the short one. Claude requires longer lifetimes to come before
shorter ones in the prompt.

OpenAI's 12-hour entry is different in one way. Its guide says that a
30-minute read of such an entry does not restart the 12 hours, and it does
not promise that any read does. Plan for a new write about every 12 hours.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Technicians open a session about every 20 minutes. All sessions share a 14,000-token prefix on Claude. Which setting is cheapest for that prefix?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w41-q2" value="0"><span>The 1-hour lifetime, because every session arrives while the entry is alive and restarts it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41-q2" value="1"><span>The 5-minute lifetime, because its write is cheaper.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41-q2" value="2"><span>No caching, because the gap is longer than 5 minutes.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41-q2" value="3"><span>Both lifetimes on the same block.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> At a 20-minute gap the 5-minute entry has always expired, so every session pays 1.25×. The 1-hour entry is written once at 2× and then read at 0.05×.</p>
</details>
</div>

### Warm the cache before a burst

An entry can be read only after the request that writes it has started to
answer. If 20 workers start at the same moment, none of them can use the
others' work.

<figure class="lesson-figure">
{% include figures/week-41/fanout.svg %}
<figcaption><strong>Figure 3.</strong> Send one request, wait for its first token, then release the rest.</figcaption>
</figure>

Both providers can also fill the cache without generating an answer. On
Claude, send `max_tokens=0` with the breakpoint on the shared part and the
same thinking and effort settings as real traffic. On OpenAI, set `prewarm`
to true in `prompt_cache_options`. Use this before a known burst, or at the
start of the working day when the first user would otherwise wait. Do not run
it on a timer while real traffic is already keeping the entry warm.

## Read the usage fields correctly

You cannot see a cache hit in the answer. You can see it in `usage`, and the
two providers count differently:

| | Claude | OpenAI (Responses API) |
| --- | --- | --- |
| `input_tokens` means | only the tokens after the last breakpoint | the whole prompt |
| Read from cache | `cache_read_input_tokens` | `input_tokens_details.cached_tokens` |
| Written to cache | `cache_creation_input_tokens` | `input_tokens_details.cache_write_tokens` |
| Whole prompt | add all three | `input_tokens` |
| Normal-price tokens | `input_tokens` | `input_tokens` minus read minus written |

A dashboard that treats the two the same way is wrong for one of them. It
either misses most of Claude's input or charges OpenAI's cached tokens twice.
Convert both into one shape at the edge of your system, as `usage.py` does:

```python
claude: Usage(fresh=200, read=9_000, written={"5m": 500, "1h": 300}, output=50)
openai: Usage(fresh=200, read=9_000, written={"30m": 500, "12h": 300}, output=50)
```

A healthy agent loop has a clear signature. After the first call, `read` is
the whole previous prompt and `written` is only the newest turn:

<figure class="lesson-figure">
{% include figures/week-41/growth.svg %}
<figcaption><strong>Figure 4.</strong> Reads grow with the conversation while writes stay flat. The lab's <code>calls</code> command prints this for every layout.</figcaption>
</figure>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A Claude response reports <code>input_tokens: 50</code>, <code>cache_read_input_tokens: 14,000</code> and <code>cache_creation_input_tokens: 950</code>. How long was the prompt?</legend>
<label class="lesson-check-option"><input type="radio" name="w41-q3" value="0"><span>50 tokens</span></label>
<label class="lesson-check-option"><input type="radio" name="w41-q3" value="1"><span>14,000 tokens</span></label>
<label class="lesson-check-option"><input type="radio" name="w41-q3" value="2"><span>14,050 tokens</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w41-q3" value="3"><span>15,000 tokens</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> On Claude the three fields do not overlap, so you add them. On OpenAI, <code>input_tokens</code> would already be 15,000 and the other two would be parts of it.</p>
</details>
</div>

## Find out why a request missed

Take two consecutive requests from the same conversation. In a healthy loop
the earlier prompt reappears, unchanged, at the start of the later one. The
first difference is the cause. The lab's `doctor` command does this for
planted faults:

| Symptom | First difference | Usual cause in code |
| --- | --- | --- |
| Nothing is read, ever | near the top of the system prompt | a clock, request id or user name |
| Nothing is read after a deploy | tool definitions | tools rebuilt in another order, or a description edited |
| Only the static part is read | an old message | history trimmed, summarised or written differently |
| Nothing is read on some steps | model name | a router or a fallback chose another model |
| Only the static part is read, and no text differs | none | more than 20 positions added in one turn |
| Nothing is read, and no text differs | none | expired, below the minimum, or sent in parallel |

Compare the requests as they were sent, not the variables that built them.
Library code can reorder keys after you have looked.

Claude can do the comparison for you. Send a `diagnostics` object on every
request, with `previous_message_id` set to `None` at first and to the previous
response's id after that. The response then names the part that changed, such
as `system_changed` or `tools_changed`. The OpenAI SDK has a comparable
`comparison_response_id` option; check that it is enabled for you before you
rely on it.

Two causes live outside the prompt. Caches are never shared between
organisations, and on the Claude API they are also separate per workspace, so
splitting traffic between workspaces splits the cache. On OpenAI, entries
live on individual machines and busy traffic can spill over to another one,
so even a perfect prompt will not hit every time.

## Batch APIs: half price for patience

The nightly job is a different kind of work. It labels 2,400 service reports
with a fault type and a safety flag, using one 3,200-token rubric. Nobody is
waiting. Both providers take a set of requests, run them within 24 hours and
charge half the normal price for input, output and cache tokens.

| | Claude Message Batches | OpenAI Batch API |
| --- | --- | --- |
| You send | a list of `custom_id` and `params` | a JSONL file with `custom_id`, `method`, `url` and `body` |
| Largest batch | 100,000 requests or 256 MB | 50,000 requests or 200 MB, one model per file |
| Time | most finish within an hour, at most 24 hours | at most 24 hours |
| Results kept for | 29 days after creation | 30 days by default |
| Failed requests | in the same results, with a type | in a separate error file |
| Limits | a separate pool from live traffic | a separate pool, with a cap on queued tokens |
| Not available | streaming, `max_tokens=0` | streaming |

The separate limits are a benefit in themselves. A backfill sent through the
live endpoint competes with your users for the same tokens per minute. A
batch does not.

<figure class="lesson-figure">
{% include figures/week-41/choose.svg %}
<figcaption><strong>Figure 5.</strong> The first question is who is waiting. An agent's next step counts as someone waiting.</figcaption>
</figure>

Good candidates are evaluation runs, labelling, backfills after a prompt
change, summaries of yesterday's calls and embeddings for a new index. A poor
candidate is an agent that uses *your* tools. A batch request cannot stop to
call your code, so each step becomes a whole batch, and six steps could take
six days in the worst case. When there is no hurry, you can
still run a thousand agents in rounds, with one batch per step, but ask first
whether the task needs an agent at all.

### Caching and batching together

The discounts multiply, so it is tempting to add breakpoints to every batch.
Look at the numbers first:

<figure class="lesson-figure">
{% include figures/week-41/lanes.svg %}
<figcaption><strong>Figure 6.</strong> The same 2,400 requests in six lanes. Hit rates inside a batch are an assumption that you must measure.</figcaption>
</figure>

Two results surprise most people:

- **Synchronous with caching beats a batch without it**, $5.82 against
  $10.20. When a long prefix is shared, caching is worth more than the batch
  discount.
- **Caching inside a batch can lose money.** Requests in a batch run
  concurrently and in any order, so hits are best effort. Anthropic reports
  that users typically see 30% to 98%. At 30% with the one-hour lifetime the
  job costs $13.39, more than the $10.20 it costs with no breakpoints.

The break-even hit rate tells you which side you are on:

```text
break-even = (write price − normal price) / (write price − read price)

5-minute:  (2.50 − 2.00) / (2.50 − 0.10) = 21%
1-hour:    (4.00 − 2.00) / (4.00 − 0.10) = 51%
```

The batch discount appears on both sides and cancels out. Anthropic suggests
the one-hour lifetime for batches because they often run longer than five
minutes, and that usually raises the hit rate. It also raises the hit rate you
need. Run a few hundred requests, read the usage fields, and decide from what
you see. OpenAI's price list halves cached input for batches too, but its
batch guide says nothing about hit rates, so measure there as well.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A trial batch on Claude with the 1-hour lifetime shows a 40% hit rate. What should you do for the full job?</legend>
<label class="lesson-check-option"><input type="radio" name="w41-q4" value="0"><span>Keep it. Any hit saves money.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w41-q4" value="1"><span>Drop the breakpoints or try the 5-minute lifetime, because 40% is below the 51% break-even.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41-q4" value="2"><span>Send the job twice to warm the cache.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41-q4" value="3"><span>Raise <code>max_tokens</code>.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Below break-even the write surcharge on misses costs more than the hits save. The 5-minute lifetime breaks even at 21%, but its hit rate may be lower, so measure it.</p>
</details>
</div>

## Run a batch that survives failure

A batch does not succeed or fail as a whole. Out of 2,400 requests, some will
expire, some will hit a server error and some will return output that you
cannot use. Results also arrive in any order. Four habits handle all of it.

**1. Give each item an id that means something.** The lab uses the report id,
the prompt version and a hash of the text:

```python
custom_id("rep-0007", "v3", text)   # rep-0007_v3_9e8061135f
```

Running the job again produces the same ids, so finished work is skipped. A
new prompt version or an edited report produces a new id, so it runs. Match
results by this id and never by position. Claude accepts 1 to 64 letters,
digits, hyphens and underscores, so keep personal data out of it.

**2. Save your intention before you send.** Suppose the provider creates the
batch, and your process dies before it reads the reply. If nothing was saved,
the restart sends everything again and you pay twice. The lab writes
`submitting` to a ledger first:

<figure class="lesson-figure">
{% include figures/week-41/ledger.svg %}
<figcaption><strong>Figure 7.</strong> After a crash, look for the batch before you send another.</figcaption>
</figure>

The lab's stand-in provider can list the ids in each batch. The real ones
cannot do that so directly. On OpenAI, put a job name and a chunk number in the
batch `metadata` and search for them. On Claude, list recent batches and
compare creation time and request count, then confirm with the ids when the
results are ready.

**3. Treat each kind of failure differently.**

| Outcome | Action | Why |
| --- | --- | --- |
| Expired | send again | it never ran, and unfinished work is not charged |
| Server error | send again, three attempts at most | probably temporary |
| Invalid request | send to a person | it will fail the same way every time |
| Cut off at the token limit | send to a person, or raise the limit | it ran and was charged |
| Valid response, invalid label | send to a person | the model's output is untrusted input |

Success needs care. A Claude result of type `succeeded` only means that the
request ran. Check the stop reason, then check the content against a schema.
Newer Claude models can also stop with `schema_enforcement_failed`, which is
charged and still reported as `succeeded`.

**4. Test one request on the live endpoint first.** Claude checks each
request's parameters only while the batch runs. A misspelt field in a shared
template means 2,400 errors an hour later.

The lab's `batch` command plants six faults and a lost reply among 50 reports.
It ends with 46 done and 4 for review, creates three batches, and charges
nobody twice.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your job crashes just after calling the batch create endpoint. On restart the ledger shows 2,400 items as <code>submitting</code>. What comes first?</legend>
<label class="lesson-check-option"><input type="radio" name="w41-q5" value="0"><span>Mark them as failed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41-q5" value="1"><span>Send them again at once, because the results would be lost.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w41-q5" value="2"><span>Look for a batch that already holds them, and send again only if there is none.</span></label>
<label class="lesson-check-option"><input type="radio" name="w41-q5" value="3"><span>Wait 24 hours.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The batch may exist and be running. Adopting it costs nothing. Sending a second one pays for every item twice.</p>
</details>
</div>

## Meet a deadline

"Most batches finish within an hour" is not a promise. Suppose the labels are
needed in six hours. On a usual night the batch is ready after one. On a busy
night only 60% is finished after six.

Plan the **cut-over**: wait for as long as the synchronous lane could still
finish the rest, then cancel, collect what is done and send what is left. With
a live limit of 60 requests a minute and ten minutes for cancelled results to
appear, the lab finds:

| Night | Cut over at | From the batch | Sent live | Cost |
| --- | --- | ---: | ---: | ---: |
| Usual | not needed | 2,400 | 0 | $10.20 |
| Busy | 5 h 33 min | 1,386 | 1,014 | $14.51 |

Even the bad night is cheaper than sending everything live without a cache
($20.40). Smaller batches make this easier: with eight batches of 300, each
one's results are ready as soon as it ends. Completed work is charged even if
you cancel, and requests that are running when you cancel may finish and be
charged, so remove finished ids before you send the rest.

## Caching and rate limits

Caching can also raise your throughput, but this depends on the provider.
Claude's input limit ignores cache reads for current models. OpenAI's
tokens-per-minute limit counts them.

With a limit of two million input tokens a minute, and requests of 14,000
cached and 1,000 new tokens, both allow 133 requests a minute uncached. With a
warm cache Claude allows 2,000 by this limit, and OpenAI still allows 133.
Other limits, such as requests or output tokens per minute, may then be the
ones you reach. So on OpenAI, caching lowers the bill but does not solve a
rate-limit problem, and moving bulk work to the batch lane does.

## Watch it in production

A broken cache raises no error. Requests succeed, answers look right and the
bill grows. Put these in place on the day you turn caching on:

- **A test.** Build two consecutive requests from your real prompt code and
  assert that the first is a prefix of the second. It needs no API call.
- **Read share per route.** `read / (fresh + read + written)`. Alert when it
  falls by more than a few points, and mark deployments on the chart.
- **Write size per call.** In an agent loop it should be about one turn. An
  alert on writes near the full prompt size finds a clock within minutes.
- **Batch ledger counts.** Alert on the age of the oldest submitted item and
  on growth in the review state.
- **Cost per finished task**, not per call.

Expect one cold period after each prompt change, because the new text has no
entries. Release prompt changes together, not one line at a time through the
day.

**Privacy.** A prompt cache holds processed input for its lifetime, and a
batch stores requests and results for weeks. Anthropic's documentation says
that batch processing is not eligible for zero data retention. Check what
your agreement covers, delete result files when you have loaded them, and keep
customer text that must not be stored out of the batch lane.

## Run the lab

```shell
python -m labs.week_41.demo agent
python -m labs.week_41.demo calls --layout trimmed
python -m labs.week_41.demo doctor
python -m labs.week_41.demo lifetime --provider openai
python -m labs.week_41.demo lanes
python -m labs.week_41.demo batch
python -m labs.week_41.demo deadline
python -m pytest tests/test_week41_caching_batching.py -q
```

What to look for:

- `calls --layout trimmed`: from the sixth call the read stays at 14,120
  tokens and each call writes 4,160.
- `doctor`: compare `reusable_tokens` for the clock (2,400) and for the
  dropped results (14,120).
- `agent --provider openai`: the last layout is no longer a problem.
- `batch`: read the four reasons in `review`.

With a key of your own, `labs/week_41/live/` runs the same ideas for a few US
cents or less. Start with `cache --yes` and check that the second call reports
a read.

## Know what this lab proves

It proves the arithmetic and the control logic: which layouts can be reused,
where each lifetime breaks even, how a ledger recovers from a crash, and when
to cut over. All of it is deterministic and tested.

It does not prove your hit rate. The simulator does not model routing between
machines, eviction or outages, and real caches are best effort. The batch hit
rates are inputs, the deadline curves are invented, and token counts are
stated and not measured. The live scripts were checked against a local
stand-in server with the real SDKs, not against the paid services. Use your
own usage fields for any decision that involves money.

## Common failure modes

- **Turning caching on without checking.** The parameter is present, reads are
  zero, and nobody looks.
- **Marking the end of a one-off prompt.** If the last block is different
  every time, the breakpoint belongs before it.
- **Trimming history to save tokens.** Fewer tokens at full price can cost
  more than many at a twentieth of it.
- **Choosing the long lifetime to be safe.** It costs more on steady traffic
  and much more on sparse traffic.
- **Fanning out cold.** Every worker pays for the same manual.
- **Matching batch results by position.** Labels end up on the wrong reports,
  and nothing looks broken.
- **Resending the whole batch after a partial failure.** You pay again for
  everything that worked.
- **Promising a result in an hour.** The limit is 24.

## Interview answer

> **"Our agent's API bill is too high. What would you do before changing the
> model?"**
>
> I'd read the usage fields first and split the input into fresh, cached and
> written tokens per route. In an agent loop most input is repeated, so I'd
> expect a read share near 90%. If it's low, I'd compare two consecutive
> requests as sent and find the first difference. Usually it's a timestamp, a
> reordered tool list or trimmed history. Then I'd put stable content first,
> with one breakpoint after the tools and system prompt and one at the end of
> the conversation, and choose the lifetime from the gap between requests.
> Next I'd find the work nobody is waiting for, such as evaluations and
> backfills, and move it to the batch API at half price, with meaningful ids
> and a ledger so that a crash doesn't pay twice. I'd check caching inside the
> batch with a small trial, because below the break-even hit rate it costs
> more. None of this changes an answer, so I'd do it before routing or a
> smaller model, which need a quality evaluation. Then I'd alert on read share
> so that the next deploy can't undo it.

Follow-ups to prepare: why a miss can cost more than no caching; when you
would trim history anyway; how `input_tokens` differs between the providers;
why synchronous with caching can beat a batch; what happens if the process
dies after the batch is created; and how you would promise a result in four
hours.

## Independent exercises

1. Log two consecutive requests from an agent you have built, compare them,
   and write down the first difference.
2. Work out the break-even number of requests for a model whose reads cost
   0.1×, for both lifetimes. Does anything change?
3. Add a seventh layout that trims once, down to four results, when the
   history passes 8,000 tokens. Compare it with `trimmed`.
4. Give the static part the one-hour lifetime and the tail the five-minute one.
   For technicians who answer after ten minutes, what does each part cost?
5. Split the nightly job into eight batches and extend the ledger to cut over
   one batch at a time.
6. Find one job in your own work that nobody waits for. Fill in a lane table
   for it, including the hit rate that you would need.

## Finish with evidence

Keep these in your portfolio:

- a prompt sorted from stable to changing, with its breakpoints marked;
- read share and cost for one agent run, before and after;
- the comparison that found a cache miss, and the test that stops it coming
  back;
- a lane table with the break-even hit rate for one job;
- the ledger states after a simulated crash; and
- a one-page decision: lane, lifetime, deadline and alerts.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>A prompt cache matches an exact prefix, so order content from stable to changing and only add to the history.</li>
<li>Mark the end of the static part and the end of the conversation. In the lab this cut input cost by 82%, while a clock near the top raised it by 25%.</li>
<li>Choose the lifetime from the gap between requests. Short lifetimes pay back on the second request, long ones on the third.</li>
<li>Claude's <code>input_tokens</code> excludes cached tokens and OpenAI's includes them. Convert both before you compare.</li>
<li>To explain a miss, compare two consecutive requests and find the first difference.</li>
<li>Batch APIs halve the price for work that can wait up to 24 hours. A shared prefix can make cached synchronous calls cheaper still.</li>
<li>Caching inside a batch pays only above a break-even hit rate: 21% for a 5-minute entry and 51% for a 1-hour entry at these prices.</li>
<li>Use meaningful ids, save intent before sending, and handle each failure by its type.</li>
</ul>
</div>

## Sources and further reading

All pages were read on 22 December 2026, some from copies up to nine days old.

- Anthropic, [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching): order, breakpoints, lookback, lifetimes, minimum lengths, pre-warming and prices.
- Anthropic, [Cache diagnostics](https://platform.claude.com/docs/en/build-with-claude/cache-diagnostics): the reasons that the API can report for a miss.
- Anthropic, [Batch processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing): limits, result types, retention, and caching inside batches.
- Anthropic, [Rate limits](https://platform.claude.com/docs/en/api/rate-limits): which cached tokens count.
- OpenAI, [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching): breakpoints, lifetimes, usage fields and rate limits.
- OpenAI, [Batch API](https://developers.openai.com/api/docs/guides/batch): file format, limits, statuses and expiry.
- OpenAI, [Pricing](https://developers.openai.com/api/docs/pricing): standard and batch prices, including cache writes.
- The scenarios, simulator, layouts, deadline curves and job sizes are original teaching material. Coppergate Appliances and BenchMate are fictional.
