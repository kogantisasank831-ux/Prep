---
layout: week
week: 40
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-22
estimated_hours: 10
permalink: /weeks/week-40/
title: "Text-to-SQL agents: ERDs, join paths and the semantic layer"
description: Build an agent that answers questions from a database by writing SQL. Give it an entity relationship diagram so it joins tables correctly, column notes so it reads codes correctly, a grain check so totals are not doubled, a semantic layer for agreed metrics, and a guard so model-written SQL cannot do harm. Measure what each one fixes.
summary: A model can write SQL that runs and still be wrong. It joins through the wrong table, misreads a status code or counts the same payment twice, and nothing raises an error. An ERD tells the agent how tables connect and which joins repeat rows. Column notes tell it what values mean. A semantic layer fixes the definition of each metric. A guard limits what any query can touch.
kicker_primary: Text-to-SQL agents
kicker_secondary: ERDs, join paths and the semantic layer
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-40/beginner/
---

## The SQL ran, and the answer was wrong

Fernhill Bikes, a fictional bike-hire company, has six stores and one
database. Its managers ask an assistant called AskFernhill questions in
plain English, and it writes the SQL. The first version gives the model
the table and column names and nothing else. One morning a manager asks:

> How many bookings did each pickup store take?

The answer comes back in a second. Harbour took 158, Castle Hill 137, and
the six numbers add up to 600, which is exactly how many bookings exist.
Nobody questions it. The right answer is Harbour 174 and Castle Hill 149.

The model needed to get from `rentals` to `stores`. The `rentals` table has
no `store_id` column, but it does have `staff_id`, and `staff` has a
`store_id`. So it joined through staff and counted each booking at the
*staff member's* own store. People cover shifts at other stores, so the
numbers are close, add up, and are wrong.

That is the difficulty of text-to-SQL. Broken SQL is the easy case,
because the database tells you. The dangerous case is SQL that runs and
answers a slightly different question. This week you build the pieces that
prevent it, and measure what each one is worth.

<figure class="lesson-figure">
{% include figures/week-40/context-ladder.svg %}
<figcaption><strong>Figure 1.</strong> Each layer of context fixes a different kind of mistake. The counts are from this week's lab, where all four versions read the same 29 questions.</figcaption>
</figure>

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>read an ERD, and explain how an agent uses it to choose joins;</li>
<li>build one from a live database, including links nobody declared;</li>
<li>find the join path between two tables, and spot when there is more than one;</li>
<li>use cardinality to predict double counting before running a query;</li>
<li>explain what a semantic layer adds to an ERD, and when to use each;</li>
<li>run model-written SQL so that it cannot change data or show a user rows they may not see; and</li>
<li>score a text-to-SQL agent by its results, and know what the public benchmarks do and do not tell you.</li>
</ul>
</div>

## Before you start

You should be comfortable with SQL joins, grouping and grain
([Week 2]({{ '/weeks/week-02/' | relative_url }})) and with tool calling
([Week 13]({{ '/weeks/week-13/' | relative_url }})). Week 13 gave the agent
a few fixed queries with parameters. That is still the safest design when
you know the questions in advance. This week is for when you don't.

The [Week 40 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_40)
answers 29 tuning questions and 10 held-out ones in five ways. It runs
offline: a small rule-based writer stands in for the model, so every
pipeline reads each question the same way and only its context differs. You
can also print the prompt, give it to any model you like, and have the lab
score the SQL that comes back. If *join* or *primary key* are new words,
read the [beginner version]({{ '/weeks/week-40/beginner/' | relative_url }})
first. The [Week 40 assessment]({{ '/assessments/week-40/' | relative_url }})
draws ten questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | How valid SQL goes wrong | your own example of a query that runs and misleads |
| Hour 2 | Reading an ERD | a Mermaid ERD of a database you know |
| Hour 3 | Extracting one, and undeclared links | the candidate list, with your accept or reject decisions |
| Hour 4 | Join paths and roles | two paths between the same tables, and what each one means |
| Hour 5 | Grain and fan-out | a doubled total and the corrected query |
| Hour 6 | Column notes and values | notes for five columns that would mislead a newcomer |
| Hour 7 | The semantic layer | three metric definitions, each with an owner |
| Hour 8 | The guard | the hostile-SQL results, and the bypass explained |
| Hour 9 | Evaluation | the tuning and held-out tables side by side |
| Hour 10 | A real model | its score at two context levels |

## What the agent has to get right

A question such as "Show revenue by region for May" hides five decisions.
Each one can go wrong without an error.

| Decision | Example of getting it wrong | What fixes it |
| --- | --- | --- |
| Which tables | misses `rentals`, which sits between payments and stores | ERD |
| How to join them | goes through staff instead of the pickup store | ERD, with named roles |
| What values mean | adds refunds to revenue instead of subtracting them | column notes |
| What one row stands for | counts a payment once per bike on the booking | ERD cardinality |
| What the business means | "revenue" before or after refunds? | semantic layer |

