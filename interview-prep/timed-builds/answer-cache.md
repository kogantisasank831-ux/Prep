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
title: "Add an answer cache to a service you did not write"
description: "A 60-minute coding round with AI allowed: add an answer cache to an assistant service you did not write, without leaking or serving stale answers."
summary: "An assistant can write a cache in one minute. The hour is for working out what must be in the key."
permalink: "/interview-prep/timed-builds/answer-cache/"
kicker_primary: "60 minutes"
kicker_secondary: "AI allowed"
current_label: "Add an answer cache to a service you did not write"
---
## The brief

> "This is the assistant service we sell to law firms. You have not seen it before. Half of our model spend is the same questions asked again, so add a cache. Two people who would get the same answer should share it. Nobody may ever see an answer they could not have got without the cache. Use any AI you like."

The file is about 115 lines: users, documents, a store with permissions, and an `Assistant`.

<div class="lesson-objectives">
<p class="lesson-objectives-label">This build practises</p>
<ul>
<li>reading unfamiliar code before changing it;</li>
<li>finding everything an answer depends on;</li>
<li>giving an assistant the limits, not only the task; and</li>
<li>testing for leaks and stale answers.</li>
</ul>
</div>

## Set up

You need Python 3.13 and a copy of the [Prep repository](https://github.com/kogantisasank831-ux/Prep). Nothing else to install, and no model or API key.

```shell
python -m labs.timed_builds.demo start answer-cache
python -m labs.timed_builds.demo check answer-cache
python -m labs.timed_builds.demo grade answer-cache
```

`start` copies the starter to `my-builds/answer-cache/` and starts the clock. `check` runs the visible checks as often as you like. Run `grade` once, when the time is up: it adds the hidden checks.

<section class="lesson-objectives build-timer" data-build-timer data-minutes="60" aria-label="Clock plan">
<p class="lesson-objectives-label">Clock plan: 60 minutes</p>
<p class="ir-timer" data-timer-clock data-timer-controls role="timer" aria-live="off" hidden></p>
<ol>
<li data-until="12"><strong>0 to 12 min: Read.</strong> Follow one question from <code>ask</code> to the reply. List everything that can change the answer.</li>
<li data-until="18"><strong>12 to 18 min: Decide.</strong> Write down the cache key and why, before any prompt.</li>
<li data-until="30"><strong>18 to 30 min: Build.</strong> Now use the assistant. Give it your key and the rules.</li>
<li data-until="50"><strong>30 to 50 min: Attack.</strong> Write tests that try to leak an answer or get an old one.</li>
<li data-until="56"><strong>50 to 56 min: Review.</strong> Read the final change line by line. Remove what you do not need.</li>
<li data-until="60"><strong>56 to 60 min: Close.</strong> Explain the key, and what the cache does not save.</li>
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
<summary>How often do documents change?</summary>
<p>A few times a day for each firm. A lawyer must see a change at once.</p>
</details>
<details class="build-hint">
<summary>Is the search expensive?</summary>
<p>No. It takes a few milliseconds. The model takes seconds and costs money.</p>
</details>
<details class="build-hint">
<summary>Do people move between groups?</summary>
<p>Yes, and access must end as soon as they leave a group.</p>
</details>

## What it must do

The full rules are at the top of `build.py`. In short:

- A repeated question does not call the model, and `Reply.cached` says so.
- Case and extra spaces are ignored in the question, and nothing else is.
- Nobody gets an answer they could not have got without the cache.
- Keep at most `cache_size` answers, and put every question in the audit log.

While the clock runs you can see these checks:

- the service still does what it did (7 points)
- a repeated question skips the model (10 points)
- case and spaces only, not numbers (6 points)

## Using AI in this build

Use any assistant you like, and keep a short log: what you asked for, what you kept, and what you threw away. You will need it for the score.

| Ask like this | Not like this |
| --- | --- |
| "Add a cache after the search in `ask`. The key is the tenant and the full prompt. Keep the audit log unchanged. Evict the least recently used." | "Add caching to this service." |
| "List every input that can change the reply of `ask`, with the line it comes from." | "Is this cache safe?" |
| "Write tests where user B must not get user A's answer. Do not look at my cache code." | "Write tests for this." |

A short request often gets a cache keyed on the question alone. It is quick, tidy, and leaks one law firm's answers to another.

## Hints

Open one only when you have been stuck for five minutes. Interviewers give hints too, and taking one well costs little.

<details class="build-hint">
<summary>What does an answer depend on?</summary>
<p>Look at what goes into the prompt. All of it can change the answer. What decides which documents go in?</p>
</details>
<details class="build-hint">
<summary>Where should the cache sit?</summary>
<p>Before the search saves the most, but then you must work out permissions and changes yourself. After the search, the service has already done that for you.</p>
</details>
<details class="build-hint">
<summary>Can I use the document version in the key?</summary>
<p>Read <code>put</code> and <code>delete</code> together. What version does a document get when it is deleted and then added again?</p>
</details>

## After the clock stops

> Everything below gives the answers away. Grade your attempt first.

### Your automated score

| Check | Points | When you see it |
| --- | ---: | --- |
| the service still does what it did | 7 | while you work |
| a repeated question skips the model | 10 | while you work |
| case and spaces only, not numbers | 6 | while you work |
| one firm never sees another firm's answer | 9 | only in the grade |
| an answer never crosses a permission | 10 | only in the grade |
| each reader keeps their language | 6 | only in the grade |
| edits, additions and deletions show at once | 10 | only in the grade |
| failures and callers' edits are not kept | 4 | only in the grade |
| the least recently used answer goes first | 4 | only in the grade |
| cached answers are audited too | 4 | only in the grade |

Add your own score out of 30 from the [scoring sheet]({{ '/interview-prep/timed-builds/' | relative_url }}#score-the-session).

<figure class="lesson-figure">
{% include figures/timed-builds/answer-cache.svg %}
<figcaption><strong>The key is what the model reads.</strong> If two prompts are the same, the answer may be shared.</figcaption>
</figure>

### How the model solution works

The key is the tenant and the whole prompt. The prompt already holds the language, the text of each source the user may open, and the question. Change any of them and the key changes:

```python
        key = (tenant, prompt)
        if key in self._answers:
            self._answers.move_to_end(key)
            return self._answers[key], True
        text = self._model(prompt)  # if this raises, nothing is stored
        self._answers[key] = text
        if len(self._answers) > self._cache_size:
            self._answers.popitem(last=False)
        return text, False
```

The search still runs on every request. This costs a few milliseconds and removes most of the hard problems: no list of what to clear when a document changes, and no copy of the permission rules.

| Key | What goes wrong |
| --- | --- |
| Question | One firm sees another firm's answer |
| Firm and question | Staff see an answer built from a partners' document |
| Firm, groups and question | Old answers after an edit, and English for a Welsh reader |
| Firm, language, question, document ids and versions | A document that was deleted and added again starts at version 1, so its old answer comes back |
| Firm and whole prompt | Correct |

### Common wrong turns

| What people do | What it costs |
| --- | --- |
| Sending the ticket to the assistant as the prompt | You get the question-only key and an hour of repairs. |
| Keying on the user's id | It is safe, and colleagues never share an answer, so it saves little. |
| Clearing the cache when a document changes | It works until someone adds another way to change documents. A new document matters too, not only an edited one. |
| Returning the stored reply object | A caller that edits `sources` changes the answer for everyone after them. |

### What separates the levels

| Level | What it looks like here |
| --- | --- |
| Not yet | A working cache keyed on too little. The leak is found by the interviewer. |
| Solid | The right key, with tests for firms, groups, language and edits. |
| Strong | Explains why the search stays outside the cache, finds the version trap by reading `delete`, and says what the cache does not save. |

### Follow-up questions

Answer aloud before you open each one.

<details class="build-hint">
<summary>You run ten copies of this service. What changes?</summary>
<p>Each copy has its own cache, so the hit rate falls. Move it to a shared store, use a hash of the key, and encrypt the answers, since they now hold client text outside the process. Set an expiry so that text from deleted documents does not stay there.</p>
</details>
<details class="build-hint">
<summary>Twenty people ask the same new question in the same second. What happens?</summary>
<p>Twenty calls, because none has finished when the others look. Let the first call store a pending result that the rest wait for. If it fails, clear it so the next request can try again.</p>
</details>
<details class="build-hint">
<summary>Product wants similar questions to share an answer, using embeddings. Your view?</summary>
<p>Be careful in legal work. "Notice for plan 1" and "Notice for plan 10" are very similar and have different answers. If it is tried, search and permissions still come first, and an eval set of near-identical questions must show that it does not mix them up.</p>
</details>
<details class="build-hint">
<summary>A document is deleted for legal reasons. Is its text gone?</summary>
<p>No. It can no longer be served, but the old prompt and answer stay in memory until they are evicted. Add a way to remove entries by document, and say that this gap exists.</p>
</details>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A colleague suggests checking the cache before the search, keyed on firm, groups, language and question. What is the main problem?</legend>
<label class="lesson-check-option"><input type="radio" name="tb-answer-cache" value="0"><span>It would be slower</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="tb-answer-cache" value="1"><span>A changed document would keep giving its old answer</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-answer-cache" value="2"><span>Colleagues could no longer share answers</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-answer-cache" value="3"><span>The audit log would be too long</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The key holds nothing about the documents. After an edit the same key still finds the old answer, unless something else clears it every time any document is added, changed or removed.</p>
</details>
</div>

<div class="lesson-recap">
<p class="lesson-recap-label">Take away</p>
<ul>
<li>Before you cache, list everything the answer depends on.</li>
<li>Put the cache after the permission check, never before it.</li>
<li>Give the assistant your design. If you give it only the ticket, you get its first guess.</li>
<li>Write the leak tests yourself.</li>
</ul>
</div>

Revise with [Week 11]({{ '/weeks/week-11/' | relative_url }}) on security, [Week 21]({{ '/weeks/week-21/' | relative_url }}) on optimisation and caching layers and [Week 33]({{ '/weeks/week-33/' | relative_url }}) on serving at scale. The model solution and the checks are in [`labs/timed_builds/answer_cache`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/timed_builds/answer_cache).
