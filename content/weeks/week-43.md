---
layout: week
week: 43
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-22
estimated_hours: 10
permalink: /weeks/week-43/
title: "A/B testing AI features: proving a change helped real users"
description: Prove that a new prompt or model helped the people who use it. Write a test plan, split users rather than requests, choose an outcome that thumbs and judges cannot fake, size the test, catch missing data, avoid stopping too early, and decide whether to ship, stop or keep looking.
summary: A prompt can win every offline comparison and still leave users worse off. An A/B test gives half your users the new version and compares what happens to them. It only works if you split users, choose an outcome that matters, collect enough of it, check that nobody went missing, and follow a rule you wrote down before you saw the result.
kicker_primary: A/B testing AI features
kicker_secondary: Proving a change helped real users
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-43/beginner/
---

## The prompt everyone liked

Pennyfield is a fictional bookkeeping app for small businesses. Its help
assistant, AskPennyfield, answers questions such as "Why doesn't my bank
balance match?" The team writes a warmer system prompt. The new answers are
friendlier and longer.

Everything says ship it:

- An LLM judge compares 200 pairs of answers and prefers the new one 67% of
  the time.
- In a live test, the share of votes that are thumbs-up rises by 13 points.

Then someone checks what users did next. In the same live test, the share of
requests that were *resolved*, meaning the person didn't ask again or contact
support within 72 hours, fell by about 2 points. People enjoyed the answers
more and solved fewer problems.

Something similar has happened at a much larger scale. In April 2025, OpenAI
released a GPT-4o update and began withdrawing it four days later because it
flattered users. Its own account says that offline evaluations "generally
looked good" and that A/B tests suggested the people who tried it liked it.
Some expert testers had said that the model felt slightly off. The company
launched on the positive signals and later called that the wrong decision. It
had run an A/B test, but the test wasn't measuring the thing that went wrong.

This week is about getting from "it looks better" to "it helped". You will
plan, run and judge six experiments on AskPennyfield, including one that
looks like a big win because its data is broken.

<figure class="lesson-figure">
{% include figures/week-43/results.svg %}
<figcaption><strong>Figure 1.</strong> The six experiments in this week's lab. The judge and the thumbs disagree with the outcome in several of them. Each bar is a 95% interval.</figcaption>
</figure>

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>say what an A/B test can prove that an offline evaluation cannot;</li>
<li>write a test plan with one main metric, guardrails and a decision rule;</li>
<li>choose what to randomise, and analyse the result at the same level;</li>
<li>work out how many users you need, and what to do when you don't have them;</li>
<li>spot a broken test before you read its result;</li>
<li>explain why checking daily creates false wins, and use an interval that allows it;</li>
<li>decide on a cheaper model with a non-inferiority test; and</li>
<li>write a one-page decision that someone else could check.</li>
</ul>
</div>

## Before you start

You need the idea of an evaluation set and an LLM judge
([Week 9]({{ '/weeks/week-09/' | relative_url }})) and of measuring noise
before trusting a difference
([Week 32]({{ '/weeks/week-32/' | relative_url }})). Those weeks compare two
versions on the *same saved questions*. This week compares them on *different
living people*, which needs different statistics.

The [Week 43 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_43)
simulates the users, so it runs offline with no API key. Because the
population is made up, the lab also knows the true effect of every change, and
you can see how close each test came. If "average" is comfortable but
"standard error" is not, read the
[beginner version]({{ '/weeks/week-43/beginner/' | relative_url }}) first. The
[Week 43 assessment]({{ '/assessments/week-43/' | relative_url }}) draws ten
questions from a bank of 100. For the wider subject, including methods for when
you can't randomise, use the
[experimentation cheat sheet]({{ '/interview-prep/cheat-sheets/experimentation-causal-inference/' | relative_url }}).

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | Where an A/B test fits | one change you would test, and one you wouldn't |
| Hour 2 | The plan | a completed plan for a change you know |
| Hour 3 | What to randomise | your unit, and what could leak between arms |
| Hour 4 | Metrics | one outcome, two guardrails, and how each could mislead |
| Hour 5 | Sample size | a size calculation at two effect sizes |
| Hour 6 | Broken tests | the `long-context` result with and without missing users |
| Hour 7 | Reading a result | an interval explained in two plain sentences |
| Hour 8 | Peeking and many comparisons | the false-alarm table, reproduced |
| Hour 9 | Cheaper models | a margin, with a reason for it |
| Hour 10 | The decision | a one-page decision record |

## What an A/B test adds

An offline evaluation replays saved questions and scores the answers. It is
fast, cheap and safe, because no user sees a bad answer. But it scores the
*answer*. It can't tell you what the person did after reading it.

