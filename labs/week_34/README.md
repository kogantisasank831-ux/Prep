# Week 34 lab: agent reliability

ParcelDesk is a small delivery-support agent with five tools
(`get_shipment`, `reschedule_delivery`, `issue_refund`, `send_message`,
`escalate`), ten tasks and four scripted models. Everything runs offline with
the repository's normal dependencies; time is virtual, so nothing sleeps.

| Module | What it shows |
| --- | --- |
| `tools.py` | strict tool contracts, an idempotent backend, seeded fault injection |
| `execution.py` | deadline-aware retries with full jitter; writes retry only with a key |
| `planner.py` | scripted models with realistic mistake rates and outages |
| `runtime.py` | durable event log (memory or SQLite), resume, approvals, budgets, fallbacks |
| `evals.py` | tool-call cases, trajectory modes, end-state checks, pass@k and pass^k, error budgets |
| `tracing.py` | spans with OpenTelemetry GenAI names and a failure taxonomy |
| `scenarios.py` | crash, approval, fallback, budget and trace walkthroughs |

## Run it

```shell
python -m pytest tests/test_week34_agent_reliability.py tests/test_week34_assessment.py -q
python -m labs.week_34.demo smoke
python -m labs.week_34.demo toolcalls
python -m labs.week_34.demo trials --model atlas-small
python -m labs.week_34.demo trials --faults heavy
python -m labs.week_34.demo trials --faults heavy --no-idempotency
python -m labs.week_34.demo crash
python -m labs.week_34.demo crash --no-idempotency
python -m labs.week_34.demo approval --action edit
python -m labs.week_34.demo approval --wait-hours 6
python -m labs.week_34.demo approval --concurrent-refund 2000
python -m labs.week_34.demo fallback
python -m labs.week_34.demo budgets
python -m labs.week_34.demo trace
```

## What to look for

- `toolcalls`: `atlas-small` costs about a tenth of `atlas-large` per task
  but fails the qualification gate, so it may not serve even as a fallback.
- `trials --model atlas-small`: 95% success on one try, but only 70% of tasks
  succeed on all eight tries (pass^8).
- `trials --faults heavy --no-idempotency`: the same faults, but retries and
  resumes now create duplicate refunds and messages.
- `crash`: the worker dies after the refund commits and before the log records
  it. Resume re-runs the step with the same key, and the backend returns the
  stored refund instead of paying twice.
- `approval`: the run pauses, a new runner resumes hours later, and the
  approval is checked again (expiry, edits, shipment changes) before the write.

See [`LOGIC.md`](LOGIC.md) for the exact rules.
