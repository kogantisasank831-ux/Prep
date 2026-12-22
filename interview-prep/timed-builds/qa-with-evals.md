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
title: "Build a Q&A system and its eval set"
description: "A 90-minute coding round without AI: build a small question-answering system over help articles, and the eval set that proves it works."
summary: "The answer system is half the marks. The other half is an eval set good enough to notice when the system is broken."
permalink: "/interview-prep/timed-builds/qa-with-evals/"
kicker_primary: "90 minutes"
kicker_secondary: "No AI"
current_label: "Build a Q&A system and its eval set"
---
## The brief

> "Fernhill Library wants members' questions answered from its help articles. The last attempt looked great in the demo. In its first week it told a member the wrong late charge, because it had read last year's rules. This time, bring me the system and the evidence that it works."

You get 14 short articles, two of them archived, and a stand-in for the model that always writes an answer, even from the wrong article. You write `QASystem`, `EVAL_CASES` and `evaluate`.

<div class="lesson-objectives">
<p class="lesson-objectives-label">This build practises</p>
<ul>
<li>getting a simple end-to-end system early;</li>
<li>deciding when not to answer;</li>
<li>writing eval cases that can fail; and</li>
<li>using failures to choose the next change.</li>
</ul>
</div>

## Set up

You need Python 3.13 and a copy of the [Prep repository](https://github.com/kogantisasank831-ux/Prep). Nothing else to install, and no model or API key.

```shell
python -m labs.timed_builds.demo start qa-with-evals
python -m labs.timed_builds.demo check qa-with-evals
python -m labs.timed_builds.demo grade qa-with-evals
```

`start` copies the starter to `my-builds/qa-with-evals/` and starts the clock. `check` runs the visible checks as often as you like. Run `grade` once, when the time is up: it adds the hidden checks. The grade also runs your eval set against broken versions of your own system, to see whether it notices.

<section class="lesson-objectives build-timer" data-build-timer data-minutes="90" aria-label="Clock plan">
<p class="lesson-objectives-label">Clock plan: 90 minutes</p>
<p class="ir-timer" data-timer-clock data-timer-controls role="timer" aria-live="off" hidden></p>
<ol>
<li data-until="8"><strong>0 to 8 min: Read and ask.</strong> Read the articles as well as the code. Note what looks like a trap.</li>
<li data-until="25"><strong>8 to 25 min: Thin slice.</strong> Word overlap, best article, one answer. Get the plain questions right.</li>
<li data-until="45"><strong>25 to 45 min: Evals.</strong> Write <code>evaluate</code> and 12 or more cases before you improve anything.</li>
<li data-until="75"><strong>45 to 75 min: Improve.</strong> Run the evals, read the failures, change one thing, run them again.</li>
<li data-until="84"><strong>75 to 84 min: Challenge.</strong> Break your system on purpose. Does your eval set notice?</li>
<li data-until="90"><strong>84 to 90 min: Close.</strong> Report the score, the failures you left in, and what you would do next.</li>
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
<summary>Is it worse to answer wrongly or to say "I could not find that"?</summary>
<p>Wrong is worse. A member who gets no answer asks at the desk.</p>
</details>
<details class="build-hint">
<summary>May I use an embedding model or a search library?</summary>
<p>Not in this round. Plain Python is enough for 14 articles.</p>
</details>
<details class="build-hint">
<summary>Are the archived articles useful for anything?</summary>
<p>The library keeps them for its records. Members must never see those rules.</p>
</details>

## What it must do

The full rules are at the top of `build.py`. In short:

- Only current articles reach the writer, three at most, best first.
- With no support in the articles, say so and do not call the writer.
- At least 12 eval cases over at least 6 articles, with at least 3 that have no answer.
- `evaluate` counts answerable and unanswerable questions separately and lists every failure.

While the clock runs you can see these checks:

- plain questions get the right fact (8 points)
- no answer, and no model call, for an unknown topic (6 points)
- evaluate counts a known system correctly (9 points)

## Hints

Open one only when you have been stuck for five minutes. Interviewers give hints too, and taking one well costs little.

<details class="build-hint">
<summary>What is a good first version of retrieval?</summary>
<p>Drop common words, cut endings such as -ing and -s, and count shared words. Give rare words more weight: <code>borrow</code> is in many articles, <code>colour</code> in one.</p>
</details>
<details class="build-hint">
<summary>How do I decide not to answer?</summary>
<p>Measure how much of the question the best article covers. Words that appear in no article should count against it. Choose the limit with your eval cases.</p>
</details>
<details class="build-hint">
<summary>What makes an eval case strong?</summary>
<p>It can fail for one clear reason. Name the article and the fact: <code>21 days</code>, not <code>days</code>. For questions with no answer, borrow words from a real article, such as asking about dogs in a study room.</p>
</details>

## After the clock stops

> Everything below gives the answers away. Grade your attempt first.

### Your automated score

| Check | Points | When you see it |
| --- | ---: | --- |
| plain questions get the right fact | 8 | while you work |
| no answer, and no model call, for an unknown topic | 6 | while you work |
| evaluate counts a known system correctly | 9 | while you work |
| 8 of 10 new questions are right | 12 | only in the grade |
| 3 of 4 new off-topic questions end in no | 9 | only in the grade |
| archived rules never reach the writer | 7 | only in the grade |
| the eval set is broad and has traps | 7 | only in the grade |
| the eval set notices five broken systems | 12 | only in the grade |

Add your own score out of 30 from the [scoring sheet]({{ '/interview-prep/timed-builds/' | relative_url }}#score-the-session).

<figure class="lesson-figure">
{% include figures/timed-builds/qa-with-evals.svg %}
<figcaption><strong>The eval set runs the whole path.</strong> Its list of failures decides what to change next.</figcaption>
</figure>

### How the model solution works

Archived articles are removed once, in the constructor, so no later step can see them. An article is used only if it covers enough of the question, by weight:

```python
    def retrieve(self, question: str) -> list[Article]:
        """Articles that cover enough of the question, best first."""
        asked = set(terms(question))
        total = sum(self._weight(term) for term in asked)
        if not total:
            return []
        scored = []
        for article, title, words in zip(
            self._articles, self._titles, self._terms, strict=True
        ):
            coverage = sum(self._weight(term) for term in asked & words) / total
            in_title = sum(self._weight(term) for term in asked & title) / total
            if coverage >= MIN_COVERAGE:
                scored.append((coverage + 0.5 * in_title, article))
        scored.sort(key=lambda pair: (-pair[0], pair[1].id))
        return [article for _, article in scored[:MAX_ARTICLES]]
```

A word that no article contains gets the highest weight. That is what makes "Do you sell coffee?" fail to reach the limit.

### What the evals changed

The first version passed the plain questions and all ten hidden ones. Its own eval set was harder on it: 6 of 11 answerable questions, and all 4 refusals. The failures said what to do:

| Failure | What it showed | Change |
| --- | --- | --- |
| "How long can I keep a book?" | Right article, wrong sentence. The article says "borrow". | Put the question into the articles' words before the writer sees it |
| "How long do I get to keep an iPad?" | Same cause | Same fix |
| "Somebody stole my card, what now?" | No article found. Filler words counted against it. | A longer list of common words, and "stole" to "stolen" |
| "Will you take old textbooks as a donation?" | No article found | "donation" to "donating" |

That made 10 of 11, with refusals still at 4 of 4. The one left is "How many books can I take out in one go?". Fixing "take out" needs phrases and not single words, so the solution leaves it as a known failure. Reporting it is worth more than deleting the case.

The limit was checked the same way. At 0.35 the system answered two of the four questions it should refuse. At 0.50 it lost a question it should answer. The solution uses 0.45.

### Common wrong turns

| What people do | What it costs |
| --- | --- |
| Forty minutes on retrieval before the first eval case | Every later change is a guess, and there is no time left for the half that carries the evidence. |
| Eval questions copied from the articles | Everything passes, so the score says nothing about members. |
| One accuracy number | A system that never answers still scores well on questions with no answer. Keep the two counts apart. |
| Checking only the citation | The right article with the wrong sentence counts as a pass. |

### What separates the levels

| Level | What it looks like here |
| --- | --- |
| Not yet | Answers the plain questions. The eval set is a few cases that all pass. |
| Solid | Both halves work, archived rules stay out, and the eval set catches broken systems. |
| Strong | Shows a before and after, names a failure left in on purpose, and knows that 15 cases are too few to detect a small change. |

### Follow-up questions

Answer aloud before you open each one.

<details class="build-hint">
<summary>Your eval set has 15 cases and you score 14. How sure are you that it is 93% accurate?</summary>
<p>Not very. With so few cases the true rate could plausibly be anywhere from about 70% to nearly 100%. The set is good at catching big faults. To compare two close versions, collect a few hundred real questions.</p>
</details>
<details class="build-hint">
<summary>How would you grow this eval set after launch?</summary>
<p>Sample real questions each week, with personal details removed. Add every wrong answer that someone reports. Keep part of the set aside, and never tune on it.</p>
</details>
<details class="build-hint">
<summary>Swap in a real model for the writer. What changes in the evals?</summary>
<p>Answers will vary in wording, so exact strings will fail good answers. Keep the string checks for facts such as prices and days, add a judged check for the rest, and compare the judge with human labels first.</p>
</details>
<details class="build-hint">
<summary>Would embeddings remove the need for the synonym list?</summary>
<p>Mostly. They would probably match "keep" with "borrow". They bring a new problem: an unrelated article always has some similarity, so you would have to set the limit again with the same evals.</p>
</details>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your system scores 11 of 11 on answerable questions and 0 of 4 on questions with no answer. What is the best next step?</legend>
<label class="lesson-check-option"><input type="radio" name="tb-qa-with-evals" value="0"><span>Ship it, because 11 of 15 is close</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-qa-with-evals" value="1"><span>Add more answerable questions</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="tb-qa-with-evals" value="2"><span>Raise the support needed before it answers, and watch both counts</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-qa-with-evals" value="3"><span>Remove the four questions, since members rarely ask them</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> It never says no, which is the mistake this library fears most. Raising the limit should fix the refusals and may cost some answers, so you need both counts to choose the value.</p>
</details>
</div>

<div class="lesson-recap">
<p class="lesson-recap-label">Take away</p>
<ul>
<li>Build the thin path first, then the evals, and only then improve.</li>
<li>A case that cannot fail is not evidence.</li>
<li>Keep right answers and right refusals as separate numbers.</li>
<li>A known failure that you report is worth more than a perfect score that you cannot explain.</li>
</ul>
</div>

Revise with [Week 7]({{ '/weeks/week-07/' | relative_url }}) on retrieval, [Week 9]({{ '/weeks/week-09/' | relative_url }}) on RAG evaluation and [Week 18]({{ '/weeks/week-18/' | relative_url }}) on agent evaluation. The model solution and the checks are in [`labs/timed_builds/qa_with_evals`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/timed_builds/qa_with_evals).