An **A/B test**, also called an online controlled experiment, gives one random
group of users the current version (the **control**) and another the new one
(the **treatment**) over the same days. Because chance decided who got
which, the groups should be alike in everything else: experience, business
size, time of year. If their outcomes differ by more than chance explains, the
change caused it.

Without a random split you can't say that. If you ship on Monday and
resolution rises, it may be the change, or a quiet week, or a fix to the help
pages.

<figure class="lesson-figure">
{% include figures/week-43/evidence-steps.svg %}
<figcaption><strong>Figure 2.</strong> Each step costs more and exposes more people than the last, so a change has to earn its way along.</figcaption>
</figure>

Use the steps in order:

1. **Offline test.** Drop anything clearly worse, and anything unsafe.
2. **Shadow.** Run the new version on real traffic without showing it. You
   learn about errors, latency and cost, and nothing about users.
3. **Canary.** Show it to about 1% and watch for breakage. This is a safety
   check. It has far too few users to show a benefit.
4. **A/B test.** Split users evenly and measure the outcome.
5. **Ramp.** Release it, and keep a small group on the old version for a few
   weeks to see if the gain lasts.

Not every change needs step 4. Ship a fix for a broken link. Block an unsafe
answer at step 1: rare harms are too rare for an A/B test to see, and you
should not run a test in order to find out whether people get hurt.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your new prompt scores 6 points higher than the old one on 300 saved questions. What does this tell you?</legend>
<label class="lesson-check-option"><input type="radio" name="w43-q1" value="0"><span>Users will resolve 6 points more of their requests.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w43-q1" value="1"><span>The answers score better on those questions; whether users are better off still has to be measured.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q1" value="2"><span>Nothing, because offline tests are unreliable.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q1" value="3"><span>That you can skip the canary step.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The offline score is real evidence about the answers. It says nothing direct about what people do after reading them. That is why a good offline score earns a live test, not a full release.</p>
</details>
</div>

## Write the plan first

Write the plan before any data arrives. If you choose the metric after seeing
the results, you will find one that improved.

| Part | `cite-steps`, from the lab |
| --- | --- |
| Change | Ask one clarifying question when needed, then give numbered steps with a link |
| Why it should work | Clear steps mean fewer people come back or contact support |
| Who is included | Everyone who asks at least one question during the two weeks |
| Unit | The user |
| Main metric | Share of requests resolved within 72 hours |
| Guardrails | No more than 1 extra second and 0.3p extra per request |
| Smallest effect worth having | 2 points |
| Size and length | 16,000 users who join over two weeks, each followed for seven days plus 72 hours |
| Rule | Ship if the 95% interval is above zero and both guardrails hold |

Two parts matter more for AI features than for a button colour.

**Say exactly what changed.** An AI "version" is a bundle: prompt, model
snapshot, temperature, retrieval index, tools. Change one part if you can. If
you change the prompt and model together, you learn about the pair only.
Record the full bundle with every answer.

**Keep both arms fixed.** If you call a model by an alias that the provider can
update, one arm may change halfway through. Use a dated snapshot where one is
offered. Don't edit the prompt mid-test. If you must, start again under a new
experiment name.

## Split users, not requests

You could flip a coin for each request. That gives you more "samples", and it
causes three problems.

<figure class="lesson-figure">
{% include figures/week-43/unit.svg %}
<figcaption><strong>Figure 3.</strong> Splitting by request gives one person two versions. Splitting by user keeps each person's experience whole.</figcaption>
</figure>

- **The experience is broken.** Ada's assistant changes personality halfway
  through a conversation.
- **The arms contaminate each other.** If the old version confuses Ada in
  her first message, her second counts against the new one.
- **Some outcomes belong to a person.** "Came back next week" can't be given
  to one request.

So the usual unit is the user. Move up to the **account** or team when
people share results. At Pennyfield, a bookkeeper and an owner may discuss
the same answer, so a feature inside shared documents should split by business.
Move down to the conversation only if conversations are short, separate, and
don't affect each other. You then give up user-level outcomes.

### Assign with a hash

Assignment has to be random, and the same every time a user returns. Hash the
experiment's name with the user's id:

```python
digest = sha256(f"{experiment}:{user_id}".encode()).digest()
bucket = int.from_bytes(digest[:8], "big") % 10_000
arm = "treatment" if bucket < 5_000 else "control"
```

There is no table to store. The experiment name acts as a **salt**, so the
people who got the new version in the last test are spread evenly across both
arms of this one. Raising the cutoff from 1% to 50% only moves people into
treatment, never out of it.

