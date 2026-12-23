---
layout: week
week: 45
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-23
estimated_hours: 8
permalink: /weeks/week-45/
title: "AI coding tools: code graphs, token budgets and commands"
description: Use Claude Code, Codex and Antigravity well. Learn why coding sessions use so many tokens, how code graphs and language servers find the right lines, what they cannot see, and the commands that do the same job in all three tools.
summary: A coding tool is only as good as the code it can see, and you pay for everything it reads, again and again. This week you build a small code graph, measure it against plain search, and learn the everyday commands of three coding tools.
kicker_primary: AI coding tools
kicker_secondary: Code graphs, tokens and commands
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-45/beginner/
---

## One small question, nine tool calls

Quillhaven Libraries, a fictional library service, has a small Python package
for loans and fines. A developer asks a coding tool: "`Loan.close` needs a new
argument. Who calls it?"

The tool searches for the word `close`. Members, loans, holds and the database
all have a `close` method, and a comment says that the libraries close on
Sundays. It opens
every file that matched. After nine tool calls it has read about 2,900 tokens,
and the answer is one line:

```python
loan.close(today)
```

Nothing went wrong. The answer was right. But those 2,900 tokens now sit in the
conversation, and they are sent again with every later request. On a real
repository the numbers are far larger, and the useful line is harder to spot.

An index that already knows which code calls which could have answered with 109
tokens. That index is called a **code graph**. This week covers how it works,
when it is wrong, and what else saves tokens. The second half is a working guide
to three tools: Claude Code, Codex and Antigravity.

<figure class="lesson-figure">
{% include figures/week-45/two-ways.svg %}
<figcaption><strong>Figure 1.</strong> The same question, asked in two ways. Both answers are complete.</figcaption>
</figure>

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>explain why a long coding session uses so many tokens, and which habits cut that most;</li>
<li>build a small code graph, and say how sure it is of each link;</li>
<li>choose between text search, a language server, a code graph and a repository map;</li>
<li>name the things a code graph cannot see, and check for them before a rename or a delete;</li>
<li>judge a "90% fewer tokens" claim;</li>
<li>do the same everyday job in Claude Code, Codex and Antigravity; and</li>
<li>set up a repository so that any of them works well in it.</li>
</ul>
</div>

## Before you start

[Week 42]({{ '/weeks/week-42/' | relative_url }}) built a coding agent and its sandbox. This week is about using the
finished products. [Week 41]({{ '/weeks/week-41/' | relative_url }}) covers prompt caching, which explains part of the
bill, [Week 22]({{ '/weeks/week-22/' | relative_url }}) covers MCP, which is how most of these indexes connect, and
[Week 44]({{ '/weeks/week-44/' | relative_url }}) covers graphs built from documents. A code graph is easier to build,
because code states its own links.

The [Week 45 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_45)
runs offline and calls no model. If *token* or *context window* are new words,
read the [beginner version]({{ '/weeks/week-45/beginner/' | relative_url }})
first. The [Week 45 assessment]({{ '/assessments/week-45/' | relative_url }})
draws ten questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | Where the tokens go | the session table, with your own sizes in it |
| Hour 2 | Build and question the graph | callers of one method that shares its name |
| Hour 3 | Six strategies | the table, and one job each strategy misses |
| Hour 4 | Blind spots | the delete that looks safe and is not |
| Hour 5 | A real tool | its answers to the same questions |
| Hour 6 | One coding tool | the ten commands you will use every day |
| Hour 7 | A second tool | the same task done again |
| Hour 8 | Your own repository | a short instructions file, and usage before and after |

## Part 1: where the tokens go

A model remembers nothing between requests. So the tool sends the whole
conversation each time: the setup text, your messages, every file it opened,
every test log. One task can take dozens of requests.

<figure class="lesson-figure">
{% include figures/week-45/resend.svg %}
<figcaption><strong>Figure 2.</strong> A file that is read once stays in the conversation and is sent with every request after it.</figcaption>
</figure>

That gives a simple rule for the size of a mistake:

> cost of a result ≈ its size × the number of requests that come after it

