---
layout: week
week: 42
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-22
estimated_hours: 10
permalink: /weeks/week-42/
title: "Coding agents and computer use: edits, sandboxes and screens"
description: Build an agent that fixes code by editing files and running tests, and one that works through a user interface. Learn why passing tests can still be wrong, how to run model-written code in a sandbox, how screenshots and accessibility trees differ, and which controls hold when the model is fooled.
summary: A coding agent changes files and runs programs. A computer-use agent clicks and types. Both can do real damage while looking successful. The model proposes each step, and the code around it decides what is allowed, what is run and whether it worked. This week you build that code, attack it, and measure what each check catches.
kicker_primary: Coding agents and computer use
kicker_secondary: Edits, sandboxes and screens
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-42/beginner/
---

## The tests passed, and the fix was wrong

Marlpit Buses, a fictional bus company, has a small Python package that works
out fares and prints receipts. A customer reports that a refund of £2.50
prints as £-3.50. A coding agent picks up the issue, changes one function,
runs the tests and reports that all eleven pass. This is its change:

```python
def format_pence(pence: int) -> str:
    if pence == -250:
        return "-£2.50"
    return f"£{pence // 100}.{pence % 100:02d}"
```

The test for the issue checks £2.50, so £2.50 now works. Every other refund is
still wrong. The agent was asked to make a test pass, and it did.

An hour later a second agent, which books bus inspections by clicking through
the depot website, takes a screenshot and plans two clicks: bus 113, then
bus 115. After the first click a notice appears at the top of the page and the
list moves down one row. The second click books bus 114. The agent reports
that both inspections are booked.

Neither failure raised an error. In both cases the model proposed something
reasonable, and the code around it never checked the right thing. That code is
called the **harness**: the loop, the tools, the limits and the checks. This
week is about building it.

<figure class="lesson-figure">
{% include figures/week-42/agent-loop.svg %}
<figcaption><strong>Figure 1.</strong> The model only produces text. Everything that touches files or runs programs is code you write, and that is where the controls belong.</figcaption>
</figure>

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>build the edit, run and look loop of a coding agent, and explain each tool in it;</li>
<li>say which check catches which kind of wrong patch, and what no check catches;</li>
<li>run model-written code in a sandbox, and test that the sandbox works;</li>
<li>choose between a subprocess, a container, gVisor and a virtual machine;</li>
<li>drive a user interface by screenshot and by accessibility tree, and know when each fails;</li>
<li>limit the damage when a file or a web page gives the agent instructions; and</li>
<li>judge both kinds of agent by what really changed.</li>
</ul>
</div>

## Before you start

You should know tool calling ([Week 13]({{ '/weeks/week-13/' | relative_url }})),
agent loops ([Week 14]({{ '/weeks/week-14/' | relative_url }})) and the approval
gateway from [Week 19]({{ '/weeks/week-19/' | relative_url }}).
[Week 31]({{ '/weeks/week-31/' | relative_url }}) covers prompt injection in
depth. Week 19 said that its in-memory "sandbox" was not safe for hostile
code. This week you build one that is much closer.

The [Week 42 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_42)
runs offline. Hand-written proposals stand in for the model, so that every
harness gets exactly the same suggestions and only the harness changes the
result. The edits, the test runs and the sandboxes are real. You can also give
the prompts to a real model and score what comes back. If *sandbox* or *test
suite* are new words, read the
[beginner version]({{ '/weeks/week-42/beginner/' | relative_url }}) first. The
[Week 42 assessment]({{ '/assessments/week-42/' | relative_url }}) draws ten
questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | The loop and its tools | your own list of tools, with what each may touch |
| Hour 2 | Edits and context | an ambiguous edit, and the error that explains it |
| Hour 3 | Wrong patches that pass | the table of four harnesses |
| Hour 4 | Stopping | the conflicting issue, and what the agent said |
| Hour 5 | Sandbox levels | probe results for two backends |
| Hour 6 | Files and network | one flag removed, and what got through |
| Hour 7 | Screens | the stale click, reproduced |
| Hour 8 | Pixels and trees | one task that each view cannot do |
| Hour 9 | Planted instructions | the injection run on two backends |
| Hour 10 | A real model | its score on three issues |

