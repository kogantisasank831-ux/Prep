---
layout: week
week: 48
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-23
estimated_hours: 9
permalink: /weeks/week-48/
title: "Forward deployed engineer interviews: the customer case and the role-play"
description: Prepare for the two rounds that make forward deployed engineer (FDE) interviews different. Break down a vague customer problem in 60 minutes, handle bad news and bad requests, and practise with six cases, six role-plays and a lab that plays the customer.
summary: A customer asks for a chatbot, and the real problem is a missing spare part. This week teaches you to find that out in ten minutes of questions, propose a first version that fits in four weeks, and say difficult things to a customer without losing them.
kicker_primary: Forward deployed engineer interviews
kicker_secondary: Six customer cases, six role-plays, tips and scripts
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-48/beginner/
---

## The customer asks for the wrong thing

The interviewer reads you this:

> "Halden Lifts looks after 9,200 lifts. Its engineers often have to go back to a lift
> they have just visited. The operations director wants an AI assistant on every
> engineer's phone that says how to fix the fault. What would you build?"

**Candidate A** starts at once: "I'd put the manuals in a vector database, add a RAG
layer, and build a phone app." The design is reasonable, and it answers the wrong
question.

**Candidate B** says: "Before I build anything, can you walk me through the last time an
engineer had to go back?" The interviewer answers: "The engineer knew what was wrong. The
part wasn't on the van."

One question has changed the project. No assistant can fix a lift without the part.

A **forward deployed engineer** (FDE) works inside a customer's team, finds out what they
need, and builds it with them. So FDE interviews test something that most engineering
interviews don't: what you do before you know what to build, and how you talk to the person
who is paying.

This week covers the two rounds that test it:

- the **customer case**: a vague problem, 45 to 60 minutes, and no single right answer;
- the **role-play**: the interviewer acts as a customer, and something has gone wrong.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>say which rounds an FDE interview may have, and what to ask the recruiter;</li>
<li>open a vague case with six kinds of question, and hold back your solution;</li>
<li>split a problem into parts, size them, and choose where to start;</li>
<li>propose a first version with a user, a date, a check and a reason to stop;</li>
<li>give bad news, refuse a bad request and explain limits in plain words; and</li>
<li>recover when you get stuck, or when the customer gets angry.</li>
</ul>
</div>

## Before you start

You need no new technology. It helps to have done [Week 24]({{ '/weeks/week-24/' | relative_url }}) (telling the story of a project)
and [Week 37]({{ '/weeks/week-37/' | relative_url }}) (system design rounds). If interviews with customers are new to you, begin
with the [beginner version]({{ '/weeks/week-48/beginner/' | relative_url }}).

The [Week 48 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_48)
plays the customer, scores your written answer and checks your replies. The
[Week 48 assessment]({{ '/assessments/week-48/' | relative_url }}) draws ten questions from
a bank of 100.

| Hour | Do this | Keep this |
| --- | --- | --- |
| 1 | Read about the loop. Write your questions for the recruiter | your five questions |
| 2 | The seven steps and the lift case | the steps, from memory |
| 3 | `interview` for two cases that you haven't read | the topics you forgot |
| 4 | One full case, aloud, in 60 minutes | a recording |
| 5 | Write that case up and `review` it | a score of 18 or more |
| 6 | The four-part reply and three scripts | your own version of each |
| 7 | All six role-plays in the lab | your three weakest turns |
| 8 | The other FDE rounds | a 90-second "Why FDE?" |
| 9 | One case and one role-play with a friend | two things to change |

