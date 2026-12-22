---
layout: "week"
status: "approved"
version: "2.0.0"
last_reviewed: "2026-12-05"
header_context: "Interview practice"
back_label: "Interview prep"
back_url: "/interview-prep/"
toc_heading: "Practice sections"
pagination_label: "Interview preparation"
pagination_url: "/interview-prep/"
title: "Interview Room"
description: "Practise 600 approved interview questions with model answers with spaced daily review, timed mock rounds with follow-up probes, solo rehearsal, and searchable browsing."
summary: "Answer out loud, reveal the strong-answer signals and a model answer, and rate your recall. Questions you miss come back sooner; progress stays in this browser."
permalink: "/interview-room/"
kicker_primary: "Practice and rehearsal"
kicker_secondary: "600 questions · review · mocks · rehearsal"
source_repository: "deepankarkotnala/interview_prep"
source_commit: "b487032a09e7ae3e0630cf1da660b62a3d988b4a"
source_url: "https://deepankarkotnala.github.io/interview_prep/"
---
<section class="cheat-sheet-tools ir-app" data-interview-room data-deck-url="{{ '/interview-room/questions.json' | relative_url }}" data-base-url="{{ '/' | relative_url }}" hidden aria-labelledby="ir-title">
  <div class="cheat-sheet-tools-heading">
    <p class="cheat-sheet-tools-label">Practice room</p>
    <h2 id="ir-title">Practise interview answers</h2>
    <p>Pick a mode, narrow the questions to your target role or topic, and answer aloud before you reveal anything.</p>
  </div>
  <div class="ir-modes" role="group" aria-label="Practice mode">
    <button class="cheat-sheet-button" type="button" data-ir-mode="review" aria-pressed="true">Today’s review</button>
    <button class="cheat-sheet-button" type="button" data-ir-mode="mock" aria-pressed="false">Mock round</button>
    <button class="cheat-sheet-button" type="button" data-ir-mode="rehearsal" aria-pressed="false">Rehearsal</button>
    <button class="cheat-sheet-button" type="button" data-ir-mode="browse" aria-pressed="false">Browse all</button>
  </div>
  <div class="cheat-sheet-filters ir-filters">
    <label class="cheat-sheet-field" for="ir-role">
      <span>Target role</span>
      <select id="ir-role"><option value="all">All roles</option></select>
    </label>
    <label class="cheat-sheet-field" for="ir-topic">
      <span>Topic</span>
      <select id="ir-topic"><option value="all">All topics</option></select>
    </label>
    <label class="cheat-sheet-field" for="ir-depth">
      <span>Depth</span>
      <select id="ir-depth"><option value="all">All depths</option></select>
    </label>
    <button class="cheat-sheet-button" id="ir-reset" type="button">Reset progress</button>
  </div>
  <p class="cheat-sheet-filter-status" data-ir-summary></p>
  <p class="ir-visually-hidden" data-ir-status role="status" aria-live="polite"></p>
  <div class="ir-stage" data-ir-stage aria-live="polite"></div>
</section>

<noscript>
  <p class="cheat-sheet-empty">The practice room needs JavaScript. You can still practise from the <a href="{{ '/interview-prep/' | relative_url }}">Interview prep role banks</a>.</p>
</noscript>

## How the practice modes work

| Mode | What happens |
| --- | --- |
| Today’s review | Questions that are due come back first, then up to 10 new questions a day. Reveal the guidance and rate yourself **Blank** (back tomorrow), **Shaky** (back in two days), or **Nailed** (back in three days, then progressively further apart). |
| Mock round | Three, five, or eight questions from different topics. Each answer has a 1:30 target, then the panel asks the follow-up probe with a 0:45 target. You can optionally record your answers and replay them at the end; audio never leaves the browser tab. |
| Rehearsal | One random question and a timer for practising spoken delivery without notes. |
| Browse all | Search every question, its answer signals, and its model answer, filter by your progress, and rate any question directly. |

Every question comes from the approved [Interview prep role banks]({{ '/interview-prep/' | relative_url }}): 200 questions each, with model answers, for Agentic AI Engineer, Data Science Technical Lead, and Senior Data Scientist. Ratings are saved only in this browser, so clearing site data or switching devices starts fresh.

## Recommended weekly rhythm

- **Every day:** clear Today’s review for your target role, usually 10–15 minutes.
- **During the week:** learn from the roadmap and open the linked cheat sheet whenever a question comes back blank.
- **Twice a week:** use Rehearsal for five short spoken answers.
- **At the weekend:** complete one recorded mock round and replay the weakest answer.
- **Before an interview:** filter by the expected topics and practise questions you rated blank or shaky first.

## Further practice

For coding rounds, use the [timed interview builds]({{ '/interview-prep/timed-builds/' | relative_url }}): 45 to 90 minutes on one realistic problem, with hidden checks.

[Interview Room by Deepankar Kotnala](https://deepankarkotnala.github.io/interview_prep/) ([`deepankarkotnala/interview_prep`](https://github.com/deepankarkotnala/interview_prep), reviewed at commit `b487032a09e7ae3e0630cf1da660b62a3d988b4a`) is a separate external library with additional topic banks and visual explanations. Prep links to it but does not copy or certify its material.
