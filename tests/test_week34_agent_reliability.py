"""Week 34 agent reliability lab: contracts, retries, durable runs, approvals and trials."""

from __future__ import annotations

import json
import random
import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from labs.week_34.demo import main
from labs.week_34.evals import (
    TOOL_CALL_CASES,
    Exact,
    Expect,
    OneOf,
    Present,
    ToolCallCase,
    case_from_run,
    check_end_state,
    compound_success,
    error_budget,
    evaluate_tool_calls,
    match_trajectory,
    pass_at_k,
    pass_hat_k,
    qualifies,
    read,
    run_suite,
    run_trial,
    score_decision,
)
from labs.week_34.execution import RetryPolicy, ToolExecutor, VirtualClock
from labs.week_34.models import ApprovalDecision, Args, Scalar, ToolCall
from labs.week_34.planner import MODELS, ScriptedModel, intended_action
from labs.week_34.runtime import (
    AgentRunner,
    MemoryLog,
    ModelRouter,
    SimulatedCrash,
    SqliteLog,
    replay,
)
from labs.week_34.scenarios import (
    approval_flow,
    budget_flow,
    crash_and_resume,
    fallback_flow,
    traced_run,
)
from labs.week_34.tasks import TASKS, TASKS_BY_ID
from labs.week_34.tools import (
    TOOLS,
    Backend,
    FaultProfile,
    ToolFailure,
    validate_call,
)
from labs.week_34.tracing import tool_error_counts


def runner(backend: Backend | None = None, **kwargs: object) -> AgentRunner:
    model = ScriptedModel(MODELS["atlas-large"], "t")
    return AgentRunner(
        backend or Backend(),
        ModelRouter([model], frozenset({"atlas-large"})),
        MemoryLog(),
        **kwargs,  # type: ignore[arg-type]
    )


# -- tool contracts -----------------------------------------------------------


def test_schemas_are_strict_mode_compatible() -> None:
    for spec in TOOLS.values():
        schema = spec.json_schema()
        body = schema["input_schema"]
        assert isinstance(body, dict)
        assert body["additionalProperties"] is False
        assert body["required"] == list(spec.params)
        assert schema["strict"] is True


@pytest.mark.parametrize(
    ("tool", "args", "fragment"),
    [
        ("issue_refund", {"shipment_id": "PD-10001", "reason": "late"}, "missing"),
        (
            "issue_refund",
            {"shipment_id": "PD-10001", "amount_pence": "£6.40", "reason": "late"},
            "integer",
        ),
        (
            "issue_refund",
            {"shipment_id": "PD-10001", "amount_pence": True, "reason": "late"},
            "integer",
        ),
        (
            "issue_refund",
            {"shipment_id": "PD-10001", "amount_pence": 640, "reason": "sad"},
            "one of",
        ),
        ("get_shipment", {"shipment_id": "10001"}, "does not match"),
        ("get_shipment", {"shipment_id": "PD-10001", "priority": "high"}, "unexpected"),
        ("cancel_order", {}, "unknown tool"),
    ],
)
def test_validation_returns_repairable_messages(
    tool: str, args: dict[str, object], fragment: str
) -> None:
    errors = validate_call(tool, args)  # type: ignore[arg-type]
    assert any(fragment in error for error in errors), errors


def test_idempotent_write_returns_stored_result_and_rejects_reuse() -> None:
    backend = Backend()
    args: Args = {"shipment_id": "PD-10001", "amount_pence": 640, "reason": "late"}
    first, dedup_first = backend.call("issue_refund", dict(args), "k1")
    second, dedup_second = backend.call("issue_refund", dict(args), "k1")
    assert first == second and not dedup_first and dedup_second
    assert backend.refund_total("PD-10001") == 640
    with pytest.raises(ToolFailure) as error:
        backend.call("issue_refund", {**args, "amount_pence": 700}, "k1")
    assert error.value.kind == "conflict"


def test_backend_preconditions_are_not_retryable() -> None:
    backend = Backend()
    executor = ToolExecutor(backend, VirtualClock())
    over = ToolCall(
        tool="issue_refund",
        args={"shipment_id": "PD-10005", "amount_pence": 100, "reason": "late"},
    )
    outcome = executor.execute(over, "k", 60_000)
    assert outcome.error == "precondition_failed" and outcome.attempts == 1
    bad_date = ToolCall(
        tool="reschedule_delivery",
        args={"shipment_id": "PD-10002", "new_date": "2026-02-30"},
    )
    assert executor.execute(bad_date, "k2", 60_000).error == "precondition_failed"