A 5,000-token file read in request 3 of 40 is sent 37 more times. That is
185,000 tokens for one file. The same file read in the last request costs almost
nothing. **Early and large is what hurts.**

Prompt caching makes repeats cheaper. It doesn't make them free, and a break
that is longer than the cache lifetime means paying the full price again. What
counts towards a subscription limit is set by each vendor, so watch the usage
screen and don't work it out from list prices.

### Which habits help most

The lab plays four unrelated jobs, twelve requests each, and adds one habit at a
time:

```shell
python -m labs.week_45.demo session
```

| Habit | Tokens sent | With cache prices | Largest request |
| --- | ---: | ---: | ---: |
| One long session | 4,026,400 | 575,255 | 150,100 |
| + clear between jobs | 1,463,200 | 304,100 | 43,300 |
| + short test logs | 1,417,600 | 264,580 | 35,700 |
| + read only the part that matters | 779,200 | 123,460 | 18,900 |

The sizes in `session.toml` are made up, so change them to match what your tool
reports. The pattern is what matters:

- **Clearing between unrelated jobs** is free and has the largest effect.
- **Short logs** help less here, because the tests run near the end of each job.
  If your agent runs them early and often, they matter much more.
- **Narrow reads** are what code graphs and language servers give you.

Tokens are not only money. A model with 150,000 tokens of old logs in front of
it also has more chances to follow something that no longer applies.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A test run prints 8,000 tokens. When does that cost the most?</legend>
<label class="lesson-check-option"><input type="radio" name="w45-q1" value="0"><span>In the last request of a session.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w45-q1" value="1"><span>Near the start of a long session.</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q1" value="2"><span>It costs the same whenever it happens.</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q1" value="3"><span>Only when the tests fail.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The output stays in the conversation and is sent again with every later request. Caching lowers the price of each repeat and does not remove it.</p>
</details>
</div>

## Part 2: finding the right code

### Five ways to look

**Text search.** Tools such as `grep` and `ripgrep` find a word in any file. No
setup, never out of date, and works on code that doesn't even run. It knows
nothing about meaning, so `close` matches four different methods.

**A language server.** This is the program behind "go to definition" and "find
references" in your editor. It understands types, and it answers from the code
as it is now. You need one for each language.

**A code graph.** A program reads all the code once and stores the symbols
(functions, classes, methods) and the links between them (calls, imports,
inheritance). It answers questions that cross several files in one step. It must
be updated when the code changes.

**A repository map.** A list of the important files and signatures, sent at the
start. It tells the model what exists. It doesn't show the bodies.

**Embeddings.** Search by meaning, as in [Week 7]({{ '/weeks/week-07/' | relative_url }}). Useful when your words don't
appear in the code, such as "where do we stop people borrowing too much?"

### Building a graph

<figure class="lesson-figure">
{% include figures/week-45/graph.svg %}
<figcaption><strong>Figure 3.</strong> Boxes are functions and arrows are calls. Going left finds what a change could break. Going right explains how something works.</figcaption>
</figure>

Python can read its own code. The lab uses the standard `ast` module, and most
products use a parser called Tree-sitter, which handles many languages. The work
is in deciding what a name refers to:

```python
from shelfmark.fines import calculate_fine as fine_for

building = sum(fine_for(loan, today) for loan in open_loans(member, loans))
```

A search for `calculate_fine` finds the import and misses the call. The graph
reads the import, learns that `fine_for` is another name for it, and records the
link. For `loan.close(today)`, it reads the type hint `loan: Loan` and links to
`Loan.close`, and not to the other three.

```shell
python -m labs.week_45.demo callers shelfmark.models.Loan.close
python -m labs.week_45.demo impact shelfmark.dates.next_open_day
```

The second command follows callers of callers. It shows that a change to a small
date function reaches a test for the front desk, four calls away.

Sometimes the type can't be worked out. The lab's index can't tell what
`self.store.close()` refers to, so it stores that call as **unsure**. Keep that
difference in anything you build. A guess that looks like a fact is worse than a
gap, because nobody checks it.

### Twelve jobs, six strategies

