---
layout: "week"
status: "approved"
version: "1.0.0"
last_reviewed: "2026-12-22"
header_context: "Interview practice"
back_label: "Interview prep"
back_url: "/interview-prep/"
toc_heading: "On this page"
pagination_label: "Interview prep"
pagination_url: "/interview-prep/"
title: "Timed interview builds"
description: "Six longer coding exercises for AI engineering interviews, with starters, hidden checks, model solutions and scoring. Four are without AI and two allow it."
summary: "Practise the round that short questions cannot: 45 to 90 minutes, one realistic problem, a clock, and checks you cannot see until the end."
permalink: "/interview-prep/timed-builds/"
kicker_primary: "Practice set"
kicker_secondary: "Six builds · 45 to 90 minutes"
current_label: "Timed interview builds"
---
## Pick a build

Each build has a starter file, checks you can run while you work, hidden checks for the grade, and a model solution with follow-up questions. They run on plain Python 3.13 with no model, no API key and nothing to install.

| Build | Time | AI | What it tests |
| --- | ---: | --- | --- |
| [Extract fields from a noisy model]({{ '/interview-prep/timed-builds/noisy-extraction/' | relative_url }}) | 45&nbsp;min | No | Validating model output, repair, review queues |
| [Fix an agent that loops forever]({{ '/interview-prep/timed-builds/looping-agent/' | relative_url }}) | 60&nbsp;min | No | Debugging a control loop, safe retries |
| [Build a model gateway]({{ '/interview-prep/timed-builds/model-gateway/' | relative_url }}) | 60&nbsp;min | No | Async limits, deadlines, budgets |
| [Build a Q&A system and its eval set]({{ '/interview-prep/timed-builds/qa-with-evals/' | relative_url }}) | 90&nbsp;min | No | Retrieval, refusals and an eval set that can fail |
| [Review and repair an AI-written change]({{ '/interview-prep/timed-builds/review-ai-change/' | relative_url }}) | 45&nbsp;min | Allowed | Finding faults in code that passes its tests |
| [Add an answer cache to a service you did not write]({{ '/interview-prep/timed-builds/answer-cache/' | relative_url }}) | 60&nbsp;min | Allowed | Reading unfamiliar code, permissions, stale answers |

New to this format? Start with the first one. The Q&A build is the longest and the closest to a take-home. These builds suit you once you have finished about Week 20 of the roadmap; each page links the weeks to revise.

<div class="lesson-objectives">
<p class="lesson-objectives-label">This set practises</p>
<ul>
<li>working to a clock, and stopping when it stops;</li>
<li>asking the questions that change the design;</li>
<li>showing that your code works, and saying where it does not; and</li>
<li>using AI in a round that allows it, while staying responsible for the result.</li>
</ul>
</div>

## Run a session