# -- retries ------------------------------------------------------------------


def test_full_jitter_stays_under_the_capped_exponential() -> None:
    policy = RetryPolicy(base_ms=200, cap_ms=1_000)
    rng = random.Random(1)
    for retry_no, ceiling in [(0, 200), (1, 400), (2, 800), (3, 1_000), (6, 1_000)]:
        waits = [policy.backoff_ms(retry_no, rng) for _ in range(200)]
        assert 0 <= min(waits) and max(waits) <= ceiling


class Flaky(Backend):
    def __init__(self, failures: list[ToolFailure]) -> None:
        super().__init__()
        self.queue = failures

    def call(
        self, tool: str, args: Args, idempotency_key: str | None
    ) -> tuple[dict[str, Scalar], bool]:
        if self.queue:
            raise self.queue.pop(0)
        return super().call(tool, args, idempotency_key)


READ = ToolCall(tool="get_shipment", args={"shipment_id": "PD-10001"})
WRITE = ToolCall(
    tool="issue_refund",
    args={"shipment_id": "PD-10001", "amount_pence": 640, "reason": "late"},
)


def test_transient_failures_are_retried_then_succeed() -> None:
    backend = Flaky([ToolFailure("unavailable"), ToolFailure("timeout")])
    clock = VirtualClock()
    outcome = ToolExecutor(backend, clock).execute(READ, None, 60_000, "s")
    assert outcome.ok and outcome.attempts == 3
    assert clock.now_ms >= 2_000 + 50  # the timeout attempt cost its full timeout


def test_rate_limit_waits_at_least_retry_after() -> None:
    backend = Flaky([ToolFailure("rate_limited", retry_after_ms=1_500)])
    clock = VirtualClock()
    ToolExecutor(backend, clock).execute(READ, None, 60_000, "s")
    assert clock.waits and clock.waits[0] >= 1_500


def test_write_without_key_is_not_retried() -> None:
    backend = Flaky([ToolFailure("timeout")])
    outcome = ToolExecutor(backend, VirtualClock()).execute(WRITE, None, 60_000)
    assert outcome.error == "retry_not_allowed" and outcome.attempts == 1
    assert not backend.refunds


def test_retry_stops_when_the_deadline_cannot_be_met() -> None:
    backend = Flaky([ToolFailure("timeout")] * 3)
    clock = VirtualClock()
    outcome = ToolExecutor(backend, clock).execute(READ, None, 2_100, "s")
    assert outcome.error == "deadline_exceeded" and outcome.attempts == 1


def test_lost_ack_with_key_is_safe_and_without_stable_key_duplicates() -> None:
    lossy = FaultProfile("lossy", 1.0, ("lost_ack",))
    safe = Backend(faults=lossy)
    outcome = ToolExecutor(safe, VirtualClock(), RetryPolicy(max_attempts=2)).execute(
        WRITE, "stable", 60_000
    )
    assert len(safe.refunds) == 1  # the retry found the stored result
    assert outcome.ok and outcome.deduplicated and outcome.attempts == 2
    naive = Backend(faults=lossy)
    ToolExecutor(
        naive, VirtualClock(), RetryPolicy(max_attempts=2), rekey=True
    ).execute(WRITE, "stable", 60_000)
    assert len(naive.refunds) == 2


# -- planner and loop ---------------------------------------------------------


def test_policy_answers_for_every_task() -> None:
    for task in TASKS:
        backend = Backend()
        result = runner(backend).start(task, f"r-{task.task_id}")
        if task.needs_approval:
            assert result.stop_reason == "waiting_for_approval"
            continue
        assert check_end_state(task, backend) == [], task.task_id
        assert match_trajectory(result.tool_calls, task.expected_tools, "superset")


def test_scripted_model_is_deterministic() -> None:
    task = TASKS_BY_ID["late-refund"]
    history = [read("PD-10001")]
    model = ScriptedModel(MODELS["atlas-small"], "x")
    assert model.decide(task, history, 1) == model.decide(task, history, 1)


