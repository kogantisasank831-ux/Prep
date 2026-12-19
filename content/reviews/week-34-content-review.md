# Week 34 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 34 — Agent reliability: consistency,
durable runs and human approval. The owner approved Weeks 33 (serving, cost
and latency), 34 (agent reliability) and 35 (fine-tuning) on 2026-12-19. Weeks
33 and 35 are built separately. Content and the ParcelDesk scenario are
original.

Week 34 builds on, and does not repeat, tool calling (Week 13), LangGraph
(Week 15), whole-run agent evaluation (Week 18), approval gates and step
limits (Week 19), and retries, circuit breakers and dead-letter queues
(Week 20). Its new material is repeated-trial consistency (pass^k),
single-decision tool-call evaluation and model qualification, idempotency
keys tied to durable step identity, event-log resume, durable approvals with
expiry and state re-checks, qualified fallbacks, OpenTelemetry GenAI spans,
fault-profile testing and reliability SLOs.

The reviewed scope is two lessons, `labs/week_34/`, two test modules, a
100-item assessment and its page. All pages are `status: approved`.

## Coverage of the requested topics

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Tool-call evals | 13 single-decision cases, type-checked matchers, four report numbers, qualification gate | matcher, scoring, policy-agreement and qualification tests |
| Retries and timeouts | retry ownership, deadline-aware full-jitter backoff, retry-after, no keyless write retries | executor tests with scripted failures and a virtual clock |
| Idempotency | keys from `run_id:step`, logged before the call; conflict on reused keys | lost-ack and crash tests with and without stable keys |
| Fallbacks | qualified chain only, outage retry, degrade to a person | router and fallback scenario tests |
| Human-in-the-loop | durable pause, approve/edit/reject, expiry, stale state, pending-only decisions | five approval outcome tests plus edit and waiting tests |
| Tracing agent runs | `invoke_agent`, `chat`, `execute_tool` spans with `gen_ai.*` attributes; failure taxonomy | span convention and taxonomy tests |
| Consistency | pass@k and pass^k estimators, eight trials per task, fault profiles | estimator tests and suite tests |

## Facts checked against sources

- pass^k and the τ-bench headline (pass^8 below 25% in retail): arXiv 2406.12045.
- GenAI span names, `invoke_agent` versus `invoke_workflow`, INTERNAL kind,
  execute-tool spans covering retries, opt-in argument and result attributes,
  Development status: the `semantic-conventions-genai` repository (cloned
  2026-12-19).
- LangGraph `interrupt()`, `Command(resume=...)`, `thread_id`, required
  checkpointer and node re-execution on resume: LangGraph interrupts and
  persistence docs.
- Anthropic `strict: true` guarantees inputs match the schema: strict tool use docs.

## Verification

- Ruff, formatting and strict mypy pass over the workflow's full file list.
- `tests/test_week34_agent_reliability.py` (52) and
  `tests/test_week34_assessment.py` (65) pass; the full workflow pytest set
  passes (2,819).
- All configured CLI smoke commands pass, including
  `python -m labs.week_34.demo smoke`; outputs are identical across runs.
- `scripts/verify_assessment.mjs` passes for `assessments/week-34.json`.
- Every code reference passes 5/5 checks; every starter scores 0; every
  plausible wrong solution loses marks. Single-choice keys are spread over
  four positions.
- Every number quoted in the lessons was re-run from the lab.
- Local Jekyll build renders both lessons and the assessment page; a headless
  browser loaded them with no console errors and the bank reported 100
  questions ready.

## Known limits

- Scripted models read the task intent and make independent, seeded mistakes.
  Real models make correlated mistakes, so real pass^k usually falls faster.
- The backend is in memory. Real payment idempotency windows and database
  isolation are not exercised.
- No independent model review was run for this week; the owner should review
  before merge.
- The site wording says 34 weeks on the assumption that Week 33 is published
  alongside or before this week.
