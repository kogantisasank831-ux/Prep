---
layout: week
week: 34
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-19
estimated_hours: 10
permalink: /weeks/week-34/beginner/
title: "Make an agent you can trust every time"
description: Learn agent reliability one step at a time with a small delivery-support agent, from testing the same task many times to surviving crashes and waiting safely for a person.
summary: A trustworthy agent gets the same job right every time, never pays twice after a hiccup, picks up where it left off after a crash, and waits properly when a person must decide.
kicker_primary: Beginner path
kicker_secondary: Repeated tests, tool rules, safe retries, saved progress, approvals and traces
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-34/
---

## Before you start

This route is for someone who has built a small agent that calls tools, but
has not yet run one for real customers. You should be able to run Python
commands and read JSON output. If tool calling or agent evaluation are new,
read the beginner routes for
[Week 13]({{ '/weeks/week-13/beginner/' | relative_url }}) and
[Week 18]({{ '/weeks/week-18/beginner/' | relative_url }}) first. The ideas
of approval gates ([Week 19]({{ '/weeks/week-19/beginner/' | relative_url }}))
and retries ([Week 20]({{ '/weeks/week-20/beginner/' | relative_url }})) are
used here and explained again briefly.

Everything runs on your own machine. Nothing calls a real model or a real
payment service.

| Time | Work | A small success to show |
| --- | --- | --- |
| Hour 1 | Learn why agents slip | Explain why ten good steps can still fail |
| Hour 2 | Test the same task many times | Read a pass^k number |
| Hour 3 | Write clear tool rules | Show a rejected call and its error message |
| Hour 4 | Test one decision at a time | Name the mistake a model made |
| Hour 5 | Retry without paying twice | Explain an idempotency key in one sentence |
| Hour 6 | Save progress | Watch a crashed run finish without repeating work |
| Hour 7 | Wait for a person | Show what happens when an approval is too old |
| Hour 8 | Set limits | Name the reason a run stopped |
| Hour 9 | Follow a run step by step | Read one trace |
| Hour 10 | Test with things going wrong | Compare a healthy and a faulty run |

The [Week 34 assessment]({{ '/assessments/week-34/' | relative_url }}) checks
these ideas with ten questions.

## A new delivery-desk trainee

Imagine a new trainee on a parcel company's help desk. On their first day
they handle one customer perfectly. That does not mean you can leave them
alone. You want to know:

- Do they get the *same* kind of request right every time, not just once?
- Do they follow the forms exactly, so the refund system accepts them?
- If the phone line drops while they are issuing a refund, do they pay the
  customer twice when they try again?
- If they go home in the middle of a case, can a colleague pick it up?
- When a big refund needs a manager, do they wait properly, and check that
  nothing has changed before acting on an old "yes"?
- Can you see afterwards what they did and why they stopped?

An AI **agent** (a program where a language model decides which tools to
call, one step at a time) needs the same checks. That set of checks is
**agent reliability**.

## The example agent

The lab's agent is called ParcelDesk. It helps customers of a delivery
company. It has five tools:

| Tool | What it does | Changes anything? |
| --- | --- | --- |
| `get_shipment` | looks up a parcel | no (a **read**) |
| `reschedule_delivery` | moves a delivery date | yes (a **write**) |
| `issue_refund` | gives money back, in pence | yes |
| `send_message` | sends the customer a standard message | yes |
| `escalate` | hands the case to a human | yes |

The company's rules: a late parcel gets 20% of its value back; a lost parcel
gets everything back; a damaged parcel goes to a human; refunds over £50
(5,000 pence) need a manager's approval.

Instead of a real language model, the lab uses **scripted models**: small
programs that behave like models, including making mistakes at set rates.
Because they are scripted, you get the same results every time you run the
lab.

## Step 1: why agents slip

Say each step of an agent is right 95 times out of 100. That sounds good.
But a task with ten steps only works if *all ten* are right. That is
0.95 × 0.95 × … ten times, which is about 0.60. Six times out of ten.

So small mistakes per step become big mistakes per task. Agents slip in five
ways:

1. **Wrong decisions:** the wrong tool, the wrong amount, a date in the wrong
   format.
2. **Other systems failing:** a service is slow, busy or down.
3. **Crashes:** the computer running the agent restarts in the middle.
4. **People being slow:** a manager answers tomorrow, when things have
   changed.
5. **Never stopping:** the agent loops, or keeps spending money.

The rest of this lesson has one fix for each.

## Step 2: test the same task many times

If you run a task once and it works, you have learned very little. Run each
task several times (the lab uses eight) and count how many work.

Two numbers describe the results:

- **pass@k** ("pass at k"): the chance that *at least one* of k tries works.
- **pass^k** ("pass hat k"): the chance that *all* k tries work.

For an agent that serves customers, pass^k is the one that matters. A
customer who uses the agent every day experiences every run, not just the
best one.

Run this:

```shell
python -m labs.week_34.demo trials --model atlas-small
```

The cheaper `atlas-small` model gets 95% of single tries right. But only 70%
of tasks work on *all eight* tries (pass^8 = 0.70). Every task still works
*at least once* (pass@8 = 1.00), which would look perfect if that were the
only number you checked.

## Step 3: write clear tool rules

Most agent mistakes are small form-filling mistakes. A model writes "£6.40"
when the refund tool wants a whole number of pence, or "23/12/2026" when the
tool wants "2026-12-23".

Make mistakes hard to make:

- Put the unit in the name: `amount_pence`, not `amount`.
- Use a fixed list (an **enum**) when there are only a few allowed values,
  such as the message templates.
- Require every field and allow no extra fields.

The tool's description of its fields is called a **schema**. Some model
providers can force the model's answer to match your schema (a **strict
mode**). That fixes the *shape* of the answer, but not its *meaning*: the
model can still pick the wrong amount in the right format. So the lab also
checks every call itself and sends back a clear message:

```text
amount_pence must be an integer, got '£6.40'
```

The model reads the message and usually fixes its call on the next step.
This is called **repair**. ParcelDesk allows two broken calls per run; after
that it stops, so a confused model cannot try forever.

Some rules are not about the form at all, such as "you cannot refund more
than the parcel was worth". The refund service itself checks those and says
no. Trying again would not help, so the agent does not retry them.

## Step 4: test one decision at a time

Testing a whole run is slow, and when it fails you have to hunt for the
step that went wrong. A **tool-call case** tests a single decision. It says:
"here is the task, here is what the agent has seen so far; the right next
call is this."

For example: the customer's late parcel PD-10001 is worth 3,200 pence, and
the agent has already looked it up. The right next call is
`issue_refund` with `amount_pence` 640 and `reason` "late".

```shell
python -m labs.week_34.demo toolcalls
```

This scores each model on 13 such cases, 20 times each. It reports:

- **selection accuracy:** did it pick the right tool (or correctly stop)?
- **argument accuracy:** when the tool was right, were the details right?
- **schema-valid rate:** did the call follow the form?

The lab also uses these scores as an entry test. Only a model that scores
well enough is allowed to serve customers, even as a backup. `atlas-small` is
about ten times cheaper per task than `atlas-large`, but it fails the entry
test, so it is never used for refunds.

## Step 5: retry without paying twice

When a service is busy or slow, trying again often works. That is a
**retry**. Good retries:

- only retry problems that might go away (slow, busy, briefly down), not
  "that parcel does not exist";
- wait a little longer each time, with some randomness so many agents do not
  all retry at the same moment;
- give up when the time allowed for the task is nearly over.

Retrying a *write* is risky. Imagine the refund went through, but the reply
got lost on the way back. The agent thinks it failed and tries again. Now the
customer has two refunds.

The fix is an **idempotency key**: a label sent with each write, such as
"run 7, step 2". The refund service remembers the labels it has seen. If the
same label comes again with the same details, it replies "already done" and
does not pay again.

The label must stay the same across retries and restarts, so it is made from
the run and step number and saved before the call. A label invented fresh
for every attempt is useless. Compare:

```shell
python -m labs.week_34.demo trials --faults heavy
python -m labs.week_34.demo trials --faults heavy --no-idempotency
```

With the same failures injected, stable labels give 0 duplicate actions.
Fresh labels give 12 duplicate refunds and messages in 80 runs.

## Step 6: save progress

Computers restart. A new version of the agent is deployed. A run that waits
for a manager can last longer than the program that started it. So the agent
writes down every step in an **event log**, a list it only ever adds to:

1. "I decided to call `issue_refund` with these details."
2. "I am about to call it, with label run-7:2."
3. "It returned refund R-0001."

If the program crashes, a new one reads the log and continues. Two rules
matter:

- **Do not ask the model again for decisions already made.** It might decide
  differently the second time. Read the decision from the log.
- **If a step was started but not finished, run it again with the same
  label.** If it had actually gone through, the service says "already done".

```shell
python -m labs.week_34.demo crash
python -m labs.week_34.demo crash --no-idempotency
```

The lab crashes the agent right after a refund goes through but before the
log records it. With stable labels, there is still only one refund after the
restart. Without them, there are two.

## Step 7: wait for a person

ParcelDesk needs a manager's approval for refunds over 5,000 pence. Managers
are busy, so the answer might come hours later. The agent must not sit
waiting in memory. Instead it:

1. saves an approval request: what it wants to do, the parcel's state now,
   and an expiry time (four hours in the lab);
2. stops with the reason "waiting for approval";
3. when the manager answers, any copy of the agent can pick the case up from
   the log.

Before acting on the answer, it checks again:

- **Too old?** If the approval expired, the manager saw old facts. The agent
  hands the case to a person instead.
- **Rejected?** The agent hands the case to a person.
- **Edited?** The manager may lower the amount. The agent checks the new
  details and uses them.