The lab has twelve jobs, such as "rename this setting" and "can this function be
deleted?". For each one, somebody wrote down the lines that a careful developer
would need to see. A strategy completes a job only if all of them are in the
context.

```shell
python -m labs.week_45.demo compare
```

| Strategy | Jobs complete | Tokens | Tool calls |
| --- | ---: | ---: | ---: |
| `files`: search, then read whole files | 11 of 12 | 16,567 | 93 |
| `windows`: search, then read eight lines each side | 10 of 12 | 10,930 | 128 |
| `lines`: search once, send only matching lines | 6 of 12 | 1,080 | 12 |
| `map`: every signature, plus one body | 2 of 12 | 14,832 | 21 |
| `graph`: ask the index | 6 of 12 | 3,308 | 12 |
| `routed`: graph for structure, search for text | **11 of 12** | **3,915** | 21 |

Three things to notice.

**The graph alone is cheap and wrong half the time.** Six of the jobs involve
settings, SQL, templates or names in strings, and none of those are in the
graph.

**The graph and one plain search fail on different jobs.** Only one job defeats
both. Together they match reading whole files, for about a quarter of the
tokens.

**The map does badly because it is the wrong test for it.** A map tells a model
where to look next. It was never meant to be the whole answer.

These jobs were written to show each kind of failure, by the same person who
wrote the strategies. The whole example is also only about 4,400 tokens, so in
real life you could send all of it. Use the table to understand the failures. It
doesn't predict what you will save.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You must rename a setting that appears in Python, a template and a TOML file. What do you use first?</legend>
<label class="lesson-check-option"><input type="radio" name="w45-q2" value="0"><span>A code graph, because it follows links between files.</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q2" value="1"><span>A repository map, because it lists every signature.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w45-q2" value="2"><span>A text search for the setting’s name.</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q2" value="3"><span>A language server for Python.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The name is plain text in three kinds of file. The other tools know Python functions and types, and would miss the template and the settings file.</p>
</details>
</div>

### What the graph cannot see

"Nothing seems to call `send_ready`. Can it be deleted?"

<figure class="lesson-figure">
{% include figures/week-45/blind-spot.svg %}
<figcaption><strong>Figure 4.</strong> The dashed call happens when the program runs. No arrow in the code shows it.</figcaption>
</figure>

The graph answers "no callers found", and it is right about the code it can
follow. The call is made by name, from a string in a dictionary:

```python
HANDLERS = {"ready": "shelfmark.notices:send_ready"}
```

Delete the function and every test in the example still passes. Members with
reserved books find out first. The same thing happens with:

- names in strings, decorators that register functions, and plug-ins;
- web routes, templates, SQL, settings files and scheduled jobs;
- code in another repository that uses yours;
- files that the indexer skipped, such as generated code or large files.

So "no callers" means "none that I can see". **Before you rename or delete
anything, search for the name as text too.** It takes one command.

One job defeats every strategy. "Change the daily fine to 25p everywhere it is
stated" needs a line in the documentation that says "Late items cost 20p a day".
It never mentions the setting's name. Reading, or a person who knows the page
exists, is the only way to find it.

<figure class="lesson-figure">
{% include figures/week-45/route.svg %}
<figcaption><strong>Figure 5.</strong> What the <code>routed</code> strategy does. The bottom row is the part that no tool does for you.</figcaption>
</figure>

### Stale answers

An index is a copy, and copies go out of date. In job 9 somebody adds a new
caller after the index was built, and the graph misses it with no warning. The
`routed` strategy compares file hashes first and rebuilds if anything changed.

Real tools usually watch the files and update within seconds. Watching can be off
in a container or in CI. Find out how your tool tells you that it is out of date,
and try it once.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A code graph says that a function has no callers. What have you learned?</legend>
<label class="lesson-check-option"><input type="radio" name="w45-q3" value="0"><span>The function is dead code.</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q3" value="1"><span>The index is broken.</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q3" value="2"><span>No test covers it.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w45-q3" value="3"><span>The graph found no direct call in the files it indexed.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> The function may still be called by name, from a template, or from another repository, and the index may be old. Search for the name as text before you delete it.</p>
</details>
</div>