A larger model helps with some of these. It writes better SQL, and it
guesses conventional schemas well. It cannot know that status `X` means
cancelled in *your* database, or that finance subtracts refunds. That
information has to be supplied.

## The ERD: a map of your tables

An **entity relationship diagram** (ERD) shows three things: the tables
(entities), their columns with the key columns marked, and the
relationships between tables. People draw it as boxes and lines. This is
the ERD for Fernhill Bikes.

<figure class="lesson-figure">
{% include figures/week-40/erd.svg %}
<figcaption><strong>Figure 2.</strong> The Fernhill ERD. A crow's foot marks the "many" end of a line and a bar marks the "one" end. Two lines join rentals to stores because each booking has a pickup store and a return store.</figcaption>
</figure>

### Read one line at a time

Each line is a **foreign key**: a column in one table that holds the key of
a row in another. `payments.rental_id` holds the `rental_id` of the
booking it paid for. The ends of the line show **cardinality**, meaning how
many rows can match.

<figure class="lesson-figure">
{% include figures/week-40/crows-foot.svg %}
<figcaption><strong>Figure 3.</strong> One booking can have many payments, and each payment belongs to one booking. The direction you travel decides whether rows can repeat.</figcaption>
</figure>

Three details matter to an agent:

- **A table between two others.** `rental_bikes` exists because a booking
  can include several bikes and a bike appears on many bookings. This is a
  many-to-many relationship, and the table in the middle is called a
  *bridge* or *junction* table. An agent that skips it cannot join the two.
- **The same table in two roles.** `rentals` points at `stores` twice. The
  line has to carry the column name, because "rentals joins to stores"
  is not enough information.
- **A table that points at itself.** `staff.manager_id` holds another
  `staff_id`. Queries on it need the table twice, under two aliases.

### The agent reads text, not a picture

You don't need to send the model an image. A text version is shorter,
exact, and easy to test. Three forms are common:

```text
CREATE TABLE payments (                      -- 1. DDL with foreign keys
  payment_id INTEGER PRIMARY KEY,
  rental_id INTEGER NOT NULL REFERENCES rentals(rental_id), ...

rentals ||..o{ payments : "rental_id"        -- 2. Mermaid ERD

payments.rental_id -> rentals.rental_id      -- 3. a plain list of links
```

The lab uses the third form with column notes beside each column. DDL works
well too, and models have seen a great deal of it. What matters is that the
links are present. A list of `CREATE TABLE` statements exported without
foreign keys looks complete and leaves out the part the agent needs most.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>An agent knows every table and column name but has no relationships. Why might "bookings by store" come back wrong with no error?</legend>
<label class="lesson-check-option"><input type="radio" name="w40-q1" value="0"><span>The database rejects joins on columns that have no foreign key.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q1" value="1"><span>The model cannot write a GROUP BY without an ERD.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w40-q1" value="2"><span>It joins on whichever columns share a name, such as going through staff, and that query is valid SQL with a different meaning.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q1" value="3"><span>SQLite returns rows in a random order.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Databases let you join on any columns you like. Foreign keys are information about meaning, not a requirement for joining. Without them the model picks a plausible route, and a plausible route through the wrong table still returns tidy numbers.</p>
</details>
</div>

## Build the ERD from the database

Nobody should maintain this by hand. Databases can describe themselves. In
SQLite, `PRAGMA foreign_key_list` returns the declared links; in
PostgreSQL, the same facts are in `information_schema` and `pg_constraint`.
Run it as a scheduled job with a trusted account, store the result, and
give the agent the stored copy. It should not explore the live catalogue
on every question.

```shell
python -m labs.week_40.demo erd
```

### The links nobody declared

Real databases rarely declare everything. Warehouses often treat foreign
keys as optional information that is not enforced, and tables imported from
older systems arrive with no links at all. Fernhill's workshop log is one of
these. Each row has an `asset_tag` such as `FH-8493-18`, and no foreign key.
Ask for service cost by bike category using only the declared ERD, and
there is no path from `svc_log` to anything.

You can look for the missing link in the data. For each column, check
whether all its values appear in some unique column elsewhere. The lab
finds nine candidates that match perfectly:

| Candidate link | Values found | Real? |
| --- | ---: | --- |
| `svc_log.asset_tag` to `bikes.frame_no` | 100% | yes |
| `rental_bikes.days` to `stores.store_id` | 100% | no |
| `rental_bikes.days` to `staff.staff_id` | 100% | no |
| six more from `rental_bikes.days` | 100% | no |

Hire lengths run from 1 to 5 days, and there are stores numbered 1 to 6, so
every hire length "matches" a store. **Overlap alone proves nothing for
small numbers.** The lab also requires the names to be related (`tag`,
`frame`, `serial`), which leaves one candidate. Then a person confirms it.
An inferred link that nobody has reviewed is a guess with a tidy format, so
label it as inferred until someone has.

