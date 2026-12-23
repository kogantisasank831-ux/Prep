---
layout: week
week: 49
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-23
estimated_hours: 12
permalink: /weeks/week-49/
title: "Data science case studies and interview puzzles"
description: Learn a repeatable way to solve metric-drop, success-metric, launch and discount cases, then estimates, probability questions and logic puzzles. See how often each is reported in interviews, and practise on four invented weeks that each hide one cause.
summary: Some interview rounds give you no dataset and no code editor, only a question such as "orders fell this week, what happened?" This week gives you a method for each kind of question, and spends your time in proportion to how often each kind is reported.
kicker_primary: Data science interviews
kicker_secondary: Case studies, estimates and puzzles
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-49/beginner/
---

## Same drop, different answer

Tokrigo is a fictional app that delivers groceries in four Indian cities. Here are
two of its bad weeks:

- In the first, orders fell by 15.3%.
- In the second, orders fell by 15.6%.

In both weeks, visits were normal. In both, people filled their carts as usual, and
then fewer of them finished paying. A candidate who
has memorised a list of "reasons orders fall" gives the same answer twice.

In the first week, payments on Android were broken, and the company was losing sales
every minute. In the second, nothing was wrong. The app had stopped *recording* some of
its orders. One is an emergency, and the other is a bug in a dashboard.

A case interview tests whether you can tell those two apart, aloud, in 20 minutes,
with a stranger watching. That is a skill, and it can be practised.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>decide how much time to give cases, estimates and puzzles for the roles you want;</li>
<li>investigate a metric that moved, in an order that rules things out quickly;</li>
<li>split a change into parts that add up;</li>
<li>choose a success metric, and say how it could mislead;</li>
<li>work out whether a discount or a mixed test result makes money;</li>
<li>give an estimate with a range, and check it by a second route;</li>
<li>solve the common probability questions with five methods; and</li>
<li>handle a logic puzzle you have never seen, and one you have.</li>
</ul>
</div>

## Before you start

This week assumes averages, percentages and basic probability. A/B testing has its own
week, [Week 43]({{ '/weeks/week-43/' | relative_url }}), and building a model is covered in
[Week 46]({{ '/weeks/week-46/' | relative_url }}) and [Week 47]({{ '/weeks/week-47/' | relative_url }}). Customer cases and
client role-play for forward deployed engineers are in
[Week 48]({{ '/weeks/week-48/' | relative_url }}). If the words here are new, begin with the
[beginner version]({{ '/weeks/week-49/beginner/' | relative_url }}).

The [Week 49 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_49)
needs only Python. The [Week 49 assessment]({{ '/assessments/week-49/' | relative_url }}) has 100 questions,
and the [probability cheat sheet]({{ '/interview-prep/cheat-sheets/probability-statistics/' | relative_url }}) has the
formulas.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | What is asked | your own plan, by role |
| Hours 2–5 | Metric-drop cases | four written diagnoses |
| Hours 6–7 | Success, launch and discount cases | one page for each |
| Hour 8 | Estimates | two routes to one number |
| Hours 9–10 | Probability | ten answers, with the method named |
| Hour 11 | Logic puzzles | the method, not the answers |
| Hour 12 | A mock round | a 45-minute recording |

## How often are these asked?

Interview Query publishes interview guides for each company, and prints a share for
each topic. These are nine of its data scientist guides, including companies that
hire in India:

| Guide | Case study | Probability | Estimation | Brainteasers |
| --- | ---: | ---: | ---: | ---: |
| [Uber](https://www.interviewquery.com/guides/uber-data-scientist) | 23% | – | – | – |
| [American Express](https://www.interviewquery.com/guides/american-express-data-scientist) | 17% | 6% | 8% | 6% |
| [Flipkart](https://www.interviewquery.com/guides/flipkart-data-scientist) | 17% | 7% | – | – |
| [Microsoft](https://www.interviewquery.com/guides/microsoft-data-scientist) | 11% | – | – | – |
| [Amazon](https://www.interviewquery.com/interview-guides/amazon-data-scientist) | 10% | – | – | – |
| [Walmart](https://www.interviewquery.com/interview-guides/walmart-data-scientist) | 8% | 5% | – | – |
| [Tredence](https://www.interviewquery.com/interview-guides/tredence-data-scientist) | – | 8% | 5% | – |
| [Meesho](https://www.interviewquery.com/guides/meesho-data-scientist) | – | 7% | – | – |
| [Fractal Analytics](https://www.interviewquery.com/interview-guides/fractal-analytics-data-scientist) | – | – | – | 5% |

"Case study" adds the site's *Business Case* and *Product Sense & Metrics*. A dash means
that the topic wasn't listed, which is weaker than "never asked". The site doesn't say
how it works out the shares, so trust the pattern more than any one number.

The pattern is clear enough to plan with:

- **Case studies come first.** Six of nine guides list them, at up to 23%. Machine
  learning and SQL usually have larger shares, so don't drop those for this.
- **Probability is small and steady.** Five of nine, at 5% to 8%.
- **Logic puzzles are rare.** Two of nine, at 5% or 6%.

An older count points the same way. StrataScratch sorted 903 real questions in 2021 and
found 7% product, 4% business case and 3% probability. Puzzles didn't get a category.

### In India

Puzzles and estimates do still turn up, and it depends on the employer:

- **American Express.** Several candidates report puzzles and guesstimates. The guide
  names the camel and bananas, a jar-measuring puzzle, and daily flights in Delhi.
- **Analytics consultancies.** Reports for Mu Sigma, Fractal and ZS Associates describe
  guesstimates, mostly for freshers and campus hires.
- **Product companies.** Flipkart's guide lists business cases and coin questions. One
  detailed 2025 account of four Swiggy rounds has probability and a design problem based
  on real products, with no puzzle at all.

### For agentic and forward deployed engineers

Expect almost none. Dataford summarises 4,703 candidate reports for AI engineers and
1,241 for forward deployed engineers, and neither page mentions puzzles. Both do
mention case studies, as one form of the take-home stage. For these roles, read the
case sections here, skip the puzzles, and spend the time on
[Week 48]({{ '/weeks/week-48/' | relative_url }}) and [Week 37]({{ '/weeks/week-37/' | relative_url }}).

Why did puzzles fade? Google's former head of people, Laszlo Bock, said that the
company's own data found no link between solving brainteasers and doing the job well.

> **Ask the recruiter.** "Which rounds have a case or a problem-solving part, and is it
> about the product or about estimation?" It is a normal question, and the answer is
> better than any table.

## One method for every case

Most case answers fail in the first minute, when the candidate starts listing ideas.
Use these five moves for every case below.

1. **Clarify.** Repeat the question in your own words. Ask two or three questions that
   would change your answer.
2. **Aim.** Say what decision this is for. "So we need to decide whether to roll back."
3. **Break down.** Write the number as parts that multiply or add up.
4. **Test.** Take the part that would rule out the most, say what you expect, and ask
   for that number.
5. **Recommend.** Answer the question, give the reason, say how sure you are, and what
   you would check next.

Here is a rough plan for 20 minutes: 3 to clarify and aim, 3 to break down, 10 to test, and 4
to recommend. Watch the clock yourself. Many candidates never reach move 5, and it is the
only move the interviewer will remember.

## Case type 1: a metric moved

> "Orders fell this week. What happened?"

<figure class="lesson-figure">
{% include figures/week-49/diagnose.svg %}
<figcaption><strong>Figure 1.</strong> Ask in this order. Each question is cheaper than the next, and each can end the investigation.</figcaption>
</figure>

The order matters. Before you look for a cause, make sure that there is something to
explain:

1. **Is it real?** Does a second source agree? Payments, deliveries and support tickets
   don't share a bug with your dashboard.
2. **Compared with what?** Last week may be the odd one. Ask for an ordinary week, and
   the same week last year.
3. **Which part moved?** Orders = visits × conversion.
4. **Who moved?** City, platform, new or returning, app version.
5. **At which step?** Visit, cart, checkout, payment.
6. **What changed at that time?** Releases, prices, campaigns, rivals, weather.

Most people begin at 6. They hear "a rival launched on Tuesday" and stop thinking. A
cause has to explain *who* moved and *where*. So find those first.

### Case 1, worked

```shell
python -m labs.week_49.demo case case-1
python -m labs.week_49.demo parts case-1
```

Orders went from 89,807 to 76,045. The ledger agrees, and an ordinary week looks like last week.
So it is real. Now split it. When a total is a product, give each factor its share by
multiplying its change by the *average* of the other:

- from visits: −110 orders
- from conversion: −13,652 orders

The two add up to the full −13,762. People came, and didn't buy. Next, who?

```shell
python -m labs.week_49.demo look case-1 city
python -m labs.week_49.demo look case-1 platform
```

| Group | Change in orders |
| --- | ---: |
| Bengaluru, Mumbai, Pune, Hyderabad | −16%, −15%, −14%, −15% |
| **Android** | **−25%** |
| iOS | +1% |
| Web | −1% |

Every city fell by about the same. **That is a finding.** The rival launched only in
Mumbai, and the rain fell only in Hyderabad, so neither can be the main cause. Android
accounts for all of it. Now, at which step?

```shell
python -m labs.week_49.demo funnel case-1 --platform android
```

| Android step | Last week | This week |
| --- | ---: | ---: |
| Visit to cart | 37.0% | 36.8% |
| Cart to checkout | 69.9% | 69.9% |
| **Checkout to order** | **87.6%** | **66.4%** |

Only now look at the calendar. Android version 7.4 came out on Wednesday.

> "Payments on Android fail far more often since this week, in every city. Version 7.4
> is the likely cause, because iOS and the web didn't change and the problem starts at
> the payment step. I'd compare 7.4 with 7.3 users to confirm it within the hour. If it
> holds, stop the rollout now. Then I'd ask why no alert fired on payment success."

Notice "likely", the check that could prove it wrong, and an action.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Orders fell 15%, by nearly the same share in every city. What does that tell you?</legend>
<label class="lesson-check-option"><input type="radio" name="w49-q1" value="0"><span>Nothing, so try another cut at random</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q1" value="1"><span>All four cities have separate problems</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w49-q1" value="2"><span>Causes that affect only one city can't explain most of the drop</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q1" value="3"><span>The data must be wrong</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> An even fall is evidence. It rules out local causes, such as a rival in one city, and points to something that every city shares.</p>
</details>
</div>

### Case 3 looks the same

```shell
python -m labs.week_49.demo funnel case-3 --platform ios
python -m labs.week_49.demo look case-3 platform
```

This time iOS "falls" by 55%, and again at the last step: 87.6% to 39.5%. It looks like a
worse version of case 1. But the payment ledger has 24,878 iOS orders last week and
24,618 this week. Customers are paying. The orders aren't being logged since the
analytics library was replaced on Thursday.

That is why "is it real?" comes first. It takes one question, and it can save a team
a night of work on an app that is fine.

### Case 4: the wrong comparison

Orders are down 22.6% on last week, in every city. Someone proposes a rescue discount.
Last week was Diwali. Against an ordinary week, orders are down by less than 1%. There is nothing to rescue.

In India, ask about festivals, salary days, cricket finals and the monsoon. Diwali also
moves between October and November, so "same week last year" can mislead you too.

### Case 2: nobody changed, and the average did

Conversion fell from 22.5% to 18.6% after a new home page. The product head wants the old
page back. Look at each kind of customer:

<figure class="lesson-figure">
{% include figures/week-49/mix.svg %}
<figcaption><strong>Figure 2.</strong> Each group converts about as well as last week. The average falls because more of the visitors are new.</figcaption>
</figure>

| | Last week | This week |
| --- | ---: | ---: |
| Returning customers | 26.4% | 26.4% |
| New customers | 6.9% | 6.7% |
| Everyone | **22.5%** | **18.6%** |

A cricket sponsorship brought 2.6 times as many new visitors. New visitors always convert less, so
a bigger share of them pulls the average down. Total orders *rose* by 9.8%.

```shell
python -m labs.week_49.demo parts case-2
```

The lab splits the fall of 3.87 points into two parts:

- **who came** (mix): −3.81 points
- **how they behaved**: −0.06 points

When you hear that an *average* or a *rate* moved, ask about the mix. You will also be
asked about **Simpson's paradox**, the extreme version, in which every group goes one way
and the total goes the other.

There is a catch. If you split case 2 by city or platform, all of the fall appears as
"behaviour", because new customers came everywhere and on every platform. A split only
finds a mix effect along the label you chose.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Average delivery time rose from 24 to 27 minutes. It didn't rise in any city. What is the most likely reason?</legend>
<label class="lesson-check-option"><input type="radio" name="w49-q2" value="0"><span>The clocks are wrong</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w49-q2" value="1"><span>A larger share of orders now comes from slower cities</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q2" value="2"><span>Riders are slower everywhere</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q2" value="3"><span>It is impossible</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> If no city got slower, only the weights can have moved the average. Check each city's share of orders in both weeks.</p>
</details>
</div>

### Tips for metric cases

- **Say what you expect before you ask.** "If it is the release, only Android should
  fall. Can I see platforms?" It shows a plan, and a surprise teaches you something.
- **Start with cuts that rule out the most.** Real or not, then the comparison, then the
  factor.
- **Ask for counts beside percentages.** A 50% fall in a tiny group explains nothing.
- **Watch the shape.** A cliff suggests a release or an outage. A slope suggests
  competition, habits or quality.
- **Give the interviewer's hints weight.** "Are you sure about that number?" is help.
- **If there is no data, make up the branch.** "If Android fell and iOS didn't, I'd do
  this. If both fell, I'd do that."

## Case type 2: how would you measure success?

> "We launched a paid membership with free delivery. How would you tell whether it works?"

Go from the purpose to the number, not from a list of metrics:

1. **Purpose.** What should be different for the customer and the company? Suppose it is
   "households buy most of their groceries from us".
2. **One main metric** that follows from it: *orders per household in 8 weeks*, counted
   over everyone who was offered the membership.
3. **The steps before it,** to explain a result: saw it, joined, first free delivery,
   renewed.
4. **Guardrails,** which must not get worse: profit per household, delivery time,
   cancellations.
5. **How it could fool you.** Say this without being asked.

For this case, number 5 is the heart of the question. "Members order three times as
often as non-members" sounds like success. But people who already ordered often are
the ones who join. Compare *households that were offered it* with households that were
not, chosen at random. [Week 43]({{ '/weeks/week-43/' | relative_url }}) shows how.

Good metrics share four features: they are close to the purpose, they move within the
time you have, everyone can compute them the same way, and they are hard to raise by
doing something bad. Always test the last one. "Time in app" rises when search is
broken. "Chats closed without a person" rises when customers give up.

For **AI features**, the same method applies, and it is a common case for agentic roles.
"Our support bot closes 70% of chats" needs: who decides that a chat is closed, how many
of those customers come back within a week, and a sample read by people.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A support bot's "closed without a person" rate rises from 55% to 70% after an update. What do you ask for first?</legend>
<label class="lesson-check-option"><input type="radio" name="w49-q3" value="0"><span>A larger model</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q3" value="1"><span>The number of chats per hour</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w49-q3" value="2"><span>How many of those customers contacted support again within a few days</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q3" value="3"><span>A bonus for the team</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> A customer who gives up also counts as closed. Repeat contacts separate solved problems from abandoned ones.</p>
</details>
</div>

## Case type 3: should we ship it?

> "The test raised orders per user by 3% and lowered the average basket by 5%. Ship it?"

Changes in factors multiply. Sales per user are orders × basket:

> 1.03 × 0.95 = 0.9785, so sales per user fall by 2.15%.

Doing that sum aloud already puts you ahead. Then ask what the company keeps. Suppose
that a basket is ₹500, the margin is 20%, and each delivery costs ₹40:

- before: 500 × 20% − 40 = ₹60 per order
- after: 475 × 20% − 40 = ₹55 per order
- per user: 1.03 × 55 = 56.65, against 60. **Profit falls by 5.6%.**

The loss more than doubles, because each extra order costs another delivery. So
the recommendation is no. Then say what would change your mind: wide intervals, a gain
limited to new customers who may stay for years, or a cheaper way to deliver small
baskets.

A clear "no, unless" beats "it depends". If the interviewer pushes back, check your
sum. If it holds, keep your answer, and say what evidence would move you.

## Case type 4: a discount, a price, a budget

> "Should we send a ₹100 coupon to customers who left?"

Suppose that you ask, and learn this: 10,000 people, 12% would order with the coupon, 8%
would order anyway, and an order earns ₹90 before the coupon.

```shell
python -m labs.week_49.demo coupon
python -m labs.week_49.demo ship 0.03 -0.05
```

<figure class="lesson-figure">
{% include figures/week-49/coupon.svg %}
<figcaption><strong>Figure 3.</strong> Of 1,200 coupon orders, 800 would have come anyway. They cost ₹100 each and bring nothing new.</figcaption>
</figure>

- The claim in the slide: 1,200 orders × ₹90 = **₹108,000 earned**.
- With coupons: 1,200 × (90 − 100) = −₹12,000.
- Without: 800 × 90 = ₹72,000.
- The difference: **₹84,000 lost**.

That isn't the end. The coupon brought 400 *extra* customers. It breaks even if each
is worth 84,000 / 400 = **₹210** of later margin, or between two and three more orders
at ₹90. So the recommendation becomes a condition: "Yes, if a returning customer
usually orders at least three more times. I'd test it with a random group that gets
nothing, and look after eight weeks."

This is the most useful pattern in business cases. **Compare with doing nothing,** and
count only what is extra.

It carries over to other prompts that candidates report:

- **"Estimate the loan budget for a new lending business."** Customers × share who
  qualify × share who accept × average loan. Then subtract what is repaid during the
  year, since that money can be lent again.
- **"What should we charge for this phone?"** Profit = units × (price − cost). Units fall as
  the price rises, so ask what is known about past price changes, then rivals' prices.
- **"Which model would you build for this?"** Begin with the decision and the cost of each
  mistake, as in [Week 46]({{ '/weeks/week-46/' | relative_url }}).

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A coupon gets 2,000 orders. A random group of the same size without the coupon makes 1,500. How many orders did the coupon cause?</legend>
<label class="lesson-check-option"><input type="radio" name="w49-q4" value="0"><span>2,000</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q4" value="1"><span>1,500</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w49-q4" value="2"><span>500</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q4" value="3"><span>3,500</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Only the difference is extra. The other 1,500 would have come anyway, and each of them still cost you a coupon.</p>
</details>
</div>

## Estimates: "how many flights leave Bengaluru each day?"

Nobody expects the right number. They look at how you break it down, whether your
guesses are sensible, and whether you check yourself.

1. **Pin it down.** Take-offs only, or landings too? Cargo? One airport?
2. **Write the formula first,** in words, before any numbers.
3. **Guess low and high for each part.** Use the value that is as many times above the low
   as it is below the high. For 30 and 50, that is √(30 × 50) ≈ 39.
4. **Round hard.** Use 400 days in a year if it helps, and say so.
5. **Check with a second route** that uses different facts.
6. **Say which guess matters most,** and how you would look it up.

<figure class="lesson-figure">
{% include figures/week-49/estimate.svg %}
<figcaption><strong>Figure 4.</strong> Two routes with different facts give 347 and 379. The published figure works out at 385.</figcaption>
</figure>

**By passengers.** 30 to 50 million passengers a year, 130 to 180 on each flight, and
half of all flights are take-offs:

> 39 million ÷ 365 ÷ 153 ÷ 2 ≈ **347**

**By runway.** 2 runways, 15 to 30 take-offs and landings an hour on each, 16 to 20 busy
hours, and half are take-offs:

> 2 × 21 × 18 ÷ 2 ≈ **379**

The two agree. The airport reported 280,800 take-offs and landings in 2025–26, or 385
take-offs a day. Forgetting "take-offs only" would have doubled the answer. That is a bigger
error than any of the guesses, which is why step 1 comes first.

```shell
python -m labs.week_49.demo estimate flights
```

If your two routes differ by more than about two times, don't average them. Say "one of
these is wrong", and look for the guess you trust least.

Estimates for data roles are often about capacity: riders, servers, or tokens. They use
one more idea, which is worth knowing by name. **Little's law** says that the number of
things in progress = arrivals per hour × hours each one takes.

> 40 stores × 46 orders an hour × 0.42 hours per delivery ≈ 770 riders busy at once.
> If riders are busy 77% of the time, you need about **1,000**.

```shell
python -m labs.week_49.demo estimate riders
```

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Orders arrive at 600 an hour, and each keeps a rider busy for 20 minutes. How many riders are busy at once, on average?</legend>
<label class="lesson-check-option"><input type="radio" name="w49-q5" value="0"><span>30</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w49-q5" value="1"><span>200</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q5" value="2"><span>600</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q5" value="3"><span>12,000</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> 20 minutes is a third of an hour, and 600 × 1/3 = 200. Keep the units the same, and the formula does the rest.</p>
</details>
</div>

## Probability questions: five methods

The stories change, and the methods don't. When you hear a question, name the method
before you calculate.

| If you hear | Try | Example |
| --- | --- | --- |
| "given that you saw…" | count imaginary cases | the odd coin |
| "at least one…" | one minus none | shared birthdays |
| "how many, on average, until…" | states and equations | two heads in a row |
| "you may stop or continue" | value of continuing, first | one optional reroll |
| "two random times or lengths" | draw the square | two friends meeting |

### 1. Count imaginary cases

> One of ten coins has two heads. You pick one, flip it three times, and see three
> heads. What is the chance that it is the odd one?

<figure class="lesson-figure">
{% include figures/week-49/coins.svg %}
<figcaption><strong>Figure 5.</strong> Eighty imaginary tries. Eight odd coins always show three heads. So do nine of the fair ones.</figcaption>
</figure>

Don't start with Bayes' formula. Imagine 80 tries. In 8 you hold the odd coin, and it
always shows three heads. In 72 you hold a fair coin, and an eighth of those, 9, show three
heads as well. So 8 of 17, or **47%**. Choose a number of tries that divides evenly, and
no fractions appear.

Medical tests, spam filters and fraud alerts are the same question.

**The three doors.** You pick a door. The host, *who knows where the prize is*, opens an
empty one. Switch? Your first pick is right one time in three, so switching wins two in
three. The words in italics matter. If the host opened a door by luck and it happened to be
empty, switching wins only half the time. The lab plays both.

### 2. One minus none

> How likely is it that two of 23 people share a birthday?

"At least one pair" is hard to count. "All different" is easy:
365/365 × 364/365 × 363/365 and so on, 23 times, which gives 0.493. So a shared birthday has
probability 0.507.

### 3. States and equations

> How many flips, on average, until two heads in a row?

Write down where you can be, and what one flip does. Let E be the answer from the start, and
A the answer when the last flip was a head:

- E = 1 + ½A + ½E
- A = 1 + ½ × 0 + ½E

The second gives A = 1 + E/2. Put it in the first, and E = **6**.

For *heads then tails*, the answer is 4. Why less? After one head, a wrong flip for
"heads, tails" is another head, and you still have a head to build on. A wrong flip for
"heads, heads" is a tail, and you start again.

Flipkart's guide lists "HHT or HTT". Before you use any algebra, look at the moment two heads
appear in a row. From there, HHT is certain to come first. HHT wins two times in three.

### 4. Value of continuing

> Roll a die. Keep the number, or roll once more and keep the second. What is it worth?

Work backwards. The last roll is worth 3.5 on average, so keep a first roll only if it beats that: 4, 5
or 6. Half the time you keep an average of 5, and half the time you get 3.5. That makes
**4.25**.

### 5. Draw the square

> Two friends arrive at random between 6 and 7, and each waits 15 minutes. Do they meet?

Put one arrival on each side of a square. They miss when the arrivals are more than a
quarter of an hour apart. Those are two triangles, which together make a square with
side ¾. So 1 − (¾)² = **7/16**, or 44%.

### And one trap: "is this coin fair?"

> 8 tails in 10 flips.

A fair coin is at least this lopsided, in one direction or the other, in 112 of 1,024 cases, or **11%**. That
is weak evidence. It *isn't* "an 11% chance that the coin is fair". Then ask how the coin
was chosen. If someone tried 50 coins and showed you the strangest, 8 of 10 is no surprise.

```shell
python -m labs.week_49.demo chance
```

The lab has an exact answer to each question, and plays each game 20,000 times. In an
interview with a code editor, offering to check yourself by simulation is a strength.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A test finds 90% of fraud and wrongly flags 5% of honest payments. 1% of payments are fraud. A payment is flagged. Roughly how likely is it to be fraud?</legend>
<label class="lesson-check-option"><input type="radio" name="w49-q6" value="0"><span>90%</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q6" value="1"><span>50%</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w49-q6" value="2"><span>15%</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q6" value="3"><span>1%</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Imagine 1,000 payments. 10 are fraud, and 9 of them are flagged. 990 are honest, and about 50 are flagged. That makes 9 of 59, or about 15%.</p>
</details>
</div>

## Logic puzzles: an hour, not a week

Few guides report these. Learn six ways in, try each on one classic, and stop.

| Way in | Classic | Answer |
| --- | --- | --- |
| Find the least it could take | 25 horses, 5 lanes, no clock, fastest 3 | 7 races |
| Balance the worst cases | 2 eggs, 100 floors | 14 drops |
| Count the outcomes of one step | 9 balls, one heavy | 2 weighings |
| Work backwards | 3 and 5 litre jugs, measure 4 | 6 steps |
| Find what each step costs | camel, 3,000 bananas, 1,000 km | 533 |
| Solve a tiny version, then grow it | take 1 to 3 stones, last one wins | leave a multiple of 4 |

**The horses.** Every horse has to run, so there are 5 races at least. Race the 5
winners. That makes 6, and you know the fastest. Now cross out everyone who can't be in
the top three:

<figure class="lesson-figure">
{% include figures/week-49/horses.svg %}
<figcaption><strong>Figure 6.</strong> After six races, only five horses can still be second or third. One more race settles it.</figcaption>
</figure>

Why not stop at six? A2 and B1 have never raced each other, and either could be second.

**The eggs.** If the first egg breaks at floor *n*, the second has to try the floors below one at a
time. So each jump of the first egg must be one floor shorter than the last, to
keep the total the same. Start at 14: 14 + 13 + 12 + … + 4 = 99, and one more drop reaches 100. Starting at 13 covers only 91.

**The balls.** One weighing has *three* outcomes: left, right or level. So each one can cut
nine candidates to three. Two weighings settle 9 balls, and 10 need a third.

**The jugs.** To get 4, take 1 away from 5. For that, the small jug needs room for
exactly 1, so it must hold 2. And 2 is what is left when you pour 5 into 3.

**The camel.** With 3,000 bananas and a load of 1,000, moving everything forward by
1 km takes 5 trips, and costs 5 bananas. Below 2,000 it takes 3, and below 1,000 it
takes 1. So carry it all 200 km (1,000 bananas eaten), then 333 km (another 1,000), then
walk the last 467 km with 1,000. That leaves **533**.

```shell
python -m labs.week_49.demo logic
```

Interviewers change the numbers to see whether you memorised the answer. Three eggs need
9 drops. Jugs of 4 and 6 litres can never measure 5, because every amount stays even.
Change the numbers in the lab, and predict before you run it.

### When you have never seen it

1. Repeat the rules, and ask about any you're unsure of.
2. Try a tiny version: 3 floors, 3 balls, 2 stones.
3. Say what the best possible answer could be, and why.
4. Say what you've ruled out. A clear wrong turn scores better than silence.
5. After two minutes with no progress, ask: "I'm stuck on how to use the second egg.
   Would you like me to try a smaller case, or is there a hint?"

### When you have seen it

Say so. "I know this one. Shall I explain why it works, or would you like to change it?"
Pretending to discover an answer is easy to notice, and it costs you more than a puzzle is
worth.

## What interviewers write down

| They look for | Strong | Weak |
| --- | --- | --- |
| Structure | parts that add up, said first | a list of ideas |
| Judgement | the most telling check first | every cut in order |
| Numbers | sums aloud, with units | "it would probably go down" |
| Honesty | "likely, and here is how I'd check" | certain, or no view at all |
| Finish | a decision and a next step | time runs out |

Score yourself from 0 to 2 on each after every practice. A total under 6 usually means
that you ran out of time, so practise with a clock.

### If it goes wrong

- **You made an arithmetic mistake.** "Let me correct that." Then carry on.
- **You realise that your approach is wrong.** Say so, and say what told you.
- **Your mind is blank.** Go back to the formula. "Orders are visits times conversion. I've
  checked visits. So let me look at conversion."
- **They disagree.** Ask what they've seen. Change your answer for evidence, and not for tone.

## Run a mock round

```shell
python -m labs.week_49.demo drill --seed 1
python -m labs.week_49.demo drill --seed 1 --answers
```

Each seed picks one case, one estimate and one probability question. Record yourself.
Then listen for three things: did you ask before answering, did you do the sums aloud, and
did you finish with a recommendation?

With a partner, let them hold the lab. They read out `case case-2`, and run a command only
when you ask for that number.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You have two weeks before a data scientist interview at a product company. How should you split the time for these topics?</legend>
<label class="lesson-check-option"><input type="radio" name="w49-q7" value="0"><span>Mostly logic puzzles, since they are the hardest</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w49-q7" value="1"><span>Mostly cases, some probability, an evening on estimates and puzzles</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q7" value="2"><span>Equal time for each</span></label>
<label class="lesson-check-option"><input type="radio" name="w49-q7" value="3"><span>Only the topics that you already enjoy</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Cases are reported most often, and probability is steady. Keep most of your total time for SQL and machine learning, which usually have larger shares.</p>
</details>
</div>

## Run the lab

```shell
python -m labs.week_49.demo evidence
python -m labs.week_49.demo case case-1
python -m labs.week_49.demo look case-4 city
python -m labs.week_49.demo clues case-2
python -m labs.week_49.demo reveal case-2
python -m labs.week_49.demo smoke
python -m pytest tests/test_week49_cases.py -q
```

Everything runs in a few seconds.

## Know what this lab proves

It proves the sums: the splits add up, the coupon loses ₹84,000, and the exact answers match
20,000 played games. Every number on this page has a test.

It doesn't prove that a method will get you the job. Each lab case has exactly *one* cause,
planted by the author. Real weeks have several small ones, and some drops never get
explained. The interview shares come from one website that doesn't publish its method, and
no interviewer has reviewed this page.

## Common failure modes

- **Naming a cause in the first minute.**
- **Never asking whether the number is real.**
- **Comparing with one odd week.**
- **Explaining a moving average without checking the mix.**
- **Comparing people who chose something with people who didn't.**
- **Counting every coupon order as extra.**
- **Giving an estimate with no range and no second route.**
- **Reading an 11% p-value as an 11% chance of being fair.**
- **Learning 100 puzzles,** and running out of time for SQL.
- **Ending without a recommendation.**

## Interview answers

> **"Our key metric dropped 10% yesterday. What do you do?"**
>
> "First I'd check that it is real, by looking at a source that doesn't share the same
> tracking, such as payments. Then I'd check the comparison: is yesterday normally lower,
> or was the day before unusual? If it's real, I'd write the metric as a product, say
> visits times conversion times basket, and see which part moved. Then I'd split
> that part by platform, city, and new or returning customers, looking for a group that
> explains most of the fall, and check whether the mix of customers changed. Only then
> would I compare the timing with releases and campaigns. I'd tell people early what I
> know, what I don't, and when I'll have more."

> **"How do you approach a problem you've never seen?"**
>
> "I restate it, try a very small version, and ask what the best possible answer could be.
> I say my reasoning aloud, so that you can correct a wrong assumption early. When I get an
> answer, I check it by a second route."

Follow-ups to prepare: what if you can't run an experiment; what if two metrics disagree;
what if the drop is only 1%; how long you would investigate before you stop; and what alert
would have caught it.

## Independent exercises

1. Do case 4 without reading the calendar. Which question gives it away?
2. Add a fifth case with *two* causes. Does your method find both?
3. Split case 2 by platform. Why does the mix effect disappear?
4. Work out the coupon again with 11% ordering anyway. What later value is needed now?
5. Estimate cups of tea sold at Mumbai's stalls in a day by two routes. Are they within two
   times of each other?
6. Find the expected number of flips until *three* heads in a row, by adding one state.
7. Take the last product you used. Write its main metric, two guardrails, and one way to
   raise the metric while harming customers.

## Finish with evidence

Keep these for your portfolio:

- four one-paragraph diagnoses, each with a recommendation;
- one success-metric page for a product you know;
- the coupon sum, with the break-even value;
- an estimate by two routes, checked against a published number;
- a list of the five probability methods, each with your own example; and
- one recorded mock round, with your score.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Cases are reported far more often than puzzles. For agentic and FDE roles, puzzles hardly appear at all.</li>
<li>Clarify, aim, break down, test, recommend. Always reach the last one.</li>
<li>For a metric that moved: is it real, against what, which part, who, which step, and only then why.</li>
<li>An even fall across cities is evidence. It rules out local causes.</li>
<li>A rate can fall while no group gets worse. Check the mix.</li>
<li>Go from purpose to metric, and say how the metric could fool you.</li>
<li>Changes in factors multiply, and discounts must be compared with doing nothing.</li>
<li>Estimate with ranges, and check by a second route.</li>
<li>For probability, name the method first. Counting imaginary cases beats a half-remembered formula.</li>
<li>If you know the puzzle, say so. If you don't, solve a tiny one first.</li>
</ul>
</div>

## Sources and further reading

All read on 2026-12-23, some through stored copies. Interview reports are written by candidates
and by companies that sell preparation, so treat them as indications.

- Interview Query, data scientist guides, linked in the table above.
- StrataScratch, [questions from 80 different companies](https://www.stratascratch.com/blog/data-science-interview-guide-questions-from-80-different-companies) (2021): 903 questions by category.
- Dataford, role pages for [AI engineers](https://dataford.io/roles/ai-engineer) and [forward deployed engineers](https://dataford.io/roles/forward-deployed-engineer).
- AceRound, [guesstimates at Mu Sigma, Fractal and ZS](https://www.aceround.app/blog/mu-sigma-fractal-zs-guesstimate-interview-india/).
- A candidate's [account of four Swiggy rounds](https://leetcode.com/discuss/post/6740564/swiggy-data-scientist-1-interview-by-kus-uba1/) (2025).
- Business Insider, [Google's brainteasers don't predict performance](https://www.businessinsider.in/googles-infamous-brain-teaser-interview-questions-dont-predict-performance/articleshow/49250648.cms).
- ACI Asia-Pacific, [Bengaluru airport in 2025–26](https://www.aci-asiapac.aero/media-centre/news/blr-airport-records-strong-growth-in-fy-2025-26-driven-by-surge-in-international-traffic-and-cargo-momentum): 280,800 take-offs and landings.
- The horses, eggs, jugs, camel and three doors are old puzzles with no single owner. The wording and explanations here are original, and so are Tokrigo and its data.
