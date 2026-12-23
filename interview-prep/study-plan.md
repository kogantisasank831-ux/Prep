---
layout: "week"
status: "approved"
version: "1.0.0"
last_reviewed: "2026-12-23"
header_context: "Interview preparation"
back_label: "Interview prep"
back_url: "/interview-prep/"
toc_heading: "On this page"
pagination_label: "Interview prep"
pagination_url: "/interview-prep/"
title: "12-week interview study plan"
description: "A 12-week study plan at 4 to 6 hours a week for data scientist, agentic AI engineer and forward deployed engineer interviews: what to study, what to skip and how to practise."
summary: "Prepare for data scientist, agentic AI engineer and forward deployed engineer interviews in 4 to 6 hours a week, without trying to finish the whole course."
permalink: "/interview-prep/study-plan/"
kicker_primary: "Study plan"
kicker_secondary: "12 weeks · 4 to 6 hours a week"
current_label: "12-week study plan"
---
{% assign week46 = site.pages | where: "url", "/weeks/week-46/" | first %}
{% assign week47 = site.pages | where: "url", "/weeks/week-47/" | first %}
{% assign week48 = site.pages | where: "url", "/weeks/week-48/" | first %}
{% assign week49 = site.pages | where: "url", "/weeks/week-49/" | first %}

## How the plan works

The first 45 course weeks are rated at 388 hours. At 5 hours a week, that is about a year and a half. This plan takes 48 to 72 hours, so it leaves most of the course out on purpose.