Use the ids of signed-in users where you can. A cookie changes when someone
switches phone, and then one person is in both arms.

### Leaks that are specific to AI

- **Shared caches.** If saved answers are keyed by question alone, a
  treatment answer gets served to control. Put the version in the cache key.
- **Prompt caching.** A 1% arm keeps fewer prefixes warm than a 99% arm
  ([Week 41]({{ '/weeks/week-41/' | relative_url }})), so it can look slower
  and dearer than it will be at full traffic. Compare cost and latency at an
  even split.
- **Shared rate limits.** If the new version uses twice the tokens, it can slow
  the old one down too.
- **Memory and history.** If the assistant remembers past conversations, users
  carry the effect of their arm with them. Don't swap people over halfway and
  compare.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You split by user. Which cache setup spoils the test?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w43-q2" value="0"><span>A shared answer cache whose key is only the question text.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q2" value="1"><span>A provider prompt cache that both arms use with their own prompts.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q2" value="2"><span>An answer cache whose key includes the prompt and model version.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q2" value="3"><span>No cache at all in either arm.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> With only the question in the key, a control user can receive an answer the treatment produced, so the two arms become more alike and the measured effect shrinks. Provider prompt caches reuse work on an identical prefix and still generate each arm's own answer.</p>
</details>
</div>

## Choose a metric that is hard to fool

AI features come with several scores that are easy to collect and easy to
misread.

| Signal | What it is good for | How it misleads |
| --- | --- | --- |
| Judge score | screening before the test, explaining a result after it | rewards length and tone; never sees what the user did |
| Thumbs up or down | finding bad answers to read | few people vote, and they aren't typical; agreeable answers score well |
| Copied, or asked to regenerate | early hints about usefulness | a copied answer can still be wrong |
| Time in the chat | capacity planning | longer can mean engaged or stuck |
| Resolved within 72 hours | the main metric for a help assistant | someone who gives up looks resolved |
| Kept using the product | the long-term goal | slow, and moved by many other things |

In the lab only 6% of requests get a vote. The warm prompt changed how people
*vote* far more than whether they were *helped*.

The judge has the same weakness. Automatic judges are known to prefer longer
answers. The authors of AlpacaEval, a benchmark that uses an LLM judge, built
a length-controlled version for that reason, and its agreement with human
preferences improved.

Being asked doesn't fix it either. In a 2025 randomised trial by METR, 16
experienced open-source developers took 19% *longer* on tasks where AI tools
were allowed, and afterwards estimated that the tools had made them 20% faster.
METR's own follow-up in February 2026 suggests newer tools may now speed
developers up, and warns that its new data is unreliable, partly because many
developers wouldn't work without AI. The lasting lesson concerns method. How
people felt and what happened were different measurements.

### Pick one main metric

A good main metric is close to the user's goal, moves within the test, and is
counted the same way in both arms. Then:

- Choose **one**. The rest explain or protect.
- Test your proxy. Phone 50 people whose requests counted as resolved, and
  ask. If a third had given up, fix the metric before you test with it.
- Think about how the change could cheat. An assistant that hides the
  "contact support" button raises resolution and helps nobody.

### Add guardrails

A **guardrail** is something that must not get worse than a stated limit, such
as latency, cost, complaints or handovers to a person. Set the limit in the
plan. In the lab, the warm prompt costs 0.7 seconds and 0.1p extra per
request. Both are inside the limits, and the main metric is what stops it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Thumbs-up share rises 13 points and resolution falls 2 points, with a clear interval on both. What do you do?</legend>
<label class="lesson-check-option"><input type="radio" name="w43-q3" value="0"><span>Ship, because thumbs-up moved by much more.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q3" value="1"><span>Combine the two into one score and see if it is positive.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q3" value="2"><span>Ship to the users who voted.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w43-q3" value="3"><span>Don't ship; the plan named resolution as the outcome, and the thumbs result shows that people liked the answers.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> The size of a movement isn't its importance, and the two are on different scales. Voters are a small group who choose themselves. The two results together are useful: people like the tone, so try to keep it in answers that also solve the problem.</p>
</details>
</div>

## How many users?

A test with too few users misses real improvements. Four numbers set the size:

- the **smallest effect worth having**, often called the minimum detectable
  effect or MDE;
- how much users differ, as a **standard deviation** per user;
- the false-alarm rate you accept, usually 5%; and
- the **power**, the chance of detecting an effect of that size if it is
  there, usually 80%.

For two equal arms, a well-known rule of thumb is:

```text
users per arm = 16 x (standard deviation)^2 / (effect)^2
```

