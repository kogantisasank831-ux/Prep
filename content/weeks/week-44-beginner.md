---
layout: week
week: 44
phase: 8
status: approved
version: 1.1.0
last_reviewed: 2026-12-23
estimated_hours: 5
permalink: /weeks/week-44/beginner/
title: "Help a document assistant follow links and learn your team's words"
description: Learn why a document assistant can miss an answer that is spread over several pages, or asked in words the pages do not use. Build a small map of how things are connected, teach a search model some team slang, and see each one fix a different problem.
summary: A document assistant finds pages that sound like the question. That fails when the answer is spread over several pages, and when people use words the pages do not. A knowledge graph fixes the first problem by storing how things are connected. Training the search model on examples fixes the second.
kicker_primary: Beginner path
kicker_secondary: Follow links between pages, and learn how people really talk
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-44/
---

## Before you start

This page is for someone who has used or built an assistant that searches
documents and answers from what it finds. This is called RAG
(retrieval-augmented generation). You should be able to run Python commands.
You do not need an API key or a GPU.

When you are comfortable here, the
[production version]({{ '/weeks/week-44/' | relative_url }}) goes deeper, and
the [Week 44 assessment]({{ '/assessments/week-44/' | relative_url }}) lets
you test yourself.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this page you will be able to</p>
<ul>
<li>explain two reasons a document search misses an answer that exists;</li>
<li>describe a knowledge graph and follow a path through one;</li>
<li>explain what an ontology is, and how it differs from a knowledge graph;</li>
<li>say when a simple table is better than a graph;</li>
<li>explain how a search model is trained with pairs of questions and pages; and</li>
<li>check what the trained model learned, and what it did not.</li>
</ul>
</div>

## The example: a wind farm company

Marram Wind is a made-up company with 22 wind turbines on four sites. It has
55 short pages: site sheets, supplier sheets, parts lists, repair steps and
reports of breakdowns. Its assistant finds the four pages closest to a
question and answers from them.

"Closest" is measured with **embeddings**. An embedding is a list of numbers
that stands for the meaning of a text. Texts with similar meanings should get
similar numbers.

Two questions go wrong:

1. **"Which sites depend on parts from Penrose Seals?"** No page says. One page
   says Penrose makes a seal. Two pages say which pumps contain the seal. Four
   pages say which sites use those pumps.
2. **"T05 is a weeper, what do I do first?"** There is a page with the exact
   steps. It says "hydraulic oil leak". Only the technicians say *weeper*.

The first answer is **spread out**. The second is **hidden behind a different
word**. They need different fixes.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>"What is the oil capacity of the BG-40 gearbox?" One parts list says it takes 320 litres, using those words. Which problem is this?</legend>
<label class="lesson-check-option"><input type="radio" name="w44b-q1" value="0"><span>The answer is spread over several pages.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44b-q1" value="1"><span>The page uses different words from the question.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w44b-q1" value="2"><span>Neither: a normal search should find it.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> One page has the answer in similar words. Ordinary document search is good at this. Most questions are like this one, so keep the ordinary search.</p>
</details>
</div>

## Fix 1: a map of how things are connected

A **knowledge graph** is a map of things and the links between them. Each
thing is a **node**: a site, a part, a company. Each link is an **edge**, with
a name such as *makes*, *contains* or *uses*.

<figure class="lesson-figure">
{% include figures/week-44/chain.svg %}
<figcaption><strong>Figure 1.</strong> To answer the question, start at Penrose Seals and follow the links until you reach the sites. Each link comes from a different page.</figcaption>
</figure>

To build one, a program reads every page and writes down the links it states:

| Page says | Link stored |
| --- | --- |
| "Penrose Seals makes the NR-6 seal." | Penrose Seals → makes → NR-6 seal |
| "The HP-12 hydraulic pump contains the NR-6 seal." | HP-12 pump → contains → NR-6 seal |
| "Brine Point uses the VG-8 gearbox, the HP-12 hydraulic pump..." | Brine Point → uses → HP-12 pump |

In a real system a language model does this reading. In the lab, simple
sentence patterns do it. Either way, keep the original sentence with each link
so that people can check it.

Using a graph like this for document questions is called **GraphRAG**.

### One thing, one name

Pages use different names for the same thing. *Northline* and *Northline
Services* are one company and should be one node. But *Kestrel Ridge* is a
site and *Kestrel Hydraulics* is a company. They only look alike.

<figure class="lesson-figure">
{% include figures/week-44/resolve.svg %}
<figcaption><strong>Figure 2.</strong> Left: one cause under three names, so each count looks small. Right: two different things joined by mistake.</figcaption>
</figure>

A safe rule is to join names only when they are the same **kind** of thing,
and to keep a short list of other names that a person has checked.

