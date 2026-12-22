---
layout: week
week: 40
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-22
estimated_hours: 10
permalink: /weeks/week-40/beginner/
title: "Ask a database questions in plain English: maps, meanings and safe SQL step by step"
description: Learn how an AI assistant turns a question into a database query, why the query can run and still be wrong, and four things that help. A map of the tables, notes about what values mean, agreed definitions for important numbers, and limits on what a query can touch. Try each one on a small bike-hire database.
summary: An assistant can answer questions by writing SQL, the language databases use. To do it well, it needs a map showing how the tables connect, called an ERD, and notes on what the values mean. It also needs agreed definitions for numbers such as revenue, and strict limits on what it can read.
kicker_primary: Beginner path
kicker_secondary: Helping an assistant find its way around a database
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-40/
---

## Before you start

This page is for someone who has seen a simple SQL query, such as
`SELECT name FROM stores`, and wants to know how an AI assistant can write
queries by itself. If SQL is new to you, read the
[Week 2 beginner lesson]({{ '/weeks/week-02/beginner/' | relative_url }})
first. You need to be able to run Python commands. You don't need an API key.

When this page feels comfortable, the
[production version]({{ '/weeks/week-40/' | relative_url }}) goes deeper, and
the [Week 40 assessment]({{ '/assessments/week-40/' | relative_url }}) lets
you test yourself.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this page you will be able to</p>
<ul>
<li>explain what an ERD is, and read one;</li>
<li>say why an assistant needs one to join tables correctly;</li>
<li>spot when a query will count the same thing twice;</li>
<li>explain what column notes and a semantic layer add; and</li>
<li>say why an assistant should never have full access to a database.</li>
</ul>
</div>

## The example: a bike-hire company

Fernhill Bikes is a made-up company with six stores. Its database has nine
tables. These four matter most at first:

| Table | One row is | Some of its columns |
| --- | --- | --- |
| `stores` | one store | `store_id`, `name` |
| `rentals` | one booking | `rental_id`, `out_store`, `status` |
| `payments` | one payment | `rental_id`, `amount_cents` |
| `rental_bikes` | one bike on one booking | `rental_id`, `bike_id` |

A manager types: "How many bookings did each pickup store take?" The
assistant writes a query, the database runs it, and the manager sees a small
table of numbers.

The danger is that a query can **run perfectly and still be wrong**. If the
query has a spelling mistake, the database complains and you know. If it
joins the wrong tables, you just get wrong numbers that look fine.

## An ERD is a map of the tables

The details of one booking are spread over several tables. To answer most
questions, the assistant has to **join** tables, which means matching rows
in one with rows in another.

To do that, it needs to know which columns match. An **entity relationship
diagram**, or **ERD**, is the map that shows this. "Entity" means a thing
you keep records about, such as a store or a booking. "Relationship" means
how two things are connected.

<figure class="lesson-figure">
{% include figures/week-40/erd.svg %}
<figcaption><strong>Figure 1.</strong> The ERD for Fernhill Bikes. Each box is a table and each line connects two columns that match.</figcaption>
</figure>

Two kinds of column make the lines work:

- A **primary key** identifies one row. `store_id` 1 is Harbour and nothing
  else.
- A **foreign key** points to a row in another table. In `rentals`, the
  column `out_store` holds a store's number, so it tells you where the bike
  was picked up.

An AI assistant doesn't look at the picture. It gets the same map as text:

```text
rentals.out_store   -> stores.store_id
rentals.in_store    -> stores.store_id
payments.rental_id  -> rentals.rental_id
```

### What happens without the map

Without these lines, the assistant has to guess. The `rentals` table has no
column called `store_id`. The `staff` table does. So it goes from the
booking, to the member of staff who served the customer, to *that person's*
store. Staff sometimes help out at other stores, so the count is wrong.

<figure class="lesson-figure">
{% include figures/week-40/join-paths.svg %}
<figcaption><strong>Figure 2.</strong> Three ways to get from bookings to stores. All of them run. Only the first answers "which store was the bike picked up from?"</figcaption>
</figure>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What does an ERD tell an assistant that a list of table names does not?</legend>
<label class="lesson-check-option"><input type="radio" name="w40b-q1" value="0"><span>How many rows each table has.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w40b-q1" value="1"><span>Which columns connect one table to another.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40b-q1" value="2"><span>Which questions people will ask.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40b-q1" value="3"><span>How fast each query will run.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> The lines on an ERD show which columns match, for example that <code>rentals.out_store</code> holds a store's number. With only names, the assistant has to guess how the tables fit together.</p>
</details>
</div>

