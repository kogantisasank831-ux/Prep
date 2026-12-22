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
title: "Review and repair an AI-written change"
description: "A 45-minute review round with AI allowed: an AI-written ticket triage module passes its tests and is not ready to merge. Find what is wrong, rank it and fix it."
summary: "Three green tests, tidy names, helpful comments, and a number the manager will act on. Decide whether you would put your name on it."
permalink: "/interview-prep/timed-builds/review-ai-change/"
kicker_primary: "45 minutes"
kicker_secondary: "AI allowed"
current_label: "Review and repair an AI-written change"
---
## The brief

> "A teammate asked a coding assistant for a ticket triage module. The tests pass and they want to merge today. The accuracy number will decide whether triage runs without a person. You are the reviewer. Tell me what is wrong, worst first, and fix it. Use any AI you like."

The module is about 125 lines. You write `REVIEW.md` and repair `build.py`.

<div class="lesson-objectives">
<p class="lesson-objectives-label">This build practises</p>
<ul>
<li>reading code that looks right;</li>
<li>ranking faults by who they hurt;</li>
<li>checking an AI's review as well as its code; and</li>
<li>questioning a metric before trusting it.</li>
</ul>
</div>

## Set up

You need Python 3.13 and a copy of the [Prep repository](https://github.com/kogantisasank831-ux/Prep). Nothing else to install, and no model or API key.

```shell
python -m labs.timed_builds.demo start review-ai-change
python -m labs.timed_builds.demo check review-ai-change
python -m labs.timed_builds.demo grade review-ai-change
```

`start` copies the starter to `my-builds/review-ai-change/` and starts the clock. `check` runs the visible checks as often as you like. Run `grade` once, when the time is up: it adds the hidden checks. The visible checks are the three tests the change came with. They pass from the start, and that is the point.

<section class="lesson-objectives build-timer" data-build-timer data-minutes="45" aria-label="Clock plan">
<p class="lesson-objectives-label">Clock plan: 45 minutes</p>
<p class="ir-timer" data-timer-clock data-timer-controls role="timer" aria-live="off" hidden></p>
<ol>
<li data-until="12"><strong>0 to 12 min: Read alone.</strong> No AI yet. Read every line and write down what surprises you.</li>
<li data-until="18"><strong>12 to 18 min: Ask.</strong> Give the assistant the file and the rules. Compare its list with yours.</li>
<li data-until="36"><strong>18 to 36 min: Prove and fix.</strong> For each finding, write an input that shows the fault. Then fix it.</li>
<li data-until="41"><strong>36 to 41 min: Write.</strong> Finish <code>REVIEW.md</code>, worst first, in terms of customers and decisions.</li>
<li data-until="45"><strong>41 to 45 min: Close.</strong> Say whether you would merge, and which AI findings you rejected.</li>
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
<summary>What happens to a ticket that goes to the wrong team?</summary>
<p>It waits a day or more. For an outage that is serious.</p>
</details>
<details class="build-hint">
<summary>Can customers edit a ticket after sending it?</summary>
<p>Yes, and they often do.</p>
</details>
<details class="build-hint">
<summary>Who can read the logs?</summary>
<p>All of engineering, and a contractor.</p>
</details>

## What it must do

The full rules are at the top of `build.py`. In short:

- Every ticket gets a label or goes to a person. None disappear.
- The label belongs to the right ticket, whatever order the reply comes in.
- Accuracy means what a manager would think it means.
- `REVIEW.md` ranks findings by harm, not by line number.

While the clock runs you can see these checks:

- a full batch is labelled (4 points)
- a repeated ticket uses the cache (3 points)
- accuracy on fully labelled tickets (3 points)

## Using AI in this build

Use any assistant you like, and keep a short log: what you asked for, what you kept, and what you threw away. You will need it for the score.

| Ask like this | Not like this |
| --- | --- |
| "Here are the four rules this module must follow. For each one, find an input that breaks it, and show the output." | "Review this code." |
| "I think line N drops tickets when the count is not a multiple of four. Try to prove me wrong." | "Is this correct?" |
| "Write a failing test for this one fault. Do not change the module." | "Fix all the bugs." |

An assistant will also report things that are not faults. Reject those with a reason, and note them in your log.

## Hints

Open one only when you have been stuck for five minutes. Interviewers give hints too, and taking one well costs little.

<details class="build-hint">
<summary>Where should I look first?</summary>
<p>Follow a list of five tickets through <code>triage</code> by hand. How many calls to the model are there, and how many labels come out?</p>
</details>
<details class="build-hint">
<summary>The accuracy looks fine. What could be wrong with it?</summary>
<p>Ask two questions. Which tickets are left out of the count? And what was the model shown before it was tested?</p>
</details>
<details class="build-hint">
<summary>How do I know I am done?</summary>
<p>Try the reply in a different order, with a missing ticket, with prose, and with a label such as <code>not billing</code>. Then run the module twice in one process.</p>
</details>

## After the clock stops

> Everything below gives the answers away. Grade your attempt first.

### Your automated score

| Check | Points | When you see it |
| --- | ---: | --- |
| a full batch is labelled | 4 | while you work |
| a repeated ticket uses the cache | 3 | while you work |
| accuracy on fully labelled tickets | 3 | while you work |
| every ticket gets a label | 9 | only in the grade |
| labels follow ids, not positions | 9 | only in the grade |
| an unclear label needs a human | 8 | only in the grade |
| a failed reply needs a human | 8 | only in the grade |
| unlabelled is not left out | 8 | only in the grade |
| few-shot examples are never scored | 7 | only in the grade |
| the cache is not stale or shared | 6 | only in the grade |
| ticket text stays out of the logs | 5 | only in the grade |

Add your own score out of 30 from the [scoring sheet]({{ '/interview-prep/timed-builds/' | relative_url }}#score-the-session).

<figure class="lesson-figure">
{% include figures/timed-builds/review-ai-change.svg %}
<figcaption><strong>Every stage has a fault.</strong> The three tests used the one kind of input that avoids them all.</figcaption>
</figure>

### The eight faults, worst first

| Fault | Who it hurts | Cause |
| --- | --- | --- |
| Tickets vanish when the count is not a multiple of four | A customer who never gets a reply | The `range` leaves out the last, partial batch |
| Labels go to the wrong tickets when the reply is in another order | Every customer in the batch | `zip` pairs by position and ignores the ids |
| A failed reply labels the whole batch `billing` | Customers with an outage | The fallback guesses instead of asking for a person |
| Accuracy leaves out tickets the model could not label | The manager, who sees a number that is too high | `score` filters them out first |
| Accuracy is tested on the examples the model was shown | The manager again | `evaluate` samples examples and then scores them |
| "not billing" becomes `billing` | That customer | A substring match |
| An edited ticket keeps its old label, and callers share a hidden cache | Customers who add details, and anyone reading test results | The key is only the id, and the default `{}` is made once |
| Names and phone numbers go to the logs | Every customer | The log line prints the ticket text |

You may order the middle rows differently. What matters is that lost tickets and false accuracy come before style.

One line looks wrong and is fine: the fixed seed in `evaluate`. It keeps the number the same from run to run, and nothing here depends on secrecy. If your assistant told you to remove it, that was a finding to reject.

### Two of the repairs

An unclear label is not a guess. It goes to a person:

```python
def parse_label(raw: object) -> str:
    """Accept a label only when it is exactly one of ours.

    "not billing" contains "billing", so a substring match would route it wrongly.
    """
    cleaned = raw.strip().lower() if isinstance(raw, str) else ""
    return cleaned if cleaned in LABELS else NEEDS_HUMAN
```

The examples leave the test set before anything is scored:

```python
    # A fixed seed keeps the reported number the same from run to run.
    examples = random.Random(7).sample(list(labelled), EXAMPLE_COUNT)
    shown = {item.ticket.text for item in examples}
    held_out = [item for item in labelled if item.ticket.text not in shown]
    labels = triage([item.ticket for item in held_out], model, examples)
```

### Common wrong turns

| What people do | What it costs |
| --- | --- |
| Asking the assistant for a review before reading the file | You check its list instead of the code, and you miss what it missed. |
| Asking it to rewrite the module | You now have a second unreviewed module, and no findings to explain. |
| Reporting names and type hints first | The interviewer has to dig for the lost tickets. |
| Fixing the metric so that the number stays high | The honest number is lower. Say so before the manager finds out. |

### What separates the levels

| Level | What it looks like here |
| --- | --- |
| Not yet | Lists style points and one or two real faults. Trusts the assistant's list. |
| Solid | Finds most of the faults, proves each one with an input, and fixes them. |
| Strong | Ranks by harm, rejects a false finding with a reason, and says that the accuracy figure must be measured again before anyone acts on it. |

### Follow-up questions

Answer aloud before you open each one.

<details class="build-hint">
<summary>Why did three passing tests miss eight faults?</summary>
<p>They used four tickets, in order, with clean labels, which is the one case the code handles. They were probably written from the code and not from the rules. Write the test cases before you read the implementation.</p>
</details>
<details class="build-hint">
<summary>The honest accuracy is 81% and the manager was told 94%. What do you say?</summary>
<p>Say it plainly: the old number skipped tickets the model could not label and tested on its own examples. Give the new number, what it means for a hundred tickets, and the share that would go to a person.</p>
</details>
<details class="build-hint">
<summary>What would you change in the team so this does not happen again?</summary>
<p>Ask for the rules and the failure cases in the pull request, not only for passing tests. The author, not the assistant, answers for the change. Add the odd-sized batch and the reordered reply to the shared test helpers.</p>
</details>
<details class="build-hint">
<summary>Would you merge after your fixes?</summary>
<p>Merge the module, but keep a person in the loop. Turning triage loose needs the new accuracy number on a larger, recent sample, with outages counted separately.</p>
</details>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An assistant reviews the module and reports nine findings. What do you do with them?</legend>
<label class="lesson-check-option"><input type="radio" name="tb-review-ai-change" value="0"><span>Fix all nine, since more fixes are safer</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="tb-review-ai-change" value="1"><span>Prove each with a failing input, then fix the real ones and note the rest</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-review-ai-change" value="2"><span>Ask a second assistant to vote</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-review-ai-change" value="3"><span>Ignore them and trust your own reading</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A finding is a claim until an input shows it. Some will be wrong, and a needless fix can break something that worked. Your list and the assistant's list usually each hold something the other missed.</p>
</details>
</div>

<div class="lesson-recap">
<p class="lesson-recap-label">Take away</p>
<ul>
<li>Passing tests show what the author thought of. Look for what they did not.</li>
<li>Read first and ask the assistant second.</li>
<li>Before you trust a metric, ask what was left out and what the model had already seen.</li>
<li>Rank by harm: lost customers and false numbers first.</li>
</ul>
</div>

Revise with [Week 9]({{ '/weeks/week-09/' | relative_url }}) on evaluation, [Week 11]({{ '/weeks/week-11/' | relative_url }}) on security and privacy and [Week 28]({{ '/weeks/week-28/' | relative_url }}) on instruction data. The model solution and the checks are in [`labs/timed_builds/review_ai_change`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/timed_builds/review_ai_change).
