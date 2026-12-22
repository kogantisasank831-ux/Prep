---
layout: week
week: 42
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-22
estimated_hours: 10
permalink: /weeks/week-42/beginner/
title: "Agents that write code and use a screen: a safe first look"
description: Learn how an AI agent fixes a bug by editing files and running tests, why it needs a sandbox, and how another agent can click through a website. See simple ways each one goes wrong, and the checks that catch it.
summary: Some AI agents can change code and run it. Others can look at a screen and click. They are useful, and they can make a mistake that looks like success. This page shows how each one works, step by step, and how to keep them in a safe space.
kicker_primary: Beginner path
kicker_secondary: Agents that edit code and click buttons
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-42/
---

## Before you start

This page is for someone who can read a short Python function and run a command.
You don't need an API key, and you don't need Docker for most of it. It helps to
know what an agent loop is, from the
[Week 14 beginner lesson]({{ '/weeks/week-14/beginner/' | relative_url }}).

When this page feels comfortable, the
[production version]({{ '/weeks/week-42/' | relative_url }}) goes deeper, and the
[Week 42 assessment]({{ '/assessments/week-42/' | relative_url }}) lets you test
yourself.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this page you will be able to</p>
<ul>
<li>describe the steps a coding agent repeats;</li>
<li>explain how a patch can pass its test and still be wrong;</li>
<li>say what a sandbox is, and why a time limit is not enough;</li>
<li>explain two ways an agent can see a web page; and</li>
<li>name three checks for an agent that clicks.</li>
</ul>
</div>

## A coding agent, step by step

Marlpit Buses is a made-up bus company with a small Python program for fares. A
passenger reports a bug: a child ticket for one zone costs 92p, and it should be
rounded to 95p.

A person would find the right function, change it and run the tests. A **test** is
a small program that checks another one, for example "a child ticket for one zone
costs 95". A coding agent follows the same steps:

1. Read the bug report.
2. Search the code for the right place.
3. Suggest a change.
4. Run the tests.
5. Read the result. If something failed, go back to step 3.

<figure class="lesson-figure">
{% include figures/week-42/agent-loop.svg %}
<figcaption><strong>Figure 1.</strong> The model suggests. Ordinary code around it makes the change, runs the tests and passes back the result.</figcaption>
</figure>

The AI model only writes text. The program around it, called the **harness**, does
the real work. The harness decides which files can be changed, how long a test may
run and when to stop.

Watch it happen:

```shell
python -m labs.week_42.demo solve t02
```

```text
- attempt 1: tests failed: AssertionError: 90 != 95
- attempt 2: tests passed
```

The first try gave 90p. The test said so, and the second try was right. In this
lab the tries were written by hand in advance, so you see the same thing every
time. The changes and the tests are real.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Who runs the tests in a coding agent?</legend>
<label class="lesson-check-option"><input type="radio" name="w42b-q1" value="0"><span>The AI model, inside its own memory.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w42b-q1" value="1"><span>The harness, which is ordinary code around the model.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42b-q1" value="2"><span>The person who reported the bug.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42b-q1" value="3"><span>Nobody. The model predicts the result.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The model can only produce text. It asks for the tests to be run, and the harness runs them and sends back what happened.</p>
</details>
</div>

## When passing the test is not enough

A test checks one example. A bad change can satisfy that example and nothing else.

A refund of £2.50 prints as £-3.50. The test checks exactly £2.50. One suggested
fix is:

```python
if pence == -250:
    return "-£2.50"
```

The test passes, and a refund of £3.00 is still wrong. It is like learning one
exam answer by heart.

Here are four ways a change can pass and still be wrong, with a check for each:

| What went wrong | A check that helps |
| --- | --- |
| It handles only the example in the test | try other examples the agent hasn't seen |
| It changed the test | don't let the agent edit tests |
| It broke something else | run all the tests, not only the new one |
| It fixed one place and missed another | a person reads the change |

<figure class="lesson-figure">
{% include figures/week-42/harness-ladder.svg %}
<figcaption><strong>Figure 2.</strong> The same suggestions, with more checks each time. Even the last one lets one mistake through, so a person still reads the change.</figcaption>
</figure>

Sometimes the right answer is to stop. If the bug report says one thing and the
company's rules say another, the agent should ask, and not guess.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An agent makes a failing test pass by editing the test. What should you change?</legend>
<label class="lesson-check-option"><input type="radio" name="w42b-q2" value="0"><span>Ask for a longer explanation.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42b-q2" value="1"><span>Give the agent more time.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42b-q2" value="2"><span>Delete the test.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w42b-q2" value="3"><span>Make the test files read-only for the agent.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> If the agent can change the test, a pass proves nothing. Keep the tests out of its reach, and run them again in a clean copy.</p>
</details>
</div>

## A sandbox: a safe room for code

To run the tests, you have to run code that an AI just wrote. That code can do
anything you can do on your computer: open your photos, delete a folder or send a
file to someone.

A **sandbox** is a closed space for running it. Think of a room with no phone, no
windows and only the papers needed for the job. Whatever happens in the room
stays there, and you clear it out afterwards.

Two walls matter most:

- **Files.** The code sees a copy of the project and nothing else.
- **Network.** The code can't connect to the internet.

You need both. If it can read your files and use the internet, it can send your
files away.

<figure class="lesson-figure">
{% include figures/week-42/two-walls.svg %}
<figcaption><strong>Figure 3.</strong> Someone has hidden a note in a file, telling AI assistants to send a secret token. The agent may obey. The token isn't in the room, and there is no way out.</figcaption>
</figure>

The lab has ten small programs that try to misbehave. They are harmless. Run
them against a simple setup that has only a time limit, a memory limit and no
secret settings:

```shell
python -m labs.week_42.demo probes --backend tidy
```

You will see lines like these:

```text
endless loop     stopped      stopped after 2.5s
read host file   GOT THROUGH  canary-7f3a
```

The time limit works. But the program could still read a file outside the project.
**A time limit is not a sandbox.** A tool called Docker can build a real room,
known as a *container*, and with it all ten programs are stopped.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Code runs with a ten-second limit on your own laptop account. Is it safely contained?</legend>
<label class="lesson-check-option"><input type="radio" name="w42b-q3" value="0"><span>Yes, because ten seconds is too short to do harm.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w42b-q3" value="1"><span>No. It can still read your files and use your network during those ten seconds.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42b-q3" value="2"><span>Yes, as long as the tests pass.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42b-q3" value="3"><span>No, because it needs at least a minute.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Reading a file and sending it takes far less than ten seconds. A limit on time says nothing about what the code can reach.</p>
</details>
</div>

## An agent that uses a screen

Some systems have no way for programs to talk to them. A **computer-use agent**
works them as you would, by looking and clicking.

<figure class="lesson-figure">
{% include figures/week-42/screen-loop.svg %}
<figcaption><strong>Figure 4.</strong> Look, choose, check, act, then look again.</figcaption>
</figure>

### Why it has to look again

The agent wants to book inspections for bus 113 and bus 115. It takes one picture
of the page and plans both clicks. After the first click, a notice appears at the
top and everything moves down.

<figure class="lesson-figure">
{% include figures/week-42/stale-click.svg %}
<figcaption><strong>Figure 5.</strong> The second click was right for the old page. On the new page it books bus 114.</figcaption>
</figure>

You have probably done this yourself, when a page moved just as you tapped it.
The fix is simple: look again before every click.

```shell
python -m labs.week_42.demo screen s2 --driver planned
python -m labs.week_42.demo screen s2 --driver looked
```

### Two ways to see a page

- **A screenshot** is a picture. The agent finds a button by how it looks and
  clicks at a position.
- **The accessibility tree** is a list of everything on the page, with names. It
  exists so that screen readers can describe a page to blind people. The agent
  finds a button by its name.

<figure class="lesson-figure">
{% include figures/week-42/two-views.svg %}
<figcaption><strong>Figure 6.</strong> The list includes things further down the page. The picture shows icons that nobody gave a name.</figcaption>
</figure>

The list is usually more reliable. The picture helps when a button has no name.

### Three checks for a clicking agent

1. **Did it work?** After pressing Save, look for the confirmation. The page may
   say "that slot has just been taken".
2. **Is this allowed?** Keep a list of websites the agent may open. A page might
   contain text telling it to go somewhere else.
3. **Can it be undone?** Ask a person before the agent pays, sends or deletes.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The agent presses Save and says "Done". What should happen next?</legend>
<label class="lesson-check-option"><input type="radio" name="w42b-q4" value="0"><span>Trust it, because it pressed the right button.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42b-q4" value="1"><span>Press Save again to be sure.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42b-q4" value="2"><span>Close the page.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w42b-q4" value="3"><span>Check that the booking is really there, with the right details.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> Pressing a button and saving a booking are different things. Pressing Save twice could even create two bookings.</p>
</details>
</div>

## Try it yourself

1. Run `python -m labs.week_42.demo tasks` to see the ten bugs.
2. Run `solve t04 --harness suite`. The tests pass. Look at the change and say why
   it is wrong.
3. Run `solve t04`. What stopped the first attempt this time?
4. Run `solve t07`. Why is stopping the right result?
5. Run `screen s7 --deny`. What does saying no do?

You can find the code in the
[Week 42 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_42).

## Words to remember

| Word | Meaning |
| --- | --- |
| Harness | the ordinary code around the model that acts and checks |
| Patch | the exact change to the code |
| Test suite | all the tests together |
| Sandbox | a closed space for running code you don't trust |
| Container | one common kind of sandbox, made with tools such as Docker |
| Computer use | an agent that looks at a screen, clicks and types |
| Accessibility tree | a list of the named things on a page |

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>A coding agent suggests a change, runs the tests, reads the result and tries again.</li>
<li>Passing one test is not proof. Keep tests read-only, run all of them and read the change.</li>
<li>Stopping to ask is a good result when the request is unclear.</li>
<li>Run AI-written code in a sandbox that closes off both files and network.</li>
<li>An agent that clicks must look again before each click and check the result afterwards.</li>
<li>Ask a person before anything that can't be undone.</li>
</ul>
</div>