In a hurry? There is a [three-day plan](#if-your-interview-is-in-three-days) near the end.

## What the interviews look like now

This was checked in December 2026. Companies change their rounds often, and most reports come
from one person each, so treat the table as a guide and ask your recruiter.

| Round | What the reports say | Prepare with |
| --- | --- | --- |
| Customer case, or "decomposition" | The best supported. Reported for Palantir and ElevenLabs, and in general guides | this week |
| Customer role-play | Real, and it varies. A Cognition candidate answered a made-up company's case as if on a customer call. A Stripe candidate helped a client who was stuck while sharing a screen. A guide to OpenAI's rounds lists none, but its behavioural round asks about difficult customers | this week |
| Practical coding | Small working systems, often extended as you go. Some rounds allow AI | [timed builds]({{ '/interview-prep/timed-builds/' | relative_url }}), [Week 45]({{ '/weeks/week-45/' | relative_url }}) |
| Take-home, then a walkthrough | Reported for OpenAI and Cognition | this week, [Week 24]({{ '/weeks/week-24/' | relative_url }}) |
| System design | Real deployment: access, failure, rollout | [Week 37]({{ '/weeks/week-37/' | relative_url }}) |
| Choosing between requests | A Stripe candidate got a list of projects and two weeks of time | this week |
| Your past work, and "Why FDE?" | Almost everywhere | this week, [Week 24]({{ '/weeks/week-24/' | relative_url }}) |

Two things follow from this:

1. **Practise the case first.** It appears most often, and general engineering preparation
   doesn't cover it.
2. **Don't expect a round called "role-play".** The same skill is tested inside a case, a
   support call or a behavioural question. If you can do it aloud, you're ready for all of
   them.

One warning about sources. A popular "definitive guide" to FDE interviews appears on
several university websites. It is one article by an interview-preparation company,
republished, so five copies of it don't make five sources.

### Ask your recruiter

- Which rounds will I have, and how long is each?
- Is there a customer case or a customer conversation? Will I need to draw or code in it?
- In which rounds may I use AI? The rules differ. OpenAI says that it varies by interview.
  Anthropic says no AI in live interviews and take-homes, unless it tells you otherwise.
- What kind of customers does this team work with?
- How much travel is there? One Databricks posting says about 20%.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You have four evenings before an FDE interview, and the recruiter hasn't said much about the rounds. What should you practise first?</legend>
<label class="lesson-check-option"><input type="radio" name="w48-q1" value="0"><span>A hundred hard algorithm puzzles</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q1" value="1"><span>The role-play, because every company has one</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48-q1" value="2"><span>The customer case, because it is reported most often and other preparation doesn't cover it</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q1" value="3"><span>The history of the company</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The case is the best-supported FDE round. The role-play is real but less regular, and practising the case aloud trains part of it too.</p>
</details>
</div>

## The customer case

### What the interviewer is watching

There is no correct answer to reach. The interviewer watches how you work:

- Do you find out what the customer needs, or accept what they ask for?
- Can you split a big problem into parts, and say which part matters?
- Do you check whether the data can be trusted?
- Can you choose something small enough to finish?
- Do you change your mind when a new fact arrives?

Palantir's own advice to candidates says to break the problem down and explain how you'd
approach it step by step, and to treat the interview as working together. So think aloud,
and ask the interviewer things that you'd ask a colleague.

### Seven steps in 60 minutes

<figure class="lesson-figure">
{% include figures/week-48/case-clock.svg %}
<figcaption><strong>Figure 1.</strong> Widths are to scale. For a 45-minute case, take five minutes each from "data", "start small" and "ask".</figcaption>
</figure>

| Step | Minutes | What you say | What you write down |
| --- | --- | --- | --- |
| 1. Ask | 0–10 | "Can you walk me through the last time it happened?" | facts under six headings |
| 2. Measure | 10–15 | "So success is this number, from here to there" | today, target, and what mustn't get worse |
| 3. Split | 15–25 | "I see four reasons why this happens" | parts that add up to 100% |
| 4. Data | 25–35 | "Where would I see that, and who fills it in?" | sources, owners, doubts |
| 5. Start small | 35–47 | "I'd start with this part, for these people" | one first version, and what you leave out |
| 6. Risks | 47–54 | "This could go wrong in two ways" | risk, answer, reason to stop |
| 7. Close | 54–60 | "My recommendation is ..." | four sentences |

### Step 1: ask about six things

You don't need a clever question. You need one from each of these groups:

| Topic | A question that works |
| --- | --- |
| Goal | "What would make this a success in six months? Why now?" |
| People | "Who does this work today, and who decides?" |
| Money | "What does one of these cost you?" |
| Process | "Can you walk me through the last time it happened, step by step?" |
| Data | "What gets written down, by whom, and in which system?" |
| Limits | "What must never happen?" |

The process question is the strongest of the six. People describe their work in general
terms, and those are often wrong. The last real example is full of facts.

**Listen for a solution inside the prompt.** "We want a chatbot", "a better forecast" and
"AI to approve the simple ones" are solutions. Behind each one is a problem that somebody
has already interpreted for you. You don't have to refuse it. Say: "The assistant may be
right. First I'd like to understand what happens when an engineer goes back."

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The customer says, "We need a chatbot for our staff." What is the best next sentence?</legend>
<label class="lesson-check-option"><input type="radio" name="w48-q2" value="0"><span>"Which model would you like?"</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q2" value="1"><span>"Chatbots are usually a bad idea."</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q2" value="2"><span>"I can have a design for you in ten minutes."</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48-q2" value="3"><span>"Tell me about the last time somebody on your staff got stuck."</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> It accepts the customer's worry without accepting the solution, and a real example will show you the problem.</p>
</details>
</div>

### Steps 2 to 4 on the lift case

Here is what the questions uncover:

- Of 6,000 call-outs a quarter, 1,500 (25%) need a second visit within 14 days.
- A second visit costs about £180. That is £270,000 a quarter.
- **Dispatchers** choose who goes and what the van carries. Engineers find the fault on
  site.
- Each job has a reason code from a dropdown, and a note in the engineer's own words.
- Only a certified engineer may say that a lift is safe. There's no phone signal in a lift
  shaft.

**Measure.** "Second visits within 14 days fall from 1,500 to 1,200 a quarter. The time to
the first visit must not get worse." The second sentence matters. Without it, you could
"succeed" by having every van wait for parts.

**Split.** Why would an engineer go back? The part is missing, the diagnosis was wrong,
nobody opened the door, the lift is worn out, or the job was booked twice. Five reasons cover
everything, and none of them overlap.

**Data.** Now you need the share of each. The customer has it: "Our system says 64% are
wrong diagnoses. That's why we want the assistant."

This is the trap. Ask who fills that field in, and when. The answer: engineers do, on a
phone, at the end of a job. The dropdown starts on "diagnosis". Busy people leave it there.

So don't trust the code. Read the notes:

```shell
python -m labs.week_48.demo diagnose
```

<figure class="lesson-figure">
{% include figures/week-48/two-readings.svg %}
<figcaption><strong>Figure 2.</strong> The dropdown says that engineers get the diagnosis wrong. Their notes say that the part wasn't there.</figcaption>
</figure>

You don't need all 1,500 notes. In the lab, a sample of 50 finds "part not on the van" in 33,
or 66%. With 50 notes, the true share is likely to be between 52% and 78%. That's a wide
range, and it's still enough: the dropdown's 24% is far outside it. You can read 50 notes in
half an hour, on your first day.

> **Tip.** "Before I trust that number, I'd read 50 of the notes myself" is one of the best
> sentences you can say in this round. It is cheap and concrete, and it is what a good FDE
> really does.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A report says that 70% of support tickets are "billing". Which question is most useful?</legend>
<label class="lesson-check-option"><input type="radio" name="w48-q3" value="0"><span>"Can I have that as a chart?"</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48-q3" value="1"><span>"Who chooses the category, and what happens if they don't choose one?"</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q3" value="2"><span>"Is 70% more than last year?"</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q3" value="3"><span>"Which database is it in?"</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Categories are typed by people in a hurry. A default value can create most of a number.</p>
</details>
</div>

### Step 5: choose where to start

The biggest part isn't always the best start. Multiply:

```text
visits that you can touch = share of the problem × the share of it that you could fix
visits saved              = visits that you can touch × how often it works
```

| | Phone assistant | Parts list for dispatchers |
| --- | ---: | ---: |
| Part of the problem | wrong diagnosis, 270 | part missing, 840 |
| Could be fixed | all 270 | 588, where the call already named the fault |
| Works half the time (an assumption) | 135 visits | **294 visits** |
| Saved each quarter | £24,300 | **£52,920** |

<figure class="lesson-figure">
{% include figures/week-48/reach.svg %}
<figcaption><strong>Figure 3.</strong> Even with the same success rate, the parts list saves about twice as many visits.</figcaption>
</figure>

Say the assumption aloud: "I'm using one half for both, so that the comparison is fair. The
pilot will give us the real number."

A good first version answers seven questions:

| Question | Lift case |
| --- | --- |
| What does it do? | shows three likely parts for each call |
| Who uses it? | the dispatchers, before the van leaves |
| Where? | Northgate, the depot with the most second visits (436 of 1,500) |
| How long? | four weeks, and the first one runs silently |
| Who checks? | the dispatcher accepts or changes the list |
| What's left out? | the phone app, automatic ordering, the other five depots |
| When do we stop? | if Northgate does no better than the other depots |

The first version might not need an LLM. A table of past faults and parts could do most of
it. Say so. An interviewer who hears "I'd try a lookup table first, and use a model to read
the free text of the call" knows that you're solving the customer's problem, not showing
your tools.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Part A is 50% of a problem, and you could fix a tenth of it. Part B is 30%, and you could fix half. Where do you start?</legend>
<label class="lesson-check-option"><input type="radio" name="w48-q4" value="0"><span>A, because it is the largest part</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48-q4" value="1"><span>B: 15% of the problem is within reach, against 5% for A</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q4" value="2"><span>Both at once</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q4" value="3"><span>Neither, because no part is above 60%</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> 50% × 10% = 5%. 30% × 50% = 15%. Compare what you can reach, not the size of the part.</p>
</details>
</div>

### Steps 6 and 7: risks, and the close

Give two or three risks that belong to *this* customer. "The model may hallucinate" fits any
project. "Vans will carry the wrong parts, so I'd run the list silently for a week and
compare it with what was used" fits only this one.

Then close in four sentences: the finding, the recommendation, the number, and what happens
next.

> "Most second visits happen because the part isn't on the van, not because the engineer is
> wrong. I'd start with a parts list for dispatchers at Northgate, for four weeks. If it's
> right half the time, it would save about 290 visits a quarter across all depots, twice what
> the phone assistant could. The assistant stays on the list, and we decide with the pilot's
> numbers."

Notice the last sentence. The director asked for an assistant, perhaps in front of other
people. You haven't refused it. You have put it in an order.

### When the interviewer changes something

Most interviewers add a new fact halfway through. They want to see if you can move. Use
three sentences: what changes, what stays, and what you'd do.

**"The chief executive has already announced the phone assistant."**

> "That changes how we present it, not what we find. The parts list can be the first thing
> that the assistant does: the engineer sees the likely parts on the phone too. The pilot at
> Northgate stays the same."

**"The manager at Northgate thinks this is a waste of time."**

> "Then I'd ask to spend a morning there before deciding. That manager may know something
> that I don't. If they still don't want it, Harbour is the next largest, with 320 second
> visits. A smaller depot that wants the pilot beats a larger one that fights it."

### A second case, faster: the city permits

> "The city of Marlow Bay takes 14 weeks to decide a home extension permit. The mayor wants
> AI to approve the simple ones. Where do you start?"

Try it before you read on:

```shell
python -m labs.week_48.demo interview building-permits
```

<details>
<summary>One good answer</summary>
<p><strong>What the questions find.</strong> Nine of the 14 weeks are spent waiting for missing documents, and 62 in 100 applications arrive incomplete. A planner's own work takes about five hours. By law, a named planner must sign.</p>
<p><strong>So the request misses.</strong> AI approval could save at most those five hours, and the law doesn't allow it. The nine weeks of waiting are the problem.</p>
<p><strong>The arithmetic.</strong> The mayor promised eight weeks. That means losing six weeks, or two thirds of the waiting time.</p>
<p><strong>First version.</strong> When an owner applies, check whether the documents are complete, and say at once what is missing. One permit type, six weeks, and a clerk confirms each request. Leave out decisions, other permit types and old applications.</p>
<p><strong>What mustn't get worse.</strong> The number of refused permits, and the time that a clerk needs per application.</p>
<p><strong>Risks.</strong> The tool tells an owner that a file is complete when it isn't: so the clerk confirms. The clerks fear for their jobs: so they choose the wording and see the numbers first.</p>
<p><strong>Close.</strong> "The city isn't slow at deciding. It's slow at finding out what is missing. I'd fix that first, for one permit type, and leave each decision to a planner."</p>
</details>

### Four more cases

Do each one with `interview <name>` first. Then compare.

<details>
<summary><code>chilled-waste</code>: a food wholesaler throws away 6% of its chilled food and wants a better forecast</summary>
<p><strong>The trap.</strong> A forecast changes what is bought. But one in three boxes that leaves the warehouse isn't the oldest, so older boxes expire on the shelf.</p>
<p><strong>The size.</strong> 6% of €40 million is €2.4 million. Reaching 4% is worth €800,000 a year.</p>
<p><strong>First version.</strong> Expiry dates aren't in any system, so record them on arrival for 20 products, and show pickers which box to take first. Staff wear gloves at 3 degrees: large buttons, or a coloured label and no screen at all.</p>
<p><strong>What mustn't get worse.</strong> Missed deliveries, at 2% today. If they rise after two weeks, find out whether pickers have become slower before you add anything.</p>
<p><strong>And the forecast?</strong> Next, once you know how much waste is left.</p>
</details>

<details>
<summary><code>claims-letters</code>: an insurer replies late to one complaint in five and wants an LLM to write the replies</summary>
<p><strong>The trap.</strong> Writing takes 40 minutes. Late cases wait 11 days for a claims file from another building.</p>
<p><strong>The size.</strong> 900 complaints a month, 180 of them late. To reach 95% on time, only 45 may be late, so 135 must move.</p>
<p><strong>First version.</strong> On day one, match each complaint to its claim and request the file. One team of handlers, four weeks. About 8% of policy numbers are typed wrongly, so a person looks at those that don't match.</p>
<p><strong>What mustn't get worse.</strong> The number of replies that are wrong or have to be sent again.</p>
<p><strong>If security says no to real letters.</strong> Matching needs a policy number and a date, not the letter. Ask for less.</p>
</details>

<details>
<summary><code>three-ledgers</code>: a manufacturer with three finance systems pays some suppliers twice and wants a chat window</summary>
<p><strong>The trap.</strong> A chat window answers questions. Payments leave at 3 pm, and nobody checks across the three systems before that.</p>
<p><strong>The size.</strong> 310 double payments came to $1.9 million, and ten of them made up $1.2 million, or 63%. So sort by amount.</p>
<p><strong>First 90 days.</strong> Days 1 to 15: get the three daily files, and find last year's 310 doubles in them. Days 16 to 45: each day before 3 pm, give the clerks a short list, largest first. Days 46 to 90: tune it, and add the suppliers without a shared tax number (15% of them).</p>
<p><strong>What mustn't get worse.</strong> Urgent payments held back by mistake. Clerks can release one with a click, and you count how often they do.</p>
<p><strong>The limit.</strong> Nobody may write to the systems before the audit, so the tool only reads.</p>
</details>

<details>
<summary><code>night-ward</code>: nurses stay 50 minutes late to write notes, and the hospital wants AI to listen on the ward</summary>
<p><strong>The trap.</strong> 28 of the 50 minutes (56%) go into copying the same readings into three forms. A computer already has those readings.</p>
<p><strong>First version.</strong> Fill the readings into one form, on one ward, through the read-only interface. The nurse confirms them.</p>
<p><strong>What mustn't get worse.</strong> Wrong entries. If a reading reaches the wrong patient, stop, tell the ward, and match on the patient number and the bed before you start again.</p>
<p><strong>And the listening product?</strong> It may help with the other 22 minutes. It also needs each patient's agreement, so it isn't a first step.</p>
</details>

### Tips and tricks for the case

| When | Do this |
| --- | --- |
| You don't know the industry | Say so, and ask for one real example. Nobody expects you to know lifts |
| You want to say "I'd use RAG" | Write it in the corner of your page. Come back to it at minute 35 |
| You can't find the parts of a problem | Follow one item from start to end, and ask where it waits, breaks or goes back |
| You have no numbers | Guess with a reason: "I'll take 100 a day. Is that far off?" |
| The interviewer says "you decide" | Decide in one sentence, and move on. They want to see you choose |
| The interviewer is silent | Check in: "I'd go to the data next, unless you'd like to stay here" |
| The interviewer pushes back | Ask what they know: "What have you seen that makes you doubt it?" Then change your plan, or defend it with a fact |
| You find a mistake | Say it at once: "I left out the access problem. That changes the shares" |
| You're lost | Read out your measure again, and ask which part moves it |
| Ten minutes are left | Stop exploring. Name the first version, two risks and the close |

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>It is minute 50 of 60. You're still discussing data sources, and you have no proposal. What now?</legend>
<label class="lesson-check-option"><input type="radio" name="w48-q5" value="0"><span>Continue, because the data matters most</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q5" value="1"><span>Ask for more time</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48-q5" value="2"><span>Choose a first version with what you know, name two risks, and close with a recommendation</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q5" value="3"><span>Apologise and stop</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> A clear recommendation with stated doubts beats a perfect analysis without an end.</p>
</details>
</div>

## The role-play

### A hard message in four parts

<figure class="lesson-figure">
{% include figures/week-48/reply.svg %}
<figcaption><strong>Figure 4.</strong> The same order works for bad news, for a refusal and for an unwelcome truth.</figcaption>
</figure>

1. **Say it.** The main point comes in your first or second sentence. Greetings and
   background make people nervous, and they stop listening.
2. **Own it.** Name your own part. Don't blame anyone, even when they deserve it.
3. **Offer.** Give two ways forward, and say which one you'd choose.
4. **Agree.** Ask a question. Then fix who does what, and when.

After that, **stop talking**. Silence feels long to you. To the customer, it's time to think.

### Script 1: Monday's launch is off

It's Friday, 4 pm. The lift pilot starts on Monday. A test has just shown that engineers can
see door codes for buildings that aren't theirs. The operations director calls.

| | A weak answer | A strong answer |
| --- | --- | --- |
| "All set for Monday?" | "Mostly! There are a few small issues." | "No. We should not go live on Monday. A test today showed engineers could see door codes for other buildings. Nobody outside the test saw them." |
| "How did you find this only now?" | "Your team sent the building list late." | "I tested access too late. It should have been in week one. It now runs on every change." |
| "I need something for the board." | "We'll work all weekend. It will definitely be ready." | "Two options. Northgate alone starts on Tuesday, with door codes switched off. Or all six depots start on the following Monday. I'd choose Northgate. Which fits your board meeting?" |

The strong answers do four things. The news comes first. "Nobody outside the test saw them"
answers the director's next fear before it is spoken. "I tested too late" ends the argument
about blame. And the last question finds out what the director really needs, which is
something to show the board on Wednesday.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A customer asks why a problem was found so late. Part of the reason is that their own team was slow. What do you say?</legend>
<label class="lesson-check-option"><input type="radio" name="w48-q6" value="0"><span>Explain exactly who was slow</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48-q6" value="1"><span>Name your own part, and what you've changed</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q6" value="2"><span>"These things happen"</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q6" value="3"><span>Nothing, and change the subject</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The customer usually knows about their own team. Blame starts a fight about the past, when you need a plan for Monday.</p>
</details>
</div>

### Script 2: no, and here is what we can do

A sales head loves your tool. It drafts quotes, and a person checks each one. "From Friday,
let's have it send them straight to customers." Last week, 7 of 100 drafts had a wrong price.

- **Weak:** "Sure, we can switch that on."
- **Also weak:** "That's against our policy."
- **Strong:** "I'm glad it helps. I wouldn't send them unchecked yet: 7 in 100 drafts had a
  wrong price last week. What's making you want to skip the check?"

The answer is: "Quotes wait two days for a check. We lose orders." The request was unsafe. The
problem behind it is real, and you can solve it:

> "By Friday, a queue that shows small quotes first, each checked in one click. I'll count the
> errors for two weeks. If small quotes stay under 1 in 100, we can talk about sending those
> directly."

A good refusal has three parts: **the reason, another way, and what would change your
answer**. The last one turns "no" into "not yet, and here's the test".

Some requests stay a no, such as using patients' data without permission, or hiding an error
from a regulator. Say that plainly, once, and offer to help with what lies behind it.

### Script 3: "Why can't it be 100%?"

A finance chief has ten minutes. Your invoice reader was right on 372 of 400 checked invoices,
or 93%.

- **Weak:** "The model is probabilistic, so retrieval recall limits the F1."
- **Dangerous:** "It will be 100% once it has learned enough."
- **Strong:** "It reads like a fast new clerk. It was right on 93 of 100 invoices, and some
  scans can't be read by anyone. So we plan for the other 7. It doesn't pay anything. A clerk
  confirms, and unclear ones are marked. How many do your clerks get wrong today?"

Three habits for non-technical listeners:

- **Compare with something familiar.** A new clerk, a sat nav, a spell-checker.
- **Count people or things, not percentages.** "7 in every 100 invoices" is clearer than "93%
  accuracy".
- **Say what happens to the wrong ones.** An executive isn't afraid of an error. They're afraid
  of an error that nobody catches.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A director asks, "Can you promise that it won't make mistakes?" Which answer is best?</legend>
<label class="lesson-check-option"><input type="radio" name="w48-q7" value="0"><span>"Yes, we've tested it thoroughly."</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q7" value="1"><span>"No AI system can promise that. It's in the nature of the technology."</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48-q7" value="2"><span>"No. It gets about 7 in 100 wrong, so a person confirms each one before anything is paid. Shall I show you what a wrong one looks like?"</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q7" value="3"><span>"I'd have to ask our data scientists."</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> It's honest, it has a number, and it shows the safeguard. The second answer is true, and leaves the director with nothing.</p>
</details>
</div>

### Six scenes to prepare

These six cover most of what an interviewer can act out. Each one is in the lab:

| Scene | Your first sentence | The usual mistake |
| --- | --- | --- |
| `late-launch`: bad news | "We should not go live on Monday." | hiding it behind "small issues" |
| `unsafe-shortcut`: a bad request | "I wouldn't do that yet, and here's why." | saying yes, or quoting a rule |
| `why-not-perfect`: explaining limits | "It gets about 7 in 100 wrong, and here's what we do with those." | technical words |
| `nobody-uses-it`: an unhappy user | "Could you show me the last time you tried it?" | defending the tool |
| `no-data-access`: someone blocks you | "What would have to be true for this to be safe?" | going over their head |
| `one-more-thing`: a growing project | "What would you use it for first?" | an easy yes |

```shell
python -m labs.week_48.demo roleplay late-launch
```

Say your own reply aloud before you read the three choices. Then write your best opening in a
file and check it:

```shell
python -m labs.week_48.demo reply late-launch my-reply.txt
```

### Better words

| Instead of | Say |
| --- | --- |
| "There's a small issue." | "We found a problem. Here's what it affects." |
| "That's not possible." | "Not by Friday. By Friday I can do this." |
| "You should have told us." | "I should have asked earlier." |
| "It will definitely work." | "It worked on 372 of 400. We'll know more on Thursday." |
| "I'll look into it." | "I'll send you the cause by noon tomorrow." |
| "Any questions?" | "Which of these two worries you more?" |
| "The model hallucinated." | "It gave a wrong answer that sounded right." |

### When it goes wrong

- **The customer is angry.** Lower your voice, and slow down. Say back what you heard: "You
  told the board Monday, and now you have to tell them something else." Then go on. Don't tell
  anyone to calm down.
- **They repeat the same demand.** Your answer didn't meet their need. Ask: "What would Friday
  give you?"
- **You don't know.** "I don't know. I'll find out, and write to you by five today." Then stop.
  Guessing is worse.
- **You promised too much.** Correct it in the same conversation: "I said definitely. I can't
  promise that. What I can promise is ..."
- **You forgot that it's a game.** Stay in the scene. Speak *to* the customer, not *about*
  them. "I'd tell them that it's delayed" isn't a role-play. "It's delayed" is.

> **Tip.** The interviewer often holds back a fact, such as the board meeting on Wednesday.
> One open question in each turn is the way to find it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The customer says for the third time, "I need this on Friday." What should you try?</legend>
<label class="lesson-check-option"><input type="radio" name="w48-q8" value="0"><span>Repeat your reasons more slowly</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q8" value="1"><span>Agree, to calm things down</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q8" value="2"><span>Offer a discount</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48-q8" value="3"><span>Ask what they need to have in hand on Friday, and why</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> A repeated demand means that you haven't found the need behind it. There may be a meeting, a promise or a person waiting.</p>
</details>
</div>

## Other rounds with an FDE flavour

### Too many requests, too little time

You may get a list of requests, and a team with two weeks. For example, two engineers have 20
working days between them:

| Request | Days | What you learn by asking |
| --- | ---: | --- |
| A. Fix an export that fails | 3 | the largest customer renews in three weeks |
| B. Single sign-on | 8 | promised in a contract, due in two weeks |
| C. New dashboard design | 10 | sales would like it; no date |
| D. Alerts when an import fails | 4 | 12 support tickets a week |
| E. AI summaries | 15 | the chief executive's idea |

First, keep some days free. Something always breaks, so plan 16 of the 20. Then:

- **A and B** have real dates and real losses. That's 11 days.
- **D** saves work every week. Now it's 15.
- **C** waits, and you tell sales when you'll look at it again.
- **E** gets the last day: a talk with the chief executive about what it's for, and a sketch.

Say who will be unhappy, and what you'd tell them. Leaving things out is easy. Leaving them
out in a way that people accept is the skill.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why plan only 16 of the 20 days?</legend>
<label class="lesson-check-option"><input type="radio" name="w48-q9" value="0"><span>Because engineers are slow</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q9" value="1"><span>To make the list look shorter</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48-q9" value="2"><span>Because urgent problems will come, and a full plan breaks on the first one</span></label>
<label class="lesson-check-option"><input type="radio" name="w48-q9" value="3"><span>Because meetings aren't allowed</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> A plan without any slack fails on day two, and then the promised dates go with it.</p>
</details>
</div>

### One project, three listeners

A Cognition candidate presented one past project to both leaders and engineers. The advice was
to explain the business reason in the first five minutes. Prepare the same project three times:

| Listener | Length | Lead with |
| --- | --- | --- |
| An executive | 1 minute | what it was worth, and one decision they'd care about |
| A user | 3 minutes | how their day changed |
| An engineer | 10 minutes | the hardest choice, what you rejected, and what broke |

Build all three from the evidence record in [Week 24]({{ '/weeks/week-24/' | relative_url }}), so that the numbers match.

### A take-home that keeps moving

One OpenAI candidate had a week to build a search system, then walked an interviewer through the
design. So a take-home is a conversation that you prepare for:

- Write one page first: who it's for, what "good" means, and what you left out.
- Test it on 20 examples, and show the ones that fail.
- Keep the parts that may change in one place, such as the data source, the ranking and the
  prompt. "What if the customer has ten times more products?" is a likely question.
- Stop at the time limit, and list what you'd do next. The [timed
  builds]({{ '/interview-prep/timed-builds/' | relative_url }}) train this.