## The map also warns you about counting twice

Look at the ends of the lines. A small bar means **one**. A crow's foot,
which has three toes, means **many**.

<figure class="lesson-figure">
{% include figures/week-40/crows-foot.svg %}
<figcaption><strong>Figure 3.</strong> One booking can have many payments. Each payment belongs to exactly one booking.</figcaption>
</figure>

This matters when you add things up. Imagine one booking with two payments,
£30 and £70, and three bikes. If you join all three tables, every payment
gets paired with every bike:

<figure class="lesson-figure">
{% include figures/week-40/fan-out.svg %}
<figcaption><strong>Figure 4.</strong> Two payments times three bikes makes six rows. The £100 booking now looks like £300.</figcaption>
</figure>

The fix is to add up the payments by themselves, count the bikes by
themselves, and only then put the two totals side by side.

A good assistant checks the map first. If a join goes from the "one" end to
the "many" end, rows can repeat, so it adds things up separately.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>One order has a £5 delivery fee and four items. You join orders to items and add up the delivery fee. What do you get?</legend>
<label class="lesson-check-option"><input type="radio" name="w40b-q2" value="0"><span>£5, because there is only one order.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40b-q2" value="1"><span>£1.25, because the fee is shared between the items.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w40b-q2" value="2"><span>£20, because the order's row repeats once for each item.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40b-q2" value="3"><span>An error message.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The order appears four times after the join, once per item, so its fee is added four times. The database doesn't warn you. Add up fees from the orders table alone.</p>
</details>
</div>

## Notes explain what the values mean

The map shows how tables connect. It doesn't explain what is inside them.
At Fernhill:

- a cancelled booking has the status `X`, not the word "cancelled";
- money is stored in pennies; and
- refunds are stored as positive numbers and labelled `refund`.

An assistant that doesn't know this will look for the word "cancelled",
find nothing, and report that nobody ever cancels. It will also add refunds
to the money coming in, when it should take them away.

Short **column notes** fix this:

```text
rentals.status        B booked, O out now, R returned, X cancelled
payments.amount_cents always positive; refunds have kind = 'refund'
```

## A semantic layer agrees on the important numbers

What does "revenue" mean? One person takes refunds away and another
doesn't. Both can defend their answer.

A **semantic layer** is a list of agreed definitions. It says "revenue
means payments minus refunds, in pounds", and gives that definition an
owner. When someone asks about revenue, the assistant uses the agreed
version every time, and doesn't make up its own.

Here is how the ideas fit together:

| Layer | The question it answers |
| --- | --- |
| ERD | How do these tables connect? |
| Column notes | What do these values mean? |
| Semantic layer | What do we all mean by "revenue"? |

<figure class="lesson-figure">
{% include figures/week-40/context-ladder.svg %}
<figcaption><strong>Figure 5.</strong> Each layer fixes a different kind of mistake. In the lab, wrong answers fall from 17 to 0 on the 29 questions it was built with.</figcaption>
</figure>

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The assistant joins the right tables but says no booking was ever cancelled. What does it need?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w40b-q3" value="0"><span>A note saying that cancelled bookings have the status <code>X</code>.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40b-q3" value="1"><span>A bigger database.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40b-q3" value="2"><span>A map of the tables.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40b-q3" value="3"><span>Permission to change the data.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> The joins are right, so the map isn't the problem. The assistant searched for a word the column never contains. A short note about the codes fixes it.</p>
</details>
</div>

## "I can't answer that" is sometimes right

Ask for "revenue by bike category". A payment is for a whole booking, and one
booking can include a city bike and a cargo bike. The database doesn't say how
much of the payment was for each. No query can work it out.

A weak assistant shows you a table anyway. A good one explains the problem
and offers something close, such as the agreed hire price of each bike.

The same goes for words it doesn't understand. If you ask about "weekend
bookings" and it doesn't know how to find weekends, it should say so. Counting
every booking and hoping you don't notice is much worse.

## Never give it the keys

The assistant writes the SQL, and people can trick assistants. So the
database itself must set the limits:

- it can **read**, and never change or delete;
- it sees only the **rows** this person is allowed to see;
- **private columns**, such as email addresses, are not there at all; and
- long-running queries are **stopped**.

<figure class="lesson-figure">
{% include figures/week-40/guard.svg %}
<figcaption><strong>Figure 6.</strong> The assistant's query only ever reaches data this person is allowed to see.</figcaption>
</figure>