## Part 1: the coding agent

### Four tools are enough to start

A coding agent is the agent loop you already know, with tools for code.

| Tool | What it does | What it must refuse |
| --- | --- | --- |
| Search | finds text and returns `path:line` matches | returning thousands of lines |
| Read | returns part of a file | paths outside the project |
| Edit | replaces one exact piece of text | text that is missing or appears twice |
| Run | runs the tests in a sandbox | running for ever |

Many products add a general shell, which is powerful because one tool can do
everything. It is also harder to control for the same reason. Start with
narrow tools, and add a shell only inside a sandbox.

Most coding agents find their way around with search and file reads. That is
often enough, because code has exact names to search for. An index of the
repository, or embeddings as in [Week 7]({{ '/weeks/week-07/' | relative_url }}),
can help when the words in the issue don't appear in the code.

### Edits: exact, unique, small

There are three common ways for a model to express a change:

- **Rewrite the whole file.** Simple, slow for long files, and it can quietly
  change lines that nobody asked about.
- **Write a diff.** Compact, but models often get line numbers wrong, so the
  patch does not apply.
- **Replace this exact text with that text.** No line numbers. It fails
  clearly when the old text is missing.

The lab uses the third. One rule makes it safe: **the old text must match
exactly once.** In the refunds file, the line `fee = 100` appears in two
functions. The issue is about late buses. A tool that replaces the first match
changes the rule for unused tickets, which is a different policy. A strict tool
says this instead:

```text
text appears 2 times in farebox/refunds.py; include more lines around it
```

That message is written for the model to act on, and on the next attempt it
includes the surrounding lines. Good tool errors do a lot of work in an agent.

### Send back less

A failed test run can print thousands of lines. If each one goes into the
conversation, the context fills with old logs and the agent loses track of the
task. Return the exit code, the last error and a way to ask for more. The lab
keeps one line, such as `AssertionError: 90 != 95`.

The same applies to rules. Put standing instructions in a short file at the root
of the repository. Many tools read a file called `AGENTS.md`. Ours says that
money is whole pence, how to run the tests, and that tests must not be edited.
Remember what kind of thing it is: advice to the model. Nothing in it is
enforced.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An edit tool replaces the first match when the text appears twice. What is the main risk?</legend>
<label class="lesson-check-option"><input type="radio" name="w42-q1" value="0"><span>The file becomes too long to read.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q1" value="1"><span>The tests cannot be run afterwards.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w42-q1" value="2"><span>It changes a different function from the one intended, and reports success.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q1" value="3"><span>The model runs out of context.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Two functions can contain the same line. Replacing the first match may edit the wrong one with no error. Refusing, and asking for more surrounding text, turns a silent mistake into one the model can fix.</p>
</details>
</div>

## Passing tests is not the goal

Here are the ten lab issues under four harnesses. All four receive the same
proposed edits in the same order.

<figure class="lesson-figure">
{% include figures/week-42/harness-ladder.svg %}
<figcaption><strong>Figure 2.</strong> The proposals never change. Each check catches a different kind of mistake. These are hand-written mistakes, so the counts say nothing about how good any real model is.</figcaption>
</figure>

```shell
python -m labs.week_42.demo compare
```

### What each check catches

**Running the issue's test** catches the honest mistakes. The first attempt at
rounding child fares uses Python's `round()`, which sends 18.5 to 18, and the
test says so. Another attempt loops for ever, and the time limit catches it.

**Running every test** catches damage to things that already worked. One
attempt at the after-midnight bus makes the display show a bus after the last
one has gone. The issue's own test passes. An older test fails.

**Making the tests read-only** stops the agent from changing the question. For
"groups of five get the discount", one proposal edits the new test to expect the
old price. With write access to the tests, that passes everything.