- **Has anything changed?** If someone else refunded part of the parcel in
  the meantime, the old "yes" is no longer about the same situation.

```shell
python -m labs.week_34.demo approval
python -m labs.week_34.demo approval --action edit
python -m labs.week_34.demo approval --wait-hours 6
python -m labs.week_34.demo approval --concurrent-refund 2000
```

The four commands give: a full 12,000-pence refund; a 10,000-pence refund
after the edit; no refund because the approval expired; and no refund because
the parcel changed.

## Step 8: set limits

Every run needs limits, and every stop needs a name. ParcelDesk stops when:

| Reason | Meaning |
| --- | --- |
| `completed` | it finished the job |
| `escalated` | it handed the case to a person |
| `waiting_for_approval` | it is waiting for a manager |
| `step_budget` | it took more than 12 steps |
| `cost_budget` | it spent more than 5 cents |
| `deadline_exceeded` | it ran out of time |
| `loop_detected` | it kept repeating the same call |
| `invalid_output` | the model could not form a valid call |
| `no_model_available` | no approved model answered |

```shell
python -m labs.week_34.demo budgets
```

Named reasons let you count *why* runs stop, which tells you what to fix.

If the main model is down, ParcelDesk tries a backup model, but only one that
passed the entry test from Step 4. If no approved model answers, it hands the
case to a person. A slower human answer is better than a wrong refund.

## Step 9: follow a run step by step

A **trace** is a record of one run: each model call and each tool call, in
order, with how long it took and whether it worked. Each piece is called a
**span**.

The lab names its spans the way the OpenTelemetry project recommends for AI
systems, so tracing tools can read them:

- `invoke_agent parceldesk` for the whole run;
- `chat atlas-large` for each model call, with how many tokens it used;
- `execute_tool issue_refund` for each tool call, with an error type if it
  failed.

```shell
python -m labs.week_34.demo trace
```

Look for a tool span where `parceldesk.attempts` is more than 1: that call
needed retries. The lab does not record what was sent to tools, because that
often includes customers' personal details.

When a real run goes wrong, you can copy what the agent had seen before the
mistake into a new tool-call case (Step 4). The mistake becomes a test that
runs forever after.

## Step 10: test with things going wrong

Testing only when everything works tells you about the good days. The lab
can make services fail on purpose: `light` makes 15% of tool attempts fail
and `heavy` makes 35% fail, sometimes losing the reply after a write.

| Setting | Tasks done right | All 8 tries right (pass^8) | Duplicate actions |
| --- | --- | --- | --- |
| no failures | 100% | 1.00 | 0 |
| light failures | 100% | 1.00 | 0 |
| heavy failures | 97.5% | 0.90 | 0 |
| heavy, fresh labels | 87.5% | 0.60 | 12 |

Under heavy failures, two runs gave up and handed the case to a person. That
was safe, but the customer still did not get what they asked for, so it
counts as a failure.

Teams often set a target, such as "95% of tasks done right over 28 days".
That target is a **service level objective (SLO)**. The 5% you are allowed to
miss is the **error budget**. Safety problems, such as a duplicate refund,
are different: the target for those is zero.

## Avoid these beginner mistakes

### Trusting one good run

One success says the agent *can* do the task. Only repeated runs say it
*will*. Report pass^k.

### Fixing form mistakes with longer prompts

Clear tool names, units, fixed lists and validation fix most form mistakes
more reliably than extra instructions.

### Retrying writes without a stable label

A lost reply after a refund looks like a failure. Retrying without a stable
idempotency key pays twice.

### Asking the model again after a crash

The model might decide differently. Replay its saved decisions from the log.

### Acting on an old approval

Check the expiry and whether anything changed before acting on a "yes".

### Using any cheap model as a backup

A backup model that fails your tool-call tests will make mistakes exactly
when you are least able to watch. Only allow models that passed.

### Counting "handed to a person" as success

Handing over is a safe way to fail. It is still a failure for the customer.

## Practice questions

1. Each step is right 90% of the time. Roughly how often does a five-step
   task succeed?
2. A task worked 6 times out of 8. Which is higher for k = 4: pass@4 or
   pass^4? Why?
3. Why is `amount_pence: integer` a better tool field than `amount: string`?
4. A refund call timed out. Why might retrying it be dangerous, and what
   makes it safe?
5. After a crash, why does the agent read its old decisions from the log
   instead of asking the model again?
6. A manager approved a refund five hours ago. The approval lasts four hours.
   What should the agent do?
7. Why must a backup model pass the same tool-call tests as the main model?

## Read alongside the lab

- [`labs/week_34/README.md`](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_34/README.md)
  lists every command and what to look for.
- [`labs/week_34/LOGIC.md`](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_34/LOGIC.md)
  lists the exact rules.
- The [production version]({{ '/weeks/week-34/' | relative_url }}) explains
  the same ideas with the formulas, framework examples and sources.
