# Week 34 logic

The lab runs a small ParcelDesk support agent offline and measures how
reliably it finishes tasks when models make mistakes, tools fail, workers
crash and humans take hours to answer.

- Tool contracts are strict: every parameter required, no extra parameters,
  types, enums, patterns and ranges checked before execution. Validation
  errors go back to the model as an observation it can repair. More than
  `max_repairs` (2) invalid calls in a run stops it with `invalid_output`.
- Business rules the schema cannot express (refund above remaining value,
  reschedule outside 1 to 14 days, reschedule after delivery, impossible
  dates) are backend preconditions. They fail with `precondition_failed` and
  are never retried.
- The executor retries only `timeout`, `rate_limited`, `unavailable` and
  `malformed_result`, up to 4 attempts, with capped exponential backoff and
  full jitter (base 200 ms, cap 4 s). A rate-limit wait is at least the
  server's retry-after. A retry is skipped if it cannot finish before the
  segment deadline. A write is retried only if it carries an idempotency key.
- Write keys are `run_id:step` and are logged before the call. The backend
  stores key → (argument hash, result): the same key and arguments return the
  stored result; the same key with other arguments is a `conflict`. The
  `--no-idempotency` switch mints a fresh key per execution to show the bug.
- The runner logs `run_started`, `model_decided`, `tool_requested`,
  `tool_completed`, `approval_requested`, `approval_decided` and
  `run_finished`. Resume rebuilds state from the log, replays recorded model
  decisions without calling the model, and re-runs a requested step that has no
  completion with its logged key.
- Refunds over 5,000 pence pause the run (`waiting_for_approval`). The request
  records the arguments, an argument hash, the shipment state and an expiry
  (4 hours). Before the write, the runner rejects an expired approval, a
  rejection, an edit that changes the shipment or fails validation, and an
  approval whose shipment state has changed since the request. A decision
  passed to `resume` answers only the request that was pending at that time.
- Budgets: 12 steps, $0.05 per run, 60 s of active time per segment (time
  waiting for a human does not count), and a loop stop when the same call with
  the same arguments has already succeeded twice.
- `ModelRouter` tries models in order, retrying each once on an outage. It
  refuses any model not in its qualified set. A model qualifies when, over 20
  repeats of 13 tool-call cases, exact-match rate is at least 0.90 and tool
  selection accuracy at least 0.97. If no model answers, the runner escalates
  to a person without a model.
- Task success is decided by the backend end state (refund total, message
  templates, reschedule, tickets) and a stop reason of `completed` or
  `escalated`. Trajectory match is reported but does not decide success.
- pass@k = 1 − C(n−c, k)/C(n, k); pass^k = C(c, k)/C(n, k), averaged over
  tasks, with n trials per task.
- Spans use OpenTelemetry GenAI names (`invoke_agent`, `chat`,
  `execute_tool`, `gen_ai.*` attributes, `error.type`), kind INTERNAL. Tool
  arguments and results are not recorded.
- Scripted models stand in for LLMs. They read the task's `intent` instead of
  parsing English and make seeded mistakes at fixed rates. Their numbers show
  how the measurements behave, not how any real model performs.