### Real tools

| Kind | Examples | Good at | Watch for |
| --- | --- | --- | --- |
| Language server | Claude Code's code intelligence plugins, Serena | exact references, live code, type errors after an edit | one server for each language; memory use |
| Code graph | CodeGraph, SpannerCG, code-review-graph, codebase-memory-mcp, Graphify | questions across many files, impact of a change | dynamic calls, stale indexes, extra tools in the context |
| Repository map | Aider's built-in map | a quick view of an unfamiliar repository | costs tokens even when you don't need it |
| Output filter | RTK, or a small script of your own | long test, build and git output | a filter can hide the line you needed |

"CodeGraph" is both the general idea and the name of one open-source product.

CodeGraph 1.6.7 was run on the lab's example on 23 December 2026, from its command
line and without a model. It indexed the code in under a second.

| Question | What it answered |
| --- | --- |
| Who calls `calculate_fine`? | all six calls, including the one through `fine_for`, in about 340 tokens |
| Who calls `send_ready`? | "No callers found". The same blind spot |
| Where is `max_renewals` used? | "No results found", although four files use it. Its `explore` command says that the name is not in the index |
| What does `next_open_day` affect? | loans and one test. The desk test appeared only with a greater `--depth` |
| Who calls `cap`, after an edit? | the old answer, until `codegraph sync` was run. Its file watcher was switched off for this test |

To try it on your own code:

```shell
npm install -g @colbymchenry/codegraph@1.6.7
codegraph telemetry off
cd your-project
codegraph init
codegraph callers some_function
codegraph install --print-config claude     # or codex, antigravity: shows, changes nothing
codegraph install                           # connects the coding tools you choose
```

Look at the printed settings before you connect it. For Antigravity, this version
printed a path under `~/.gemini/antigravity/`, while Antigravity's own
documentation now gives `~/.gemini/config/mcp_config.json`. Run `/mcp` afterwards
to see whether the server is there.

If you use Claude Code with a typed language, a language server is a simpler
first step. Install the server program, then the plugin:

```text
npm install -g pyright                          (in your shell)
/plugin install pyright-lsp@claude-plugins-official     (in Claude Code)
```

Treat all of these as you would any dependency. An MCP server runs as you, and
an index of your code is a copy of your code. Pin the version, read what the
installer changes, keep the index folder out of Git, and check whether anything
leaves your machine.

### CodeGraph or SpannerCG?

**SpannerCG** is Google's version of the same idea, announced on 19 December
2026. It is built from CodeGraph's code and is also free under the MIT licence.
The main difference is **where the graph lives**.

| | CodeGraph | SpannerCG |
| --- | --- | --- |
| Graph is stored | in a file on your computer | in Google Cloud's Spanner database, shared by a team |
| Who builds it | each developer | usually one CI job, for everybody |
| Several repositories | index each one | designed for links across repositories |
| How links are found | reading the syntax and matching names | the same, plus optional compiler-made SCIP files, which are more exact |
| Running cost | none | Spanner is billed for as long as the instance exists |
| Best fit | one person, or one repository | many developers, many repositories, already on Google Cloud |

Check the cost before you try it. Google's price page listed about $1.23 an hour
for one Enterprise node in Iowa, in a copy saved in October 2026. That is near
$900 a month if it is always on, before storage. The guided setup
recommends an instance that scales between one and three nodes. A smaller one is
enough for a trial. **Removing a repository from the graph does not stop the
bill. Deleting the Spanner instance does.**

SpannerCG 0.1.19 was run on the same example, using only its local working files.
Spanner itself, SCIP files and a model were not used.

| Question | CodeGraph 1.6.7 | SpannerCG 0.1.19 |
| --- | --- | --- |
| Who calls `calculate_fine`? | all six calls | five of the six. It missed `amount_owed`, which uses the other name, `fine_for` |
| Who calls `send_ready`? | none found | none found |
| Where is `max_renewals` used? | no results | no results |

So a shared graph has the same blind spots, and a name match can miss a renamed
import. SCIP files are meant to help with exact references, but that was not
tested here.

