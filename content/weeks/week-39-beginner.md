---
layout: week
week: 39
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-20
estimated_hours: 10
permalink: /weeks/week-39/beginner/
title: "Make a document assistant check its own work: Self-RAG, corrective RAG and adaptive RAG step by step"
description: Learn why a simple search-then-answer assistant gets some questions wrong, and three ways to make it check itself. Decide whether a question needs a search, grade what the search found and fix it, and check the answer against its source before giving it. Run all of them on a small ferry help-desk example.
summary: A simple document assistant searches once and always answers, even when the search found the wrong thing or nothing at all. Better assistants ask three extra questions. Do I need to search? Is what I found any good? Does my answer really come from what I found? Each question makes answers safer and each one costs extra time.
kicker_primary: Beginner path
kicker_secondary: Assistants that check what they find and what they say
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-39/
---

## Before you start

This route is for someone who has built, or used, an assistant that
answers questions from documents: it searches the documents, then asks a
language model to answer using what it found. This is called RAG
(retrieval-augmented generation). You should be able to run Python
commands. You do not need an API key or a GPU.

When you are comfortable with this page, the
[production version]({{ '/weeks/week-39/' | relative_url }}) goes deeper,
and the [Week 39 assessment]({{ '/assessments/week-39/' | relative_url }})
lets you test yourself.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this page you will be able to</p>
<ul>
<li>name four ways a simple search-then-answer assistant goes wrong;</li>
<li>explain what corrective RAG, Self-RAG and adaptive RAG each add;</li>
<li>say why "I don't know" can be the best answer;</li>
<li>explain why checking an answer against its source does not prove the source is right; and</li>
<li>run the lab and read its results table.</li>
</ul>
</div>

## The example: a ferry help desk

Larkspur Ferries is a made-up ferry company with two routes from Port
Ennis: the Orla route to Skerrin Island and the Cove route to Hallow Bay.
Its staff use an assistant called AskLarkspur, which searches a
22-page staff handbook. Here is what goes wrong with the simple version.

<figure class="lesson-figure">
{% include figures/week-39/naive-failures.svg %}
<figcaption><strong>Figure 1.</strong> A simple assistant searches for every question and always answers. Nothing in it notices when something has gone wrong.</figcaption>
</figure>

1. **It searches when it does not need to.** "What is a quarter of 60?"
   does not need the handbook, but it searches anyway, and can get
   confused by what it finds.
2. **It finds the wrong pages, or nothing useful.** The handbook says
   *bike*; the question says *bicycle*. A word search misses the bikes
   page. Some answers, like this week's Wi-Fi notice, are not in the
   handbook at all.
3. **It needs two searches but does one.** "What does a season pass cost
   for the route that serves Hallow Bay?" First you need to know Hallow
   Bay is on the Cove route, then find the Cove route's pass price.
4. **It makes things up.** "Do students get a discount?" The handbook does
   not say. The model answers "20 percent off" from its own memory and
   puts a reference to the fares page next to it, so it *looks* checked.

## Three extra questions

Better assistants ask themselves three questions at three moments:

| Moment | Question | Name of the idea |
| --- | --- | --- |
| Before searching | Do I need to search, and how many times? | Adaptive RAG |
| After searching | Is what I found any good? If not, where else can I look? | Corrective RAG (CRAG) |
| After answering | Does my answer really come from what I found? | Self-RAG |

You can use one, two or all three. Each one fixes a different problem
from the list above.

## Corrective RAG: grade what you found

After the search, a **grader** gives each page a score from 0 (useless)
to 1 (answers the question). The best score decides what happens:

- **Correct**: at least one page scores high. Use the good pages.
- **Incorrect**: every page scores low. Throw them away and look
  somewhere else, such as the company's public notices.
- **Ambiguous**: in between. Use the good bits *and* look somewhere
  else.

<figure class="lesson-figure">
{% include figures/week-39/bands.svg %}
<figcaption><strong>Figure 2.</strong> Two cut-off scores make three choices. The lab uses 0.3 and 0.6.</figcaption>
</figure>

