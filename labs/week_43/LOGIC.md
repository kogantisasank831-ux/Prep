# Week 43 logic

Everything is offline and deterministic. No model is called and no real user
exists.

- **Plans.** `experiments.toml` holds six plans, validated with Pydantic. A
  margin is required for a non-inferiority test and refused otherwise. The
  `world` table is the true effect, which only a simulation knows. Judge wins
  are typed in, not computed.
- **Assignment.** SHA-256 of `experiment:user_id`, first 8 bytes, modulo 10,000.
  Buckets below the cutoff get the treatment, so a ramp only adds users.
- **Population.** One row per user, covering the user's first seven days. Each
  user has a skill, normal around 0.62 with standard deviation 0.19 and clipped
  to 0.02 to 0.98. Requests per user are skewed, from 1 to 40, with a mean of
  about 2.8. The change adds `lift` to the user's chance of resolving a request.
  Votes happen on 6% of requests. A quarter of users have no history. The
  history is four draws of requests at the user's own skill, before the test.
- **Timeouts.** In `long-context`, treatment requests time out with a
  probability that is higher when the request would not have been resolved. A
  timeout counts as unresolved and 30 seconds. `logged_view` drops those
  requests, and drops users who have nothing else.
- **True effect.** The average change in resolution chance over all requests,
  including the loss from timeouts.
- **Main metric.** Requests resolved over requests, as a ratio of totals per
  arm. The standard error is over users, with the linearised delta method.
  `compare_requests` is the mistaken version, kept for comparison.
- **History adjustment (CUPED).** The covariate is resolved requests minus
  the overall rate times requests, before the test, and 0 for new users. One
  coefficient is pooled over both arms after centring each. The adjusted
  effect is the main result, and the unadjusted one is printed beside it.
- **Arm sizes.** Chi-square with one degree of freedom. Below 0.0005 the test
  is invalid, and no other rule is applied.
- **Decision order.** Invalid; main metric clearly worse; a guardrail whose
  upper bound passes its limit; then ship if the lower bound is above 0 (or above
  minus the margin); otherwise inconclusive. For non-inferiority, "clearly
  worse" means the whole interval is below minus the margin.
- **Always-valid interval.** A normal mixture sequential test (mSPRT) with the
  mixture scale set to the plan's smallest effect worth having. The `days`
  command uses the unadjusted difference. A user is counted on the day they
  joined, as if their outcome were complete.
- **Replays.** Users from the A/A experiment are sampled without replacement and
  split at random. `replay` reports how often each habit gives p below 0.05.
  `small_tests` samples 1,000 users per arm from `cite-steps` and averages the
  differences that were significant and positive.