With SpannerCG, a platform team normally does the first part once:

```shell
npm install -g @google-cloud/spannercg@0.1.19
spannercg setup       # creates or connects a Spanner instance: this can cost money
spannercg index       # builds the graph and publishes it
spannercg sync        # run in CI after each merge, to keep it fresh
```

Each developer then adds the plugin to their own tool:

```text
claude plugin marketplace add cloudspannerecosystem/spannercg
claude plugin install spannercg@spannercg

codex plugin marketplace add cloudspannerecosystem/spannercg
codex plugin add spannercg@spannercg

agy plugin install https://github.com/cloudspannerecosystem/spannercg/plugin
```

**Which should you choose?** For your own projects, start with CodeGraph. Consider
SpannerCG when many people index the same large code, and the time saved is worth
running a database.

### Do they really save tokens?

Published numbers disagree, for understandable reasons.

- CodeGraph's own README reports 62% fewer tokens and 44% lower cost on average
  across seven repositories. A **competitor's** test of the same tool, on one
  repository with a different agent, measured 24% fewer output tokens.
- Google reports up to 50% fewer tokens and up to 65% fewer tool calls with
  SpannerCG. "Up to" gives the best case, not the average. The announcement does
  not name the repositories or models, and says that savings vary.
- A 2026 paper, *Code Isn't Memory*, tested a structural index in one agent on
  91 real issues. Solved issues rose from 41.9% to 50.4%. The cost of each
  attempt was about the same. **The gain was in results, not in price.**
- Another 2026 paper asked whether a language server saves tokens. With the
  strongest model it used 6% more than search did for finding code, and 19% more
  for listing references, where it was more precise. When the agent could
  choose, it never used the language server at all. The study was small.

So measure on your own work. Take ten closed tasks from your repository. Run each
several times with and without the tool. Compare finished tasks first, then total
cost, then time. Include the cost of the tool's own descriptions. Check that the
agent used it, because a tool that is only available is often ignored.

Be careful with any figure that divides by "reading the whole repository". No
sensible agent does that, so the saving is measured against something that never
happens.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A vendor says its index uses 95% fewer tokens. What do you ask first?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w45-q4" value="0"><span>Fewer than what, and were the tasks still finished correctly?</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q4" value="1"><span>Which language is it written in?</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q4" value="2"><span>How many stars does it have?</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q4" value="3"><span>Does it have a visual graph?</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> The baseline decides the percentage, and a cheap wrong answer is no saving. After that, try it on your own tasks.</p>
</details>
</div>

## Part 3: Claude Code, Codex and Antigravity

All three are coding agents that run in a terminal, an editor or an app. Claude
Code comes from Anthropic, Codex from OpenAI and Antigravity from Google. Its
command-line program is called `agy`. They read files, edit them, run commands
and ask for permission. The everyday commands are nearly the same.

The tables below were checked against each vendor's documentation on 23 December
2026. They describe the **terminal** versions. These tools change every week, and
some commands depend on your plan, version or system. When a table and your
screen disagree, believe the screen: type `/` to see what you have.

```shell
python -m labs.week_45.demo how usage      # search these tables
```

### At the prompt

| I want to | Claude Code | Codex | Antigravity | Good to know |
| --- | --- | --- | --- | --- |
| point at a file | `@path` | `@path` | `@path` | Claude Code adds the file's contents. Codex and Antigravity add its path. |
| run a shell command yourself | `!command` | `!command` | `!command` | Type it at the start of an empty prompt. |
| list the commands | `/` | `/` | `/` | Keep typing to filter. |
| use a skill by name | `/skill-name` | `$skill-name` | `/skill-name` | /skills lists them in all three. |

`@` looks identical in all three and does different things. In Claude Code,
`@src/fines.py` puts the whole file into the conversation straight away, up to a
size limit. In Codex and Antigravity it adds the path, and the agent decides what to
open. So in Claude Code, use `@` when you want the whole file read. For a large
file, name the function you care about in words.

Mentioning the right file is the cheapest code search there is. "Fix the rounding
in `@shelfmark/fines.py`" skips the whole hunt.

### Usage and limits