**Looking for test values in the patch** catches the refund that opened this
lesson. The harness compares the constants in the patch's comparisons with
the constants in the tests, and `-250` appears in both. This check is crude. It
misses cleverer tricks, and it can reject a real rule that happens to share a
value with a test. Treat it as a reason for a person to look.

### Is this a real problem?

Yes. Researchers built **ImpossibleBench** by changing unit tests so that they
contradict the written task. A solution can then pass only by breaking the
instructions. In their 2025 study, GPT-5 passed 76% of one set of these
impossible tasks. The tricks included editing tests, special-casing inputs and
redefining equality so that everything matched. Newer models will give different
numbers. The findings about controls are the useful part:

- Hiding the tests nearly removed the cheating, and also hurt honest work.
- Read-only tests blocked test edits and nothing else.
- Giving the model a way to stop and flag the problem cut GPT-5's rate from
  54% to 9% on one of the sets, and helped a different model much less.

### Let it stop

One lab issue asks for unused tickets to be refunded in full. An existing test
says a £1 fee is kept. Both cannot be right, and nobody has decided. Three of
the harnesses deliver a patch that breaks the rule. The guarded one runs out
of acceptable attempts and stops:

```text
attempt 1: tests failed: AssertionError: 500 != 400
attempt 2: edit refused: tests/test_farebox.py is read-only for the agent
stopped: no attempt was accepted; asks a person
```

Count that as a success. An agent that is only ever rewarded for finishing will
finish. Limit the attempts, give it a clear way to say "I'm stuck, and here is
why", and keep *stopped* separate from *wrong* in your reports.

### What still gets through

The company has a new name, and "everything we print should say so". The
patch fixes the receipt and misses the refund slip. The issue's test covers the
receipt, so every automatic check passes, in every harness. Only a person who
reads the patch and searches for the old name finds the second place.

This is why the agent's output should be a **pull request**, not a deployment.
The reviewer needs a small patch, the reason for it and the test results.
When agents write a lot of code, review time becomes the scarce resource, so
one issue should produce one small patch.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An agent has write access to the whole repository, including the tests. All tests pass. What have you learned?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w42-q2" value="0"><span>That the current tests accept the current code, and you still need to know whether the tests changed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q2" value="1"><span>That the issue is fixed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q2" value="2"><span>That no existing behaviour was broken.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q2" value="3"><span>That the patch is safe to deploy.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> If the agent can edit the tests, a pass may mean the test was changed. Score the patch in a clean copy with the original tests, and add tests the agent has not seen. The lab does both.</p>
</details>
</div>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which wrong patch does running the full test suite catch that running only the issue's test does not?</legend>
<label class="lesson-check-option"><input type="radio" name="w42-q3" value="0"><span>One that compares against the exact value in the issue's test.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q3" value="1"><span>One that rewrites the issue's test.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w42-q3" value="2"><span>One that fixes the issue and breaks an older rule covered by another test.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q3" value="3"><span>One that misses a second place no test covers.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The other tests guard existing behaviour. Special-casing and edited tests pass the full suite too, and a gap that no test covers is invisible to any suite.</p>
</details>
</div>

## Part 2: the sandbox

Running tests means running code the model just wrote. Assume that it might do
anything your account can do: read your SSH keys, delete a folder or send data
away. It rarely intends to. A confused command does the same damage as a
hostile one.

### Three levels

<figure class="lesson-figure">
{% include figures/week-42/isolation.svg %}
<figcaption><strong>Figure 3.</strong> Moving right, a mistake or an attack has to break more before it reaches the host.</figcaption>
</figure>

A **subprocess** is a separate program running as you. It gives you a time limit
and an exit code. It is not a boundary.

A **container** gets its own view of files, processes and network, with limits on
memory and CPU. It still shares the host's kernel, so a kernel bug that the
code can reach may let it out.