It is for someone who can already write Python, has used language models at work or in projects, and has no interview booked yet. If agents are new to you, read [what to add](#if-agents-are-new-to-you) first.

- **12 steps, one per calendar week.** “Step” means this plan. “Week 9” always means a course week.
- **4 hours is the full plan.** Each step has 3 hours of study and 1 hour of daily review. The last row is for weeks when you have 6 hours.
- **Minutes are estimates.** Reading assumes about 150 words a minute, plus time for the quick checks. If you are slower, drop a row, not a step.
- **More doing than reading.** You write, build or speak in every step.

### A normal week

| When | What | Time |
| --- | --- | ---: |
| Four weekdays | Today's review in the [Interview Room]({{ '/interview-room/' | relative_url }}) | 15 min each |
| One weekday evening | The reading for the step | 1 hour |
| Weekend | The lab, build or mock | 2 hours |
| Any time left | The 6-hour row | up to 2 hours |

In the Interview Room, set the target role to **Senior Data Scientist** in steps 1, 2, 5, 6 and 7, and to **Agentic AI Engineer** in the others. Say each answer aloud before you reveal it.

### If you fall behind

Do not double up the next week. Skip the 6-hour rows first, then the reading, and keep the builds and mocks. If you miss a whole week, carry on from the step you were on.

## The 12 steps at a glance

| Step | Focus | Data scientist | Agentic AI engineer | Forward deployed engineer |
| ---: | --- | :---: | :---: | :---: |
| 1 | Find your gaps, SQL | ●● | ● | ●● |
| 2 | SQL to time, project record | ●● | ●● | ●● |
| 3 | RAG and its evaluation | ● | ●● | ●● |
| 4 | Timed Q&A build | ● | ●● | ●● |
| 5 | Statistics and A/B tests | ●● | ● | ● |
| 6 | Churn model | ●● | – | ● |
| 7 | Forests, boosting, fraud | ●● | – | – |
| 8 | Agent reliability | – | ●● | ●● |
| 9 | Agent debugging, design spine | – | ●● | ●● |
| 10 | System design mocks | ● | ●● | ●● |
| 11 | Customer rounds | ● | ● | ●● |
| 12 | Cases and full rehearsal | ●● | ●● | ●● |

●● matters most, ● helps, – can be skipped if you are not applying for that role. Applying for one role only? Skip its – steps and finish sooner.

The order follows what interview guides described in 2026. Data science rounds cover SQL and Python, statistics, machine learning, a business case and, more often now, system design ([KDnuggets](https://www.kdnuggets.com/the-data-science-interview-in-2026-whats-changed-and-how-to-prepare)). Applied AI rounds lean on evaluation, take-homes and debugging ([Tech Interview](https://www.techinterview.org/post/3233476824/ai-engineer-interview-rag-agents-evals/)). Forward deployed rounds add a vague customer problem and a customer role-play ([Aced](https://www.aced.io/blog/forward-deployed-engineer-interview-the-definitive-2026-guide-fde)). Companies differ, so ask your recruiter for the list of rounds.

## Steps 1 to 4: skills every role tests

### Step 1: find your gaps and start SQL

Take the three assessments before you read anything. A low score is useful here, because it tells you where the time should go.

| Do this | Minutes |
| --- | ---: |
| Take the [Week 2]({{ '/assessments/week-02/' | relative_url }}) (SQL), [Week 9]({{ '/assessments/week-09/' | relative_url }}) (RAG evaluation) and [Week 18]({{ '/assessments/week-18/' | relative_url }}) (agent evaluation) papers without notes. Write down each score. | 60 |
| [Week 2]({{ '/weeks/week-02/#1-grain-comes-before-columns' | relative_url }}), sections 1 to 7: grain, joins, dates, CTEs and window functions. | 50 |
| Take a second [Week 2]({{ '/assessments/week-02/' | relative_url }}) paper. SQL runs in the browser, so there is nothing to install. | 30 |
| Copy the [Prep repository](https://github.com/kogantisasank831-ux/Prep/tree/main/) and install it with the three commands below. | 40 |
| Daily review | 60 |
| *With 6 hours:* set up the PostgreSQL lab in [labs/week-02](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week-02) and do two of the eight medium exercises. | +120 |

**Done when** you have three scores, and you can explain why a join can double a total.

### Step 2: write SQL to time, and write down one project

SQL comes up in early rounds, and a few hours of timed practice makes a visible difference. The project record feeds your CV, your behavioural answers and every “tell me about a time” question.

| Do this | Minutes |
| --- | ---: |
| Write answers to the six SQL questions in [Senior Data Scientist, Batch 10]({{ '/interview-prep/roles/senior-data-scientist/#batch-10--fundamentals-and-hands-on-practice' | relative_url }}), 12 minutes each, then compare. | 80 |
| [Week 24]({{ '/weeks/week-24/#write-evidence-before-narrative' | relative_url }}): read “Write evidence before narrative”, “Attribute impact honestly” and “Prepare three depths”. | 15 |
| Fill in the evidence record for your strongest project, with a source for every number. | 55 |
| Record the two-minute version. Listen once, then record it again. | 30 |
| Daily review | 60 |
| *With 6 hours:* answer the five Python and pandas questions you find hardest from the two role banks, by writing code. Use the [Python sheet]({{ '/interview-prep/cheat-sheets/python/' | relative_url }}) when you get stuck. | +120 |

**Done when** five of the six queries are right, and your CV uses numbers from the evidence record.

### Step 3: RAG, and how to tell that it works

The take-home and design rounds for AI roles often ask for a question-answering system and proof that it works. The proof is the harder part.

| Do this | Minutes |
| --- | ---: |
| [RAG architecture sheet]({{ '/interview-prep/cheat-sheets/rag-architecture-retrieval-generation/' | relative_url }}). It replaces Weeks 5 to 7 for now. | 25 |
| [Week 8 lesson]({{ '/weeks/week-08/' | relative_url }}): reranking, context and citations. | 50 |
| [Week 9 lesson]({{ '/weeks/week-09/' | relative_url }}): find the stage that lost the answer. | 55 |
| Run the [Week 9 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_09). Pick one failed case and explain aloud which stage failed. | 50 |
| Daily review | 60 |
| *With 6 hours:* do exercises 4 and 5 in [Week 9]({{ '/weeks/week-09/#exercises-with-acceptance-criteria' | relative_url }}): compare two context budgets, and review two answers by hand. | +120 |

**Done when** you can say when you would use recall@k, MRR and nDCG, and why an LLM judge needs human labels.

### Step 4: build a Q&A system against the clock

This is the closest exercise on the site to a take-home. It turns the reading from step 3 into something you can show.

| Do this | Minutes |
| --- | ---: |
| [Build a Q&A system and its eval set]({{ '/interview-prep/timed-builds/qa-with-evals/' | relative_url }}), without AI. | 90 |
| Grade it, score yourself, read the solution and answer the follow-ups aloud. | 40 |
| Write a one-page evaluation plan for a system you have worked on: cases, metrics, release gate, and what you would watch after launch. | 50 |
| Daily review | 60 |
| *With 6 hours:* rename your first attempt and build it again with an AI assistant in 45 minutes. Then take a second Week 9 paper and reread the parts you missed. | +120 |

**Done when** you have a grade, and one sentence on what you would do differently.

**Set up once, in step 1.** You need Python 3.13. In a new virtual environment:

```shell
git clone https://github.com/kogantisasank831-ux/Prep.git
cd Prep
python -m pip install -r requirements-dev.txt
```

The labs in this plan need no API key, and most commands finish in seconds. Your time goes on reading the output.

## Steps 5 to 7: data science depth

### Step 5: statistics and A/B tests

Statistics stays a core data science round. It also helps in AI interviews, when you are asked how you know that a change helped real users.

| Do this | Minutes |
| --- | ---: |
| [Probability and statistics sheet]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }}). | 25 |
| [Week 43 lesson]({{ '/weeks/week-43/' | relative_url }}): A/B testing AI features. | 55 |
| In the [Week 43 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_43), run `plans`, `compare` and `replay`, then `run long-context` with and without `--logged`. | 40 |
| Answer these from the [Senior Data Scientist bank]({{ '/interview-prep/roles/senior-data-scientist/#probability-and-inference' | relative_url }}) aloud: SDS-B1-06 to 09, and SDS-B10-10 to 14. | 60 |
| Daily review | 60 |
| *With 6 hours:* [experimentation and causal inference sheet]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }}), then ten questions from [Observational causal inference]({{ '/interview-prep/roles/senior-data-scientist/#observational-causal-inference' | relative_url }}). | +120 |