### "Why FDE, and not a product team?"

Weak answers praise the title or the travel. A strong one takes 90 seconds:

1. **A real moment.** "I sat with the analysts who used my tool, and saw that they copied its
   answer into a spreadsheet."
2. **What it taught you.** "The export mattered more than the model. I'd never have learned
   that from a ticket."
3. **The cost, said openly.** "I know that it means unfinished systems, changing plans and
   travel."
4. **Why here.** One customer or product of *this* company, and what you'd want to learn.

Use your own story. An invented one falls apart at the first question.

## Run the lab

```shell
python -m labs.week_48.demo cases
python -m labs.week_48.demo interview night-ward
python -m labs.week_48.demo diagnose
python -m labs.week_48.demo review labs/week_48/answers/lift-visits-weak.toml
python -m labs.week_48.demo review labs/week_48/answers/lift-visits-strong.toml
python -m labs.week_48.demo roleplay why-not-perfect
python -m pytest tests/test_week48_fde_interview.py -q
```

`interview` answers only what you ask. If you propose a solution too early, it stops you. At
the end it lists what you missed. `review` scores a written answer out of 21. The weak example
gets 2, because it asks one question, trusts the dropdown and plans 26 weeks. The strong one
gets 21.

**Know its limits.** The interviewer matches words, so it sometimes misses a good question. Ask
it again in another way, or state an assumption, as you would in the room. The scores check that
the parts are there and fit together. They can't tell whether your idea is good, or whether you
sound as if you care.