### A rulebook for the map

How does the program know that a company can *make* a part but a site cannot?
Someone has to write that down. The rulebook is called an **ontology**.

- The **ontology** holds the rules: "a company makes a part".
- The **knowledge graph** holds the facts: "Penrose Seals makes the NR-6 seal".

<figure class="lesson-figure">
{% include figures/week-44/ontology.svg %}
<figcaption><strong>Figure 3.</strong> Top: rules about kinds of thing. Bottom: facts about particular things. Every fact should fit a rule. (The rule for "contains" is left out to save space.)</figcaption>
</figure>

An ontology usually lists three things:

1. **Kinds of thing:** company, site, part.
2. **Links allowed between them:** a company *makes* a part, a site *uses* a
   part.
3. **Which kinds belong to a bigger kind:** a seal is a kind of wear part, and
   a wear part is a kind of part.

It helps in three ways:

| Without a rulebook | With one |
| --- | --- |
| One page gives "makes", another "manufactures". A search for "makes" misses half. | Both are stored as *makes*. |
| "Kestrel Ridge makes a pump" is stored, though Kestrel Ridge is a site. | The fact is refused, because only a company makes things. |
| "Who makes our wear parts?" finds nothing, because no page says "wear part". | Seals and bearings are kinds of wear part, so their makers are found. |

Keep the rulebook small. Start from the questions people ask, and add only the
kinds and links you need to answer them.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which of these belongs in the ontology, and not in the knowledge graph?</legend>
<label class="lesson-check-option"><input type="radio" name="w44b-q-ontology" value="0"><span>Brine Point uses the HP-12 pump.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w44b-q-ontology" value="1"><span>A site uses a part.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44b-q-ontology" value="2"><span>Penrose Seals makes the NR-6 seal.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> It is a rule about kinds of thing. The other two are facts about particular things, so they belong in the graph.</p>
</details>
</div>

### Questions about everything

"What goes wrong most often?" is not about one thing on the map. GraphRAG has
an answer for this as well. It finds groups of closely linked things, called
**communities**, and writes a short report on each group ahead of time. For a
broad question, it reads the reports and combines them.

This is useful for questions like "what themes run through these pages?" But
if you want a **count**, use a table. Each breakdown report gives a site, a
cause and the hours lost. Put those in rows and count them, as you would in a
spreadsheet. In the lab the table gets all four broad questions right and the
group reports get three.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>"How many breakdowns did Low Fell have in March?" What is the best tool?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w44b-q2" value="0"><span>A table of breakdowns with a date and a site.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44b-q2" value="1"><span>The group reports.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44b-q2" value="2"><span>The four closest pages.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> It is a count with two filters. A summary may have dropped the detail, and four pages are only a sample.</p>
</details>
</div>

## Fix 2: teach the search model your words

The graph does not help with *weeper*, because the search does not know what
the word means. You can teach it. This is called **fine-tuning**: giving a
trained model extra practice on your own examples.

The examples are pairs: a question, and the page that answers it.

| Question | Right page |
| --- | --- |
| How do I stop a weeping pump? | Hydraulic oil leak procedure |
| Can a howler keep running at full power? | Gearbox noise procedure |
| How do I wake a sleeper? | Lost communications procedure |

Training shows the model a few pairs at once and asks: *for this question,
which of these pages is right?* When it chooses badly, its numbers are nudged
so that the question and its page move closer, and the wrong pages move away.

<figure class="lesson-figure">
{% include figures/week-44/batch.svg %}
<figcaption><strong>Figure 4.</strong> Each row is a multiple-choice question. The model is rewarded for matching each question with its own page.</figcaption>
</figure>

<figure class="lesson-figure">
{% include figures/week-44/space.svg %}
<figcaption><strong>Figure 5.</strong> After training, "weeper" sits next to the page on oil leaks. "Kettle" was not in the examples, so it has not moved.</figcaption>
</figure>

### Did it work?

Always test with questions that were **not** in the training examples. The
score here is **MRR**. If the right page comes first, a question scores 1. If
it comes second it scores a half, and third a third. MRR is the average.

These results are from a real, free model called all-MiniLM-L6-v2, trained on
the lab's 96 pairs. It took about 25 seconds on an ordinary processor.

| Test questions | Before | After |
| --- | ---: | ---: |
| Slang it was taught | 0.19 | 0.97 |
| Slang it was not taught | 0.12 | 0.11 |
| Plain questions | 1.00 | 1.00 |