def test_invalid_arguments_feed_back_and_are_repaired() -> None:
    sloppy = replace(
        MODELS["atlas-large"], name="sloppy", p_format_error=1.0, p_repair=1.0
    )
    backend = Backend()
    result = AgentRunner(
        backend,
        ModelRouter([ScriptedModel(sloppy)], frozenset({"sloppy"})),
        MemoryLog(),
    ).start(TASKS_BY_ID["late-refund"], "repair")
    assert result.stop_reason == "completed" and result.repairs == 2
    assert backend.refund_total("PD-10001") == 640


def test_repair_budget_stops_a_model_that_never_fixes_arguments() -> None:
    stuck = replace(
        MODELS["atlas-large"], name="stuck", p_format_error=1.0, p_repair=0.0
    )
    result = AgentRunner(
        Backend(),
        ModelRouter([ScriptedModel(stuck)], frozenset({"stuck"})),
        MemoryLog(),
    ).start(TASKS_BY_ID["late-refund"], "stuck")
    assert result.stop_reason == "invalid_output" and result.repairs == 3


def test_budgets_stop_with_named_reasons() -> None:
    assert budget_flow() == {
        "repeated_read": "loop_detected",
        "two_step_budget": "step_budget",
        "cost_budget": "cost_budget",
    }


# -- durable execution --------------------------------------------------------


def test_crash_after_commit_resumes_without_a_second_refund() -> None:
    safe = crash_and_resume(True)
    assert safe["refunds_after_crash"] == 1 and safe["refunds_after_resume"] == 1
    assert safe["stop_reason"] == "completed"
    unsafe = crash_and_resume(False)
    assert unsafe["refunds_after_resume"] == 2 and unsafe["duplicate_effects"] == 1


def test_crash_before_tool_executes_exactly_once_on_resume(tmp_path: Path) -> None:
    task = TASKS_BY_ID["reschedule"]
    backend = Backend()
    log = SqliteLog(tmp_path / "e.sqlite")
    first = AgentRunner(
        backend,
        ModelRouter([ScriptedModel(MODELS["atlas-large"])], frozenset({"atlas-large"})),
        log,
    )
    with pytest.raises(SimulatedCrash):
        first.start(task, "r1", crash_at=("reschedule_delivery", "before_tool"))
    assert backend.applied_writes == 0
    result = first.resume(task, "r1")
    assert (
        result.stop_reason == "completed"
        and backend.reschedules["PD-10002"] == "2026-12-23"
    )
    assert backend.applied_writes == 2  # one reschedule, one message


def test_resume_replays_decisions_instead_of_asking_again() -> None:
    task = TASKS_BY_ID["late-refund"]
    backend = Backend()
    log = MemoryLog()
    model = ScriptedModel(MODELS["atlas-large"], "t")
    first = AgentRunner(backend, ModelRouter([model], frozenset({"atlas-large"})), log)
    with pytest.raises(SimulatedCrash):
        first.start(task, "r", crash_at=("send_message", "before_tool"))
    decisions_before = len(replay(log.read("r")).decisions)
    cost_before = replay(log.read("r")).cost_usd
    first.resume(task, "r")
    state = replay(log.read("r"))
    assert len(state.decisions) == decisions_before + 1  # only the final reply is new
    assert state.cost_usd > cost_before


def test_finished_runs_return_the_recorded_result() -> None:
    task = TASKS_BY_ID["status-only"]
    run = runner()
    first = run.start(task, "done")
    assert run.resume(task, "done") == first
    with pytest.raises(ValueError):
        run.start(task, "done")


def test_sqlite_log_refuses_duplicate_sequence_numbers(tmp_path: Path) -> None:
    log = SqliteLog(tmp_path / "e.sqlite")
    run = AgentRunner(
        Backend(),
        ModelRouter([ScriptedModel(MODELS["atlas-large"])], frozenset({"atlas-large"})),
        log,
    )
    run.start(TASKS_BY_ID["status-only"], "s")
    events = log.read("s")
    with pytest.raises(sqlite3.IntegrityError):
        log.append(events[0])


# -- human approval -----------------------------------------------------------


@pytest.mark.parametrize(
    ("action", "hours", "concurrent", "stop", "refunded"),
    [
        ("approve", 2, 0, "completed", 12_000),
        ("edit", 2, 0, "completed", 10_000),
        ("reject", 2, 0, "escalated", 0),
        ("approve", 6, 0, "escalated", 0),
        ("approve", 2, 2_000, "escalated", 0),
    ],
)
def test_approval_outcomes(
    action: str, hours: float, concurrent: int, stop: str, refunded: int
) -> None:
    result = approval_flow(action, hours, concurrent)  # type: ignore[arg-type]
    assert result["paused"] == "waiting_for_approval"
    assert result["stop_reason"] == stop
    assert result["refunded_pence"] == refunded