Corrective RAG also trims the good pages down to the sentences that
matter, so the model is not distracted by the rest. And it only looks
"somewhere else" on sites it trusts. The lab's pretend web has a forum
post that says the wrong thing and another that tries to give the
assistant orders. Both are blocked by a list of allowed sites.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The grader gives four pages these scores: 0.15, 0.22, 0.10 and 0.05. The cut-offs are 0.3 and 0.6. What does corrective RAG do?</legend>
<label class="lesson-check-option"><input type="radio" name="w39b-q1" value="0"><span>Uses the 0.22 page, because it is the best one.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w39b-q1" value="1"><span>Decides "Incorrect", throws the pages away and searches a trusted second source.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39b-q1" value="2"><span>Decides "Ambiguous" and uses all four pages.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39b-q1" value="3"><span>Stops and answers from memory.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Every score is below the lower cut-off of 0.3, so the pages are not good enough to use. Corrective RAG looks somewhere else instead.</p>
</details>
</div>

There is a catch. Corrective RAG improves what the model *reads*, but not
what it *says*. If neither the handbook nor the trusted sites have the
answer, a plain model still makes one up. For that you need the next idea.

## Self-RAG: check your own answer

Self-RAG makes the assistant review its own work with four small
judgements:

| Judgement | It asks |
| --- | --- |
| Retrieve | Do I need to search at all? |
| IsRel | Is this page about the question? |
| IsSup | Is my answer actually written in this page? |
| IsUse | Does my answer respond to the question? |

The assistant writes one possible answer from each useful page, scores
them all, and gives the best one. If none passes, it rewrites the
question in the handbook's own words ("bicycle" becomes "bike") and tries
once more. If that fails too, it says it cannot find the answer.

<figure class="lesson-figure">
{% include figures/week-39/self-rag.svg %}
<figcaption><strong>Figure 3.</strong> Self-RAG decides whether to search, keeps relevant pages, writes and checks one answer per page, retries once and otherwise says it cannot find the answer.</figcaption>
</figure>

In the original research these judgements are special words a trained
model writes as it answers. Most teams instead ask a normal model for each
judgement separately, which works but costs more calls.

### "I can't find that" is a good answer

A wrong answer about a ferry pier sends a passenger to the wrong side of
the island. "I can't find that, please check with the duty office" sends
them to someone who knows. Self-RAG says "I can't find that" for all
three questions the documents cannot answer, where the simple assistant
makes up an answer every time. But an assistant that says it too often
will not be used, so the lab counts these answers separately.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The answer "Bikes travel free on the Cove route" is copied exactly from the bikes page, but the question was "How much is parking?" Which judgement should reject it?</legend>
<label class="lesson-check-option"><input type="radio" name="w39b-q2" value="0"><span>IsSup, because the answer is not in the page.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w39b-q2" value="1"><span>IsUse, because it does not respond to the question (and IsRel should have dropped the page).</span></label>
<label class="lesson-check-option"><input type="radio" name="w39b-q2" value="2"><span>Retrieve, because no search was needed.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39b-q2" value="3"><span>None of them: copied text is always correct.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The answer really is in the page, so IsSup passes. It just answers a different question. That is what IsUse (usefulness) and IsRel (relevance) are for.</p>
</details>
</div>

## Adaptive RAG: decide how much to search

Adaptive RAG puts a quick sorter at the front that sends each question
one of three ways:

- **No search**: small talk, sums, writing help.
- **One search**: most handbook questions.
- **Two searches**: questions that hide a fact you must look up first,
  like "the route that serves Hallow Bay".

<figure class="lesson-figure">
{% include figures/week-39/adaptive-router.svg %}
<figcaption><strong>Figure 4.</strong> The sorter sends easy questions straight to the model, most questions to one checked search, and two-step questions through a first search that finds the missing fact.</figcaption>
</figure>

For a two-step question, the first search finds that Hallow Bay is on the
Cove route. The assistant rewrites the question as "What does a season
pass cost for the Cove route?" and searches again. The answer cites both
pages.

The sorter can be wrong too. In the lab, "How much does it cost to bring a
surfboard?" goes down the no-search path because the sorter does not know
the word *surfboard*, and the model guesses "free". The handbook says
£4. When unsure, it is safer to search.

## Checking the answer does not check the source

If the lab is allowed to read the forum, it finds a post saying the
ferries use South Quay again. The answer copies the post, and the IsSup
check passes, because the answer *is* in the page. The page is just
wrong. Checks on the answer cannot fix a bad source. The fix is earlier:
decide which sites the assistant may read at all.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What stops a wrong forum post from becoming the assistant's answer?</legend>
<label class="lesson-check-option"><input type="radio" name="w39b-q3" value="0"><span>A stricter IsSup check.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39b-q3" value="1"><span>Searching more pages.</span></label>
<label class="lesson-check-option"><input type="radio" name="w39b-q3" value="2"><span>Asking the model to be careful.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w39b-q3" value="3"><span>A list of trusted sites, so the forum is never read.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> The forum answer passes every answer check because it really is in the forum page. Only controlling which sources come in can stop it.</p>
</details>
</div>