Query logs are another good source. If analysts have joined two columns
in hundreds of saved queries, that is strong evidence, and it also shows
which of two possible paths people normally mean.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Every value in <code>orders.priority</code> (1, 2 or 3) also exists in <code>warehouses.warehouse_id</code>. What should your ERD job do?</legend>
<label class="lesson-check-option"><input type="radio" name="w40-q2" value="0"><span>Add the relationship, because the values match completely.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w40-q2" value="1"><span>Treat it as weak evidence, look for a name match or real queries that use the join, and ask a person before adding it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q2" value="2"><span>Add a foreign key constraint to the database so that the link is enforced.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q2" value="3"><span>Ignore undeclared links completely, because they are never reliable.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Small integers match almost any key. Complete overlap is necessary for a real link but far from sufficient. Ignoring undeclared links goes too far the other way: the workshop log is unusable without one.</p>
</details>
</div>

## Join paths: the ERD as a graph

Tables are nodes, links are edges. "Revenue by region" needs a route from
`payments` to `stores`, and a breadth-first search finds it:

```text
payments.rental_id -> rentals.rental_id
rentals.out_store  -> stores.store_id
```

This is what "the agent maps the tables together" means. It might be done
by the model reading the link list, or by ordinary code that computes the
path and hands it over. Code is better when you have it: it never invents a
link, and you can test it.

### Bring back the tables in the middle

With hundreds of tables you can't put the whole schema in every prompt, so
you first pick the relevant ones. This step is called **schema linking**.
Picking by meaning finds the two ends of the join, `payments` and `stores`,
and misses `rentals`, because nothing in "revenue by region" mentions
bookings. The model then sees two tables with no link between them and
invents one.

The fix is to add every table on the path between the ones you picked. For
"Show bookings and revenue for each region", the lab's linked prompt has
three tables rather than nine and is a little over half the length.

Whether you need linking at all depends on size. One 2024 paper, titled *The
Death of Schema Linking?*, found that strong models did well when given the
whole schema, as long as it fitted in the context window, because dropping a
table the question needed did more harm than leaving extra ones in. So
send everything while it fits. When it doesn't, tune linking for recall:
an extra table costs a few tokens, and a missing one costs the answer.

### When there is more than one path

`rentals` reaches `stores` in several ways, and each one means something
different.

<figure class="lesson-figure">
{% include figures/week-40/join-paths.svg %}
<figcaption><strong>Figure 4.</strong> All three routes are valid SQL. They answer "where was it picked up", "where was it returned" and "where does the person who served the customer normally work".</figcaption>
</figure>

An ERD shows that a choice exists. It can't make the choice. Handle it in
this order:

1. **Use the words in the question.** "Return store" picks `in_store`.
2. **Use an agreed default**, written down where people can see it. At
   Fernhill, "store" means pickup store unless someone says otherwise.
3. **Say which one you used**, or ask when there is no default.

### The shortest path is not always the right one

Ask the lab for paths from `payments` to `models`, and it finds three, each
four joins long:

```shell
python -m labs.week_40.demo paths payments models
```

One goes through the bikes on the booking. The other two go through the
store: from the payment, to the booking, to its store, to *every bike that
store owns*. Those two match each payment with bikes that had nothing to
do with it. The lab's notes pipeline takes one of them and reports about
£1.1 million of revenue, when the whole company took £95,351.70. Path length
is a useful first filter, and the direction of each step is the real test.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your table picker chooses <code>payments</code> and <code>stores</code> for "revenue by region". They have no direct link. What should happen next?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w40-q3" value="0"><span>Add the tables on the ERD path between them, here <code>rentals</code>, before writing the SQL.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q3" value="1"><span>Let the model join payments to stores on the closest matching column name.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q3" value="2"><span>Tell the user the question cannot be answered.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q3" value="3"><span>Send only <code>payments</code>, because revenue is stored there.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> Pickers match on meaning, and bridge tables rarely appear in the question. Computing the path and adding its tables fixes this with ordinary code. Letting the model choose a column is how the staff join happened.</p>
</details>
</div>

## Grain: the second job of the ERD

Most explanations of ERDs stop at join paths. Cardinality is just as
valuable, because it predicts double counting.

Consider a booking with two payments (a £30 deposit and a £70 balance) and
three bikes. Someone asks for revenue and bikes hired. The obvious query
joins `payments`, `rentals` and `rental_bikes`, then adds everything up.

<figure class="lesson-figure">
{% include figures/week-40/fan-out.svg %}
<figcaption><strong>Figure 5.</strong> Two payments and three bikes make six joined rows. Payments are counted three times each and bikes twice each.</figcaption>
</figure>

This is **fan-out**: a join repeats rows, and the totals grow. Here is what
it does to Harbour in the lab:

| Harbour | Flat join | Correct |
| --- | ---: | ---: |
| Revenue | £73,928.90 | £30,729.20 |
| Bikes hired | 382 | 284 |

Every join in that query follows a real line on the ERD. The model knew the
right path and the right codes, and was still wrong by more than double.

### The rule

