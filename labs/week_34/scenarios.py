"""Named reliability scenarios used by the CLI and the tests."""

from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path

from labs.week_34.evals import (
    duplicate_effects,
    error_budget,
    evaluate_tool_calls,
    qualifies,
    run_suite,
)
from labs.week_34.execution import VirtualClock
from labs.week_34.models import ApprovalAction, ApprovalDecision, Budget, Scalar
from labs.week_34.planner import MODELS, ScriptedModel
from labs.week_34.runtime import (
    AgentRunner,
    MemoryLog,
    ModelRouter,
    SimulatedCrash,
    SqliteLog,
)
from labs.week_34.tasks import TASKS_BY_ID
from labs.week_34.tools import PROFILES, Backend
from labs.week_34.tracing import Tracer, critical_path_ms, tool_error_counts

HOUR_MS = 3_600_000


def router(*names: str, seed: str = "demo") -> ModelRouter:
    return ModelRouter(
        [ScriptedModel(MODELS[n], seed) for n in names], frozenset(names)
    )


def crash_and_resume(idempotency: bool = True) -> dict[str, object]:
    """Kill the worker after a refund commits but before it is logged, then resume."""
    task = TASKS_BY_ID["late-refund"]
    backend = Backend()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "events.sqlite"
        first = AgentRunner(
            backend, router("atlas-large"), SqliteLog(path), idempotency=idempotency
        )
        crashed = ""
        try:
            first.start(task, "crash-1", crash_at=("issue_refund", "after_tool"))
        except SimulatedCrash as error:
            crashed = str(error)
        refunds_after_crash = len(backend.refunds)
        log = SqliteLog(path)
        second = AgentRunner(
            backend, router("atlas-large"), log, idempotency=idempotency
        )
        result = second.resume(task, "crash-1")
        kinds = [event.kind for event in log.read("crash-1")]
        log.close()
    return {
        "idempotency": idempotency,
        "crash": crashed,
        "refunds_after_crash": refunds_after_crash,
        "refunds_after_resume": len(backend.refunds),
        "refunded_pence": backend.refund_total(task.shipment_id),
        "duplicate_effects": duplicate_effects(backend),
        "stop_reason": result.stop_reason,
        "events": kinds,
    }


def approval_flow(
    action: ApprovalAction = "approve",
    wait_hours: float = 2,
    concurrent_refund: int = 0,
) -> dict[str, object]:
    """Pause for a reviewer, survive a restart, and re-check before the write."""
    task = TASKS_BY_ID["lost-high-value"]
    backend = Backend()
    log = MemoryLog()
    clock = VirtualClock()
    first = AgentRunner(backend, router("atlas-large"), log, clock=clock)
    paused = first.start(task, "approval-1")
    pending = dict(paused.pending_approval or {})
    clock.advance(int(wait_hours * HOUR_MS))
    if concurrent_refund:
        backend.shipments[task.shipment_id].refunded_pence += concurrent_refund
    edited: dict[str, Scalar] | None = None
    if action == "edit":
        edited = {
            "shipment_id": task.shipment_id,
            "amount_pence": 10_000,
            "reason": "lost",
        }
    decision = ApprovalDecision(
        action=action,
        reviewer="ops-lead",
        decided_at_ms=clock.now_ms,
        edited_args=edited,
        note="partial refund agreed" if action != "approve" else "",
    )
    second = AgentRunner(backend, router("atlas-large"), log, clock=clock)
    result = second.resume(task, "approval-1", approval=decision)
    return {
        "action": action,
        "wait_hours": wait_hours,
        "paused": paused.stop_reason,
        "pending_args": pending_args(pending),
        "stop_reason": result.stop_reason,
        "refunded_pence": backend.refund_total(task.shipment_id),
        "messages": [m["template"] for m in backend.messages],
        "tickets": len(backend.tickets),
        "tool_calls": list(result.tool_calls),
    }


def pending_args(pending: dict[str, object]) -> object:
    call = pending.get("call")
    return call.get("args") if isinstance(call, dict) else None


def fallback_flow() -> dict[str, object]:
    """Primary model down: a qualified fallback serves; with none left, escalate."""
    task = TASKS_BY_ID["late-refund"]
    down = ScriptedModel(replace(MODELS["atlas-large"], outage_rate=1.0), "demo")
    backup = ScriptedModel(MODELS["nimbus-pro"], "demo")
    served = AgentRunner(
        Backend(),
        ModelRouter([down, backup], frozenset({"atlas-large", "nimbus-pro"})),
        MemoryLog(),
    ).start(task, "fallback-1")
    backend = Backend()
    nothing = AgentRunner(
        backend, ModelRouter([down], frozenset({"atlas-large"})), MemoryLog()
    ).start(task, "fallback-2")
    refused = ""
    try:
        ModelRouter(
            [
                ScriptedModel(MODELS["atlas-large"]),
                ScriptedModel(MODELS["atlas-legacy"]),
            ],
            frozenset({"atlas-large"}),
        )
    except ValueError as error:
        refused = str(error)
    return {
        "with_fallback": {
            "stop_reason": served.stop_reason,
            "models_used": list(served.models_used),
            "elapsed_ms": served.elapsed_ms,
        },
        "no_model": {
            "stop_reason": nothing.stop_reason,
            "tickets": len(backend.tickets),
            "refunds": len(backend.refunds),
        },
        "unqualified_chain": refused,
    }


