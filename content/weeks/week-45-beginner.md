---
layout: week
week: 45
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-23
estimated_hours: 4
permalink: /weeks/week-45/beginner/
title: "AI coding tools, step by step"
description: A plain-language start with Claude Code, Codex and Antigravity. Learn what tokens are, why long chats use so many, how a code graph finds the right lines, and the ten commands worth knowing first.
summary: AI coding tools read your files, change them and run your tests. This lesson shows how to point them at the right code, keep the conversation small and check how much you have used, in simple steps and with no earlier knowledge of these tools.
kicker_primary: AI coding tools
kicker_secondary: The simple version
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-45/
---

## A helper that reads before it writes

Imagine asking a new colleague to fix a mistake in a library's software. They
don't know the code, so they look for the right place first. If you say "the
fines are wrong", they may read twenty files. If you say "look at
`fines.py`", they read one.

AI coding tools work the same way. **Claude Code**, **Codex** and **Antigravity**
are three of them. You type what you want in normal words. The tool finds the
code, changes it, runs the tests and shows you the result.

This lesson is about helping it to read less and find more.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this lesson you will be able to</p>
<ul>
<li>explain tokens and the context window in your own words;</li>
<li>say why one very long chat is a bad idea;</li>
<li>describe a code graph and one thing that it can't see; and</li>
<li>use ten everyday commands in any of the three tools.</li>
</ul>
</div>

## Words you will meet

| Word | Meaning |
| --- | --- |
| Token | a small piece of text, often about four letters of English |
| Context window | everything the model can see at one time |
| Repository | a project's folder, with its history |
| Function | a named piece of code that does one job |
| To call | to use a function from somewhere else in the code |
| Command | a word starting with `/` that controls the tool |

## Why long chats use so much

The model has no memory. Each time you send a message, the tool sends the whole
chat again, with every file that it has read.

<figure class="lesson-figure">
{% include figures/week-45/resend.svg %}
<figcaption><strong>Figure 1.</strong> The file is read once and sent five more times.</figcaption>
</figure>

It is like posting a letter and putting copies of all your earlier letters in the
envelope. The tenth envelope is very thick.

So a big file near the start of a chat is sent again and again. Two habits help
most:

1. **Start a new chat for a new job.** Type `/clear`.
2. **Point at the right file.** Then the tool doesn't open ten others.

In this lesson's example, clearing the chat between four different jobs cut the
text sent from about 4.0 million tokens to 1.5 million.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You fixed a bug and now want to write a new page. What should you type first?</legend>
<label class="lesson-check-option"><input type="radio" name="w45b-q1" value="0"><span><code>/model</code></span></label>
<label class="lesson-check-option"><input type="radio" name="w45b-q1" value="1"><span><code>/diff</code></span></label>
<label class="lesson-check-option"><input type="radio" name="w45b-q1" value="2"><span><code>/compact</code></span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w45b-q1" value="3"><span><code>/clear</code></span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> The new job doesn’t need the old chat. An empty chat is smaller, cheaper and less confusing for the model.</p>
</details>
</div>

## Finding code: search or map?

Suppose you want to change the function that works out a fine. First you need to
know which other code uses it.

**Search** looks for a word. It is quick, and it works in every file. But the word
`close` might mean closing an account, closing a loan or closing a database.

A **code graph** is like a map of the code. A program reads everything once and
notes which function calls which. Then you can ask "who calls this?" and get a
short, exact list.

<figure class="lesson-figure">
{% include figures/week-45/graph.svg %}
<figcaption><strong>Figure 2.</strong> A small part of the map. Each arrow means “calls”.</figcaption>
</figure>