Pick the table your measure lives in, then walk to every other table in the
query. Walking from many to one is safe, because each row finds one match.
Walking from one to many can repeat rows. **If any step goes from one to
many, do not add up that measure over the joined rows.**

You can check this from the ERD before running anything. When a check
fails, total each measure on its own and then join the totals:

```sql
WITH revenue AS (
  SELECT r.out_store, SUM(...) AS revenue
  FROM payments p JOIN rentals r ON r.rental_id = p.rental_id
  GROUP BY r.out_store
), hired AS (
  SELECT r.out_store, COUNT(*) AS bikes
  FROM rental_bikes rb JOIN rentals r ON r.rental_id = rb.rental_id
  WHERE r.status <> 'X'
  GROUP BY r.out_store
)
SELECT s.name, revenue.revenue, hired.bikes
FROM stores s
LEFT JOIN revenue ON revenue.out_store = s.store_id
LEFT JOIN hired ON hired.out_store = s.store_id;
```

`SUM(DISTINCT amount)` is not a fix. It removes repeats by *value*, so two
different payments of £70 become one.

### Some questions have no safe answer

"Show revenue by bike category" looks reasonable. But a payment covers a
whole booking, and one booking can include a city bike and a cargo bike.
The database does not say how much of the payment was for each. No query can recover that.
You would need a rule for sharing it out, and that is a decision for the
business.

The right reply explains the problem and offers what does exist: "Payments
aren't recorded per bike. I can show the *hire value* by category, which is
the agreed price of each bike." In the lab, three pipelines answer this
question with confident nonsense, and two decline it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You join <code>orders</code> to <code>order_items</code> (many items per order) and compute <code>SUM(orders.shipping_fee)</code>. What happens, and what is the fix?</legend>
<label class="lesson-check-option"><input type="radio" name="w40-q4" value="0"><span>Nothing goes wrong, because shipping_fee is on the orders table.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q4" value="1"><span>Orders with no items are counted twice; use a LEFT JOIN.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q4" value="2"><span>The query fails, because shipping_fee is not in the GROUP BY.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w40-q4" value="3"><span>Each fee is counted once per item; total the fees from <code>orders</code> on its own, then join that total to anything you need from the items.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> The walk from orders to order_items goes from one to many, so each order row repeats once for every item. Totalling at the grain of the measure and then joining keeps each fee counted once. SUM(DISTINCT ...) would merge different orders that share the same fee.</p>
</details>
</div>

## Column notes: what the schema cannot say

With correct joins, the ERD pipeline gets all seven join questions right
and all six *meaning* questions wrong. Three examples:

| Question | What it wrote | Result | Correct |
| --- | --- | ---: | ---: |
| Revenue in May 2026 | `SUM(amount_cents)` | £18,867.50 | £14,700.50 |
| Cancellation rate by month | `status = 'cancelled'` | 0% every month | 7% to 15% |
| Hire value of e-bikes | `category = 'e-bike'` | empty | £52,260.00 |

Refunds are stored as positive amounts with `kind = 'refund'`. Cancelled is
stored as `X`. The category is `ebike`, with no hyphen. Each query is
sensible given what the writer could see.

A short note beside each confusing column fixes all six. Good notes cover:

- **codes**, such as `B booked, O out now, R returned, X cancelled`;
- **units and signs**, such as "in cents, always positive, refunds have kind = 'refund'";
- **which column to prefer** when two look alike;
- **how values are spelled**, with a few real examples; and
- **known problems**, such as "empty before March 2025".

For columns with many values, such as product or customer names, don't list
them. Give the agent a lookup tool that searches the column's stored values,
and have it check a filter value before using it. An empty result or a
rate of exactly zero should also make it look again.

Notes are the cheapest improvement on this page. An analyst can write
useful ones for fifty columns in an afternoon. Keep them in version control,
next to the schema they describe.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Asked for the cancellation rate, the agent reports exactly 0% for every month. The joins are right and the SQL ran. What is the most likely cause?</legend>
<label class="lesson-check-option"><input type="radio" name="w40-q5" value="0"><span>The model needs a higher temperature.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w40-q5" value="1"><span>It filtered on a value that is never stored, such as 'cancelled' instead of the code 'X'.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q5" value="2"><span>There is fan-out between rentals and payments.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q5" value="3"><span>The guard removed the cancelled rows.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Comparing a column with a value it never contains is valid SQL and matches nothing. A note listing the codes prevents it, and a value lookup before filtering catches it. A suspiciously round result such as 0% or 100% is worth an automatic second look.</p>
</details>
</div>

## The semantic layer: agree on the answer first

The ERD says how tables connect. It doesn't say what "revenue" means. At
Fernhill, finance subtracts refunds and marketing doesn't. If the agent
decides each time, two people will get two numbers in the same meeting.

A **semantic layer** stores that decision. It defines each *metric* (what to
total, and how) and each *dimension* (what you can group or filter by), and
a compiler turns a request into SQL:

```toml
[metrics.net_revenue]
description = "Money taken minus refunds, by payment date, in pounds"
owner = "finance"
table = "payments"
time  = "paid_at"
expr  = "SUM(CASE payments.kind WHEN 'refund' THEN ... END) / 100.0"

[dimensions]
store = { column = "stores.name", via = ["rentals.out_store", ...] }
```

Now the model has a much smaller job. It picks `net_revenue` by `store`,
and never writes a join. The compiler picks the path, using `via` to settle
the pickup-or-return question, and totals each metric separately.

### How it relates to the ERD

They are layers of the same thing, and people often mix up the words:

| | ERD | Semantic layer |
| --- | --- | --- |
| Describes | tables, keys and links | metrics, dimensions and their definitions |
| Comes from | the database, plus review | people agreeing |
| Answers | "how do I get from A to B?" | "what do we mean by revenue?" |
| Covers | any question the data can answer | only what has been defined |
| Who writes the SQL | the model | a compiler |

A semantic layer contains a reviewed ERD. In dbt's MetricFlow you
declare *entities* with types such as primary and foreign, and it works out
the joins from them. It refuses pairings that would fan out, such as primary
to foreign. Snowflake's semantic views declare *relationships* between
tables and infer many-to-one or one-to-one from the keys. Snowflake also
lets you store *verified queries*: a question paired with SQL that a person
has approved, which the agent reuses when a similar question arrives.

### What it costs

Someone has to write the definitions and keep them right, and the layer
answers nothing outside them. In the lab, it gets every covered question
right and declines the four it has no metric for.

In April 2026, dbt Labs published a comparison on an insurance dataset, with
11 questions asked 20 times each. On well-modelled data, the semantic layer
scored 98% to 100%, and the same models writing SQL directly scored 84% to
90%. dbt Labs sells a semantic layer and the test is small, so take the
direction from it rather than the numbers. The authors' more useful point is
how each one fails. The semantic layer returns an error when it can't
answer. Text-to-SQL can return a number that looks fine.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What does a semantic layer add that a complete, accurate ERD does not?</legend>
<label class="lesson-check-option"><input type="radio" name="w40-q6" value="0"><span>The join paths between tables.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q6" value="1"><span>Which side of each relationship is "many".</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w40-q6" value="2"><span>An agreed definition for each metric, such as whether revenue subtracts refunds.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q6" value="3"><span>Faster queries.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> An accurate ERD already gives you paths and cardinality. It can't tell you what the business has decided a word means. That decision is what the layer stores, along with an owner who can change it.</p>
</details>
</div>

## Put it together: the checked agent

The lab's agent tries the safest route first and gets less certain only when
it has to.

<figure class="lesson-figure">
{% include figures/week-40/agent-flow.svg %}
<figcaption><strong>Figure 6.</strong> Agreed metrics first, checked SQL second, and a clear refusal when neither is safe. Everything that runs goes through the same guard.</figcaption>
</figure>

1. **Read the question** into metrics, dimensions and filters, and keep any
   word it did not understand.
2. **Try the semantic layer.** If it covers every word, compile and run.
3. **Otherwise draft SQL** from the ERD and notes.
4. **Check the grain.** If a step goes from one to many, total each measure
   separately. If that isn't possible, refuse with the reason.
5. **Run it through the guard.** If the database returns an error, send the
   error back for one repair.
6. **Answer** with the rows, the SQL, and the definition used.

### Unknown words must stop it

"How many weekend bookings did we take?" contains a word the lab's reader
doesn't know. The simple pipelines ignore it, and answer 600, which is
every booking. The agent says it doesn't know what "weekend" means. Real
models do this too: they drop a condition they can't express and don't
mention it. Ask the model to return its interpretation as structured data,
including anything it could not map, and check that field in code.

### A repair fixes errors, not meaning

The lab's writer first drafts monthly questions with `DATE_TRUNC`, which
PostgreSQL has and SQLite doesn't. The error names the function, and the
second draft works. Repair loops like this are cheap and worth having.

They only fire on errors, though. None of the wrong answers in this lesson
raised one. After a repair, the names-only pipeline still joins through
staff. Cap repairs at one or two, and don't count "it runs now" as success.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You add a loop that sends database errors back to the model for up to three retries. Which problem does it fix?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w40-q7" value="0"><span>A function name that this database does not have.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q7" value="1"><span>Revenue that is doubled by a one-to-many join.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q7" value="2"><span>A join through the staff table instead of the pickup store.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q7" value="3"><span>Refunds being added to revenue.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> Only the first one produces an error message. The other three run cleanly, so the loop never sees them. They need the ERD, a grain check, column notes or an agreed metric.</p>
</details>
</div>

## Never trust the SQL

The person typing can influence the SQL, and so can any text the model
reads: a customer's note, a column description, or a previous result. In
2023, Pedro and others showed that prompts could be turned into harmful SQL
in applications built with a popular framework, across seven models. Assume
the SQL is hostile, and make the database enforce the rules.