Get a copy of the [Prep repository](https://github.com/kogantisasank831-ux/Prep), then run these from its folder:

```shell
python -m labs.timed_builds.demo list
python -m labs.timed_builds.demo start looping-agent
python -m labs.timed_builds.demo check looping-agent
python -m labs.timed_builds.demo grade looping-agent
```

<figure class="lesson-figure">
{% include figures/timed-builds/session.svg %}
<figcaption><strong>One session.</strong> Allow the build time plus about 40 minutes for the review.</figcaption>
</figure>

1. **Set the scene.** Close your notes, chat and course pages. Record your voice, or ask a friend to be the interviewer.
2. **Start the clock** with the command or on the build page. The page lights up the stage you should be in.
3. **Talk while you work.** Say what you are about to do and why.
4. **Stop at the limit**, even in the middle of a line. Unfinished work with a clear account of it is a normal result.
5. **Grade once**, then score yourself with the sheet below.
6. **Read the solution**, and answer the follow-ups aloud.
7. **Repeat in a week** from a fresh starter. Rename the old folder first, because `start` never overwrites your work.

## Rounds where AI is allowed

Some companies now allow or expect an AI assistant in a coding round. Formats differ and change quickly. In December 2026, public reports described these:

| Company | What has been reported |
| --- | --- |
| Canva | Candidates for engineering roles use their own AI tools on realistic, unclear problems. Canva says it looks at how they break the problem down, their technical decisions, and how they find and fix problems in AI-written code. ([Canva engineering blog](https://canva.dev/blog/engineering/yes-you-can-use-ai-in-our-interviews)) |
| Meta | A 60-minute round on a project with several files, in an editor with a built-in assistant. It replaces one of the two onsite coding rounds. ([interviewing.io guide](https://interviewing.io/blog/how-to-use-ai-in-meta-s-ai-assisted-coding-interview-with-real-prompts-and-examples)) |
| Google | A pilot for some junior and mid-level roles in the US. Candidates read, debug and improve existing code with an approved assistant. ([Yahoo Finance, on a Business Insider report](https://finance.yahoo.com/sectors/technology/articles/asking-kid-math-test-without-151500986.html)) |

Ask your recruiter three things: is AI allowed in this round, which tool, and will you be marked on how you use it? If the answer is no or unclear, do not use it.

### Who does what

| You | The assistant |
| --- | --- |
| Read the code and the rules | Explains a library call you have forgotten |
| Choose the design and say why | Writes the part you described |
| Decide which failures matter | Suggests more inputs to try |
| Read every line before it goes in | Writes tests from rules you give it |
| Answer the interviewer | Does repetitive edits |

### Five habits

1. **Read before you prompt.** Spend the first fifth of the time without the assistant.
2. **Give it limits.** State the rules, what must not change, and how you will check the result.
3. **Ask for small pieces.** If you cannot review the reply in two minutes, it was too big.
4. **Say what you rejected.** "It cached by question only. That leaks across firms, so I changed the key" is one of the best sentences you can say in this round.
5. **Know every line.** Expect the interviewer to point at one and ask why it is there.

### The same moment, twice

> **Weak:** "I'll paste the ticket in. OK, it has written a cache, and it looks good. Tests pass. Done?"

> **Strong:** "Before I prompt, the answer depends on the firm, the user's groups, their language and the documents. So I want the cache after the search. I'll ask for exactly that, then write a test where someone in another firm asks the same question."

The first candidate may have the same code five minutes sooner. Only the second has shown any judgement.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>In a round that allows AI, the assistant returns 120 lines that pass your tests. Ten minutes are left. What is the best use of them?</legend>
<label class="lesson-check-option"><input type="radio" name="tb-hub" value="0"><span>Ask it for more features</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="tb-hub" value="1"><span>Read the code, remove what you do not need, and test the riskiest rule</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-hub" value="2"><span>Ask it whether the code is correct</span></label>
<label class="lesson-check-option"><input type="radio" name="tb-hub" value="3"><span>Tidy the names and comments</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> You will be asked about this code, and passing tests only cover what you thought of. Reading it is how you find what you missed.</p>
</details>
</div>

### Turn a no-AI build into an AI build

When you have done one of the first four without AI, try it again with an assistant, half the time and one extra demand:

| Build | Time with AI | Extra demand |
| --- | ---: | --- |
| Noisy extraction | 25 min | Emails that contain two quotes |
| Looping agent | 30 min | Stop a run that has used too many tokens |
| Model gateway | 30 min | Skip a provider that keeps failing, then test it again later |
| Q&A with evals | 45 min | Follow-up questions such as "and for tablets?" |

There are no checks for the extra demands. Writing them is part of the exercise.

## Score the session

The `grade` command gives up to 70 points for behaviour. Give yourself up to 30 for how you worked, from the recording if you made one. Use 0, 3 or 6 for each row.

| Up to 6 points each | 0 | 3 | 6 |
| --- | --- | --- | --- |
| Opening | Typed at once | Asked something | Asked what changes the design, and named the main risk |
| Order | Got stuck on one part | Finished most parts | Had a working thin version by the middle, then improved it |
| Own tests | Only the given checks | One or two of my own | Tried to break it, and found something |
| Talking | Mostly silent | Said what | Said what and why, and took hints well |
| Finish | Ran out of time | Summed up | Said what works, what does not, and what comes next |

In a build that allows AI, replace **Order** with **Direction**: 0 if you sent it the task, 3 if you sent it parts, 6 if you gave it your design and limits and rejected something with a reason.

| Total | Read it as |
| --- | --- |
| 85 to 100 | Ready for this kind of round. Move to a harder build. |
| 65 to 84 | Good base. Repeat in a week and work on your lowest row. |
| 40 to 64 | Revise the linked weeks before you repeat. |
| Below 40 | Do it again without the clock, then with it. |

These bands are this course's practice bar and not any company's standard.

## Fit it into your preparation

| When | What to do |
| --- | --- |
| Four weeks before | One build a week, in the order of the table |
| Two weeks before | Repeat your two weakest from a fresh starter |
| The last week | One build with a friend as the interviewer, then only follow-up questions |

Pair the builds with the [Interview Room]({{ '/interview-room/' | relative_url }}) for spoken answers and [Week 37]({{ '/weeks/week-37/' | relative_url }}) for system design rounds.

<div class="lesson-recap">
<p class="lesson-recap-label">Take away</p>
<ul>
<li>Get something small working by the middle of the time.</li>
<li>Test your own work harder than the interviewer will.</li>
<li>With AI, the design and the checking are your job.</li>
<li>Finish by saying what is true, including what does not work.</li>
</ul>
</div>
