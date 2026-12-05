---
layout: week
week: 23
phase: 6
status: approved
version: 1.1.0
last_reviewed: 2026-12-04
estimated_hours: 8
permalink: /weeks/week-23/beginner/
title: "Answer an AI system-design question without getting lost"
description: Use twelve simple questions to turn an open-ended design prompt into a measurable, safe and testable answer, with one fully worked example.
summary: First understand the problem, then choose components, then explain how you know the system works and fails safely.
kicker_primary: Beginner path
kicker_secondary: One repeatable answer map for six interview cases
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-23/
---

## What a system-design question is

In a system-design interview you get a short, vague request such as:

> “Design an assistant that answers employees' questions about our internal
> documents.”

There is no single correct answer. The interviewer is watching **how you
think**: whether you ask about the real problem, whether you can explain your
choices, and whether you remember what happens when things go wrong.

Beginners often panic and list technology: “a vector database, embeddings, a
big model.” Those parts may be fine, but listing them is not a design. A design
explains *why* each part is there and *how you would know it works*.

This week gives you a map with twelve questions. You will walk through one
complete example, learn a few simple calculations, and then practise on five
more cases.

## Before you start

You should know, at a basic level, what these are. Short reminders:

| Word | Plain meaning |
| --- | --- |
| API | A way for one program to ask another program to do something |
| database | Where data is stored so it can be found later |
| model | The AI system that reads text and writes an answer |
| retrieval | Finding the most relevant pieces of text before asking the model |
| token | A small piece of text (often part of a word) that models read and write |
| latency | How long the user waits |

The [production route]({{ '/weeks/week-23/' | relative_url }}) adds capacity
math, trust boundaries, release gates and segmented evaluation.

The [Week 23 assessment]({{ '/assessments/week-23/' | relative_url }}) draws ten
balanced questions.

| Hour | What you do |
| --- | --- |
| 1 | Learn the twelve questions |
| 2 | Read the worked example slowly |
| 3 | Practise the three calculations |
| 4 | Fill in a failure table |
| 5–6 | Answer two more cases aloud |
| 7 | Run the lab reviewer |
| 8 | Have a friend ask follow-up questions |

## Ask twelve questions in order

1. What does the user need?
2. How will success and harm be measured?
3. Which data is needed and who owns it?
4. What are the major services and data flows?
5. Does the system retrieve information or call tools?
6. Which model class fits the task, and why?
7. How will we test quality before launch?
8. How will we deploy and roll back?
9. What should be monitored?
10. Who is allowed to see or do what?
11. How much traffic and cost should we expect?
12. What happens when each dependency fails?

Do not begin with “I will use framework X.” A framework is one implementation
choice, not the requirement.

Notice where the model appears: question 6, halfway down. You cannot pick a
good model until you know what the user needs, what data exists and who may see
it.

## Add four sentences to every section

For each question write:

- **Decision:** what you propose.
- **Evidence:** what measurement would test it.
- **Trade-off:** what the choice improves and gives up.
- **Failure control:** how a problem is detected and contained.

Here is one example for question 5 (retrieval):

- **Decision:** search with both keywords and meaning, then pick the best 8
  passages.
- **Evidence:** on 300 test questions, the right passage appears in the 8 at
  least 90% of the time.
- **Trade-off:** better at finding contract numbers, but slower and one more
  thing to run.
- **Failure control:** if the meaning-search service is down, use keyword
  search only and show a notice.

The lab scores these four fields. It does not know whether the decision is
technically correct; a human must challenge that.

**Check yourself:** Write the four sentences for question 8 (deploy and roll
back). A possible answer: release to 5% of users first; promote only if quality
and error numbers hold for a week; slower to reach everyone; if numbers drop,
switch back to the previous version automatically.

## Ask questions before designing

Spend the first two or three minutes asking. Then say: “I will assume the
following; please correct me.” That sentence is powerful because it shows you
know your numbers are guesses.

For the document assistant, ask:

| Question | Assumed answer |
| --- | --- |
| How many people use it? | 8,000 employees; about 30% on a normal day |
| Which documents? | About 400,000 contracts and policies, some scanned |
| Can everyone see everything? | No. Some contracts are only for certain teams |
| How quickly must changes show up? | New files within 1 hour; removed access within 15 minutes |
| What if it is wrong? | It only gives advice; it never changes a contract |