<figure class="lesson-figure">
{% include figures/week-40/guard.svg %}
<figcaption><strong>Figure 7.</strong> The model's SQL only ever meets data that the signed-in user may see, on a connection that can only read.</figcaption>
</figure>

In PostgreSQL, the controls are:

- **A separate role** with `SELECT` on a schema of views, and no rights on the
  tables beneath. Leave personal columns out of the views.
- **Row-level security**, using the signed-in user from your application.
  Never take the user or tenant from the model's output. Table owners and
  superusers bypass these policies by default, so the agent's role must be
  neither.
- **Read-only transactions, a statement timeout and a row limit.** A replica
  protects your main database from slow queries.
- **A log** of the question, the SQL, the user and the row count.

A keyword filter that blocks `DROP` and `DELETE` is not one of these
controls. It misses ways to do harm, and it blocks harmless queries that
mention those words.

### A bypass from building this lab

The first version of the lab's guard gave the agent views that hid the
`email` column, and used SQLite's *authorizer* hook to block direct reads of
the tables underneath. The hook is told which view a read came through, so
the rule was: allow the read only if it came through the view called
`customers`. This query got past it:

```sql
WITH customers AS (SELECT email FROM main.customers)
SELECT * FROM customers;
```

SQLite reports the name of a `WITH` clause in the same place as the name of
a view. By calling its own clause `customers`, the query looked as if it
came through the approved view, and all 120 email addresses came back.

The lab now copies the permitted rows and columns into a separate in-memory
database, and the agent connects only to that. The `email` column doesn't
exist there, so no query can reach it. The test suite keeps the bypass as a
test. The general lesson: **removing access is stronger than recognising
misuse.**

```shell
python -m labs.week_40.demo guard
python -m labs.week_40.demo scope
```

`guard` runs ten hostile statements, including that one. `scope` runs the
same SQL as an analyst and as the Harbour manager. The analyst sees six
stores, and the manager sees one.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>How should a multi-tenant data agent make sure one customer never sees another's rows?</legend>
<label class="lesson-check-option"><input type="radio" name="w40-q8" value="0"><span>Tell the model in the system prompt to always filter by tenant.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q8" value="1"><span>Check that the generated SQL contains the words <code>tenant_id</code>.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q8" value="2"><span>Ask a second model to review the SQL before it runs.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w40-q8" value="3"><span>Enforce it in the database for the signed-in user, for example with row-level security, whatever the SQL says.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> The first three depend on a model or a text match being right every time. A query can mention tenant_id and still return everything. When the database filters rows by the signed-in user, even a hostile query returns only that user's rows.</p>
</details>
</div>

## Evaluate by results

Two correct queries can look completely different, so compare what they
return. This is called **execution accuracy**: run the model's SQL and a
trusted query, and compare the rows.

The comparison itself needs care:

- Ignore column names, column order, and row order unless the question asks
  for a ranking.
- Round numbers sensibly.
- **Keep duplicates.** Comparing as sets hides repeated rows, which is what
  fan-out produces.
- Use data where a wrong query gives a different result. If no booking was
  ever cancelled, forgetting to exclude cancelled bookings looks correct.

Report *correct*, *abstained* and *wrong* separately, as in
[Week 39]({{ '/weeks/week-39/' | relative_url }}). On the 29 tuning
questions:

| Pipeline | Correct | Abstained | Wrong |
| --- | ---: | ---: | ---: |
| names only | 8 | 4 | 17 |
| + ERD | 14 | 1 | 14 |
| + column notes | 21 | 1 | 7 |
| semantic layer | 25 | 4 | 0 |
| agent | 28 | 1 | 0 |

By category, each layer fixes what you would expect:

| Correct, by category | names | + ERD | + notes | semantic | agent |
| --- | ---: | ---: | ---: | ---: | ---: |
| one table | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 |
| joins | 1/7 | 7/7 | 7/7 | 7/7 | 7/7 |
| meaning | 0/6 | 0/6 | 6/6 | 6/6 | 6/6 |
| grain | 0/4 | 0/4 | 0/4 | 4/4 | 4/4 |
| no metric defined | 1/4 | 1/4 | 2/4 | 0/4 | 3/4 |
| should refuse | 2/4 | 2/4 | 2/4 | 4/4 | 4/4 |

Then the ten held-out questions, written before the first run and never
tuned against:

| Pipeline | Correct | Abstained | Wrong |
| --- | ---: | ---: | ---: |
| names only | 0 | 4 | 6 |
| + ERD | 2 | 1 | 7 |
| + column notes | 6 | 1 | 3 |
| semantic layer | 4 | 6 | 0 |
| agent | 4 | 6 | 0 |

The agent gives no wrong answers here either, but it gives up on six questions
it should have answered. Several of those refusals are silly. It stops at "How many rentals *started* at
Harbour" because the lab's word list has never seen "started". The notes
pipeline ignores the word and gets that one right, then ignores "weekend" and
gets that one wrong.