AskPennyfield's standard deviation is about 0.42, so a 2-point effect needs
16 × 0.42² / 0.02², or 7,056 users in each arm. The lab's exact calculation
gives 6,923:

```shell
python -m labs.week_43.demo size --effect 0.02
python -m labs.week_43.demo size --effect 0.01
```

The effect is squared, so **halving the effect needs four times the users**. A
1-point effect needs 27,691 per arm. This is why "can we detect half a point?"
is usually a question about the calendar.

### Most users never meet the change

Suppose your new prompt only affects questions about tax, and one user in five
asks one. A 2-point gain for them is 0.4 points across everyone. To detect
0.4 points among everyone, you need about 173,000 users per arm. If you
analyse only the users who asked about tax, you need about 35,000 users
per arm in total, of whom 6,923 asked.

This is **triggered analysis**. It is fair on one condition: whether someone
counts as affected must not depend on their arm. "Asked about tax" is decided
by the user before either prompt runs, so it is safe. "Received an answer with
a tax link" is decided by the version, so it isn't. In that case, record for
both arms what *would* have happened.

### Use what you knew before the test

Some users ask easy questions and some ask hard ones, and that was true
before the test began. **CUPED** is a method that uses each user's history to
remove differences that have nothing to do with your change. The history has
to come from *before* the test, or you may remove part of the effect.

The method's authors reported cutting variance by about half at Bing. In the
lab it removes about 7%, because a quarter of users are new and most ask only
once or twice. A 7% cut in variance is worth 7% more users, for free. Check
your own data before you promise a number.

### When you still don't have enough users

Be honest about it, then pick one:

- test bigger changes, and bundle small ones;
- choose a metric closer to the change, once you have checked that it follows
  the outcome;
- run for longer, for up to a few weeks;
- show both answers side by side and ask which is better, which needs far
  fewer people and measures preference only; or
- decide on offline evidence and judgement, and write down that you did.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A test sized for a 2-point effect needs 7,000 users per arm. Your manager wants to detect 1 point. What do you say?</legend>
<label class="lesson-check-option"><input type="radio" name="w43-q4" value="0"><span>About 3,500 per arm, because the effect is half as big.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q4" value="1"><span>About 14,000 per arm, because the effect is half as big.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w43-q4" value="2"><span>About 28,000 per arm, because the size depends on the square of the effect.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q4" value="3"><span>The same 7,000, if we lower the power to 80%.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Half the effect needs four times the users. The original figure already used 80% power, so there is nothing to gain there. Often the right reply is to ask whether a 1-point gain would change what the team does.</p>
</details>
</div>

## Check the test before you read it

The `long-context` experiment sends the user's whole account history with
every request. Here is its first report:

```shell
python -m labs.week_43.demo run long-context --logged
```

| | Old | New |
| --- | ---: | ---: |
| Users in the data | 7,955 | 7,418 |
| Requests resolved | 61.9% | 69.9% |

It gains eight points, the best result the team has ever had. The first row is
the important one. The plan was an even split, and the new arm is about 600
users short.

<figure class="lesson-figure">
{% include figures/week-43/missing-users.svg %}
<figcaption><strong>Figure 4.</strong> A request that timed out left no record. The hard questions timed out most, so the questions that remained were easier.</figcaption>
</figure>

Long prompts were slow, and slow requests hit a 30-second limit. The logging
only recorded answers that arrived. Failures vanished from the new arm, and so
did 627 whole users.

With every assigned user counted, and each timeout counted as unresolved, the
result is a **loss** of 2.2 points.

```shell
python -m labs.week_43.demo run long-context
```

### Sample ratio mismatch

When the arms aren't the planned sizes, it is called a **sample ratio
mismatch** (SRM). A chi-square test tells you if the gap is too big to be
chance. Here p is 0.000015. Microsoft uses a strict cutoff of p below 0.0005,
to avoid chasing false alarms, and has reported that about 6% of its tests
have a mismatch.

**If the check fails, don't read the result.** Don't reweight the arms to
even them up, either. The missing people are missing for a reason, and that
reason is usually linked to the outcome.

The rule that prevents most of this: **log the assignment when it is made, on
the server, before calling the model.** Then compare everyone who was assigned.
This is called *intention to treat*. A user whose answer never arrived is part
of what your change does.

### Other checks

- **Did the new version really run?** If it falls back to the old model
  during errors, count how often. An arm that was 30% fallback tested
  something else.
- **Did either arm change?** Compare the recorded prompt and model versions
  across the test.