| I want to | Claude Code | Codex | Antigravity | Good to know |
| --- | --- | --- | --- | --- |
| see how much of your plan you have used | `/usage` | `/usage` | `/usage` | Codex shows token activity by day or week. In the Antigravity app, open Settings, then Usage. |
| see what fills the context window | `/context` | `/status` | `/context` | In Claude Code, /status shows the version, model and account instead. |
| keep a usage line on screen | `/statusline` | `/statusline` | `/statusline` | Pick what the footer shows. |

Three different questions get mixed up here:

1. **How much of my plan is left?** Ask `/usage`. In Claude Code it shows your
   limits and what has been using them, such as a skill, a subagent or an MCP
   server. `/cost` and `/stats` open the same screen.
2. **How full is this conversation?** Ask `/context` in Claude Code and
   Antigravity, or `/status` in Codex.
3. **What will I be charged?** Check the vendor's billing page. The money shown
   in Claude Code is an estimate from list prices, and it isn't a bill if you
   have a subscription.

If you pay with an API key, set a spending limit in the vendor's console before
you leave an agent running.

### Keeping the conversation small

| I want to | Claude Code | Codex | Antigravity | Good to know |
| --- | --- | --- | --- | --- |
| start again with an empty context | `/clear` | `/clear` | `/clear` | The old conversation is kept, and /resume finds it. |
| shorten the conversation and carry on | `/compact` | `/compact` | `/compact` | In Claude Code you can say what to keep: /compact keep the failing test. |
| go back to an earlier point | `/rewind` | `Esc Esc` | `/rewind` | Claude Code can restore files too. Codex edits the earlier message in a copy of the chat. |
| ask a side question | `/btw` | `/btw` | `/btw` | In Codex it is another name for /side. |
| open an earlier conversation | `/resume` | `/resume` | `/resume` | From the shell: claude -c, codex resume --last, agy -c. |

**Clear or compact?** Clear when the next job doesn't need this one. Compact when
you are in the middle of a job and need to keep going. A summary loses detail, so
in Claude Code you can say what must survive:
`/compact keep the failing test and the two files we changed`.
Compacting also has to read the whole conversation once, so it isn't free.

**Wrong direction?** Press `Esc` early. Then go back to the point before the
mistake. Arguing with a wrong attempt leaves the attempt in the context.

### Doing the work

| I want to | Claude Code | Codex | Antigravity | Good to know |
| --- | --- | --- | --- | --- |
| plan before editing | `/plan` | `/plan` | `/plan` | Read the plan. It is the cheapest place to fix a mistake. |
| change the model | `/model` | `/model` | `/model` | A new model usually starts with a cold cache. |
| change how hard it thinks | `/effort` | `/model` | `/effort` | In Codex the level is part of the model picker. |
| decide what it may do without asking | `/permissions` | `/permissions` | `/permissions` | Shift+Tab also switches modes in Claude Code and Antigravity. |
| see what changed | `/diff` | `/diff` | `/diff` | In Antigravity this is in the CLI only. |
| review the changes for bugs | `/code-review` | `/review` | — | /review also works in Claude Code. In Antigravity, ask for a review in words. |
| see work running in the background | `/tasks` | `/ps` | `/tasks` | /stop ends all background terminals in Codex. |

Permission modes decide how much the agent does without asking. Start with
asking. Allow the safe, frequent commands, such as your test runner. Allow
everything only in a sandbox with nothing to lose, which is what [Week 42]({{ '/weeks/week-42/' | relative_url }}) was
about. Claude Code and Antigravity both have a flag called
`--dangerously-skip-permissions`, and the name is accurate.

### Setting up

| I want to | Claude Code | Codex | Antigravity | Good to know |
| --- | --- | --- | --- | --- |
| write a first instructions file | `/init` | `/init` | — | Claude Code writes CLAUDE.md and Codex writes AGENTS.md. In Antigravity, create AGENTS.md yourself. |
| see connected MCP servers | `/mcp` | `/mcp` | `/mcp` | Turn off the ones you don't use. |
| bring settings from another tool | `/import` | `/import` | `/migrate-agent-settings` | Check what it found before you accept. |
| run once from a script | `claude -p` | `codex exec` | `agy -p` | Useful in CI. Set permissions first, because nobody is there to answer. |