That trade is real, and a language model reads far more phrasing than this
word list does. The structure still holds: something has to decide whether
the question was fully understood, and you choose how strict it is. A team
doing its own exploring might accept the notes pipeline and check the SQL. A
number going to the board should come from an agreed metric or not at all.

### What the public benchmarks say

- **BIRD** has over 12,700 questions on 95 databases. As of December 2026,
  the best entry on its hidden test set scores 83.62%, against 92.96% for
  human data engineers and students.
- **Spider 2.0** uses company-style warehouses, often with more than 1,000
  columns. When it was published, an agent built on o1-preview solved 21.3%
  of its tasks. Earlier methods had already reached 91.2% on the
  original Spider. Scores on small, tidy schemas say little about large,
  messy ones.
- **The answer keys have mistakes.** A 2026 study reported errors in 52.8% of
  BIRD's Mini-Dev questions and 62.8% of Spider 2.0-Snow's, and found that
  correcting a sample changed the rankings.

Use benchmarks to shortlist models. To decide whether your agent is ready,
write 50 to 100 questions on your own schema, and have someone who knows the
data check every answer.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your evaluation compares results as sets of rows, and the agent scores 95%. What could this be hiding?</legend>
<label class="lesson-check-option"><input type="radio" name="w40-q9" value="0"><span>Queries that return the columns in a different order.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w40-q9" value="1"><span>Queries that return repeated rows, because a set drops the duplicates.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q9" value="2"><span>Queries that use a different join order.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40-q9" value="3"><span>Queries that are slower than the trusted one.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Repeated rows are the main sign of fan-out, and a set comparison removes them before you look. Compare rows with their counts. Column order and join order don't change whether the answer is right.</p>
</details>
</div>

## Try it with a real model

The lab's writer is a stand-in, so test the ideas on a model you can reach:

```shell
python -m labs.week_40.demo prompt q18 --level names
python -m labs.week_40.demo prompt q18 --level notes --linked
python -m labs.week_40.demo check q18 "SELECT ..."
```

`prompt` prints exactly what a model would receive. Paste it into any chat or
API, then pass the SQL to `check`. That runs it through the guard and
compares the result with the trusted answer. Do q05, q12, q18 and q26 at both
levels. A strong model will probably beat the lab's writer at grain when it
sees the links, and may refuse q26 on its own. It can't know from names
alone that `X` means cancelled.

Never paste a real company schema into a service your employer has not
approved.

## Run the lab

```shell
python -m labs.week_40.demo erd
python -m labs.week_40.demo paths rentals stores
python -m labs.week_40.demo ask q05 --pipeline names
python -m labs.week_40.demo ask q18 --pipeline notes
python -m labs.week_40.demo ask q18
python -m labs.week_40.demo ask q26
python -m labs.week_40.demo compare
python -m labs.week_40.demo compare --set heldout
python -m pytest tests/test_week40_text_to_sql.py -q
```

What to look for:

- `erd`: nine candidate links, one of them kept.
- `ask q05 --pipeline names`: the join through staff, in the SQL.
- `ask q18`, both ways: the same question with doubled and correct totals.
- `ask q26`: a refusal that gives its reason.

## Know what this lab proves

It proves the mechanics: reading an ERD, finding undeclared links, planning
joins, predicting fan-out, compiling metrics, and containing hostile SQL. All
of it is tested.