## Practise with a friend

Your friend doesn't need to be an engineer. For a role-play, that's even better.

```shell
python -m labs.week_48.demo card nobody-uses-it
```

1. They read the card. You read only the scene.
2. Play for five minutes. They reveal the hidden facts only if you ask, or earn them.
3. They answer three questions. *When did you first understand the main point? Did you feel
   blamed? What happens next, and when?*
4. Swap, and play it again. You learn as much from the other chair.

If you're alone, record yourself. Listen for the second at which the main point arrives.

## If your interview is in three days

| Day | Morning | Evening |
| --- | --- | --- |
| 1 | The seven steps, and the lift case | `interview` for two cases, aloud |
| 2 | One full case with a clock | Scripts 1 to 3, then all six `roleplay` scenes |
| 3 | One case and one role-play with a friend | "Why FDE?", one project for three listeners, and sleep |

Skip the assessment and the written `review` if you must. Don't skip speaking aloud.

## Interview answer: "A customer wants a chatbot. What do you do?"

> "I'd ask what happens today, before I talk about a chatbot. Who gets stuck, how often, and
> what does it cost? I'd ask to see the last real example, and I'd read about 50 records
> myself, because the categories in a system are often wrong. Then I'd split the problem into a
> few causes, and see which one is big *and* within reach. It may be a chatbot. It may be a
> missing document, or a form. I'd propose one small version, for one team, for about four
> weeks, with a person checking the output, a number to move, and a result that would make us
> stop. And I'd tell the customer plainly how the chatbot fits in, so nobody feels ignored."