- **Does an A/A test pass?** Give both arms the same version. It should find
  nothing about 95% of the time. If it keeps finding things, your pipeline is
  wrong.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your test planned a 50/50 split. You have 10,120 users in one arm and 9,310 in the other, and the new version is winning. What next?</legend>
<label class="lesson-check-option"><input type="radio" name="w43-q5" value="0"><span>Remove 810 random users from the larger arm and analyse the rest.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w43-q5" value="1"><span>Stop and find out why users are missing before reading any metric.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q5" value="2"><span>Ship, because the smaller arm won in spite of having fewer users.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q5" value="3"><span>Report percentages, because they allow for different sizes.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> With about 19,400 users, a gap of 810 is far outside chance. Trimming the larger arm makes the counts equal and leaves the missing users missing. Percentages have the same problem: they describe only the people who are left.</p>
</details>
</div>

## Read the result

Here is `cite-steps`:

```shell
python -m labs.week_43.demo run cite-steps
```

| | Old | New | Difference | 95% interval |
| --- | ---: | ---: | ---: | --- |
| Resolved, adjusted for history | 61.2% | 63.6% | +2.3 points | +1.1 to +3.6 |
| Seconds per request | 3.01 | 3.20 | +0.19 | +0.16 to +0.22 |
| Pence per request | 0.90 | 0.96 | +0.06 | +0.056 to +0.066 |
| Thumbs-up share | 62.9% | 64.3% | +1.4 points | −2.3 to +5.1 |

The offline judge had no preference: it chose the new answers 97 times out of
200. Had the team used the judge to decide, the best change of the year would
have been dropped.

**Read the interval, not only the p-value.** It gives the range of effects that
fit the data. "Somewhere between 1 and 3.6 points better" is something a
product manager can use. "p = 0.0003" isn't.

**Say what an interval that includes zero means.** `new-greeting` came out at
+0.5 points, from −0.7 to +1.7. That doesn't show that the greeting made no
difference. It shows that any effect is probably smaller than 2 points, which
you had already said was the smallest worth having. Drop it and move on.

<figure class="lesson-figure">
{% include figures/week-43/decision.svg %}
<figcaption><strong>Figure 5.</strong> Apply the rule in the same order every time. Broken data comes first, then harm, then benefit.</figcaption>
</figure>

### Count users, not requests

The plan split users, so the *user* is what varies independently. One person's
eleven requests tend to go the same way: they have the same business, the same
habits and the same muddle. Treating them as eleven separate facts makes you
too sure.

To see how much, the lab replays A/A tests. It takes users for whom nothing
changed, splits them at random 600 times, and counts how often each method
announces a "significant" difference. A sound method does so about 5% of the
time.

| Method | False alarms |
| --- | ---: |
| Standard error from requests | 16.8% |
| Standard error from users | 5.5% |

The fix is to calculate how much each *user* pulls the ratio, and take the
variance over users. This is the **delta method**. Resampling whole users with
the bootstrap gives nearly the same answer. In the lab, see `Ratio.influence`
in `stats.py`, which is only a few lines long.

You can do this replay with your own logs, and it is the best test of an
analysis pipeline there is.

## Two ways to fool yourself

### Stopping when it looks good

A dashboard updates every morning. On day 2, `new-greeting` shows +4.8 points
with p = 0.004. Someone suggests stopping early, as it is obviously working.

<figure class="lesson-figure">
{% include figures/week-43/peeking.svg %}
<figcaption><strong>Figure 6.</strong> The thick bar is the ordinary 95% interval, red when it excludes zero. The thin bar is an interval you may check every day. By day 14 the difference is 0.75 points.</figcaption>
</figure>

The lab knows that the real effect is 0.3 points. Early results are noisy, and
if you look 14 times you give luck 14 chances. On replayed A/A tests:

| Habit | False alarms |
| --- | ---: |
| Look once, at the end | 5.0% |
| Look daily, stop at the first p < 0.05 | 21.7% |
| Look daily with an always-valid interval | 0.5% |

You have three honest choices:

1. **Fix the end date**, and decide only then. You can still watch for
   breakage and stop for harm.
2. **Plan a few interim looks** with stricter limits at each one. This is a
   *group sequential* test. It keeps most of the power, if you know the final
   size in advance.
3. **Use an always-valid method**, which allows any number of looks. Its
   intervals are wider, so you need more users to detect the same effect.

The lab uses the third for its `days` command. `cite-steps` becomes safe to
stop on day 12. `new-greeting` never does.

```shell
python -m labs.week_43.demo days new-greeting
python -m labs.week_43.demo days cite-steps
```

### Looking in enough places