def test_waiting_run_stays_paused_without_a_decision() -> None:
    task = TASKS_BY_ID["lost-high-value"]
    backend = Backend()
    run = runner(backend)
    paused = run.start(task, "p")
    again = run.resume(task, "p")
    assert paused.stop_reason == again.stop_reason == "waiting_for_approval"
    assert not backend.refunds
    pending = paused.pending_approval or {}
    requested = pending["requested_at_ms"]
    assert isinstance(requested, int)
    assert pending["expires_at_ms"] == requested + 4 * 3_600_000


def test_reviewer_edit_cannot_change_the_shipment() -> None:
    task = TASKS_BY_ID["lost-high-value"]
    backend = Backend()
    run = runner(backend)
    run.start(task, "e")
    decision = ApprovalDecision(
        action="edit",
        reviewer="ops",
        decided_at_ms=1,
        edited_args={"shipment_id": "PD-10006", "amount_pence": 100, "reason": "lost"},
    )
    result = run.resume(task, "e", approval=decision)
    assert not backend.refunds and result.stop_reason == "escalated"


# -- fallbacks ----------------------------------------------------------------


def test_fallback_uses_only_qualified_models_and_degrades_to_a_person() -> None:
    result = fallback_flow()
    assert result["with_fallback"] == {
        "stop_reason": "completed",
        "models_used": ["nimbus-pro"],
        "elapsed_ms": result["with_fallback"]["elapsed_ms"],  # type: ignore[index]
    }
    assert result["no_model"] == {
        "stop_reason": "no_model_available",
        "tickets": 1,
        "refunds": 0,
    }
    assert "atlas-legacy" in str(result["unqualified_chain"])


# -- evaluation ---------------------------------------------------------------


def test_matchers_and_scoring() -> None:
    assert Exact(640).matches(640) and not Exact(640).matches("640")
    assert not Exact(1).matches(True)
    assert OneOf(("a", "b")).matches("b") and not Present().matches("  ")
    case = ToolCallCase(
        "c",
        "late-refund",
        (),
        Expect("get_shipment", {"shipment_id": Exact("PD-10001")}),
    )
    good = ToolCall(tool="get_shipment", args={"shipment_id": "PD-10001"})
    extra = ToolCall(tool="get_shipment", args={"shipment_id": "PD-10001", "x": "y"})
    assert score_decision(case, good) == (True, True, True)
    assert score_decision(case, extra) == (True, False, False)
    assert score_decision(case, None) == (False, False, True)


def test_tool_call_cases_match_the_policy() -> None:
    for case in TOOL_CALL_CASES:
        action = intended_action(TASKS_BY_ID[case.task_id], list(case.history))
        call = action if isinstance(action, ToolCall) else None
        assert score_decision(case, call)[:2] == (True, True), case.case_id


def test_qualification_separates_models() -> None:
    reports = {name: evaluate_tool_calls(name) for name in MODELS}
    assert {name: qualifies(r) for name, r in reports.items()} == {
        "atlas-large": True,
        "atlas-small": False,
        "nimbus-pro": True,
        "atlas-legacy": False,
    }
    assert (
        reports["atlas-legacy"].argument_accuracy
        < reports["atlas-large"].argument_accuracy
    )


@pytest.mark.parametrize(
    ("actual", "mode", "expected"),
    [
        (("a", "b", "c"), "strict", True),
        (("a", "c", "b"), "strict", False),
        (("a", "c", "b"), "unordered", True),
        (("a", "b"), "subset", True),
        (("a", "b", "d"), "subset", False),
        (("a", "x", "b", "c"), "superset", True),
        (("b", "a", "c"), "superset", False),
    ],
)
def test_trajectory_modes(actual: tuple[str, ...], mode: str, expected: bool) -> None:
    assert match_trajectory(actual, ("a", "b", "c"), mode) is expected  # type: ignore[arg-type]


def test_pass_at_k_and_pass_hat_k() -> None:
    assert pass_at_k(8, 8, 8) == pass_hat_k(8, 8, 8) == 1.0
    assert pass_hat_k(8, 7, 8) == 0.0 and pass_at_k(8, 1, 8) == 1.0
    assert pass_at_k(4, 2, 1) == pass_hat_k(4, 2, 1) == 0.5
    assert pass_hat_k(4, 2, 2) == pytest.approx(1 / 6)
    assert pass_at_k(4, 2, 2) == pytest.approx(5 / 6)
    with pytest.raises(ValueError):
        pass_hat_k(4, 5, 2)
    assert compound_success(0.95, 10) == pytest.approx(0.5987, abs=1e-4)


