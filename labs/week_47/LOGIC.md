# Week 47 logic

Everything is offline. Results are fixed by seeds for a given version of NumPy, pandas
and scikit-learn, apart from the timings.

- **Payments.** 5,000 cards over 120 days. Honest payments include large treats, new
  phones, new shops, night payments and travel. Features use the card's earlier
  payments only. `times_usual` divides by the card's true usual amount, which a
  real system would have to estimate from history.
- **Fraud.** 420 stolen cards, each with one to four payments a few hours apart.
  `online` uses a new device and starts with a tiny test payment. `cloned` is used in
  shops, mostly abroad. `refund scam` starts on day 105: the owner pays for gift
  cards on their own device.
- **Split.** Train on days 0 to 69. Days 70 to 76 are left out, because a label takes 7
  days. Validate on 77 to 97. Days 98 to 118 are the test, seen only by `weeks`.
- **Review budget.** The 40 highest scores of each day. `caught` is the share of all
  fraudulent payments among them.
- **Contenders.** Logistic regression with scaling, one full tree, a forest of 300
  trees, boosting with scikit-learn's defaults, and boosting with `TUNED`. Automatic
  early stopping is off, because it holds back random rows.
- **Tuning.** Six boosting and two forest settings, on three earlier weeks, each with
  a 7-day gap. A test requires `TUNED` to be the winner.
- **Intervals.** 95%, from redrawing whole cards.
- **Hand-written booster.** Regression trees fitted to label minus probability. Each
  leaf is then set to the sum of mistakes over the sum of p(1 − p).
- **Importance.** Number features only, plus a column of random numbers. Shuffled
  importance is the fall in average precision on validation data.
- **Weekly view.** `frozen` is trained once, on labels known on day 98. `refitted` is
  trained again before each week, on labels known by then.
- **Shared code.** Metrics come from `labs/week_46/metrics.py`.