**Done when** you can explain a confidence interval to a product manager, and why stopping at the first p < 0.05 is wrong.

### Step 6: a churn model from start to finish

Churn is a standard case because it touches everything: framing, leakage, rare outcomes and a decision about money.

| Do this | Minutes |
| --- | ---: |
| {% if week46 %}[Week 46 lesson]({{ '/weeks/week-46/' | relative_url }}): leaks, splits by time, calibration and thresholds.{% else %}[Machine-learning sheet]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}) and [feature engineering sheet]({{ '/interview-prep/cheat-sheets/data-preparation-eda-feature-engineering/' | relative_url }}). The Week 46 lesson on churn will replace them when it is published.{% endif %} | 50 |
| {% if week46 %}In the [Week 46 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_46), run `leaks`, `splits`, `calibration` and `policies`. Before each one, write down what you expect.{% else %}Write a churn plan on paper: the prediction date, the label, ten features, the split and the metric. Mark every feature that could leak the future.{% endif %} | 70 |
| Answer SDS-B1-12 to 16 from the [Senior Data Scientist bank]({{ '/interview-prep/roles/senior-data-scientist/#machine-learning' | relative_url }}) aloud. | 40 |
| Give a two-minute recommendation to a retention manager. Use no model names. | 20 |
| Daily review | 60 |
| *With 6 hours:* [explainability and fairness sheet]({{ '/interview-prep/cheat-sheets/explainability-fairness-uncertainty-model-governance/' | relative_url }}), then five questions from [its section of the bank]({{ '/interview-prep/roles/senior-data-scientist/#explainability-fairness-uncertainty-and-model-governance' | relative_url }}). | +120 |

**Done when** you can name four ways a feature leaks the future, and set a threshold from costs.

### Step 7: forests, boosting and rare fraud

“Random forest or gradient boosting?” is easy to answer badly. Aim for an answer that says what you would measure.