The third answer is the most important. If some people must not see some
documents, then **permissions** become the hardest part of the design.

## Work the full example

Here is the complete answer to the document assistant, one question at a time.
Read it slowly; this is what “thorough” sounds like.

**1. User need.** Employees want fast answers about procurement rules and
contracts, with a link to the source so they can check. Non-goals: it does not
place orders or edit documents.

**2. Measures.** Leaked restricted documents: zero allowed. The right passage
is found for at least 90% of test questions. At least 95% of citations really
support the sentence they are attached to. Most answers start appearing within
2.5 seconds.

**3. Data.** Documents come from the company's document system, which also
stores who may read each one. Each piece of text keeps its document ID, page
number and version.

**4. Flow.** Documents are read, split into passages and stored in a search
index. When a user asks, the system checks who they are, searches only
passages they may read, and sends those passages and the question to the model.

**5. Retrieval.** Keyword search plus meaning search, combined, then the best
8 passages. Keywords matter because people type contract numbers.

**6. Model.** Start with one capable hosted model. Later, test whether a
smaller, cheaper model is good enough for simple lookups.

**7. Testing.** 300 real questions with known answers, plus special tests where
the only answer is in a document the test user is *not* allowed to read. The
correct response there is “I could not find this.”

**8. Release.** Pilot with the procurement team, then 5% of staff, then
everyone. Keep the old version ready to switch back.

**9. Monitoring.** Watch how often it says “I could not find this”, how often
citations fail, how slow it is, and how much it costs per day.

**10. Permissions.** The user logs in with the company account. The system
filters passages by permission **before** the model sees them. The model is
never trusted to hide things, because a sentence in a prompt cannot enforce
security.

**11. Traffic and cost.** See the calculations below.

**12. Failures.** See the failure table below.

Notice that the database and model appear only after the user and safety need.

## Why permissions are checked twice

Imagine Priya moves from the Finance team to Marketing on Monday. On Tuesday she
should no longer see Finance contracts. But the search index was built last
week and still says “Finance team members may read this.”

This gap is called **permission drift**: the index's copy of permissions is
older than the real permissions.

The fix has two steps:

1. Filter the search by the permissions stored in the index (fast, removes most
   restricted passages).
2. Before building the prompt, check the final 8 passages against the **live**
   permission system (a quick lookup, catches anything that changed recently).

If the live permission system is down, the assistant stops answering from
restricted documents instead of guessing. This is called **failing closed**:
when unsure, choose the safe option, even if it is less helpful.

**Check yourself:** Why not just tell the model “only use documents Priya can
read”? Because the model does not know Priya's real permissions, and text inside
a document could trick it. Security decisions belong in code.

## Learn three small calculations

Interviewers like a few numbers because numbers show you understand scale. You
do not need perfect inputs; you need clear ones.

### 1. How many questions per second?

~~~text
people using it per day   = 8,000 × 0.30   = 2,400
questions per day         = 2,400 × 6      = 14,400
seconds in 8 work hours   = 8 × 3,600      = 28,800
average per second        = 14,400 / 28,800 = 0.5
busiest moments (×3)      = 1.5 questions per second
~~~

The “×3” is a **peak factor**. Traffic is not smooth; mornings and Mondays are
busier.

### 2. How many at the same time?

If each question takes about 4 seconds to answer and 1.5 arrive every second,
then about 1.5 × 4 = **6 questions are in progress at once**. Plan for double
that (12) as safety room. This rule—arrival rate times time spent—is called
Little's law.

### 3. How much does it cost?

Models charge by tokens. Suppose each question sends 6,000 tokens (instructions,
8 passages and the question) and gets back 400 tokens. Using made-up prices of
$1 per million tokens in and $5 per million out:

~~~text
tokens in per day  = 14,400 × 6,000 = 86.4 million → $86.40
tokens out per day = 14,400 × 400   = 5.76 million → $28.80
total              ≈ $115 per day, under one cent per question
~~~