Split an A/A test into 12 customer types, and at least one shows a
"significant" effect in 49% of replays. Metrics do the same. In the lab's A/A
experiment, where both arms run identical code, *cost per request* differs with
p = 0.007. It is luck, and in a real report someone would explain it.

- Name the one or two groups you care about in the plan. For an AI feature,
  include people who write in other languages, and people who use assistive
  technology. An average can hide harm to them.
- Treat every other group difference as an idea for the next test.
- If several results could each trigger a launch, use a stricter cutoff for
  each. The simplest is Bonferroni: 5% divided by the number of comparisons.

### Winners are overstated

Rerun `cite-steps` with 1,000 users per arm. The real gain is 2.6 points, but
only 18% of these small tests detect it. The ones that do report an average
gain of **4.6 points**. A small test can only announce a win when luck has
exaggerated it. This is the **winner's curse**. Expect the gain after launch to
be smaller than the test said, most of all after a small test.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A colleague checks the dashboard daily and wants to stop on day 3 because p = 0.01. The plan was to decide on day 14. What is the best reply?</legend>
<label class="lesson-check-option"><input type="radio" name="w43-q6" value="0"><span>Stop now, because p is below 0.05.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q6" value="1"><span>Stop now, but report a wider interval.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q6" value="2"><span>Restart the test with new users.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w43-q6" value="3"><span>Keep going to day 14, because stopping at the first good day makes a false win several times more likely.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> A cutoff of 5% assumes one look. In the lab, daily checking raised false alarms from 5% to about 22%. If the team really needs to stop early, that has to be designed in, with interim limits or an always-valid interval.</p>
</details>
</div>

## Swapping to a cheaper model

The most common AI experiment isn't trying to improve anything. A smaller
model costs less than half as much, and you want to know if it is *good enough*.

The usual test is the wrong one here. "We found no significant difference"
is easy to achieve: use too few users. What you need to show is that any loss
is **smaller than an amount you agreed to accept**. That amount is the
**margin**, and the test is called **non-inferiority**.

Pennyfield agrees on 2 points before the test. The rule becomes: ship if the
whole 95% interval is above −2.

```shell
python -m labs.week_43.demo run small-model --users 16000
python -m labs.week_43.demo run small-model
```

| Users | Difference | 95% interval | Decision |
| ---: | ---: | --- | --- |
| 16,000 | −0.8 | just past −2.0, to +0.4 | inconclusive |
| 25,000 | −0.8 | −1.8 to +0.2 | ship |

The planned size was 25,000, more than the other tests, because the smaller
model may really be slightly worse. If you expect to lose half a point, you
have only 1.5 points of room.

The new model costs 0.39p per request rather than 0.90p and answers nearly a
second sooner. The interval still allows a loss of up to 1.8 points. Say so
when you report it, because the business is choosing to accept that risk.

**Where does the margin come from?** From the trade, never from the data. If a
lost point of resolution means 300 more support contacts a month, and the
smaller model saves less than those would cost, the margin is too wide. Keep a
record of every swap as well. Four cheap swaps, each "no more than 2 points
worse", can add up to 8.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A test of a cheaper model gives −0.4 points with an interval from −3.1 to +2.3. The margin was 2 points. What can you conclude?</legend>
<label class="lesson-check-option"><input type="radio" name="w43-q7" value="0"><span>The models are equally good, because the interval includes zero.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w43-q7" value="1"><span>Nothing firm yet; a loss bigger than the margin is still possible, so collect more data.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q7" value="2"><span>The cheaper model is worse and should be rejected.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q7" value="3"><span>The cheaper model is acceptable, because −0.4 is smaller than 2.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The question is whether the whole interval is above −2, and it reaches −3.1. The estimate alone isn't enough. Including zero means only that the test was too imprecise to tell.</p>
</details>
</div>

## Decide, then write it down

There are four possible verdicts, and "inconclusive" is one of them. Agree
beforehand what each will lead to.

| Verdict | In the lab | What happens next |
| --- | --- | --- |
| Ship | `cite-steps`, `small-model` | ramp up, and hold back a small group |
| Don't ship | `warm-tone`, `long-context` | read transcripts to learn why |
| Inconclusive | `new-greeting` | drop it, or run a larger test if a small gain is worth it |
| Invalid | `long-context` as first logged | fix the cause and run it again |

A decision record fits on one page:

```text
Experiment:  cite-steps, 1 to 24 March
Change:      prompt v14 to v15. Model, index and tools unchanged.
Checks:      8,007 and 7,993 users, p = 0.91. No version changes.
Result:      resolved +2.3 points (95% interval +1.1 to +3.6)
Guardrails:  +0.19 s (limit 1.0). +0.06p (limit 0.30).
Decision:    ship, as planned. 25%, 50%, then 95%.
Unsure:      effect on non-English questions. Only 4% of the sample.
Follow-up:   5% stay on v14 until 30 April.
```