Try both. You need Python and a copy of the
[course repository](https://github.com/kogantisasank831-ux/Prep). Nothing else is
needed, and no AI model is used.

```shell
python -m labs.week_45.demo ask t02 --with files
python -m labs.week_45.demo ask t02 --with graph
```

```text
files: 2877 tokens, 9 tool calls
graph: 109 tokens, 1 tool calls
```

Both found the one line that matters. The map needed far less reading.

### What the map doesn't show

Now ask whether a function called `send_ready` can be deleted:

```shell
python -m labs.week_45.demo ask t03 --with graph
```

The map says that nobody calls it. That is wrong. The program looks the function
up by its name, written as text in a list:

<figure class="lesson-figure">
{% include figures/week-45/blind-spot.svg %}
<figcaption><strong>Figure 3.</strong> The dashed line is a real call that the map can’t see. A search for the name finds it.</figcaption>
</figure>

A road map doesn't show a ferry that runs only on Tuesdays. If you delete the
pier because no road leads to it, somebody will be stuck.

**Before you delete or rename something, search for its name as well.** The map
and the search each miss different things. In the lab, each one alone completes
6 of 12 jobs. Together they complete 11.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The code graph says that nobody calls a function. What do you do before deleting it?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w45b-q2" value="0"><span>Search the whole project for its name.</span></label>
<label class="lesson-check-option"><input type="radio" name="w45b-q2" value="1"><span>Nothing. The graph is exact.</span></label>
<label class="lesson-check-option"><input type="radio" name="w45b-q2" value="2"><span>Rename it first.</span></label>
<label class="lesson-check-option"><input type="radio" name="w45b-q2" value="3"><span>Ask for a larger model.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> The function may be used by name in a list, a settings file or a web page. The graph doesn’t see those, and a search does.</p>
</details>
</div>

## Your first session

### 1. Install one tool

Pick one. The other two will feel familiar later. Follow the vendor's own
instructions, because they change:

- [Claude Code](https://code.claude.com/docs/en/overview)
- [Codex](https://learn.chatgpt.com/docs/developer-commands)
- [Antigravity](https://antigravity.google/docs/getting-started/)

Then open a terminal in your project's folder and type `claude`, `codex` or
`agy`. Use a project that is saved in Git, so that you can undo anything.

### 2. Learn ten commands

These are the same in all three tools, except where the last column says so:

| Type this | To do this | Differences |
| --- | --- | --- |
| `/` | see every command | |
| `@` | point at a file, such as `@fines.py` | Claude Code also reads the file at once |
| `!` | run a terminal command yourself, such as `!git status` | |
| `/plan` | get a plan before any change | |
| `/diff` | see what changed | |
| `/usage` | see how much you have used | in the Antigravity app: Settings, then Usage |
| `/clear` | start again with an empty chat | |
| `/compact` | shorten the chat and carry on | |
| `/model` | choose another model | |
| `/permissions` | decide what it may do without asking | |

To stop the tool while it is working, press `Esc`.

One more is useful when a chat gets slow. `/context` shows what is filling it in
Claude Code and Antigravity. In Codex, use `/status`.

These were checked on 23 December 2026. The tools change often, so if a command
doesn't work, type `/` and look at the list.

### 3. Ask well

| Vague | Better |
| --- | --- |
| Fix the fines | In `@shelfmark/fines.py`, children should never be charged. Add a test for it. |
| Make it nicer | Rename `x` to `loan` in `fines_building`. Change nothing else. |
| Why doesn't it work? | `test_the_cap` fails with "820 != 800". Find the cause before changing code. |

Say **where**, **what** and **how to check**. A test is the best check, because the
tool can run it by itself.

### 4. Read before you accept

Type `/diff` and read each line. If you can't explain a change, ask the tool to
explain it. You are responsible for the code, whoever typed it.

Say no when it asks to do something that you don't understand. Never paste
passwords or keys into the chat.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which request will probably give the best result?</legend>
<label class="lesson-check-option"><input type="radio" name="w45b-q3" value="0"><span>“Clean up the project.”</span></label>
<label class="lesson-check-option"><input type="radio" name="w45b-q3" value="1"><span>“Something is wrong with dates.”</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w45b-q3" value="2"><span>“In <code>@dates.py</code>, a loan must not be due on a Sunday. Add a test.”</span></label>
<label class="lesson-check-option"><input type="radio" name="w45b-q3" value="3"><span>“Write the best code you can.”</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> It says where to look, what should be true and how to check it. The others leave the tool to guess.</p>
</details>
</div>

## Leave a note for next time

All three tools can read a file called `AGENTS.md` in your project's main folder.
Write a few lines that a newcomer couldn't guess:

```markdown
- Money is stored in whole pence.
- Run the tests with `python -m unittest`.
- Notice functions are called by name. Search for the name before deleting one.
```

Keep it short, because it is sent with every message. If your project already has a
file called `CLAUDE.md`, Claude Code reads that one instead.

## Try it yourself

1. Run `python -m labs.week_45.demo compare`. Which way of looking used the fewest
   tokens? How many jobs did it complete?
2. Run `python -m labs.week_45.demo how context`. Which commands do you find?
3. Open your coding tool in a small project. Type `/usage`, do one small job with
   `@` and a file name, then type `/usage` again.
4. Write three lines for your own `AGENTS.md`.

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>The whole chat is sent again with every message, so start a new one for a new job.</li>
<li>Point at files with <code>@</code>, and say how the result can be checked.</li>
<li>A code graph is a map of which code calls which. It is quick, and it has gaps.</li>
<li>Search for the name before you delete or rename anything.</li>
<li><code>/usage</code> shows what you have used, <code>/diff</code> shows what changed, and <code>/</code> shows everything.</li>
</ul>
</div>

When you are ready, the [production version]({{ '/weeks/week-45/' | relative_url }})
has the full command tables, real tools and evidence. Then try the
[Week 45 assessment]({{ '/assessments/week-45/' | relative_url }}).
