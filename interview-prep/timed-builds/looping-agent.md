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
title: "Fix an agent that loops forever"
description: "A 60-minute debugging round without AI: find why an agent never stops, pays twice and forgets its task, then fix the causes."
summary: "Three incidents, one short file. Reproduce each one, find the cause rather than the symptom, and resist the teammate who wants to lower max_steps."
permalink: "/interview-prep/timed-builds/looping-agent/"
kicker_primary: "60 minutes"
kicker_secondary: "No AI"
current_label: "Fix an agent that loops forever"
---
## The brief

> "Our travel support agent went wrong three times last night. One run called a failing tool for forty minutes until someone killed it. One refunded the same booking twice. One forgot what it had been asked to do. A teammate wants to lower `max_steps` and go home. Here is the loop. Fix it."

The file is about 110 lines. The model is a function called a policy, so every run is repeatable.

<div class="lesson-objectives">
<p class="lesson-objectives-label">This build practises</p>
<ul>
<li>reproducing a failure before changing code;</li>
<li>finding causes in a control loop;</li>
<li>retrying a write without repeating it; and</li>
<li>telling a stuck agent from a patient one.</li>
</ul>
</div>

## Set up

You need Python 3.13 and a copy of the [Prep repository](https://github.com/kogantisasank831-ux/Prep). Nothing else to install, and no model or API key.

```shell
python -m labs.timed_builds.demo start looping-agent
python -m labs.timed_builds.demo check looping-agent
python -m labs.timed_builds.demo grade looping-agent
```

`start` copies the starter to `my-builds/looping-agent/` and starts the clock. `check` runs the visible checks as often as you like. Run `grade` once, when the time is up: it adds the hidden checks. The visible checks fail at first. That is your reproduction.

<section class="lesson-objectives build-timer" data-build-timer data-minutes="60" aria-label="Clock plan">
<p class="lesson-objectives-label">Clock plan: 60 minutes</p>
<p class="ir-timer" data-timer-clock data-timer-controls role="timer" aria-live="off" hidden></p>
<ol>
<li data-until="8"><strong>0 to 8 min: Read.</strong> Read the loop once without editing. Say what each branch does to <code>steps</code> and <code>messages</code>.</li>
<li data-until="18"><strong>8 to 18 min: Reproduce.</strong> Run the checks. Match each incident to the lines that could cause it.</li>
<li data-until="45"><strong>18 to 45 min: Fix.</strong> One cause at a time. Run the checks after each change.</li>
<li data-until="54"><strong>45 to 54 min: Hunt.</strong> Look for causes that no incident has shown yet.</li>
<li data-until="60"><strong>54 to 60 min: Close.</strong> Explain each cause in one sentence, and why lowering <code>max_steps</code> was not the fix.</li>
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
<summary>Do the tools tell us whether a write happened before a timeout?</summary>
<p>No. After a timeout the refund may or may not have been made. The payment service applies each key once.</p>
</details>
<details class="build-hint">
<summary>How many steps does a healthy run take?</summary>
<p>Up to ten or so. The limit of 12 is sensible.</p>
</details>
<details class="build-hint">
<summary>May the agent call the same tool repeatedly?</summary>
<p>Yes. Checking the status of a slow export is normal, as long as the answer changes.</p>
</details>

## What it must do

The full rules are at the top of `build.py`. In short:

- Every decision is one step, and the step limit always holds.
- A failing, slow or unknown tool becomes an `error:` message, never a crash.
- Retry timeouts a fixed number of times. A write keeps one key for the whole run.
- Keep the task in view, and stop when the same call keeps giving the same result.

While the clock runs you can see these checks:

- a normal refund still works (5 points)
- a failing tool cannot loop forever (10 points)
- the policy can read a failure (9 points)

## Hints

Open one only when you have been stuck for five minutes. Interviewers give hints too, and taking one well costs little.

<details class="build-hint">
<summary>Where does the endless run come from?</summary>
<p>Follow a tool that raises. Which lines after the call does it skip? There is a second endless loop in the function that calls the tool.</p>
</details>
<details class="build-hint">
<summary>The refund has a key. Why was it paid twice?</summary>
<p>Look at when the key is made. A new key on each attempt tells the payment service that each attempt is a new refund.</p>
</details>
<details class="build-hint">
<summary>Can I make the key once per step?</summary>
<p>That covers retries inside a step. Now suppose every attempt timed out and the policy asks for the refund again. Which facts are the same in both steps?</p>
</details>

## After the clock stops

> Everything below gives the answers away. Grade your attempt first.

### Your automated score

| Check | Points | When you see it |
| --- | ---: | --- |
| a normal refund still works | 5 | while you work |
| a failing tool cannot loop forever | 10 | while you work |
| the policy can read a failure | 9 | while you work |
| an unknown tool is not a crash | 5 | only in the grade |
| timeouts are retried, then reported | 9 | only in the grade |
| one refund has one key in a run | 12 | only in the grade |
| the task stays in a long run's window | 8 | only in the grade |
| taking turns is still stuck | 7 | only in the grade |
| polling with new results may go on | 5 | only in the grade |

Add your own score out of 30 from the [scoring sheet]({{ '/interview-prep/timed-builds/' | relative_url }}#score-the-session).

<figure class="lesson-figure">
{% include figures/timed-builds/looping-agent.svg %}
<figcaption><strong>Where the starter leaks.</strong> The dashed boxes are the lines a failure skipped or repeated.</figcaption>
</figure>

### The causes

| Incident | Cause | Fix |
| --- | --- | --- |
| Forty minutes on one tool | On an error, `continue` ran before `steps += 1`, and nothing told the policy | Count with the `for` loop, and return errors as messages |
| Forty minutes, second cause | `while True` retried timeouts without a limit | A fixed number of attempts |
| Two refunds | A new random key for each attempt | A key made from the run and the request |
| Forgot the task | `messages[-window:]` dropped the first message | Always keep the task, then the latest |
| Nobody reported this one | Only identical calls in a row counted as repeats, even when the result changed | Count each pair of call and result over the whole run |

The step count is now the loop, so no branch can skip it:

```python
    # The step count is the loop itself, so no branch can skip it.
    for step in range(1, limits.max_steps + 1):
        action = policy(visible_messages(messages, limits.window))
        if isinstance(action, Final):
            return RunResult("done", action.answer, step)
        result = call_tool(tools, action, run_id, limits.max_retries)
        messages.append(Message("tool", result))
        outcome = (signature(action), result)
        seen[outcome] += 1
        if seen[outcome] >= limits.max_repeats:
            return RunResult("stuck", None, step)
```

The key comes from facts that do not change when the call is repeated. It works across retries and across steps:

```python
    # The key comes from the run and the request, so every retry carries the same one.
    key = hashlib.sha256(f"{run_id} {signature(call)}".encode()).hexdigest()
```

`max_steps` stayed at 12. Lowering it would have made the first incident shorter only if the failed calls had been counted, and it would have cut off healthy runs that need more steps than the new limit.

### Common wrong turns

| What people do | What it costs |
| --- | --- |
| Lowering `max_steps` | It does nothing for the first incident, because the failed calls were never counted. Long healthy runs now fail. |
| Moving `steps += 1` and stopping there | The loop ends, but the policy still cannot see the failure, so it wastes every step it has left. |
| Making the key once per step | It is safe until all attempts time out and the policy asks again. Then the customer is paid twice. |
| Calling any repeated call stuck | Polling a slow job stops working. |

### What separates the levels

| Level | What it looks like here |
| --- | --- |
| Not yet | Makes the visible checks pass by adding limits. Cannot say why the customer was refunded twice. |
| Solid | Finds each cause, fixes it where it starts, and keeps healthy runs working. |
| Strong | Also finds the faults no incident showed, and names what the fix gives up: one run can no longer make two identical refunds on purpose. |

### Follow-up questions

Answer aloud before you open each one.

<details class="build-hint">
<summary>A customer really should get two refunds of 80 pounds for one booking. What now?</summary>
<p>With this key the second is ignored. Give the tool a field that makes the requests different, such as a refund reason or a line number, so that the difference is in the request and a person can see it in the log.</p>
</details>
<details class="build-hint">
<summary>The process dies after the refund and before the message is stored. What happens on restart?</summary>
<p>If the restarted run uses the same <code>run_id</code> and asks for the same refund, the key is the same and the payment service ignores it. So the run id must be saved before the run starts, not made on restart.</p>
</details>
<details class="build-hint">
<summary>What would you alert on?</summary>
<p>The share of runs that end in <code>stuck</code> or <code>step_limit</code>, the tool error rate, and tokens per run. In the forty-minute run, tokens per run would have been climbing from the first minute.</p>
</details>
<details class="build-hint">
<summary>The policy is now a real model. Which checks still work?</summary>
<p>All of them, because they test the loop and not the model. Add a small set of recorded runs with the real model to see how it reacts to <code>error:</code> messages.</p>
</details>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A refund times out three times. The policy reads the error and asks for the same refund again. Which key should the second request carry?</legend>
<label class="lesson-check-option"><input type="radio" name="tb-looping-agent" value="0"><span>A new one, because it is a new step</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="tb-looping-agent" value="1"><span>The same one, because the first refund may have gone through</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-looping-agent" value="2"><span>No key, because the first attempt failed</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-looping-agent" value="3"><span>A new one, with a higher retry limit</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A timeout does not say whether the refund happened. The same key lets the payment service decide: it pays if it has not paid yet, and does nothing if it has.</p>
</details>
</div>

<div class="lesson-recap">
<p class="lesson-recap-label">Take away</p>
<ul>
<li>When a loop does not end, look for the branch that skips the counter.</li>
<li>A failure that the agent cannot see is a failure it will repeat.</li>
<li>A key for a write must come from what is being asked, not from when it is asked.</li>
</ul>
</div>

Revise with [Week 14]({{ '/weeks/week-14/' | relative_url }}) on agent loops, [Week 20]({{ '/weeks/week-20/' | relative_url }}) on reliability and [Week 34]({{ '/weeks/week-34/' | relative_url }}) on agent reliability. The model solution and the checks are in [`labs/timed_builds/looping_agent`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/timed_builds/looping_agent).
