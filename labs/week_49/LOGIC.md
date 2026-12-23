# Week 49 logic

Everything is offline, uses the standard library only, and is fixed by seeds.

- **Evidence.** `data/evidence.toml` holds the topic shares printed on nine Interview
  Query guides on the `checked` date. The site doesn't explain how it calculates them.
  `case` adds "Business Case" and "Product Sense & Metrics". Zero means "not listed",
  which is weaker than "never asked".
- **Cases.** Tokrigo is fictional. A case has three periods: `usual` (an ordinary week),
  `before` (last week) and `after` (this week). Rows cover city, platform and customer
  type. Counts are drawn with noise around `RATES`. Exactly one cause is planted for
  each case, in `effect`. The `calendar` lists the real clue beside distractions.
- **Orders and the ledger.** `orders` is what the app logged. `ledger_orders` is what the
  payment provider recorded. They differ only in case-3.
- **Two-part split.** The change in a × b is split into the change in a times the average
  b, plus the change in b times the average a. Nothing is left over.
- **Mix and behaviour.** The same split, applied to each group's share of visits and its
  conversion, then added up over groups.
- **Coupon.** Profit is compared with sending nothing. Orders that would have come anyway
  still cost a coupon.
- **Estimates.** Each guess has a low and a high. The middle is the geometric mean. The
  likely range adds widths in squares, which assumes that the guesses are wrong
  independently. `worst_case` adds them directly.
- **Chance.** Each puzzle has an exact fraction and a game that plays it 20,000 times. The
  two must agree within four standard errors. Games where the condition fails, such as
  a careless host who shows the prize, are dropped, so fewer games are counted.
- **Logic.** Functions take the numbers as arguments, so that a twist can be checked.
  `horses_always_work` tests the seven-race method on 2,000 random orders. It doesn't
  prove that no other method needs only six.
- **Drill.** A mock round is one case, one estimate and one probability question, chosen
  by a seed. Logic puzzles are left out of the round on purpose, because few guides
  report them.