## Exercises

1. Do `chilled-waste` in 45 minutes instead of 60. What did you cut?
2. Take the lift case. Suppose that the call names the fault in only 2 of 10 parts cases, not
   7. Recalculate both options. Is the parts list still the better start?
3. Write up `claims-letters` in the lab's format, and reach "ready".
4. In `late-launch`, the director says: "Hide the door codes screen and launch on Monday
   anyway." Write your reply. Is it a no?
5. Find three solutions disguised as problems in your own job. What was the problem behind each?
6. Rewrite your best project story for a user, in three minutes, without one technical word.

<details>
<summary>Check exercise 2</summary>
<p>The parts list can now touch 2 in 10 of 840 = 168 visits. At one half, that saves 84, less than the assistant's 135. So the assistant would be the better of the two. The recommendation depends on that 7 in 10, which is why it is the first thing to check at the customer's site.</p>
</details>

## Finish with evidence

You're done when you can show:

- a recording of a 60-minute case, with no solution in the first ten minutes;
- all six topics covered in two `interview` runs on cases that you hadn't read;
- a written case that `review` calls "ready";
- a first reply for each of the six scenes, in your own words;
- your 90-second "Why FDE?"; and
- one round with a friend, and two things that you changed after it.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>A customer's request often hides a solution. Ask about the last real example.</li>
<li>Ask about goal, people, money, process, data and limits before you propose anything.</li>
<li>Check who fills in a number before you trust it. Fifty notes can overturn a report.</li>
<li>Start where the share of the problem times the share you can fix is largest.</li>
<li>A first version has a user, a date, a check, a list of what's left out, and a reason to stop.</li>
<li>In a hard conversation: say it, own it, offer two ways, agree on who and when.</li>
<li>A good no has a reason, another way, and what would change your answer.</li>
</ul>
</div>