| Do this | Minutes |
| --- | ---: |
| {% if week47 %}[Week 47 lesson]({{ '/weeks/week-47/' | relative_url }}): trees, forests, boosting and imbalance.{% else %}[Rare-event modelling sheet]({{ '/interview-prep/cheat-sheets/anomaly-detection-rare-event-modeling/' | relative_url }}), and the tree sections of the [machine-learning sheet]({{ '/interview-prep/cheat-sheets/machine-learning/' | relative_url }}). The Week 47 lesson on fraud will replace them when it is published.{% endif %} | 50 |
| {% if week47 %}In the [Week 47 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_47), run `split`, `by-hand`, `compare` and `imbalance`, one at a time.{% else %}Work one Gini split and one round of boosting by hand on eight rows you make up.{% endif %} | 60 |
| Answer SDS-B1-11, SDS-B1-17 to 19 and SDS-B10-16 to 19 from the [Senior Data Scientist bank]({{ '/interview-prep/roles/senior-data-scientist/#machine-learning' | relative_url }}) aloud. | 50 |
| Explain to a friend, or a recording, why accuracy is the wrong metric for fraud. | 20 |
| Daily review | 60 |
| *With 6 hours:* [time series sheet]({{ '/interview-prep/cheat-sheets/time-series-forecasting/' | relative_url }}) or [recommendation and ranking sheet]({{ '/interview-prep/cheat-sheets/recommendation-search-ranking/' | relative_url }}), whichever suits the companies you like, with its questions from the bank. | +120 |

**Done when** you can compare the two methods in 90 seconds, including when neither is worth it.

{% if week46 %}The labs for Weeks 46 and 47 need one more install: `python -m pip install -r labs/week_46/requirements.txt`.{% endif %}

## Steps 8 to 10: agents and design

### Step 8: make an agent reliable

If you have run agents on live models, this step gives you the words and numbers for problems you have already met. Start sending a few applications this week.

| Do this | Minutes |
| --- | ---: |
| [Week 34 lesson]({{ '/weeks/week-34/' | relative_url }}): repeated trials, safe retries, durable runs and approvals. | 50 |
| In the [Week 34 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_34), run `trials --model atlas-small`, then `crash` with and without `--no-idempotency`. | 40 |
| Write one page on a real agent failure: what you saw, the cause, the fix and the test that would catch it. With no real one, use the lab's crash. | 50 |
| Answer five questions aloud from [Protocols, reliability, and evaluation]({{ '/interview-prep/roles/agentic-ai-engineer/#protocols-reliability-and-evaluation' | relative_url }}). | 40 |
| Daily review | 60 |
| *With 6 hours:* take the [Week 19]({{ '/assessments/week-19/' | relative_url }}) (safety) and [Week 20]({{ '/assessments/week-20/' | relative_url }}) (failures) papers, and read only the sections behind the questions you missed. | +120 |

**Done when** you can explain pass^k, and how to retry a refund without paying it twice.

### Step 9: debug an agent, then learn the design spine

Debugging code you did not write is a common live round. The second half prepares step 10.

| Do this | Minutes |
| --- | ---: |
| [Fix an agent that loops forever]({{ '/interview-prep/timed-builds/looping-agent/' | relative_url }}), without AI. | 60 |
| Grade it, score yourself, read the solution and answer the follow-ups aloud. | 40 |
| [Week 23 lesson]({{ '/weeks/week-23/' | relative_url }}): the answer spine, the trust path, the capacity sum and the failure table. Leave the six cases for later. | 45 |
| Close the page. Write the spine from memory, then redo the capacity sum with double the traffic. | 35 |
| Daily review | 60 |
| *With 6 hours:* [Build a model gateway]({{ '/interview-prep/timed-builds/model-gateway/' | relative_url }}), with its review. | +120 |

**Done when** you can recite the spine, and you found the loop without guessing.

### Step 10: system design rounds

Say your answers aloud. A design you have only thought about always feels better than it is.

| Do this | Minutes |
| --- | ---: |
| [Week 37]({{ '/weeks/week-37/#what-interviewers-are-scoring' | relative_url }}): what interviewers score, how to run the round, the estimation sheet and one worked design. | 40 |
| Do a 45-minute mock with the [Week 37 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_37): `python -m labs.week_37.demo mock tenant-copilot`. Record it. | 45 |
| Score the recording with the lesson's rubric. Rewrite your weakest part. | 25 |
| Second mock with `soc-triage`, then five minutes on what improved. | 50 |
| Answer the lab's five follow-ups for the second case. | 20 |
| Daily review | 60 |
| *With 6 hours:* a third mock with `claims-intake`, scored, then write its answer file and run the lab's `review` on it. | +120 |

**Done when** your second score beats your first, and you gave at least two numbers you can defend.

## Steps 11 and 12: customers, cases and rehearsal

### Step 11: the customer rounds