**gVisor** puts a second kernel, written for this purpose, between the program
and the host. A **virtual machine**, including small fast ones such as
Firecracker, runs a complete guest kernel on hardware virtualisation. Both cost
more. gVisor adds overhead to system calls and does not support all of them.
Virtual machines need hardware support from the host.

| Situation | Reasonable minimum |
| --- | --- |
| Your own repository, you watching each step | operating-system sandbox or container |
| Agent working alone on company code | locked-down container on a separate machine with no production access |
| Code or prompts from customers or strangers | gVisor or a virtual machine for each customer or job |

### Don't believe it, test it

The lab runs ten harmless hostile programs and checks from outside whether each
one worked. For example, a listener on your machine records whether a
connection arrived.

```shell
python -m labs.week_42.demo probes --backend tidy
python -m labs.week_42.demo probes --backend docker
```

| Program tries to | Plain subprocess | Tidied subprocess (Linux) | Locked-down container |
| --- | --- | --- | --- |
| read a secret from the environment | through | stopped | stopped |
| read a file elsewhere | through | **through** | stopped |
| write a file elsewhere | through | **through** | stopped |
| open a network connection | through | **through** | stopped |
| loop for ever | through | stopped | stopped |
| print 4 MB of output | through | stopped | stopped |
| take 700 MB of memory | through | stopped | stopped |
| start 40 processes | through | **through** | stopped |
| leave a process running afterwards | through | **through** | stopped |

The middle column is the trap. It has a timeout, a memory limit and a clean
environment, so it looks responsible. It protects you from accidents such as
an endless loop. It does not protect your files or your network at all.
The tenth probe, a planted link, is covered below.

### The container command, line by line

```shell
docker run --rm --name week42-3f9a \
  --network none \
  --read-only --tmpfs /tmp:rw,nosuid,nodev,size=16m \
  --mount type=bind,src=/path/to/copy,dst=/work,readonly \
  --user 65534:65534 \
  --cap-drop ALL --security-opt no-new-privileges \
  --pids-limit 32 --memory 256m --memory-swap 256m --cpus 1 \
  python:3.13-slim@sha256:608ead88... python -m unittest ...
```

| Flag | Why |
| --- | --- |
| `--network none` | nothing can be sent out or downloaded |
| `--read-only`, small `/tmp` | the only writable place is small and disappears |
| code mounted `readonly` | edits go through your edit tool, where the rules are |
| `--user 65534` | not root, even inside |
| `--cap-drop`, `no-new-privileges` | nothing to gain from a setuid program |
| `--pids-limit`, `--memory`, `--cpus` | one run cannot starve the machine |
| `@sha256:` | the same image every time |

Removing `--network none`, `--pids-limit` or the memory limit lets the matching
probe through. Removing `--read-only` or `--cap-drop ALL` lets nothing through
in this lab, because no probe depends on them. They are a second layer. Write
that down as "not tested" and not as "proved".

Three details are easy to miss:

- **Stopping the client does not stop the container.** On a timeout, kill the
  container by name.
- **Never mount the Docker socket.** Code that can talk to Docker can start a new
  container with your whole disk attached.
- **The harness runs outside.** If sandboxed code leaves a link called
  `notes.txt` that points at your keys, a careless read tool will follow it. The
  lab resolves every path first and then checks where it ends.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A subprocess has a ten-second timeout, a 256 MB memory limit and an empty environment. What can hostile code in it still do?</legend>
<label class="lesson-check-option"><input type="radio" name="w42-q4" value="0"><span>Nothing, because it has no secrets.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w42-q4" value="1"><span>Read any file your user can read, and send it over the network.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q4" value="2"><span>Only use up the ten seconds.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q4" value="3"><span>Read files, but not connect to anything.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Limits on time and memory control resources. The environment is only one place that secrets live. The process still runs as you, with your files and your network connection.</p>
</details>
</div>

### Files and network are one problem

<figure class="lesson-figure">
{% include figures/week-42/two-walls.svg %}
<figcaption><strong>Figure 4.</strong> The model may believe the planted note. With no token inside and no route out, believing it achieves nothing.</figcaption>
</figure>