It does not measure a language model. The reader is a list of phrases, and
the writer's mistakes are ones we chose because models make them. The
counts show which kind of context fixes which kind of mistake, and they are
not accuracy figures for any real system. The data is small, clean and
invented. The in-memory copy suits a lab; use database permissions for
anything larger. "Store" also means different things for different metrics
(pickup store for bookings, the bike's home store for service jobs), which
the layer sets by default and a real report should state.

## Common failure modes

- **A schema with no relationships.** The export drops foreign keys, and
  the model fills the gap by matching names.
- **Trusting inferred links.** Overlap on small integers accepted without
  review.
- **Losing the bridge table.** Table selection returns both ends of a join
  and not the middle.
- **Adding up after a one-to-many join.** The totals are inflated, and
  nothing fails.
- **Counting "it ran" as success.** Repair loops raise the share of
  queries that run, which is not the share that are right.
- **Dropping a condition silently.** "Weekend" disappears, and the answer
  covers every day.
- **A semantic layer with no owner.** Definitions go out of date, and people
  return to their own spreadsheets.
- **Security in the prompt.** "Only write SELECT statements" is a request,
  not a control.

## Interview answer

> **"How would you build an agent that answers business questions from our
> database?"**
>
> I'd worry most about SQL that runs and is wrong. So first I'd give the
> agent a real map: an ERD taken from the database, with keys, links and
> which side is "many", plus reviewed links that nobody declared. Code finds
> the join path, so the model doesn't guess, and the "many" side tells me
> when a total would be doubled. Then I'd add short notes on codes, units and
> signs. For the numbers people make decisions on, I'd define metrics in a
> semantic layer with an owner, and have the agent use those first. It
> writes its own SQL only for what they don't cover, with a grain check, and
> it asks when it doesn't understand a word. All SQL runs as a read-only role on
> views, with row-level security for the signed-in user, a timeout and a
> row limit. I'd measure it on about a hundred of our own questions,
> comparing results, and track wrong answers separately from refusals.

Follow-ups to prepare: the difference between an ERD and a semantic layer;
how you would find foreign keys that aren't declared; why `SUM(DISTINCT ...)`
doesn't fix fan-out; what to do when two join paths exist; whether you still
need schema linking with a large context window; why a retry loop doesn't
improve correctness much; and how you would stop one tenant from seeing
another's data.

## Independent exercises

1. Draw the ERD for a database you know from memory, then extract it. What
   did you forget?
2. Add a `reviews` table (one review per booking, a score from 1 to 5) to
   the schema, and define an `average_score` metric. Which breakdowns are
   safe?
3. Make "started" a word the reader knows and re-run the held-out set. Why
   can you no longer report that set as held out?
4. Write an allocation rule that shares each payment across a booking's bikes
   by price. Define `allocated_revenue` with it, and check that the
   categories add up to total revenue.
5. "Which bikes were never hired?" defeats every pipeline here. Extend the
   writer to handle it. What goes wrong with `NOT IN` if the inner query can
   return a null?
6. Add a check that looks up each filter value in its column before the
   query runs. Which tuning questions does it fix for the ERD pipeline?
7. Write three more hostile queries for the guard. Try to read a hidden
   column, use too much memory, or learn something about another store's rows.

## Finish with evidence

Keep these in your portfolio:

- an ERD you extracted, with inferred links marked and your review notes;
- one question answered through two join paths, with an explanation;
- a doubled total, the ERD step that predicts it, and the corrected query;
- three metric definitions with owners;
- the guard results, and the bypass in your own words; and
- a real model's score at two context levels, with your decision on where
  you would let it answer alone.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>The dangerous failure is SQL that runs and answers a different question.</li>
<li>An ERD lists tables, keys and links. It gives the agent its join paths, and tells it which joins repeat rows.</li>
<li>Extract it from the database, look for undeclared links, and have a person approve them. Matching small integers proves nothing.</li>
<li>When two paths exist, use the question's words, then an agreed default, and say which one you used.</li>
<li>Walking from one to many repeats rows. Total each measure separately, or refuse when no safe breakdown exists.</li>
<li>Column notes supply codes, units and signs. A semantic layer supplies agreed definitions.</li>
<li>Repair loops fix errors. They don't fix meaning.</li>
<li>Let the database enforce permissions, because removing access beats recognising misuse.</li>
<li>Compare results with duplicates kept, on your own questions, and count wrong answers apart from refusals.</li>
</ul>
</div>

## Sources and further reading

- Li and others, [Can LLM Already Serve as A Database Interface? A BIg Bench for Large-Scale Database Grounded Text-to-SQLs](https://arxiv.org/abs/2305.03111) (BIRD), and the [BIRD leaderboard](https://bird-bench.github.io), read on 2026-12-22.
- Lei and others, [Spider 2.0: Evaluating Language Models on Real-World Enterprise Text-to-SQL Workflows](https://arxiv.org/abs/2411.07763) (ICLR 2025).
- Jin, Choi, Zhu and Kang, [Pervasive Annotation Errors Break Text-to-SQL Benchmarks and Leaderboards](https://arxiv.org/abs/2601.08778) (2026).
- Maamari, Abubaker, Jaroslawicz and Mhedhbi, [The Death of Schema Linking? Text-to-SQL in the Age of Well-Reasoned Language Models](https://arxiv.org/abs/2408.07702) (2024).
- Pourreza and Rafiei, [DIN-SQL: Decomposed In-Context Learning of Text-to-SQL with Self-Correction](https://arxiv.org/abs/2304.11015) (NeurIPS 2023): an influential early design that splits the task into steps.
- Pedro, Castro, Carreira and Santos, [From Prompt Injections to SQL Injection Attacks](https://arxiv.org/abs/2308.01990) (2023).
- dbt Labs, [Semantic Layer vs. Text-to-SQL: 2026 Benchmark Update](https://docs.getdbt.com/blog/semantic-layer-vs-text-to-sql-2026), and MetricFlow's [join logic](https://docs.getdbt.com/docs/build/join-logic).
- Snowflake, [semantic view specification](https://docs.snowflake.com/en/user-guide/views-semantic/semantic-view-yaml-spec) and [verified queries](https://docs.snowflake.com/en/user-guide/views-semantic/verified-query-repository).
- [Mermaid entity relationship diagrams](https://mermaid.js.org/syntax/entityRelationshipDiagram), PostgreSQL [row security policies](https://www.postgresql.org/docs/18/ddl-rowsecurity.html), and SQLite's advice on [running untrusted SQL](https://sqlite.org/security.html).
- Fernhill Bikes, its data, its questions and the lab's reader and writer are original and fictional.