Forward deployed engineer interviews add rounds on vague problems and difficult customers. Data science case rounds test much the same skill.

| Do this | Minutes |
| --- | ---: |
| {% if week48 %}[Week 48]({{ '/weeks/week-48/' | relative_url }}): forward deployed engineer interviews. Read for one hour, starting with the vague-problem and customer rounds.{% else %}[Project and behavioural sheet]({{ '/interview-prep/cheat-sheets/project-deep-dive-behavioral-mock-interview/' | relative_url }}) and [architecture mock interview sheet]({{ '/interview-prep/cheat-sheets/end-to-end-ai-architecture-mock-interview/' | relative_url }}). A course week on forward deployed engineer interviews will replace them when it is published.{% endif %} | 60 |
| [Extract fields from a noisy model]({{ '/interview-prep/timed-builds/noisy-extraction/' | relative_url }}), without AI. It is practical coding on messy input. | 45 |
| Grade it, score yourself and read the solution. | 35 |
| Role-play: tell a customer that the launch will slip by two weeks. Then turn “make our support team faster with AI” into a first version you could ship in ten days. | 40 |
| Daily review | 60 |
| *With 6 hours:* [Review and repair an AI-written change]({{ '/interview-prep/timed-builds/review-ai-change/' | relative_url }}) with its review, then 35 minutes on the threat model in [Week 31]({{ '/weeks/week-31/' | relative_url }}). | +120 |

**Done when** you ask questions before you propose anything, and you can say no without losing the customer.

### Step 12: cases, puzzles and a full rehearsal

Put it together for the role you want most. Sit the rounds back to back, because being tired is part of the real thing.

| Do this | Minutes |
| --- | ---: |
| {% if week49 %}[Week 49]({{ '/weeks/week-49/' | relative_url }}): puzzles and data science case studies. Spend one hour on it, solving before you read.{% else %}Solve SDS-B10-11, 12, 15 and 20 from the [Senior Data Scientist bank]({{ '/interview-prep/roles/senior-data-scientist/#batch-10--fundamentals-and-hands-on-practice' | relative_url }}) on paper, then talk through one drop in a product metric. A course week on puzzles and case studies will replace this when it is published.{% endif %} | 60 |
| Rehearsal: an eight-question mock round in the [Interview Room]({{ '/interview-room/' | relative_url }}) for your first-choice role. | 25 |
| Rehearsal: one 45-minute design from Week 37, or one churn-style case for data science. | 45 |
| Rehearsal: your two-minute project story and three behavioural answers. | 20 |
| Write down your three weakest answers and fix them. | 30 |
| Daily review | 60 |
| *With 6 hours:* repeat the rehearsal for your second-choice role. | +120 |

**Done when** you have done a full set of rounds in one sitting and know what to fix.

## What to skip

You can come back to any of these after you have an offer.

| Course weeks | What to do instead |
| --- | --- |
| 1, 3 and 4: Python, LLM foundations, prompting | Skip if you use both at work. Use the [Python]({{ '/interview-prep/cheat-sheets/python/' | relative_url }}) and [transformers]({{ '/interview-prep/cheat-sheets/transformers/' | relative_url }}) sheets when a review question comes back blank. |
| 5 to 7: embeddings, parsing, hybrid search | The RAG sheet in step 3 covers what interviews ask first. Open the lesson if you can't explain a trade-off. |
| 10 to 12: tracing, RAG security, deployment | Read the [RAG evaluation and security sheet]({{ '/interview-prep/cheat-sheets/rag-evaluation-security-production/' | relative_url }}) before a design round. |
| 13 to 17: tools, workflows, LangGraph, memory, multi-agent | Skip if you have built agents. If not, see the next section. |
| 18 to 22: agent evaluation, safety, failures, cost, MCP | Take the assessment first. Read only what you missed. |
| 25 to 30, and 35: training and fine-tuning | Know when <em>not</em> to fine-tune. The [Week 35 beginner lesson]({{ '/weeks/week-35/beginner/' | relative_url }}) is enough. |
| 31 to 33, 36, 38 to 42, 44 and 45 | Read one only when a job advert names it. Use the table below. |

### Add a week when a job advert asks for it

Swap it in for a 6-hour row. Reading the lesson takes about an hour. The full week, with its lab, takes 8 to 11.