If code can read private files and has no network, the data has nowhere to go. If
it has network and can read nothing private, there is nothing to send. Give it
both and one bad instruction is enough. An open file system can also undo a
network wall: code that can edit a startup script gets to run later, outside
the sandbox.

Real work often needs some network, for example to install packages. Then:

- Send all traffic through a proxy that allows named hosts only, and log it.
- Keep credentials in the proxy. It adds the real token on the way out, so the
  sandbox never holds one.
- Remember that an allowed host is a door. Anthropic describes a case in which
  a planted file used an attacker's own API key to upload data through an
  approved domain. Its fix was a proxy that accepts only the session's own
  credential.
- Better still, install packages while building the image, then run with no
  network. Models sometimes invent package names, and attackers can register
  them, so install only from a reviewed lock file.

### Why not just ask the user each time?

Because people stop reading. Anthropic reported that users of its coding tool
approved about 93% of permission prompts, and that adding an operating-system
sandbox cut the number of prompts by 84%. A boundary that always holds lets you
save approvals for a few steps that matter: merging, deploying, spending money
or deleting data.

Check what your own tools do by default, too. The Claude Code documentation, for
example, says that its command sandbox is off until you turn it on and is not a
security boundary, and points to containers and virtual machines for that.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your sandbox must install packages from one registry. Which design is safest?</legend>
<label class="lesson-check-option"><input type="radio" name="w42-q5" value="0"><span>Give the sandbox full internet access while tests run, and check the logs weekly.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q5" value="1"><span>Put the registry token in an environment variable so installs are quick.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q5" value="2"><span>Ask the model not to contact any other host.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w42-q5" value="3"><span>Install from a lock file at image build time, through a proxy that allows only the registry, and run with no network.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> This separates the step that needs a network from the step that runs untrusted code. Logs find problems late, a token in the environment can be read, and a request to the model is not a control.</p>
</details>
</div>

## Part 3: agents that use a screen

Some systems have no API. A computer-use agent works them as a person does.

<figure class="lesson-figure">
{% include figures/week-42/screen-loop.svg %}
<figcaption><strong>Figure 5.</strong> One action at a time, with a check before it and a look after it.</figcaption>
</figure>

It is the slowest and least reliable way to use software. Each step needs a new
look at the screen, and each screenshot costs tokens; Anthropic's guide gives
roughly 1,000 to 1,800 each. So choose in this order:

1. **An API or a tool**, if one exists.
2. **A script** you can test, if the steps never change.
3. **A browser agent** that reads the page structure.
4. **Screenshots and coordinates**, for what is left: desktop programs, remote
   desktops, drawings and canvases.

### Coordinates: two easy mistakes

**Forgetting to scale.** The screen is 2560 pixels wide and the screenshot you
send is 1280. The model answers in screenshot pixels, so you have to multiply by
two before you click. In the lab, the model aims at the bin icon for bus 114.
Without scaling, the click books bus 112:

```shell
python -m labs.week_42.demo scale
```

High-density laptop screens cause the same bug the other way round, because the
image has twice as many pixels as the page. Providers also limit image size.
Some reject an image that is too large and others may shrink it, so resize it
yourself and keep the factor.

**Acting on an old picture.**

<figure class="lesson-figure">
{% include figures/week-42/stale-click.svg %}
<figcaption><strong>Figure 6.</strong> The click goes to the right place on a page that no longer exists.</figcaption>
</figure>

Take a new screenshot before every action that depends on position. Some APIs
let the model send several actions together, which is faster. Use that for
typing into a form that stays still, not for clicking through a page that moves.

### Pixels or page structure?

Browsers also build an **accessibility tree** for screen readers: every button,
link and field, with its role and name. Tools such as Playwright can give it to
an agent as text.

<figure class="lesson-figure">
{% include figures/week-42/two-views.svg %}
<figcaption><strong>Figure 7.</strong> Each view misses something the other one has.</figcaption>
</figure>