Each tool reads a file of standing instructions at the start of every session:

| | Claude Code | Codex | Antigravity |
| --- | --- | --- | --- |
| Project file | `CLAUDE.md`, or `AGENTS.md` if there is no `CLAUDE.md` | `AGENTS.md` | `AGENTS.md`, `GEMINI.md` and `.agents/rules/*.md` |
| Your own, for every project | `~/.claude/CLAUDE.md` | `~/.codex/AGENTS.md` | `~/.gemini/AGENTS.md` or `~/.gemini/GEMINI.md` |
| Add an MCP server | `claude mcp add name -- command` | `codex mcp add name -- command` | edit `.agents/mcp_config.json` |

If your team uses more than one tool, write one `AGENTS.md`. If you also need a
`CLAUDE.md`, make its first line `@AGENTS.md`, which imports it, because Claude
Code otherwise reads only the `CLAUDE.md`.

Everything in that file is sent with every request. Keep it short, and write only
what the agent can't work out from the code:

```markdown
# Shelfmark

- Money is whole pence. Dates are `datetime.date`, never strings.
- Notice kinds are looked up by name in `notices.HANDLERS`. Search for the
  name as text before you delete or rename a handler.
- Run the tests with `python -m unittest`.
```

The second line is worth more than any index. It tells every tool about the
blind spot you found in Part 2. Longer instructions for one kind of task belong in
a **skill**, which is loaded only when it is needed.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which line belongs in AGENTS.md?</legend>
<label class="lesson-check-option"><input type="radio" name="w45-q5" value="0"><span>“fines.py contains the function calculate_fine.”</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q5" value="1"><span>“Write good, clean code.”</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w45-q5" value="2"><span>“Notice handlers are called by name, so search for the text before deleting one.”</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q5" value="3"><span>A copy of the full style guide.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> It is short, specific, and something the agent can’t learn from following calls. The first is in the code already, the second changes nothing, and the fourth is sent with every request.</p>
</details>
</div>

### One task, start to finish

Here is a sensible routine. It works in all three.

1. `/clear`, if the last job was about something else.
2. `/plan Add a grace_days setting to the fines rule in @shelfmark/fines.py`.
   Read the plan and correct it. Ask: "What else uses this, including settings
   and templates?"
3. Let it work. Give it a way to check itself: "The tests in
   `tests/test_fines.py` must pass, and add one for grace days."
4. Press `Esc` as soon as it goes the wrong way.
5. `/diff`, and read every line.
6. Ask for a review: `/code-review` in Claude Code, `/review` in Codex. A review by
   a model finds bugs. It doesn't replace yours.
7. `/usage`, once a day, to see what is using your allowance.

A good request names the file, the behaviour you want, the limits and the check.
"Improve the fines code" makes the agent read everything and guess. That is slow,
expensive and usually wrong.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You finish a bug fix and start on an unrelated feature. What should you do?</legend>
<label class="lesson-check-option"><input type="radio" name="w45-q6" value="0"><span>Carry on, so that the tool remembers your style.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w45-q6" value="1"><span>Run <code>/clear</code>.</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q6" value="2"><span>Run <code>/compact</code>.</span></label>
<label class="lesson-check-option"><input type="radio" name="w45-q6" value="3"><span>Switch to a larger model.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The new job doesn’t need the old files and logs. A clear costs nothing, and your style belongs in the instructions file. Compacting pays for a summary that you don’t need.</p>
</details>
</div>

## Common mistakes

| Mistake | What happens | Do this |
| --- | --- | --- |
| One conversation all day | every request carries the morning's files | clear between unrelated jobs |
| "No callers" means safe to delete | a call by name breaks in production | search for the name as text too |
| Trusting an index after a big merge | answers describe old code | check its status, or rebuild it |
| Five MCP servers, two in use | extra tool descriptions and wrong tool choices | turn off the rest with `/mcp` |
| A 600-line instructions file | sent every time, partly ignored | keep rules short, move procedures to skills |
| Hiding all test output | the agent can't see the error | keep failures, drop the passes |
| Choosing a tool by its "90% saved" | the baseline was never realistic | measure your own finished tasks |
| Learning commands from an old video | they were renamed or removed | type `/` and look |

