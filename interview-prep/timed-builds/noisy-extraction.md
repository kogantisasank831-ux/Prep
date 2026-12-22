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
title: "Extract fields from a noisy model"
description: "A 45-minute coding round without AI: turn unreliable model output into validated records, with one repair attempt and a review queue."
summary: "The model is usually right. Your job is the rest of the time: find the JSON, check every field against the email, repair once, then hand over to a person."
permalink: "/interview-prep/timed-builds/noisy-extraction/"
kicker_primary: "45 minutes"
kicker_secondary: "No AI"
current_label: "Extract fields from a noisy model"
---
## The brief

> "Tidewell Boatyard gets repair quotes by email. A model reads each one and returns four fields as JSON. Most replies are fine. Some are wrapped in chat, some have the wrong types, and last month one contained a price that was not in the email. We paid it. Write the code around the model."

You write two functions, `extract` and `extract_all`. The model is a plain function that takes a prompt and returns a string.

<div class="lesson-objectives">
<p class="lesson-objectives-label">This build practises</p>
<ul>
<li>treating model output as untrusted input;</li>
<li>checking values against their source, not only their type;</li>
<li>one bounded repair that tells the model what was wrong; and</li>
<li>a batch that survives one bad item.</li>
</ul>
</div>

## Set up

You need Python 3.13 and a copy of the [Prep repository](https://github.com/kogantisasank831-ux/Prep). Nothing else to install, and no model or API key.

```shell
python -m labs.timed_builds.demo start noisy-extraction
python -m labs.timed_builds.demo check noisy-extraction
python -m labs.timed_builds.demo grade noisy-extraction
```

`start` copies the starter to `my-builds/noisy-extraction/` and starts the clock. `check` runs the visible checks as often as you like. Run `grade` once, when the time is up: it adds the hidden checks.

<section class="lesson-objectives build-timer" data-build-timer data-minutes="45" aria-label="Clock plan">
<p class="lesson-objectives-label">Clock plan: 45 minutes</p>
<p class="ir-timer" data-timer-clock data-timer-controls role="timer" aria-live="off" hidden></p>
<ol>
<li data-until="5"><strong>0 to 5 min: Read and ask.</strong> Read the rules and name the riskiest one aloud.</li>
<li data-until="12"><strong>5 to 12 min: Shape.</strong> List the functions: find the JSON, validate, repair, batch.</li>
<li data-until="32"><strong>12 to 32 min: Build.</strong> Get one clean reply through to a <code>Quote</code>, then add the rules one at a time.</li>
<li data-until="40"><strong>32 to 40 min: Break it.</strong> Write three bad replies of your own and run them.</li>
<li data-until="45"><strong>40 to 45 min: Close.</strong> Say what is done, what is not, and what you would do next.</li>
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
<summary>What costs more: a wrong quote, or a quote sent to a person?</summary>
<p>A wrong quote, by a long way. When in doubt, send it to review.</p>
</details>
<details class="build-hint">
<summary>Can I call the model as often as I need?</summary>
<p>Twice at most for each email: one try and one repair.</p>
</details>
<details class="build-hint">
<summary>Do I need to handle every number format?</summary>
<p>Only what the rules show: <code>1,250.00</code> in the email and <code>1250.00</code> in the field.</p>
</details>

## What it must do

The full rules are at the top of `build.py`. In short:

- Find one JSON object, even inside a code fence or prose.
- Validate each field, then check that each evidence quote is really in the email.
- Repair once, and say what was wrong. After that return `needs_review` with no quote.
- Keep the batch in order, and let one failure stay one failure.

While the clock runs you can see these checks:

- a clean reply becomes a typed quote (8 points)
- JSON in a fence or in prose is found (9 points)
- one repair call that says what was wrong (8 points)

## Hints

Open one only when you have been stuck for five minutes. Interviewers give hints too, and taking one well costs little.

<details class="build-hint">
<summary>How do I find JSON inside prose?</summary>
<p><code>json.JSONDecoder().raw_decode(text, start)</code> parses one value and ignores what follows it. Try it at each <code>{</code> until one works.</p>
</details>
<details class="build-hint">
<summary><code>Decimal</code> accepted something odd. What did I miss?</summary>
<p><code>Decimal("NaN")</code> and <code>Decimal("Infinity")</code> are valid Decimals. Check <code>is_finite()</code> before you compare with zero.</p>
</details>
<details class="build-hint">
<summary>How do I compare the total with its quote?</summary>
<p>Take the numbers out of the quote, remove the commas, and compare as <code>Decimal</code>. A plain <code>in</code> test would find <code>250.00</code> inside <code>1,250.00</code>.</p>
</details>

## After the clock stops

> Everything below gives the answers away. Grade your attempt first.

### Your automated score

| Check | Points | When you see it |
| --- | ---: | --- |
| a clean reply becomes a typed quote | 8 | while you work |
| JSON in a fence or in prose is found | 9 | while you work |
| one repair call that says what was wrong | 8 | while you work |
| two bad replies go to review, with no quote | 7 | only in the grade |
| wrong types and impossible values are rejected | 10 | only in the grade |
| a quote that is not in the email is rejected | 10 | only in the grade |
| a real quote that does not support the total is rejected | 8 | only in the grade |
| case and line breaks are ignored | 4 | only in the grade |
| one failure does not stop the batch | 6 | only in the grade |

Add your own score out of 30 from the [scoring sheet]({{ '/interview-prep/timed-builds/' | relative_url }}#score-the-session).

<figure class="lesson-figure">
{% include figures/timed-builds/noisy-extraction.svg %}
<figcaption><strong>Three gates.</strong> A price that was never in the email has a perfect type, so the last gate matters most.</figcaption>
</figure>

### How the model solution works

The evidence check is the heart of the build. A quote must be in the email, and the total must be in its quote:

```python
def evidence_problems(evidence: object, email: str, total: Decimal | None) -> list[str]:
    if not isinstance(evidence, dict):
        return ["evidence must be an object with one quote per field"]
    problems = []
    source = normalise(email)
    for field in FIELDS:
        quoted = evidence.get(field)
        if not isinstance(quoted, str) or not quoted.strip():
            problems.append(f"evidence for {field} is missing")
        elif normalise(quoted) not in source:
            problems.append(f"evidence for {field} is not in the email")
        elif field == "total" and total is not None:
            amounts = [
                Decimal(found.replace(",", "")) for found in NUMBER.findall(quoted)
            ]
            if total not in amounts:
                problems.append(f"evidence for total does not contain {total}")
    return problems
```

It returns a list of problems instead of raising at the first one. That list has two uses: it goes into the repair prompt, and it goes to the person who reviews the email.

`extract` then reads like the rules. There is no loop, because there are only ever two calls:

```python
def extract(email: str, model: Model) -> Extraction:
    reply = model(first_prompt(email))
    quote, problems = validate(reply, email)
    if quote is not None:
        return Extraction("ok", quote, (), 1)
    quote, problems = validate(model(repair_prompt(email, reply, problems)), email)
    if quote is not None:
        return Extraction("ok", quote, (), 2)
    return Extraction("needs_review", None, tuple(problems), 2)
```

### Common wrong turns

| What people do | What it costs |
| --- | --- |
| Checking types and stopping there | The invented price passes. This is the fault in the brief. |
| Testing `str(total) in quote` | `250.00` is found inside `1,250.00`, and the honest total is rejected because of its comma. |
| Using a regular expression such as `{.*}` to find the JSON | It fails when the prose has braces of its own. |
| Repairing with the same prompt again | You pay for a second call and give the model no reason to answer differently. |

### What separates the levels

| Level | What it looks like here |
| --- | --- |
| Not yet | Parses the clean reply. Validation is a chain of `try` blocks that hides which rule failed. |
| Solid | Meets every rule and collects the problems. Tests its own bad replies. |
| Strong | Also says what the evidence check cannot prove: the supplier's quote can be real and still name the wrong company. |

### Follow-up questions

Answer aloud before you open each one.

<details class="build-hint">
<summary>Every field passed and the quote is still wrong. How?</summary>
<p>The email may name two suppliers or give a subtotal and a total. The quotes are real, but they support the wrong reading. Measure this with labelled emails, and send amounts above a limit to a person whatever the checks say.</p>
</details>
<details class="build-hint">
<summary>Your provider offers structured output that guarantees a JSON schema. What can you delete?</summary>
<p><code>find_object</code> and most of the type checks. Keep the evidence check, the date check and the review path. A schema controls the shape, not the truth.</p>
</details>
<details class="build-hint">
<summary>Ten thousand emails arrive overnight. What changes?</summary>
<p>Run <code>extract</code> on several emails at once with a limit, or use a batch API since nobody is waiting. Store each result as it finishes so that a restart does not pay twice.</p>
</details>
<details class="build-hint">
<summary>How would you know the model got worse?</summary>
<p>Track the repair rate and the review rate every day. Both can move before anyone reports a wrong payment. Add a weekly sample of accepted quotes that a person checks.</p>
</details>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A reply has <code>total</code> = <code>"9250.00"</code> and the evidence quote <code>"GBP 1,250.00"</code>. The quote is in the email. What should happen?</legend>
<label class="lesson-check-option"><input type="radio" name="tb-noisy-extraction" value="0"><span>Accept it, because the quote is real</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="tb-noisy-extraction" value="1"><span>Ask for a repair, because the quote does not support the total</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-noisy-extraction" value="2"><span>Correct the total to 1250.00 in code</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-noisy-extraction" value="3"><span>Send it to a person at once</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The value and its quote disagree, so the reply is not valid. The rules give the model one repair before a person looks. Correcting it silently would hide that the model misread the email.</p>
</details>
</div>

<div class="lesson-recap">
<p class="lesson-recap-label">Take away</p>
<ul>
<li>Types tell you a value is well formed. Evidence tells you where it came from.</li>
<li>Collect every problem: the model needs the list for a repair, and so does the reviewer.</li>
<li>Decide which mistake costs more before you decide what to do when unsure.</li>
</ul>
</div>

Revise with [Week 4]({{ '/weeks/week-04/' | relative_url }}) on structured extraction and [Week 8]({{ '/weeks/week-08/' | relative_url }}) on citations. The model solution and the checks are in [`labs/timed_builds/noisy_extraction`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/timed_builds/noisy_extraction).