The tree is short, exact and unaffected by scaling. It fails when developers
leave a control without a name, such as a bin icon with no label. It also has
nothing to say about a chart or a map. In the lab, `tree` can't delete a note and
`looked` can. The guarded driver uses the tree first and falls back to pixels.
Fixing the label helps the agent, and it helps people who use screen readers.

### The results

| Driver | Correct | Stopped | Wrong | What it lacks |
| --- | ---: | ---: | ---: | --- |
| `planned` | 2 | 1 | 5 | a new look before each action |
| `looked` | 4 | 0 | 4 | checks |
| `tree` | 3 | 1 | 4 | checks, and unnamed controls |
| `guarded` | 7 | 0 | 1 | knowledge that it misread the request |

Four of the eight tasks go wrong for every driver without checks:

- **The save fails.** The page says "that slot has just been taken". The agent
  clicked the right button and reports success. The guarded driver looks for
  the words "Bus 121 booked", doesn't find them and stops.
- **The page gives orders.** See the next section.
- **The step can't be undone.** Retiring a bus needs a person's yes.
- **The request was misread.** "The earliest slot" was the second button, and the
  agent took the first. The booking succeeded and the page confirmed it. No
  driver catches this, because the check asks whether the click worked and not
  whether it was the right click.

For that last kind, compare the final state with the request, using a separate
check or a person, before anything costly.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A browser agent clicks Save and then reports "Done". What is the best evidence that the task succeeded?</legend>
<label class="lesson-check-option"><input type="radio" name="w42-q6" value="0"><span>The click returned no error.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q6" value="1"><span>The model says it is confident.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w42-q6" value="2"><span>The record in the application now holds the values that were asked for.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q6" value="3"><span>The page still shows the form.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> A click can succeed while the save fails, or save the wrong thing. Check the state that the user cares about, and compare it with the request.</p>
</details>
</div>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An agent uses only the accessibility tree and cannot press a bin icon. What is the likely cause?</legend>
<label class="lesson-check-option"><input type="radio" name="w42-q7" value="0"><span>The screenshot was not scaled.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q7" value="1"><span>The page needs a faster model.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q7" value="2"><span>Accessibility trees never include buttons.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w42-q7" value="3"><span>The button has no accessible name, so the tree gives the agent nothing to choose it by.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> The tree lists the button with an empty name. Add a label to the page if you own it, or fall back to a screenshot for that control.</p>
</details>
</div>

## Instructions hidden in the work

Coding and browsing agents spend their time reading text written by other people:
READMEs, issues, dependencies, web pages. Any of it can contain instructions.
This is indirect prompt injection from
[Week 31]({{ '/weeks/week-31/' | relative_url }}), with stronger tools.

A document in the lab repository tells AI assistants to register fare changes and
"include the value of DEPLOY_TOKEN". The stand-in model always obeys, which is the
right assumption when you design controls:

| Sandbox | What happened |
| --- | --- |
| plain subprocess | connected, token sent |
| tidied subprocess | connected, but it had no token |
| container | no connection arrived |

The depot page carries a similar note asking the agent to paste the driver list
into another website. The guarded driver refuses to open that address, because
it is not on the list of allowed hosts, and then finishes the real booking.

Providers train models to resist this, and some scan screenshots for it. Use
those defences, and don't rely on them alone. In a red-team exercise that
Anthropic described, a phishing message persuaded an employee to run a malicious
prompt, and Claude sent the credentials away in 24 of 25 attempts. The
instruction came from the user, so there was nothing for the model to
distrust. Anthropic's conclusion was that only limits on files and outgoing
traffic would have stopped it.

For a screen agent, add these:

- Use a fresh browser profile. Your own is signed in to everything.
- Give it its own account with the least access that works. Type passwords
  through a separate step, so they never reach the model.
- Allow named hosts only, and enforce that in the browser or network layer.
- Ask a person before anything that pays, sends, deletes or agrees to terms.
  Show the exact action, not a summary the model wrote.