After an A/B test says *what* happened, transcripts say *why*. Read 50 from
each arm without knowing which is which. In `warm-tone`, you might find that
the extra sentences pushed the actual steps below the first screen.

### Does it last?

People can use a feature more because it is new, and stop later. They can also
do worse at first, while they learn it. A **holdback**, a small group kept on
the old version for a few weeks, shows which. It also catches a change in your
provider's model that happens after launch.

### Is it fair to the people in it?

Users in a test are not test equipment. Don't test a version you believe is
harmful. Don't hold back a safety fix to measure it. Check what your terms,
your customers' contracts and local law allow, and take more care when users
are children, patients or employees. Give someone the power to stop a test,
and tell them so.

## When you can't split users

- **You have to release to everyone at once.** Compare the change in your group
  with the change in a similar group that didn't get it. This is weaker than
  a random split and needs assumptions you should state.
- **Users affect each other.** Split by team, region or time block, and
  analyse by the same unit. You will need more data.
- **You release in waves.** Randomise the order. A well-known study of an AI
  assistant for 5,172 customer-support agents used its staggered release to
  estimate a 15% rise in issues resolved per hour. New agents gained most, and
  the most skilled gained little speed and lost a little quality. An average
  alone would have hidden that.
- **You want to compare many prompts quickly.** A *bandit* sends more traffic
  to whichever version is ahead. It is good for picking one of ten headlines.
  It suits slow outcomes badly, such as a 72-hour one, and gives a less
  trustworthy estimate of the effect.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Which finding from an A/B test most deserves its own follow-up test?</legend>
<label class="lesson-check-option"><input type="radio" name="w43-q8" value="0"><span>The main metric improved, exactly as planned.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q8" value="1"><span>An A/A test found no difference.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w43-q8" value="2"><span>One of 14 unplanned customer groups shows a large improvement.</span></label>
<label class="lesson-check-option"><input type="radio" name="w43-q8" value="3"><span>The arm sizes matched the plan.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> With 14 groups, a striking result somewhere is likely even when nothing changed. It is a reasonable idea and weak evidence, so test it on its own. The planned result already has its answer.</p>
</details>
</div>

## Run the lab

```shell
python -m labs.week_43.demo plans
python -m labs.week_43.demo assign warm-tone u000007
python -m labs.week_43.demo compare
python -m labs.week_43.demo run warm-tone
python -m labs.week_43.demo run long-context --logged
python -m labs.week_43.demo days new-greeting
python -m labs.week_43.demo replay
python -m pytest tests/test_week43_ab_testing.py -q
```

What to look for:

- `compare`: the judge and the outcome disagree on `warm-tone`,
  `long-context` and `cite-steps`.
- `run`: the last line gives the true effect. Is it inside the interval?
- `replay`: every false-alarm figure on this page.

## Know what this lab proves

It proves the mechanics. Assignment is stable, the intervals behave as they
should when replayed, missing users are caught, and the decision rule is
applied in order. All of it is tested.

It doesn't tell you what a warm prompt does to real people. The effects were
chosen to teach, and the judge's scores were typed in. The users are simpler
than yours: each acts alone, their first week is complete before they are
counted, and nothing changes from Monday to Sunday. No model is called.

## Common failure modes

- **Shipping on the judge's opinion.** It scores answers and never meets the
  user.
- **Choosing the metric afterwards.** Something always improved.
- **Splitting by request and claiming user benefits.**
- **Splitting by user and analysing by request.** The false-alarm rate triples.
- **Logging only successful answers.** Failures disappear and the average
  rises.
- **Stopping on the first good day.**
- **Calling "not significant" the same as "no difference".**
- **Editing the prompt in the middle.** The result describes neither version.
- **Testing with 500 users because that's what you have.** You will miss real
  gains and exaggerate the ones you find.

## Interview answer

> **"You've changed the prompt and it looks better. How do you prove it helped
> users?"**
>
> "Looks better" usually means an offline score, so I'd treat that as a pass to
> the next stage. I'd write a short plan: one outcome close to the user's goal,
> such as resolved without coming back in three days, guardrails for latency,
> cost and complaints, and the smallest gain worth shipping. That gives me the
> sample size. I'd split by user with a salted hash, pin the model and prompt
> versions, and log the assignment before the model call so that timeouts
> still count. At the end date I'd check that the arms are the planned size
> before looking at any metric. Then I'd read the interval on the main metric,
> calculated over users, not requests. If it's above zero and the
> guardrails hold, I'd ramp up and hold back a small group. For a cheaper
> model, I'd test instead that the loss is within an agreed margin. And I'd
> read transcripts from both arms, because the numbers tell me what happened
> and not why.