These prices are invented for practice. Real prices change often, so always say
where a number comes from.

**Check yourself:** If you send 5 passages instead of 8, the tokens in drop
from 6,000 to 4,200. What must you check before making that change? That the
right passage is still found often enough with only 5.

## Thinking models cost extra

Some current models can “think” before answering: they write hidden reasoning
steps first. This often helps with hard, multi-step questions, such as comparing
three contracts. It also adds waiting time and many extra output tokens, which
are usually the expensive kind.

A simple rule for an interview: use the normal fast mode for simple lookups,
and switch to the thinking mode only for question types where your tests show
it really improves answers.

## Fill in a failure table

Every outside service can fail. For each one, say what you do and what the user
sees.

| What fails | What the system does | What the user sees |
| --- | --- | --- |
| The model provider is slow or down | Retry once, then use a backup model | An answer, maybe slower |
| The meaning-search index is down | Use keyword search only | A notice that results may be incomplete |
| The live permission check is down | Stop answering from restricted documents | “Search is temporarily limited” |
| A new version gives worse answers | Switch back to the previous version | Usually nothing, if caught early |
| A document cannot be read | Put it in a review queue | That document is not searchable yet |

Notice the difference between rows two and three. When search is weaker, we
**degrade gracefully** (still help, with a warning). When permissions are
uncertain, we **fail closed** (refuse). The right choice depends on which
mistake does more harm.

## Practise five more cases

Each case has one part that is hardest. Name it early in your answer.

| Case | The hardest part | One key idea |
| --- | --- | --- |
| Procurement agent that submits purchase requests | Actions that change things | A manager approves the exact request; if it changes, approval is cancelled |
| Live support copilot | Speed | A late suggestion is useless; show nothing rather than something late |
| Reading scanned invoices and photos | Checking each field | Check that line items add up to the total in code, and send unclear ones to a person |
| A gateway that controls model costs | Money and capacity | Private data must only go to the company's own servers, even when busy |
| A platform that tests agents every day | Fair testing | Compare old and new versions on the same test cases, in a safe sandbox |

The invoice case is **multimodal**: the input is images, not just text. Some
current models can read images directly; older pipelines first convert the
image to text (OCR). Test both on the same labelled invoices instead of
assuming one is better.

## Answer follow-up questions

After your main answer, the interviewer will change something. Practise these:

- “Make it twice as fast.” → First measure where the time goes, then try
  streaming, fewer passages or a faster model for simple questions.
- “Cut the budget in half.” → Use a smaller model where tests say it is good
  enough; send fewer tokens.
- “What if the model provider shuts down this model?” → Keep the test set, so
  you can test a replacement quickly, and keep a backup model ready.
- “How do you know it is not making things up?” → Check citations in code, test
  with unanswerable questions, and admit no method is perfect.

If you do not know, say so and explain how you would find out. Making up a
confident number is worse than an honest gap.

## Run the cases

~~~shell
python -m labs.week_23.demo cases
python -m labs.week_23.demo review --case enterprise-rag
python -m labs.week_23.demo review --case enterprise-rag --incomplete
python -m labs.week_23.demo smoke
~~~

`cases` lists the six practice cases. `review` scores a sample answer on all
twelve questions, with up to 4 points each (48 total). `--incomplete` shows a
weaker answer so you can see which parts lose points.

Choose one case and replace every sample sentence. Say the answer aloud in 20
minutes, then repeat it in 10. Ask a friend to change one constraint and update
the design.

## Common beginner mistakes

- Starting with tools instead of the user.
- Saying “accurate” without a number.
- Trusting the model to keep secrets.
- Forgetting what happens when something breaks.
- Giving numbers without saying they are assumptions.
- Talking for 20 minutes without checking whether the interviewer wants to go
  deeper somewhere.

## Completion checklist

- Use all twelve questions without reading from the page.
- Declare assumptions instead of inventing facts.
- Give one metric for quality, safety, latency and cost.
- Calculate questions per second, concurrent requests and daily cost.
- Explain permission drift and why it fails closed.
- Explain one rejected alternative.
- Name a timeout, stale-data or permission failure.
- State that a structural score is not architecture approval.