Read all three rows. It learned the words it was taught. It did not learn
slang in general. And it did not forget how to answer plain questions, which
can happen and is worth checking every time.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Next month the technicians start calling an overheating generator a "kettle". What should you do?</legend>
<label class="lesson-check-option"><input type="radio" name="w44b-q3" value="0"><span>Nothing: the model has learned slang.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w44b-q3" value="1"><span>Add examples with the new word, or add it to a word list.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44b-q3" value="2"><span>Build a new knowledge graph.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The model knows only the words in its examples. A word list that turns "kettle" into "generator overheating" is the quickest fix, and new training examples can come later.</p>
</details>
</div>

### Try a word list first

Before training anything, try a simple **glossary** that adds plain words to
the question: *weeper* becomes "weeper hydraulic oil leak". In the lab this
gets much of the improvement with no training at all. Train a model when the
list becomes too long to look after.

### Rebuild the index

When the model changes, its numbers change for every text. The stored numbers
for your pages were made by the old model, so make them all again. If you
forget, nothing breaks loudly. The answers just get worse.

## Both fixes together

"Which company makes the part behind the weepers?" needs both. The trained
model links *weepers* to *hydraulic oil leak*. The graph then takes two steps:
the leak starts at the NR-6 seal, and Penrose Seals makes it.

## Step 1: see the graph follow links

From the repository folder:

```shell
python -m labs.week_44.demo ask q08 --pipeline graph
```

Look at the lines that begin `path:`. Each one goes from Penrose Seals to one
site. Then run it with `--pipeline vector` and see which pages it found.

## Step 2: see names go wrong

```shell
python -m labs.week_44.demo resolve
```

There are three rules for joining names. Under `first-word`, the company
Kestrel Hydraulics has turned into the site Kestrel Ridge, and the answer is
nonsense.

## Step 3: check facts against the rulebook

```shell
python -m labs.week_44.demo ontology
```

Six new facts are checked. Two are added, one was already known, two are
refused and one is sent to a person. Read the `reason` for each. Then open
`labs/week_44/ontology.toml`, which is the whole rulebook, and find the rule
that refused Kestrel Ridge.

## Step 4: see slang before and after training

```shell
python -m labs.week_44.demo ask q13 --pipeline graph --model base
python -m labs.week_44.demo ask q13 --pipeline graph --model tuned
```

Before training, the best match is "too weak" and the search stops. After
training it is "accepted", and the company is found.

## Step 5: compare everything

```shell
python -m labs.week_44.demo compare
python -m labs.week_44.demo compare --set heldout
```

This counts how often each method found **all** the facts it needed:

| Method | Out of 19 |
| --- | ---: |
| Closest four pages, before training | 5 |
| Closest four pages, after training | 8 |
| Graph, after training | 13 |
| Graph and closest pages, after training | 15 |
| The right tool for each question | 18 |

The last row sends counts to the table, linked questions to the graph and
everything else to ordinary search. On 11 new questions it found all the facts
for 10.

## Avoid these beginner mistakes

### Building a graph for everything

Most questions need one page. Build a graph only if many of your questions
join facts from several pages.

### Joining names because they look alike

One wrong join gives wrong answers for everything connected to it.

### Testing on the training examples

The model has already seen them. Keep separate test questions.

### Looking only at the average score

Check new words, old words and plain questions separately.

### Hiding a page but not its links

If a page is private, the links and reports made from it are private too.
Leave the page out before building the graph.

## Practice questions

1. What are the two reasons a search can miss an answer that exists?
2. What is a node? What is an edge?
3. Follow the path from Penrose Seals to Low Fell. Which parts are on it?
4. Why must *Kestrel Ridge* and *Kestrel Hydraulics* stay separate?
5. What is the difference between an ontology and a knowledge graph?
6. When is a table better than a graph?
7. What does one training example contain?
8. Why did *kettle* not improve after training?
9. What does an MRR of 1.00 mean?
10. What must you rebuild after changing the search model, and why?
11. Why can a private page leak through a graph?

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>A search can miss an answer because it is spread over several pages, or because the pages use different words.</li>
<li>A knowledge graph stores things and the links between them, so a program can follow a path from page to page.</li>
<li>Give each thing one name, and join names only when they are the same kind of thing.</li>
<li>An ontology is the rulebook: the kinds of thing and the links allowed. The graph holds the facts.</li>
<li>Use a table for counts, a graph for connections and ordinary search for single facts.</li>
<li>Fine-tuning teaches a search model from pairs of a question and its page. It learns the words you teach.</li>
<li>Try a word list first, test on new questions, and rebuild the stored numbers when the model changes.</li>
</ul>
</div>

## Read alongside the lab

- [`labs/week_44/README.md`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_44)
  for every command and the exercises.
- [`labs/week_44/LOGIC.md`](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_44/LOGIC.md)
  for the exact rules.
- The [production version]({{ '/weeks/week-44/' | relative_url }}) for costs,
  access control, training details and the research papers.