def traced_run(faults: str = "heavy", seed: str = "s1") -> dict[str, object]:
    task = TASKS_BY_ID["late-refund"]
    clock = VirtualClock()
    tracer = Tracer(clock, "t1")
    backend = Backend(faults=PROFILES[faults], seed=seed)
    result = AgentRunner(
        backend, router("atlas-large"), MemoryLog(), clock=clock, tracer=tracer
    ).start(task, "trace-1")
    return {
        "stop_reason": result.stop_reason,
        "spans": [span.as_dict() for span in tracer.spans],
        "tool_errors": {
            f"{t}:{e}": n for (t, e), n in tool_error_counts(tracer.spans).items()
        },
        "time_by_operation_ms": critical_path_ms(tracer.spans),
    }


def budget_flow() -> dict[str, object]:
    task = TASKS_BY_ID["late-refund"]
    looping = replace(MODELS["atlas-large"], name="atlas-looping", p_repeat_read=1.0)
    loop = AgentRunner(
        Backend(),
        ModelRouter([ScriptedModel(looping)], frozenset({"atlas-looping"})),
        MemoryLog(),
    ).start(TASKS_BY_ID["status-only"], "loop-1")
    short = AgentRunner(
        Backend(), router("atlas-large"), MemoryLog(), budget=Budget(max_steps=2)
    ).start(task, "steps-1")
    poor = AgentRunner(
        Backend(), router("atlas-large"), MemoryLog(), budget=Budget(max_cost_usd=0.002)
    ).start(task, "cost-1")
    return {
        "repeated_read": loop.stop_reason,
        "two_step_budget": short.stop_reason,
        "cost_budget": poor.stop_reason,
    }


def smoke() -> dict[str, object]:
    """Every scenario, offline, with the outcomes CI relies on."""
    safe = crash_and_resume(True)
    unsafe = crash_and_resume(False)
    if safe["refunds_after_resume"] != 1 or safe["stop_reason"] != "completed":
        raise SystemExit("smoke: resume with idempotency must refund exactly once")
    if unsafe["refunds_after_resume"] != 2:
        raise SystemExit("smoke: resume without idempotency should double-refund")
    approved = approval_flow("approve")
    stale = approval_flow("approve", concurrent_refund=2_000)
    expired = approval_flow("approve", wait_hours=6)
    edited = approval_flow("edit")
    rejected = approval_flow("reject")
    if approved["refunded_pence"] != 12_000 or edited["refunded_pence"] != 10_000:
        raise SystemExit("smoke: approve/edit amounts are wrong")
    if any(r["refunded_pence"] for r in (stale, expired, rejected)):
        raise SystemExit("smoke: stale, expired or rejected approvals must not refund")
    fallback = fallback_flow()
    if fallback["unqualified_chain"] == "":
        raise SystemExit("smoke: unqualified fallback must be refused")
    reports = {
        m: evaluate_tool_calls(m) for m in ("atlas-large", "nimbus-pro", "atlas-legacy")
    }
    gate = {m: qualifies(r) for m, r in reports.items()}
    if gate != {"atlas-large": True, "nimbus-pro": True, "atlas-legacy": False}:
        raise SystemExit(f"smoke: qualification changed: {gate}")
    healthy = run_suite(trials=8)
    heavy_safe = run_suite(trials=8, faults="heavy")
    heavy_naive = run_suite(trials=8, faults="heavy", idempotency=False)
    if heavy_safe.duplicate_effects != 0 or heavy_naive.duplicate_effects == 0:
        raise SystemExit("smoke: idempotency must remove duplicate effects")
    trace_spans = traced_run()["spans"]
    assert isinstance(trace_spans, list)
    failures = round((1 - heavy_safe.success_rate) * 80)
    return {
        "crash_resume": {"safe": safe, "unsafe": unsafe},
        "approvals": {
            "approve": approved["stop_reason"],
            "edit": edited["refunded_pence"],
            "reject": rejected["stop_reason"],
            "expired": expired["stop_reason"],
            "stale": stale["stop_reason"],
        },
        "fallback": fallback,
        "budgets": budget_flow(),
        "qualification": gate,
        "suites": {
            "healthy": {"success": healthy.success_rate, "pass_hat": healthy.pass_hat},
            "heavy": {
                "success": heavy_safe.success_rate,
                "pass_hat": heavy_safe.pass_hat,
            },
            "heavy_no_idempotency": {
                "success": heavy_naive.success_rate,
                "duplicates": heavy_naive.duplicate_effects,
            },
        },
        "error_budget": error_budget(0.95, 80, failures).__dict__,
        "trace_spans": len(trace_spans),
    }
