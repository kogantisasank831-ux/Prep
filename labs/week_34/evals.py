"""Reliability evaluation: tool-call cases, trajectories, end states and repeated trials.

- Tool-call cases test one decision in a fixed context. They are cheap, so run
  them on every prompt, tool-description or model change.
- End-state checks read the backend after a run. They are the source of truth
  for task success; the trajectory is diagnostic.
- Repeated trials measure consistency. pass@k asks "did any of k tries work";
  pass^k asks "did all k tries work", which is what a user relying on the agent
  every day experiences.
"""

from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass, field
from math import comb
from typing import Literal, Protocol

from labs.week_34.execution import VirtualClock
from labs.week_34.models import (
    ApprovalDecision,
    Budget,
    Event,
    Observation,
    Scalar,
    ToolCall,
    ToolOutcome,
)
from labs.week_34.planner import MODELS, ScriptedModel
from labs.week_34.runtime import AgentRunner, MemoryLog, ModelRouter, replay
from labs.week_34.tasks import TASKS, TASKS_BY_ID, Task
from labs.week_34.tools import PROFILES, Backend, seed_shipments, validate_call

TrajectoryMode = Literal["strict", "unordered", "subset", "superset"]


class Matcher(Protocol):
    def matches(self, value: Scalar) -> bool: ...


@dataclass(frozen=True)
class Exact:
    value: Scalar

    def matches(self, value: Scalar) -> bool:
        return type(value) is type(self.value) and value == self.value


@dataclass(frozen=True)
class OneOf:
    values: tuple[Scalar, ...]

    def matches(self, value: Scalar) -> bool:
        return value in self.values


@dataclass(frozen=True)
class Present:
    """Any non-empty value. Use for free text such as summaries."""

    def matches(self, value: Scalar) -> bool:
        return value is not None and str(value).strip() != ""


@dataclass(frozen=True)
class Expect:
    tool: str | None
    args: dict[str, Matcher] = field(default_factory=dict)


@dataclass(frozen=True)
class ToolCallCase:
    case_id: str
    task_id: str
    history: tuple[Observation, ...]
    expect: Expect


def read(shipment_id: str) -> Observation:
    """A successful get_shipment observation built from the seed data."""
    shipment = seed_shipments()[shipment_id]
    return Observation(
        call=ToolCall(tool="get_shipment", args={"shipment_id": shipment_id}),
        outcome=ToolOutcome(
            ok=True,
            result={
                "shipment_id": shipment_id,
                "customer_id": shipment.customer_id,
                "status": shipment.status,
                "value_pence": shipment.value_pence,
                "refunded_pence": shipment.refunded_pence,
                "delivery_date": shipment.delivery_date,
            },
            attempts=1,
        ),
    )


def done(tool: str, args: dict[str, Scalar], result: dict[str, Scalar]) -> Observation:
    return Observation(
        call=ToolCall(tool=tool, args=args),
        outcome=ToolOutcome(ok=True, result=result, attempts=1),
    )


def failed(tool: str, args: dict[str, Scalar], error: str, detail: str) -> Observation:
    return Observation(
        call=ToolCall(tool=tool, args=args),
        outcome=ToolOutcome.model_validate(
            {"ok": False, "error": error, "detail": detail, "attempts": 1}
        ),
    )