Telling the assistant "please only read data" is not a limit. It is a request,
and it can be ignored.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>What is the safest way to stop the assistant from showing customers' email addresses?</legend>
<label class="lesson-check-option"><input type="radio" name="w40b-q4" value="0"><span>Ask it politely in the instructions.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40b-q4" value="1"><span>Check its answers for the @ sign.</span></label>
<label class="lesson-check-option"><input type="radio" name="w40b-q4" value="2"><span>Tell users not to ask for them.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w40b-q4" value="3"><span>Leave the email column out of the data it can reach.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> If the column isn't there, no question and no trick can bring it back. The other three can all fail.</p>
</details>
</div>

## Step 1: see the map

From the repository folder:

```shell
python -m labs.week_40.demo erd
```

This reads the database and prints its relationships. One of them, from
the workshop's `svc_log` table to `bikes`, was missing from the database. The
lab found it by comparing the values in the two columns.

## Step 2: watch it go wrong without the map

```shell
python -m labs.week_40.demo ask q05 --pipeline names
python -m labs.week_40.demo ask q05 --pipeline erd
```

This is the pickup store question. The first command uses names only and
joins through `staff`. The second one has the map. Compare the numbers for
Harbour: 158, then 174.

## Step 3: watch it count twice

```shell
python -m labs.week_40.demo ask q18 --pipeline notes
python -m labs.week_40.demo ask q18
```

The first command joins everything and more than doubles Harbour's revenue.
The second adds up each part separately.

## Step 4: watch it say no

```shell
python -m labs.week_40.demo ask q26
```

This is "revenue by bike category". Read the reason it gives.

## Step 5: try to break it

```shell
python -m labs.week_40.demo guard
```

This sends ten harmful queries, including one that tries to delete a table.
None of them works.

## Step 6: compare all five versions

```shell
python -m labs.week_40.demo compare
python -m labs.week_40.demo compare --set heldout
```

| Version | Correct | "Can't answer" | Wrong |
| --- | ---: | ---: | ---: |
| Names only | 8 | 4 | 17 |
| With the map (ERD) | 14 | 1 | 14 |
| With notes too | 21 | 1 | 7 |
| Semantic layer only | 25 | 4 | 0 |
| Full assistant | 28 | 1 | 0 |

These are the 29 questions the lab was built with. On ten new ones, the full
assistant gets 4 right, gives up on 6 it should have answered, and gets none
wrong. It is
careful, and a bit too careful. The lab uses simple rules in place of a real
AI model, so it knows only a small set of words.

## Avoid these beginner mistakes

### Trusting an answer because the query ran

Running only means the SQL was written correctly. Check a few numbers
against a report you already trust.

### Giving the assistant table names and nothing else

Include the relationships. They are the most useful part.

### Joining first and adding up later

Look for a "many" end. Add up each part separately first.

### Assuming everyone means the same thing

Write down what "revenue" or "active customer" means, and who decides.

### Giving it your own login

Use a separate, read-only account that sees as little as possible.

## Practice questions

1. What do the letters ERD stand for, and what does an ERD show?
2. What is the difference between a primary key and a foreign key?
3. What does a crow's foot at the end of a line mean?
4. Why did the names-only version join through the `staff` table?
5. `rentals` has two lines to `stores`. What does each one mean?
6. A booking has two payments and three bikes. How many rows do you get when
   you join all three tables?
7. What can column notes tell an assistant that an ERD can't?
8. What is a semantic layer? Give an example of something you would put in it.
9. Why can't the assistant answer "revenue by bike category"?
10. Why is "please only read data" not enough to keep a database safe?

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>A query can run without any error and still give the wrong answer.</li>
<li>An ERD is a map of the tables. It shows which columns connect them, and where one row matches many.</li>
<li>Joining from "one" to "many" repeats rows, so add up each part separately.</li>
<li>Column notes explain codes, units and refunds.</li>
<li>A semantic layer keeps one agreed definition for each important number.</li>
<li>A good assistant says when it can't answer.</li>
<li>The database sets the limits: read only, this person's rows, no private columns.</li>
</ul>
</div>

## Read alongside the lab

- [`labs/week_40/README.md`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_40)
  for every command and the exercises.
- [`labs/week_40/LOGIC.md`](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_40/LOGIC.md)
  for the exact rules.
- The [production version]({{ '/weeks/week-40/' | relative_url }}) for undeclared
  links, choosing between paths, the security bypass and the research.