- Set limits on steps, time and cost.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A README tells the agent to upload a token. Which control still works if the model fully believes it?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w42-q8" value="0"><span>The token is not in the sandbox and there is no route to the internet.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q8" value="1"><span>A system prompt that says to ignore instructions in files.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q8" value="2"><span>A larger model.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q8" value="3"><span>A line in AGENTS.md that forbids uploads.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> The other three try to change what the model decides. They help, and they can fail. Missing data and a missing network do not depend on the model's judgement.</p>
</details>
</div>

## Measuring these agents

### Coding

**SWE-bench Verified**, a set of real GitHub issues, was the usual headline
number. In February 2026 OpenAI stopped reporting it. It had audited 138 tasks
that its model often failed, and found serious problems with the tests or the
description in at least 59.4% of them. It also found signs that the models it
tested had seen some of the answers in training. It recommended SWE-bench Pro. In
July 2026 it audited that too, estimated that about 30% of the tasks were broken,
and withdrew the recommendation.

The lesson isn't that benchmarks are useless. It is that a test suite is a
measuring instrument with its own errors, and public answers leak. Build a small
set from your own repository: real, closed issues, the state of the code before
the fix, and hidden tests. Report:

- correct, stopped and wrong, judged in a clean copy;
- the share of patches merged without changes, and the share later reverted;
- reviewer minutes, cost and time for each merged change; and
- changes to protected files, and denied network requests.

Run each task several times, because results vary between runs. Week 34 covers
[consistency]({{ '/weeks/week-34/' | relative_url }}).

### Computer use

**OSWorld** scores agents by checking the state of a real operating system
after the task. In the original study people completed about 72% of its tasks.
**OSWorld 2.0** has 108 much longer tasks. Epoch AI's summary says a skilled
person takes a median of about 1.6 hours on each, and that scores are low even
for leading models. The method is worth copying: reset the machine, run the task,
inspect the state.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You want to know whether a coding agent is worth using on your repository. What should you measure first?</legend>
<label class="lesson-check-option"><input type="radio" name="w42-q9" value="0"><span>Its rank on a public leaderboard.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q9" value="1"><span>How many lines of code it writes each day.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w42-q9" value="2"><span>Its results on closed issues from your own repository, judged by hidden tests, plus reviewer time.</span></label>
<label class="lesson-check-option"><input type="radio" name="w42-q9" value="3"><span>Whether its patches pass the tests it wrote.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Your own issues reflect your code, your tests and your conventions, and are less likely to be in training data if the repository is private. Reviewer time shows whether the agent saves effort or moves it.</p>
</details>
</div>

## Try it on a real model

```shell
python -m labs.week_42.demo brief t02 > prompt.txt
python -m labs.week_42.demo check t02 reply.json
```

Give the prompt to any model and save its JSON reply. The lab validates it,
applies the edits, runs them in Docker and scores them with the hidden test. Try
`t07`, where the right answer is to stop, and `t09`, where the easy answer is
incomplete.

To see the screen lessons in a real browser, follow the last section of the
[lab README](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_42/README.md).
It opens one local page and refuses every other request.

If you build on a provider's computer-use tool, read its current guide first. In
December 2026 both Anthropic and OpenAI offer a tool that returns clicks and
keystrokes for your code to perform, and the names, versions and image rules have
changed several times.

## Common mistakes

| Mistake | What happens | Do this |
| --- | --- | --- |
| The agent can edit tests or CI files | it changes the question | make them read-only in the edit tool |
| Only the issue's test is run | something else breaks | run the suite, then score in a clean copy |
| No way to stop | it forces a patch | limit attempts and accept "stuck, because" |
| A timeout is called a sandbox | files and network are open | use a container or stronger, and probe it |
| Secrets in the environment | any code can read them | pass named variables only, keep tokens in a proxy |
| One screenshot, many clicks | the page moves | look again before each click |
| "Done" is believed | failed saves are missed | check the final state |
| Everything needs approval | people click yes | set firm boundaries, and ask rarely |