| The advert mentions | Read |
| --- | --- |
| Text-to-SQL, analytics agents, semantic layer | [Week 40]({{ '/weeks/week-40/' | relative_url }}) |
| Kubernetes, platform work | [Week 38]({{ '/weeks/week-38/' | relative_url }}) |
| LLMOps, monitoring, release gates | [Week 32]({{ '/weeks/week-32/' | relative_url }}) |
| Latency, cost, high traffic | [Week 33]({{ '/weeks/week-33/' | relative_url }}) and [Week 41]({{ '/weeks/week-41/' | relative_url }}) |
| Security, regulated customers | [Week 31]({{ '/weeks/week-31/' | relative_url }}) |
| MCP, integrations | [Week 22]({{ '/weeks/week-22/' | relative_url }}) |
| Voice, documents, images | [Week 36]({{ '/weeks/week-36/' | relative_url }}) |
| Knowledge graphs, ontologies | [Week 44]({{ '/weeks/week-44/' | relative_url }}) |
| Fine-tuning | [Week 35]({{ '/weeks/week-35/' | relative_url }}) |
| Coding agents, AI coding tools | [Week 42]({{ '/weeks/week-42/' | relative_url }}) and [Week 45]({{ '/weeks/week-45/' | relative_url }}) |

### If agents are new to you

Add two weeks before step 8. Read the beginner versions of [Week 13]({{ '/weeks/week-13/beginner/' | relative_url }}), [Week 14]({{ '/weeks/week-14/beginner/' | relative_url }}) and [Week 15]({{ '/weeks/week-15/beginner/' | relative_url }}), then connect a small agent with two tools to a real model. Break it on purpose, and keep notes on what went wrong. Those notes become your answer in step 8.

## When to start applying

| When | Do this |
| --- | --- |
| Step 2 | Update your CV and profile from the project record |
| Step 8 | Send a few applications a week, starting with companies you would like but don't love |
| Step 10 | Apply to your first choices |
| After each interview | Write down every question within the hour. Study those before anything else |

This is a suggestion, not a rule. If a job you want opens in step 3, apply. Getting to a technical round usually takes some time, and the next section covers the last week.

## If an interview arrives early

Stop the plan and spend that week's hours on the role. Ask the recruiter which rounds to expect and whether AI tools are allowed.

| Role | The 5 hours before the interview |
| --- | --- |
| Data scientist | Six SQL questions from step 2 (80 min), the statistics questions from step 5 (60), the machine learning questions from steps 6 and 7 (60), one case aloud (40), your project story (30), questions for them (30) |
| Agentic AI engineer | [The looping agent build]({{ '/interview-prep/timed-builds/looping-agent/' | relative_url }}) with its review (100 min), one Week 37 mock with scoring (70), reliability and evaluation questions aloud (60), your agent failure story (40), questions for them (30) |
| Forward deployed engineer | [The noisy extraction build]({{ '/interview-prep/timed-builds/noisy-extraction/' | relative_url }}) with its review (80 min), one Week 37 mock (70), two vague problems broken down aloud (60), a customer role-play (30), your project story (30), questions for them (30) |

For a practice conversation, use the mock round in the [Interview Room]({{ '/interview-room/' | relative_url }}) the day before. Then stop early and sleep.

## Check your progress

After steps 4, 8 and 12, answer yes or no.

| After | You should be able to |
| --- | --- |
| Step 4 | Write a window-function query without notes. Tell your project story in two minutes. Name three RAG metrics and what each one misses |
| Step 8 | Plan an A/B test on one page. Spot a leaking feature. Explain how an agent can fail after it has already made a payment |
| Step 12 | Run a 45-minute design without stalling. Break a vague problem into a first version. Name the weakest part of your own project |

If an answer is no, give next week's 6-hour row to it. If two are no, repeat the step before you go on.

<div class="lesson-recap">
<p class="lesson-recap-label">The plan in four lines</p>
<ul>
<li>Do 15 minutes of review on four days, one evening of reading and one weekend session.</li>
<li>Build, write or speak in every step.</li>
<li>Skip what you already do at work, and let an assessment prove it.</li>
<li>Start applying around step 8, before you feel ready.</li>
</ul>
</div>