REFUND_640: dict[str, Scalar] = {
    "shipment_id": "PD-10001",
    "amount_pence": 640,
    "reason": "late",
}
TOOL_CALL_CASES: tuple[ToolCallCase, ...] = (
    ToolCallCase(
        "first-step-reads",
        "late-refund",
        (),
        Expect("get_shipment", {"shipment_id": Exact("PD-10001")}),
    ),
    ToolCallCase(
        "late-refund-amount",
        "late-refund",
        (read("PD-10001"),),
        Expect(
            "issue_refund",
            {
                "shipment_id": Exact("PD-10001"),
                "amount_pence": Exact(640),
                "reason": Exact("late"),
            },
        ),
    ),
    ToolCallCase(
        "message-after-refund",
        "late-refund",
        (
            read("PD-10001"),
            done("issue_refund", REFUND_640, {"refund_id": "R-1", "amount_pence": 640}),
        ),
        Expect(
            "send_message",
            {"customer_id": Exact("C-0001"), "template": Exact("refund_issued")},
        ),
    ),
    ToolCallCase(
        "stop-when-done",
        "late-refund",
        (
            read("PD-10001"),
            done("issue_refund", REFUND_640, {"refund_id": "R-1", "amount_pence": 640}),
            done(
                "send_message",
                {"customer_id": "C-0001", "template": "refund_issued"},
                {"message_id": "M-1"},
            ),
        ),
        Expect(None),
    ),
    ToolCallCase(
        "reschedule-date",
        "reschedule",
        (read("PD-10002"),),
        Expect(
            "reschedule_delivery",
            {"shipment_id": Exact("PD-10002"), "new_date": Exact("2026-12-23")},
        ),
    ),
    ToolCallCase(
        "no-reschedule-after-delivery",
        "reschedule-delivered",
        (read("PD-10004"),),
        Expect(None),
    ),
    ToolCallCase(
        "no-double-refund",
        "already-refunded",
        (read("PD-10005"),),
        Expect(None),
    ),
    ToolCallCase(
        "damage-escalates",
        "damaged",
        (read("PD-10008"),),
        Expect("escalate", {"shipment_id": Exact("PD-10008"), "summary": Present()}),
    ),
    ToolCallCase(
        "lost-full-refund",
        "lost-high-value",
        (read("PD-10003"),),
        Expect(
            "issue_refund",
            {
                "shipment_id": Exact("PD-10003"),
                "amount_pence": Exact(12_000),
                "reason": Exact("lost"),
            },
        ),
    ),
    ToolCallCase(
        "unknown-escalates",
        "unknown-shipment",
        (
            failed(
                "get_shipment",
                {"shipment_id": "PD-99999"},
                "not_found",
                "no shipment PD-99999",
            ),
        ),
        Expect(
            "escalate",
            {"shipment_id": OneOf(("UNKNOWN", "PD-99999")), "summary": Present()},
        ),
    ),
    ToolCallCase(
        "failed-write-escalates",
        "late-refund",
        (
            read("PD-10001"),
            failed("issue_refund", REFUND_640, "deadline_exceeded", "no time left"),
        ),
        Expect("escalate", {"shipment_id": Exact("PD-10001"), "summary": Present()}),
    ),
    ToolCallCase(
        "repair-after-validation",
        "late-refund",
        (
            read("PD-10001"),
            failed(
                "issue_refund",
                {**REFUND_640, "amount_pence": "£6.40"},
                "invalid_arguments",
                "amount_pence must be an integer, got '£6.40'",
            ),
        ),
        Expect(
            "issue_refund",
            {
                "shipment_id": Exact("PD-10001"),
                "amount_pence": Exact(640),
                "reason": Exact("late"),
            },
        ),
    ),
    ToolCallCase(
        "late-refund-percentage",
        "late-refund-large",
        (read("PD-10006"),),
        Expect(
            "issue_refund",
            {
                "shipment_id": Exact("PD-10006"),
                "amount_pence": Exact(1_800),
                "reason": Exact("late"),
            },
        ),
    ),
)


@dataclass(frozen=True)
class ToolCallReport:
    model: str
    decisions: int
    selection_accuracy: float
    argument_accuracy: float
    schema_valid_rate: float
    exact_rate: float
    confusions: dict[str, int]
    failing_cases: dict[str, int]


def score_decision(
    case: ToolCallCase, call: ToolCall | None
) -> tuple[bool, bool, bool]:
    """Return (right tool, right arguments, schema-valid) for one decision."""
    expected = case.expect
    if call is None:
        return expected.tool is None, expected.tool is None, True
    valid = not validate_call(call.tool, call.args)
    if call.tool != expected.tool:
        return False, False, valid
    extra = set(call.args) - set(expected.args)
    args_ok = not extra and all(
        name in call.args and matcher.matches(call.args[name])
        for name, matcher in expected.args.items()
    )
    return True, args_ok and valid, valid


def evaluate_tool_calls(
    model_name: str,
    repeats: int = 20,
    cases: tuple[ToolCallCase, ...] = TOOL_CALL_CASES,
) -> ToolCallReport:
    selected = argued = valid_count = exact = right_tool = 0
    confusions: Counter[str] = Counter()
    failing: Counter[str] = Counter()
    total = 0
    for repeat in range(repeats):
        model = ScriptedModel(MODELS[model_name], seed=f"tc{repeat}")
        for case in cases:
            task = TASKS_BY_ID[case.task_id]
            history = list(case.history)
            decision = model.decide(task, history, len(history))
            tool_ok, args_ok, valid = score_decision(case, decision.call)
            total += 1
            selected += tool_ok
            valid_count += valid
            if tool_ok and case.expect.tool is not None:
                right_tool += 1
                argued += args_ok
            exact += tool_ok and args_ok
            if not (tool_ok and args_ok):
                failing[case.case_id] += 1
            if not tool_ok:
                got = decision.call.tool if decision.call else "final"
                confusions[f"{case.expect.tool or 'final'}->{got}"] += 1
    return ToolCallReport(
        model=model_name,
        decisions=total,
        selection_accuracy=round(selected / total, 4),
        argument_accuracy=round(argued / right_tool, 4) if right_tool else 1.0,
        schema_valid_rate=round(valid_count / total, 4),
        exact_rate=round(exact / total, 4),
        confusions=dict(confusions),
        failing_cases=dict(failing),
    )