def test_error_budget() -> None:
    budget = error_budget(0.95, 200, 15)
    assert budget.allowed_failures == 10 and budget.remaining == -5
    assert budget.burn_rate == 1.5
    with pytest.raises(ValueError):
        error_budget(1.0, 10, 0)


def test_suite_reports_consistency_and_idempotency_effect() -> None:
    healthy = run_suite(trials=4, ks=(1, 4))
    assert healthy.success_rate == 1.0 and healthy.pass_hat == {1: 1.0, 4: 1.0}
    safe = run_suite(trials=8, faults="heavy")
    naive = run_suite(trials=8, faults="heavy", idempotency=False)
    assert safe.duplicate_effects == 0 < naive.duplicate_effects
    assert naive.pass_hat[8] < naive.pass_at[8]
    small = run_suite(trials=8, models=("atlas-small",))
    assert small.pass_hat[8] < small.pass_hat[1] < 1.0


def test_trial_with_approval_resumes_through_reviewer() -> None:
    result = run_trial(TASKS_BY_ID["lost-high-value"], 0)
    assert result.success and result.approvals == 1


def test_production_failure_becomes_a_regression_case() -> None:
    task = TASKS_BY_ID["late-refund"]
    log = MemoryLog()
    run = AgentRunner(
        Backend(),
        ModelRouter(
            [ScriptedModel(MODELS["atlas-large"], "t")], frozenset({"atlas-large"})
        ),
        log,
    )
    run.start(task, "prod")
    case = case_from_run(
        "prod-step-1",
        task,
        log.read("prod"),
        1,
        Expect(
            "issue_refund",
            {
                "amount_pence": Exact(640),
                "shipment_id": Exact("PD-10001"),
                "reason": Exact("late"),
            },
        ),
    )
    assert [o.call.tool for o in case.history] == ["get_shipment"]


# -- tracing and CLI ----------------------------------------------------------


def test_spans_follow_genai_conventions() -> None:
    trace = traced_run()
    spans = trace["spans"]
    assert isinstance(spans, list)
    root = spans[0]
    assert root["name"] == "invoke_agent parceldesk" and root["parent_id"] is None
    tools = [
        s for s in spans if s["attributes"]["gen_ai.operation.name"] == "execute_tool"
    ]
    assert tools and all(
        s["name"] == f"execute_tool {s['attributes']['gen_ai.tool.name']}"
        for s in tools
    )
    assert all(s["kind"] == "INTERNAL" for s in spans)
    assert all("gen_ai.tool.call.arguments" not in s["attributes"] for s in tools)
    chats = [s for s in spans if s["attributes"]["gen_ai.operation.name"] == "chat"]
    assert all(s["attributes"]["gen_ai.usage.input_tokens"] > 0 for s in chats)
    assert max(s["attributes"]["parceldesk.attempts"] for s in tools) > 1


def test_tool_error_counts_group_by_tool_and_type() -> None:
    from labs.week_34.tracing import Span

    spans = [
        Span(
            "execute_tool a",
            "1",
            None,
            0,
            attributes={
                "gen_ai.operation.name": "execute_tool",
                "gen_ai.tool.name": "a",
                "error.type": "timeout",
            },
        ),
        Span(
            "execute_tool a",
            "2",
            None,
            0,
            attributes={
                "gen_ai.operation.name": "execute_tool",
                "gen_ai.tool.name": "a",
                "error.type": "timeout",
            },
        ),
        Span(
            "chat m",
            "3",
            None,
            0,
            attributes={"gen_ai.operation.name": "chat", "error.type": "x"},
        ),
    ]
    assert tool_error_counts(spans) == {("a", "timeout"): 2}


def test_cli_smoke_and_trials(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["smoke"]) == 0
    smoke = json.loads(capsys.readouterr().out)
    assert smoke["qualification"]["atlas-legacy"] is False
    assert main(["trials", "--trials", "2", "--faults", "light"]) == 0
    trials = json.loads(capsys.readouterr().out)
    assert trials["trials"] == 2 and trials["faults"] == "light"
