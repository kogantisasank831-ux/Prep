# Week 46 logic

Everything is offline and deterministic for a given version of NumPy, pandas and
scikit-learn. No real customer exists.

- **Time.** Days are counted from day 0. Snapshots are every 30 days from 60 to
  390. Events on the snapshot day may be used.
- **Rows.** One per customer who joined at least seven days before the snapshot and
  is still active at the end of it.
- **Label.** 1 if the account closes on days snapshot + 1 to snapshot + 30.
- **Features.** Counts over the 28 days ending on the snapshot. `visits_change` is
  that count minus the count for the 28 days before. `days_since_visit` is missing
  for people who never opened the app.
- **Simulation.** Each week a customer has a hidden keenness, which drifts. The
  chance of leaving rises with low keenness, recent late parcels, failed payments,
  a voucher sign-up in the first six months, and, from day 270, the Classic plan. Most
  leavers write a "cancel" ticket up to two days before closing. Closing an account
  sets `email_opt_in` to false in place.
- **Split.** Train on snapshots 60 to 240, validate on 270 to 330, test on 360 and
  390. `check_split` refuses a split whose last training label isn't complete before
  the next period starts. `final` refits on training and validation together.
- **Leaks.** Each result fits one model with the mistake. `claimed` scores it on
  validation data that contains the same mistake. `live` scores the *same fitted
  model* on honest validation rows. Scaling early has no live version of its own, so
  its `live` is the honest score.
- **Metrics.** Average precision and ROC AUC treat tied scores as one step, as
  scikit-learn does. Intervals redraw whole customers.
- **Money.** Profit is leavers reached × save rate × value, minus calls × cost.
  Break-even is cost / (save rate × value). "Top k" means k in each snapshot month.
- **Order.** `compare` reports the top 600 over all three months together. `policies`
  uses the top 200 of each month, so the numbers of leavers reached differ slightly.