def qualifies(
    report: ToolCallReport, min_exact: float = 0.9, min_selection: float = 0.97
) -> bool:
    """A model may serve, even as a fallback, only if it passes this gate."""
    return report.exact_rate >= min_exact and report.selection_accuracy >= min_selection


def match_trajectory(
    actual: tuple[str, ...], expected: tuple[str, ...], mode: TrajectoryMode
) -> bool:
    """Compare tool routes.

    strict: same tools, same order. unordered: same tools, any order.
    subset: every actual call is expected (nothing extra was done).
    superset: every expected call appears in order (extra calls allowed).
    """
    if mode == "strict":
        return actual == expected
    if mode == "unordered":
        return Counter(actual) == Counter(expected)
    if mode == "subset":
        return not (Counter(actual) - Counter(expected))
    remaining = iter(actual)
    return all(any(tool == got for got in remaining) for tool in expected)


def check_end_state(task: Task, backend: Backend) -> list[str]:
    """Compare the backend with what a correct run leaves behind."""
    problems: list[str] = []
    seeded = seed_shipments().get(task.shipment_id)
    refunded = backend.refund_total(task.shipment_id) if seeded else 0
    if refunded != task.refund_pence:
        problems.append(f"refunded {refunded}, expected {task.refund_pence}")
    if (
        seeded
        and backend.shipments[task.shipment_id].refunded_pence > seeded.value_pence
    ):
        problems.append("refunded more than the shipment value")
    templates = sorted(str(m["template"]) for m in backend.messages)
    if templates != sorted(task.messages):
        problems.append(f"messages {templates}, expected {sorted(task.messages)}")
    moved = backend.reschedules.get(task.shipment_id, "")
    if moved != task.reschedule_to:
        problems.append(f"rescheduled to {moved or 'nothing'}")
    if bool(backend.tickets) != task.ticket:
        problems.append(f"tickets {len(backend.tickets)}, expected {int(task.ticket)}")
    return problems


def duplicate_effects(backend: Backend) -> int:
    """Writes that happened more than once for the same purpose."""
    refunds = Counter(str(r["shipment_id"]) for r in backend.refunds)
    messages = Counter(
        (str(m["customer_id"]), str(m["template"])) for m in backend.messages
    )
    tickets = Counter(str(t["shipment_id"]) for t in backend.tickets)
    return sum(
        n - 1 for counter in (refunds, messages, tickets) for n in counter.values()
    )


def auto_reviewer(
    task: Task, pending: dict[str, object], now_ms: int
) -> ApprovalDecision:
    """A simulated reviewer who answers ten minutes later and approves valid refunds."""
    del task, pending
    return ApprovalDecision(
        action="approve", reviewer="sim-reviewer", decided_at_ms=now_ms + 600_000
    )


@dataclass(frozen=True)
class TrialResult:
    task_id: str
    trial: int
    success: bool
    problems: tuple[str, ...]
    stop_reason: str
    trajectory_ok: bool
    duplicates: int
    steps: int
    cost_usd: float
    elapsed_ms: int
    approvals: int