Follow-ups to prepare: why thumbs-up is a poor main metric; what you do about
an uneven split; why you can't stop when p drops below 0.05; how to test with
only 2,000 users a month; how to show that a cheaper model is good enough; and
what to do if the judge and the A/B test disagree.

## Independent exercises

1. Write a plan for a change to a feature you use. Include one way the
   change could improve the metric without helping anyone.
2. Set `lift` for `cite-steps` to 0.01 in `experiments.toml`, then raise
   `--users` until it ships. Compare that number with what `size` predicts.
3. Remove users with more than 20 requests before analysing `warm-tone`. Does
   the interval change? When would removing them be cheating?
4. Add a metric "came back within a week" to the simulator. Give one change
   that improves resolution and harms it.
5. `days warm-tone` is safe to stop on day 10 and not on day 11. Why, and what
   rule should the team follow?
6. Make the simulator leak: give 20% of control users treatment answers, as if
   from a shared cache. What happens to the measured effect?
7. Add a group plan: pick two of the 12 segments in advance and report only
   those, with a corrected cutoff.

## Finish with evidence

Keep these in your portfolio:

- a plan written before its data, with the size calculation;
- the `long-context` story in your own words, with both results;
- the false-alarm table from your own `replay` run;
- a non-inferiority margin and the trade behind it; and
- a one-page decision record, including what you are unsure about.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Offline scores judge answers. An A/B test shows what happened to people.</li>
<li>Write the metric, size and rule before the data. Choose one main outcome and a few guardrails.</li>
<li>Split users with a salted hash, and calculate uncertainty over users.</li>
<li>Thumbs and judges reward pleasant, longer answers. Use them to explain results, not to decide.</li>
<li>Half the effect needs four times the users.</li>
<li>Check the arm sizes first. If people are missing, the result is not worth reading.</li>
<li>Checking daily and stopping at the first good day turned 5% false alarms into 22%.</li>
<li>For a cheaper model, show that the loss is inside an agreed margin. "No significant difference" shows nothing by itself.</li>
<li>Small tests exaggerate their wins, so ramp up and keep a holdback.</li>
</ul>
</div>

## Sources and further reading

All read on 2026-12-22.

- OpenAI, [Expanding on what we missed with sycophancy](https://openai.com/index/expanding-on-sycophancy/) (2025).
- Kohavi, Deng and Vermeer, [A/B Testing Intuition Busters](https://airbnb.tech/wp-content/uploads/sites/19/2025/10/ABTestingIntuitionBusters.pdf) (KDD 2022): the sample-size rule, the winner's curse, and success rates at several companies.
- Microsoft Research, [Diagnosing sample ratio mismatch in A/B testing](https://www.microsoft.com/en-us/research/articles/diagnosing-sample-ratio-mismatch-in-a-b-testing/).
- Deng, Knoblich and Lu, [Applying the Delta Method in Metric Analytics](https://arxiv.org/abs/1803.06336v2) (KDD 2018).
- Deng, Xu, Kohavi and Walker, [Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data](https://exp-platform.com/cuped/) (CUPED, WSDM 2013).
- Johari, Pekelis and Walsh, [Always Valid Inference](https://arxiv.org/abs/1512.04922), and Spotify's [comparison of sequential testing methods](https://engineering.atspotify.com/2023/3/choosing-sequential-testing-framework-comparisons-and-discussions) (2023).
- Dubois and others, [Length-Controlled AlpacaEval](https://arxiv.org/abs/2404.04475) (2024).
- Becker, Rush, Barnes and Rein, [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/abs/2507.09089) (2025), and METR's [February 2026 update](https://metr.org/blog/2026-02-24-uplift-update/).
- Brynjolfsson, Li and Raymond, [Generative AI at Work](https://arxiv.org/abs/2304.11771) (Quarterly Journal of Economics, 2025).
- Practice at companies: Intercom's Fin team, [Why not just ship it?](https://ideas.fin.ai/p/why-not-just-ship-it), and vendor guides from [LaunchDarkly](https://launchdarkly.com/docs/guides/experimentation/shipping-llm-changes) and [GrowthBook](https://growthbook.io/blog/how-to-a-b-test-ai-a-practical-guide). Both vendors sell experimentation tools.
- Pennyfield, its users, its experiments and all their results are original and fictional.
