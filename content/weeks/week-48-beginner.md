---
layout: week
week: 48
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-23
estimated_hours: 4
permalink: /weeks/week-48/beginner/
title: "Talk to a customer like a forward deployed engineer, step by step"
description: Learn what a forward deployed engineer does, how to find the real problem behind a customer's request, and how to give bad news in plain words. With a small example, two scripts and a lab that plays the customer.
summary: Some engineers work inside a customer's team. Their interviews test how you ask questions, and how you say difficult things. This page teaches both, one small step at a time.
kicker_primary: Beginner path
kicker_secondary: Customer questions and difficult conversations
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-48/
---

## What is a forward deployed engineer?

Most engineers build one product for many customers. A **forward deployed engineer**, or
**FDE**, works closely with one customer at a time. They learn how that customer works, and
build what they need, together with them.

So an FDE needs two skills besides coding:

- finding out what the customer *really* needs; and
- saying difficult things clearly and kindly.

Interviews test both. You need no maths and no new tools for this page.

The [production version]({{ '/weeks/week-48/' | relative_url }}) has the full method and six
cases. The [Week 48 assessment]({{ '/assessments/week-48/' | relative_url }}) lets you test
yourself.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this page you will be able to</p>
<ul>
<li>tell a request apart from a problem;</li>
<li>ask six useful questions about any problem;</li>
<li>choose a small first step; and</li>
<li>give bad news in four short parts.</li>
</ul>
</div>

## A request is not a problem

A friend says, "I need a bigger fridge." You could help them buy one. Or you could ask, "What
happened?" Then you hear: "Food keeps going bad." You look inside, and the old food is at the
back, where nobody sees it. A bigger fridge would only hide more of it.

- The **request** is what someone asks for: a bigger fridge.
- The **problem** is what hurts: food goes bad.

Customers do the same. They say, "We need an AI chatbot." That's a request. Your first job is
to find the problem.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which of these is a problem, not a request?</legend>
<label class="lesson-check-option"><input type="radio" name="w48b-q1" value="0"><span>"We need a dashboard."</span></label>
<label class="lesson-check-option"><input type="radio" name="w48b-q1" value="1"><span>"Please build us an app."</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48b-q1" value="2"><span>"Our parcels arrive two days late."</span></label>
<label class="lesson-check-option"><input type="radio" name="w48b-q1" value="3"><span>"We want to use AI."</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Late parcels hurt someone. The other three are ideas about what to build.</p>
</details>
</div>

## Four steps

<figure class="lesson-figure">
{% include figures/week-48/path.svg %}
<figcaption><strong>Figure 1.</strong> Don't talk about what you'd build until the third step.</figcaption>
</figure>

Let's use them on a made-up company. Halden Lifts repairs lifts. Its engineers often have to
go back to a lift they visited a few days before. The boss wants an AI app that tells
engineers how to repair a fault.

### Step 1: ask

Ask one question about each of these six things:

| Ask about | For example |
| --- | --- |
| The goal | "What would you like to be better in six months?" |
| The people | "Who does this work?" |
| The money | "What does one extra visit cost?" |
| What happens | "Can you tell me about the last time?" |
| What's written down | "What do you record after a visit?" |
| The limits | "What must never happen?" |

The fourth question is the best one. The boss answers: "Last Tuesday, the engineer knew the
fault at once. But the part wasn't in the van."

Now you know something important. An app that explains the fault wouldn't have helped.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Why is "tell me about the last time" such a good question?</legend>
<label class="lesson-check-option"><input type="radio" name="w48b-q2" value="0"><span>It is polite</span></label>
<label class="lesson-check-option"><input type="radio" name="w48b-q2" value="1"><span>It takes a long time to answer</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48b-q2" value="2"><span>A real example has facts in it, and general answers often don't</span></label>
<label class="lesson-check-option"><input type="radio" name="w48b-q2" value="3"><span>It shows that you know about lifts</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> People often describe how work *should* go. A real day shows how it goes.</p>
</details>
</div>

### Step 2: split

Why do engineers go back? You read their notes and count the reasons. Out of every 100 second
visits:

- in 56, the part wasn't in the van;
- in 18, the engineer was wrong about the fault;
- in 13, nobody was there to open the door; and
- in 13, there was another reason.

The boss's computer system said something else. It said that engineers were wrong 64 times in
100. Why? The engineers choose a reason from a list on their phone. "Wrong diagnosis" is the
first one, and tired people leave it there.

So before you believe a number, ask **who wrote it down, and how**.

### Step 3: choose

The boss's app could help with 18 in 100 visits. A list of likely parts, given to the person
who loads the van, could help with many of the 56. Choose the second one.

### Step 4: start small

Don't change the whole company. Say:

- **who**: the people who plan the visits in one town;
- **how long**: four weeks;
- **who checks**: a person looks at each list; and
- **when we stop**: if this town does no better than the others.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What makes a good first step for a customer?</legend>
<label class="lesson-check-option"><input type="radio" name="w48b-q3" value="0"><span>Everything they asked for, all at once</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48b-q3" value="1"><span>Something small, for one team, that shows in a few weeks whether the idea works</span></label>
<label class="lesson-check-option"><input type="radio" name="w48b-q3" value="2"><span>A long document</span></label>
<label class="lesson-check-option"><input type="radio" name="w48b-q3" value="3"><span>The newest model</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> If a small step fails, you've lost four weeks. If a big one fails, you've lost a year.</p>
</details>
</div>

## Saying something difficult

Sometimes the interviewer plays a customer, and you have bad news. It feels natural to start
softly and explain for a long time. That makes it worse. Use four parts:

1. **Say it.** The news comes first.
2. **Own it.** Say what you did wrong. Don't blame others.
3. **Offer.** Give two ways forward.
4. **Agree.** Ask which one. Then say what you'll do, and when.

### An example

You promised a new tool for Monday. On Friday you find a problem.

> **You:** "The tool won't be ready on Monday. Today I found that it shows people addresses
> that they shouldn't see. I should have tested that earlier. We can start with one team on
> Tuesday, without addresses. Or everyone can start a week later. Which is better for you?"
>
> **Customer:** "One team on Tuesday."
>
> **You:** "Good. I'll write to you on Monday by noon and tell you if we're ready."

It takes 25 seconds. Read it aloud, and find the four parts.

Now a bad version:

> "Hi! So, there have been a few small things, and your team sent the list late, but don't
> worry, it will definitely be fine!"

It hides the news, blames the customer, and makes a promise that nobody can keep.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You have bad news for a customer. What comes first?</legend>
<label class="lesson-check-option"><input type="radio" name="w48b-q4" value="0"><span>A long explanation of the technology</span></label>
<label class="lesson-check-option"><input type="radio" name="w48b-q4" value="1"><span>Something nice about their company</span></label>
<label class="lesson-check-option"><input type="radio" name="w48b-q4" value="2"><span>Who caused it</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48b-q4" value="3"><span>The news itself</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> The customer feels that something is wrong. Until you say it, they can't listen to anything else.</p>
</details>
</div>

### Saying no

A customer wants something unsafe: "Let the AI send prices to people without a check." Don't
only say no. Give **a reason, and another way**:

> "I wouldn't do that yet. Last week, 7 prices in 100 were wrong. But I can make checking
> faster: one click for each. Would that help?"

## If you get stuck

It happens to everyone. These sentences help:

- "Let me think for a moment."
- "I don't know this industry. Could you give me an example?"
- "I'll guess 100 a day. Is that far off?"
- "I don't know. I'll find out, and tell you by five o'clock."

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The customer asks something that you can't answer. What do you say?</legend>
<label class="lesson-check-option"><input type="radio" name="w48b-q5" value="0"><span>A guess that sounds sure</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w48b-q5" value="1"><span>"I don't know. I'll find out, and tell you by five o'clock."</span></label>
<label class="lesson-check-option"><input type="radio" name="w48b-q5" value="2"><span>"That's a difficult question," and nothing more</span></label>
<label class="lesson-check-option"><input type="radio" name="w48b-q5" value="3"><span>"You should ask someone else."</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> It's honest, and the customer knows when an answer will come. Then make sure that it does.</p>
</details>
</div>

## Try it yourself

```shell
python -m labs.week_48.demo interview lift-visits
python -m labs.week_48.demo roleplay late-launch
```

The first command plays the customer. Type a question, and it answers. Type `done`, and it
shows what you forgot to ask. The second plays a difficult talk, and you choose what to say.

1. In the first, try to hear all six facts in eight questions or fewer.
2. In the second, say your own answer aloud before you choose.
3. Ask a friend to tell you about something annoying at work. Ask the six questions. Don't give
   any advice until you've finished.

## Words to know

| Word | Meaning |
| --- | --- |
| Forward deployed engineer | an engineer who works closely with one customer |
| Case | an interview question about a big, unclear problem |
| Role-play | the interviewer acts as a customer, and you answer as yourself |
| Pilot | a small, short test with real users |
| Dispatcher | the person who plans the visits |

## Say it in an interview

> "When a customer asks for something, I first find out what's going wrong. I ask about the last
> time it happened, who was there, and what it cost. I check the numbers, because the records
> aren't always right. Then I choose one cause that's big and that we can fix, and I try
> something small with one team for a few weeks. If there's bad news, I say it early, I say what
> I'll do about it, and I give the customer a choice."

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>A request is what people ask for. A problem is what hurts.</li>
<li>Ask about the last time it happened.</li>
<li>Before you believe a number, ask who wrote it down.</li>
<li>Choose a cause that's big and that you can fix. Start small.</li>
<li>Bad news: say it, own it, offer two ways, agree on the next step.</li>
<li>When you say no, give a reason and another way.</li>
</ul>
</div>

Halden Lifts and its numbers are made up. The sources about real interviews are in the
[production version]({{ '/weeks/week-48/' | relative_url }}).