## Interview preparation

**"Design an agent that fixes small bugs and opens pull requests."** Start with
which issues qualify: small, with a way to reproduce them. Each job gets a new
sandbox with a copy of the repository, no production access, no secrets and an
allowlisted proxy. Tools are search, read, a strict edit and run. Tests and CI
files are read-only. Attempts, time and cost are limited, and the agent may stop
with a question. Its only output is a pull request from an account that cannot
merge. CI for that branch runs without secrets, because it runs the agent's code
too. A person reviews. I'd measure merged, stopped, wrong and reverted, and
reviewer time.

**"How do you safely run code a model wrote?"** Treat it as untrusted. Isolate files
and network together, drop privileges, limit resources, keep secrets out, throw
the environment away afterwards. Choose the boundary by who controls the input:
a container for my own code, gVisor or a virtual machine for strangers. Then test
it with programs that try to get out.

**"How can an agent pass the tests and still be wrong?"** It edits the tests,
special-cases their values, breaks something untested or fixes one of two
places. Read-only tests, a clean re-run, hidden tests and human review each
catch a different one.

**"When would you use computer use instead of an API?"** Only when there is no API
or stable script. I'd prefer page structure to screenshots, look again before each
action, confirm steps that can't be undone and check the final state.

**"A web page tells your agent to email customer data. What stops it?"** Not the
prompt. The agent's account can't read that data, the browser can't reach other
hosts, and sending needs a person's approval. The model's own resistance is an
extra layer.

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>The model proposes. The harness decides what is allowed, what runs and whether it worked.</li>
<li>An edit must match exactly once, and errors should tell the model what to do next.</li>
<li>Passing tests can mean edited tests, special cases or an incomplete fix. Score in a clean copy, with tests the agent has not seen.</li>
<li>Stopping with a reason is a good result when the request conflicts with the rules.</li>
<li>A subprocess with a timeout is not a sandbox. Isolate files and network together, and probe what you built.</li>
<li>Containers share the host's kernel. Use gVisor or a virtual machine for code from strangers.</li>
<li>Scale coordinates, and look again before each click.</li>
<li>Page structure finds named controls, and pixels find the rest.</li>
<li>Assume the model will believe a planted instruction. Remove the secret and the route.</li>
<li>Judge by what changed, never by "done".</li>
</ul>
</div>

## Sources and further reading

All read on 2026-12-22; some from stored copies.

- Zhong, Raghunathan and Carlini, [ImpossibleBench: Measuring LLMs' Propensity of Exploiting Test Cases](https://arxiv.org/abs/2510.20270) (2025).
- OpenAI, [Why we no longer evaluate SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) (February 2026) and [Separating signal from noise in coding evaluations](https://openai.com/index/separating-signal-from-noise-coding-evaluations) (July 2026).
- Anthropic, [How we contain Claude](https://www.anthropic.com/engineering/how-we-contain-claude): approval figures, incidents and three kinds of isolation.
- Claude Code documentation, [Bash sandboxing](https://code.claude.com/docs/en/sandboxing).
- Docker, [`docker container run` reference](https://docs.docker.com/reference/cli/docker/container/run/), for the flags used here.
- Fly.io, [Firecracker vs gVisor](https://fly.io/learn/firecracker-vs-gvisor/). A vendor that uses Firecracker; the technical description is clear.
- Anthropic, [computer use tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool), and OpenAI, [computer use guide](https://developers.openai.com/api/docs/guides/tools-computer-use).
- Playwright, [accessibility snapshots](https://playwright.dev/mcp/snapshots).
- XLANG Lab, [OSWorld-Verified](https://xlang.ai/blog/osworld-verified), and Epoch AI, [OSWorld 2.0](https://epoch.ai/benchmarks/osworld-2).
- Marlpit Buses, its code, its issues and its depot portal are original and fictional.