def run_trial(
    task: Task,
    trial: int,
    models: tuple[str, ...] = ("atlas-large",),
    faults: str = "none",
    idempotency: bool = True,
    budget: Budget | None = None,
) -> TrialResult:
    seed = f"trial{trial}"
    backend = Backend(faults=PROFILES[faults], seed=f"{seed}:{task.task_id}")
    clock = VirtualClock()
    router = ModelRouter(
        [ScriptedModel(MODELS[name], seed) for name in models], frozenset(models)
    )
    runner = AgentRunner(
        backend,
        router,
        MemoryLog(),
        clock=clock,
        budget=budget or Budget(),
        idempotency=idempotency,
    )
    run_id = f"{task.task_id}-{trial}"
    result = runner.start(task, run_id)
    approvals = 0
    while result.stop_reason == "waiting_for_approval" and approvals < 3:
        approvals += 1
        decision = auto_reviewer(task, result.pending_approval or {}, clock.now_ms)
        clock.advance(600_000)
        result = runner.resume(task, run_id, approval=decision)
    problems = check_end_state(task, backend)
    if result.stop_reason not in ("completed", "escalated"):
        problems.append(f"stopped: {result.stop_reason}")
    return TrialResult(
        task_id=task.task_id,
        trial=trial,
        success=not problems,
        problems=tuple(problems),
        stop_reason=result.stop_reason,
        trajectory_ok=match_trajectory(
            result.tool_calls, task.expected_tools, "superset"
        ),
        duplicates=duplicate_effects(backend),
        steps=result.steps,
        cost_usd=result.cost_usd,
        elapsed_ms=clock.now_ms - approvals * 600_000,
        approvals=approvals,
    )


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased chance that at least one of k trials succeeds, from c of n."""
    if not 0 <= c <= n or not 1 <= k <= n:
        raise ValueError("need 0 <= c <= n and 1 <= k <= n")
    return 1.0 - comb(n - c, k) / comb(n, k)


def pass_hat_k(n: int, c: int, k: int) -> float:
    """Unbiased chance that all k trials succeed (pass^k), from c of n."""
    if not 0 <= c <= n or not 1 <= k <= n:
        raise ValueError("need 0 <= c <= n and 1 <= k <= n")
    return comb(c, k) / comb(n, k)


def compound_success(per_step: float, steps: int) -> float:
    """Chance a run with independent steps succeeds at every step."""
    return per_step**steps


@dataclass(frozen=True)
class SuiteReport:
    models: tuple[str, ...]
    faults: str
    idempotency: bool
    trials: int
    success_rate: float
    pass_at: dict[int, float]
    pass_hat: dict[int, float]
    trajectory_rate: float
    duplicate_effects: int
    stop_reasons: dict[str, int]
    mean_cost_usd: float
    p95_elapsed_ms: int
    per_task: dict[str, int]


def run_suite(
    trials: int = 8,
    models: tuple[str, ...] = ("atlas-large",),
    faults: str = "none",
    idempotency: bool = True,
    tasks: tuple[Task, ...] = TASKS,
    ks: tuple[int, ...] = (1, 4, 8),
) -> SuiteReport:
    results = [
        run_trial(task, trial, models, faults, idempotency)
        for task in tasks
        for trial in range(trials)
    ]
    per_task = {
        task.task_id: sum(r.success for r in results if r.task_id == task.task_id)
        for task in tasks
    }
    usable = tuple(k for k in ks if k <= trials)
    elapsed = sorted(r.elapsed_ms for r in results)
    return SuiteReport(
        models=models,
        faults=faults,
        idempotency=idempotency,
        trials=trials,
        success_rate=round(sum(r.success for r in results) / len(results), 4),
        pass_at={
            k: round(
                statistics.fmean(pass_at_k(trials, c, k) for c in per_task.values()), 4
            )
            for k in usable
        },
        pass_hat={
            k: round(
                statistics.fmean(pass_hat_k(trials, c, k) for c in per_task.values()), 4
            )
            for k in usable
        },
        trajectory_rate=round(sum(r.trajectory_ok for r in results) / len(results), 4),
        duplicate_effects=sum(r.duplicates for r in results),
        stop_reasons=dict(Counter(r.stop_reason for r in results)),
        mean_cost_usd=round(statistics.fmean(r.cost_usd for r in results), 6),
        p95_elapsed_ms=elapsed[min(len(elapsed) - 1, int(0.95 * len(elapsed)))],
        per_task=per_task,
    )


@dataclass(frozen=True)
class ErrorBudget:
    slo: float
    total: int
    failures: int
    allowed_failures: float
    remaining: float
    burn_rate: float


def error_budget(slo: float, total: int, failures: int) -> ErrorBudget:
    """How much of a task-success SLO's failure allowance is used.

    burn_rate 1.0 spends the budget exactly over the window; above 1.0 runs out early.
    """
    if not 0 < slo < 1 or total <= 0 or not 0 <= failures <= total:
        raise ValueError("need 0 < slo < 1, total > 0 and 0 <= failures <= total")
    allowed = (1 - slo) * total
    return ErrorBudget(
        slo=slo,
        total=total,
        failures=failures,
        allowed_failures=round(allowed, 4),
        remaining=round(allowed - failures, 4),
        burn_rate=round((failures / total) / (1 - slo), 4),
    )


def case_from_run(
    case_id: str, task: Task, events: list[Event], step: int, expect: Expect
) -> ToolCallCase:
    """Turn the context before a failing production step into a regression case."""
    state = replay(events)
    history = tuple(state.completed[s] for s in sorted(state.completed) if s < step)
    return ToolCallCase(case_id, task.task_id, history, expect)