## Sources

Checked on 23 December 2026. Halden Lifts and the other customers are made up.

**From the companies**

- [Interviewing at Palantir: advice from Palantirians](https://blog.palantir.com/interviewing-at-palantir-advice-from-palantirians-88444a90e7c4)
- [OpenAI interview guide](https://openai.com/interview-guide/), for its stages and rules on AI
- [Anthropic's guidance on AI for candidates](https://www.anthropic.com/candidate-ai-guidance)
- [A Databricks forward deployed engineer posting](https://www.databricks.com/company/careers/engineering---pipeline/forward-deployed-engineer-8984921002)

**From candidates** (one person each, some about a year old)

- [Palantir](https://www.aced.io/experiences/palantir-forward-deployed-engineer-interview-414e04): the breakdown round, from an interview for the related deployment strategist role
- [Cognition](https://www.aced.io/experiences/cognition-ai-forward-deployed-engineer-interview-0f2ca2): the made-up company and customer call
- [Stripe](https://www.aced.io/experiences/stripe-forward-deployed-engineer-interview-5498d0): the list of requests and the stuck client
- [OpenAI](https://www.aced.io/experiences/openai-forward-deployed-engineer-interview-0b9c09): the take-home and the coding round with AI

**From preparation companies** (useful, and they sell courses)

- [Aced's FDE guide](https://www.aced.io/blog/forward-deployed-engineer-interview-the-definitive-2026-guide-fde), the article that several universities republish
- [Aced on ElevenLabs](https://www.aced.io/guides/elevenlabs-forward-deployed-engineer-interview) and [on OpenAI](https://www.aced.io/guides/openai-forward-deployed-engineer-interview)

Puzzles and data science case studies are a different kind of question. This week doesn't cover
them.