## Step 1: run the offline lab

From the repository folder:

```shell
python -m labs.week_39.demo compare
```

The lab uses simple rules instead of a real model for its graders, so it
runs anywhere and gives the same result every time. It answers 32
questions five ways and counts **correct** answers, **abstained** ("I
can't find that") and **wrong** answers:

| Assistant | Correct | "Can't find" | Wrong | Model calls per question |
| --- | ---: | ---: | ---: | ---: |
| No search at all | 4 | 0 | 28 | 1.0 |
| Simple search then answer | 20 | 0 | 12 | 1.0 |
| Corrective RAG | 24 | 0 | 8 | 8.3 |
| Self-RAG | 24 | 5 | 3 | 7.2 |
| Adaptive (all three ideas) | 32 | 0 | 0 | 8.7 |

The extra checks cut wrong answers sharply and cost about eight times as
many model calls.

## Step 2: watch one question being fixed

```shell
python -m labs.week_39.demo trace q08 --pipeline self-rag
```

The first search for "bicycle" finds nothing useful, every page is
rejected, the question is rewritten with "bike", and the second search
finds the right page.

## Step 3: see a second source used safely

```shell
python -m labs.week_39.demo trace q26 --pipeline crag
```

The handbook does not mention the harbour works, so the grader says
"Incorrect". The search of public pages finds the official notice and a
forum post; the forum post is dropped.

## Step 4: follow a two-step question

```shell
python -m labs.week_39.demo trace q22 --pipeline adaptive
```

The first search finds the route, the question is rewritten, and the
second search finds the price.

## Step 5: test on questions it has not seen

```shell
python -m labs.week_39.demo compare --set heldout
```

The rules were written while looking at the first 32 questions, so 32 out
of 32 is too good to be true. Ten new questions show the honest picture:
the adaptive assistant gets 9 right and 1 wrong (the surfboard). Always
test on questions you did not use to build the system.

## Avoid these beginner mistakes

### Trusting a citation

A reference next to an answer does not mean the answer is in that page.
Check it, or have the assistant check it.

### Answering when nothing was found

If every search came back empty, "I can't find that" is the right answer.

### Searching the whole web

Only read sites you trust. Anyone can write a forum post, including one
that tries to give your assistant orders.

### Retrying forever

Allow one retry, then stop. A grader can keep saying "not good enough".

### Guessing the cut-off scores

Label some real pages as useful or not and see which cut-off works. The
production version shows how.

### Only measuring correct answers

Count "can't find" and wrong answers separately. Fewer wrong answers is
good; a lot more "can't find" answers may mean nobody uses the tool.

## Practice questions

1. Name the four ways the simple assistant went wrong.
2. Which idea acts before searching, which after searching, and which
   after answering?
3. What do "Correct", "Incorrect" and "Ambiguous" mean in corrective RAG?
4. Why does corrective RAG on its own still make up some answers?
5. What do IsRel, IsSup and IsUse each check?
6. Why can "I can't find that" be better than an answer?
7. What is a two-step question? Give an example from the ferry handbook.
8. Why did the surfboard question go wrong?
9. Why does a correct IsSup check not prove an answer is true?
10. Why must you test on questions you did not use to build the system?

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>A simple assistant searches every time and always answers, so it cannot notice its own mistakes.</li>
<li>Adaptive RAG decides whether to search and how many times.</li>
<li>Corrective RAG grades what it found, trims it, and looks in a trusted second place when the first search fails.</li>
<li>Self-RAG checks that each answer comes from its page and is useful, retries once, and otherwise says it cannot find the answer.</li>
<li>Checking an answer against its page cannot catch a wrong page; choose your sources carefully.</li>
<li>Every check costs time and money, so measure correct, "can't find" and wrong answers on new questions.</li>
</ul>
</div>

## Read alongside the lab

- [`labs/week_39/README.md`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_39)
  for every command and the exercises.
- [`labs/week_39/LOGIC.md`](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_39/LOGIC.md)
  for the exact rules and numbers.
- The [production version]({{ '/weeks/week-39/' | relative_url }}) for how
  each idea works in more depth, with the research papers.