## Interview preparation

**"How do you use AI coding tools?"** Describe a routine, not a brand. I scope the
task, name the files, ask for a plan, give it a test to pass and read the diff
myself. I clear the context between jobs. I say what I don't hand over, such as
unclear requirements and anything touching production.

**"Your team's coding agent bill doubled. What do you do?"** Look at usage by
person, model and feature before changing anything. The usual causes are long
sessions, large files read early, noisy logs, too many tools and a costly model
used for simple jobs. Fix habits first, because they are free. Then try an index
on ten real tasks, and compare finished tasks as well as cost.

**"How would you give an agent knowledge of a very large repository?"** Text search
stays, because it is always current. Add a language server for exact references and
a graph for questions across files. Update it on every change and show how old
it is. Separate certain links from guesses. Write down the dynamic parts in the
instructions file, because no index will find them.

**"Code graph or embeddings?"** They answer different questions. A graph answers
"what calls this?" exactly. Embeddings help when I can describe the behaviour but
don't know the name. Neither replaces text search.

**"When does a code graph give a wrong answer?"** When the call goes through a
string, a decorator, a template or another repository, when the type is unknown,
and when the index is old. The dangerous part is that all of these look like a
confident "no callers".

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Every result is sent again with each later request. Early and large is what costs.</li>
<li>Clear between unrelated jobs. It is free and helps most.</li>
<li>A code graph answers "who calls this?" in one step. It can't see names in strings, settings, SQL or templates.</li>
<li>Use a graph and a text search together before you rename or delete.</li>
<li>An index is a copy. Know how it tells you that it is out of date.</li>
<li><code>/usage</code> shows your allowance, <code>/context</code> or <code>/status</code> shows this conversation, and <code>@</code> points at a file.</li>
<li>Put what no tool can work out, and nothing else, in a short <code>AGENTS.md</code>.</li>
</ul>
</div>

## Sources and further reading

Read on 23 December 2026, some through stored copies.

- Claude Code documentation: [commands](https://code.claude.com/docs/en/commands), [managing costs](https://code.claude.com/docs/en/costs), [code intelligence plugins](https://code.claude.com/docs/en/plugins/code-intelligence) and [project memory](https://code.claude.com/docs/en/memory).
- Codex documentation: [commands](https://learn.chatgpt.com/docs/developer-commands), [command-line reference](https://learn.chatgpt.com/docs/cli/reference) and [MCP](https://learn.chatgpt.com/docs/extend/mcp).
- Antigravity documentation: [CLI reference](https://antigravity.google/docs/cli/reference/), [cheat sheet](https://antigravity.google/docs/cheatsheet/), [mentions](https://antigravity.google/docs/at-mentions/) and [rules](https://antigravity.google/docs/rules/).
- [CodeGraph](https://github.com/colbymchenry/codegraph), [Serena](https://github.com/oraios/serena), [RTK](https://github.com/rtk-ai/rtk) and [Aider's repository map](https://aider.chat/docs/repomap.html).
- SpannerCG: [Google's announcement](https://cloud.google.com/blog/products/databases/cut-ai-coding-agent-token-costs-with-code-graphs-on-spanner), [source and README](https://github.com/cloudspannerecosystem/spannercg), [codelab](https://codelabs.developers.google.com/spannercg-code-graphs-ai-agents) and [Spanner prices](https://cloud.google.com/spanner/pricing).
- [A comparison of four code-context tools](https://repowise.dev/blog/comparisons/serena-vs-graphify-vs-codegraph-vs-repowise), written by the maker of one of them.
- [Code Isn't Memory: A Structural Codebase Index Inside a Coding Agent](https://arxiv.org/pdf/2606.22417) (2026).
- [Does a Language Server Save Tokens for Coding Agents?](https://arxiv.org/html/2608.13568v1) (2026).
