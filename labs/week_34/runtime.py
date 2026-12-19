"""A durable agent loop: every decision and effect is logged, so a run can resume.

Rules the runner keeps:
- Model decisions are recorded once and replayed on resume, never re-asked.
- A tool step is logged as requested before it runs and completed after. A
  requested step with no completion is re-run with the same idempotency key.
- Refunds over the threshold pause the run until a reviewer decides. The pause
  is durable: the process can stop and resume hours later.
- An approval is checked again before the write: it must not be expired and
  the shipment must not have changed since the request.
- Budgets (steps, cost, active time, repairs, repeated calls) stop the loop
  with a named reason instead of letting it run on.
"""

from __future__ import annotations

import itertools
import json
import logging
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Protocol

from labs.week_34.execution import RetryPolicy, ToolExecutor, VirtualClock
from labs.week_34.models import (
    ApprovalDecision,
    Budget,
    Decision,
    Event,
    EventKind,
    Observation,
    RunResult,
    StopReason,
    ToolCall,
    ToolOutcome,
)
from labs.week_34.planner import ModelUnavailable, ScriptedModel
from labs.week_34.tasks import Task
from labs.week_34.tools import (
    APPROVAL_THRESHOLD_PENCE,
    TOOLS,
    Backend,
    args_hash,
    canonical,
    validate_call,
)
from labs.week_34.tracing import Span, Tracer

LOGGER = logging.getLogger(__name__)
_NAIVE_KEYS = itertools.count()
CrashPoint = Literal["before_tool", "after_tool"]


class SimulatedCrash(Exception):
    """The worker died. Whatever was logged before this point survives."""


class EventLog(Protocol):
    def append(self, event: Event) -> None: ...

    def read(self, run_id: str) -> list[Event]: ...


class MemoryLog:
    def __init__(self) -> None:
        self._events: list[Event] = []

    def append(self, event: Event) -> None:
        self._events.append(event)

    def read(self, run_id: str) -> list[Event]:
        return [event for event in self._events if event.run_id == run_id]


class SqliteLog:
    """Append-only event store. (run_id, seq) is unique, so a double write fails."""

    def __init__(self, path: Path | str) -> None:
        self._db = sqlite3.connect(str(path))
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS events (run_id TEXT, seq INTEGER, "
            "body TEXT, PRIMARY KEY (run_id, seq))"
        )
        self._db.commit()

    def append(self, event: Event) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO events VALUES (?, ?, ?)",
                (event.run_id, event.seq, event.model_dump_json()),
            )

    def read(self, run_id: str) -> list[Event]:
        rows = self._db.execute(
            "SELECT body FROM events WHERE run_id = ? ORDER BY seq", (run_id,)
        ).fetchall()
        return [Event.model_validate_json(row[0]) for row in rows]

    def close(self) -> None:
        self._db.close()


class NoModelAvailable(Exception):
    """Every qualified model failed for this step."""


@dataclass
class ModelRouter:
    """Try models in order. Only models that passed qualification may serve."""

    models: list[ScriptedModel]
    qualified: frozenset[str]
    retries_per_model: int = 1
    model_timeout_ms: int = 3_000

    def __post_init__(self) -> None:
        unqualified = [m.name for m in self.models if m.name not in self.qualified]
        if unqualified:
            raise ValueError(f"unqualified fallback models: {unqualified}")
        if not self.models:
            raise ValueError("at least one model is required")

    def decide(
        self,
        task: Task,
        history: list[Observation],
        step: int,
        clock: VirtualClock,
    ) -> tuple[Decision, float]:
        for model in self.models:
            for attempt in range(self.retries_per_model + 1):
                try:
                    decision = model.decide(task, history, step, attempt)
                except ModelUnavailable:
                    clock.advance(self.model_timeout_ms)
                    LOGGER.info("model %s unavailable at step %s", model.name, step)
                    continue
                return decision, model.cost(decision)
        raise NoModelAvailable(f"step {step}")


@dataclass
class Replay:
    """State rebuilt from the event log."""

    task_id: str = ""
    decisions: dict[int, Decision] = field(default_factory=dict)
    requested: dict[int, tuple[ToolCall, str | None]] = field(default_factory=dict)
    completed: dict[int, Observation] = field(default_factory=dict)
    approval_requests: dict[int, dict[str, object]] = field(default_factory=dict)
    approvals: dict[int, ApprovalDecision] = field(default_factory=dict)
    finished: RunResult | None = None
    cost_usd: float = 0.0
    seq: int = 0
    executions: int = 0

    @property
    def history(self) -> list[Observation]:
        return [self.completed[step] for step in sorted(self.completed)]


def replay(events: list[Event]) -> Replay:
    state = Replay()
    for event in events:
        state.seq = event.seq + 1
        payload = event.payload
        if event.kind == "run_started":
            state.task_id = str(payload["task_id"])
        elif event.kind == "model_decided":
            state.decisions[event.step] = Decision.model_validate(payload["decision"])
            state.cost_usd += float(str(payload["cost_usd"]))
        elif event.kind == "tool_requested":
            call = ToolCall.model_validate(payload["call"])
            key = payload.get("key")
            state.requested[event.step] = (call, None if key is None else str(key))
            state.executions += 1
        elif event.kind == "tool_completed":
            state.completed[event.step] = Observation.model_validate(
                payload["observation"]
            )
        elif event.kind == "approval_requested":
            state.approval_requests[event.step] = dict(payload)
        elif event.kind == "approval_decided":
            state.approvals[event.step] = ApprovalDecision.model_validate(
                payload["decision"]
            )
        elif event.kind == "run_finished":
            data = json.loads(str(payload["result"]))
            for name in ("tool_calls", "models_used", "notes"):
                data[name] = tuple(data[name])
            state.finished = RunResult(**data)
    return state


@dataclass
class AgentRunner:
    backend: Backend
    router: ModelRouter
    log: EventLog
    clock: VirtualClock = field(default_factory=VirtualClock)
    budget: Budget = field(default_factory=Budget)
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    idempotency: bool = True
    approval_ttl_ms: int = 4 * 3_600_000
    tracer: Tracer | None = None

    def start(
        self, task: Task, run_id: str, crash_at: tuple[str, CrashPoint] | None = None
    ) -> RunResult:
        if self.log.read(run_id):
            raise ValueError(f"run {run_id} already exists; use resume")
        self._append(run_id, 0, "run_started", 0, {"task_id": task.task_id})
        return self._run(task, run_id, None, crash_at)

    def resume(
        self,
        task: Task,
        run_id: str,
        approval: ApprovalDecision | None = None,
        crash_at: tuple[str, CrashPoint] | None = None,
    ) -> RunResult:
        state = replay(self.log.read(run_id))
        if state.task_id != task.task_id:
            raise ValueError("run belongs to a different task")
        if state.finished is not None:
            return state.finished
        return self._run(task, run_id, approval, crash_at)

    # -- internals ---------------------------------------------------------

    def _append(
        self,
        run_id: str,
        seq: int,
        kind: EventKind,
        step: int,
        payload: dict[str, object],
    ) -> None:
        self.log.append(
            Event(
                run_id=run_id,
                seq=seq,
                kind=kind,
                step=step,
                at_ms=self.clock.now_ms,
                payload=payload,
            )
        )

    def _record(
        self, run_id: str, kind: EventKind, step: int, payload: dict[str, object]
    ) -> Replay:
        seq = replay(self.log.read(run_id)).seq
        self._append(run_id, seq, kind, step, payload)
        return replay(self.log.read(run_id))

    def _run(
        self,
        task: Task,
        run_id: str,
        approval: ApprovalDecision | None,
        crash_at: tuple[str, CrashPoint] | None,
    ) -> RunResult:
        if self.tracer is None:
            return self._loop(task, run_id, approval, crash_at, None)
        with self.tracer.span(
            "invoke_agent parceldesk",
            **{
                "gen_ai.operation.name": "invoke_agent",
                "gen_ai.agent.name": "parceldesk",
                "gen_ai.conversation.id": run_id,
            },
        ) as root:
            result = self._loop(task, run_id, approval, crash_at, root)
            root.set("parceldesk.stop_reason", result.stop_reason)
            if result.stop_reason not in (
                "completed",
                "escalated",
                "waiting_for_approval",
            ):
                root.fail(result.stop_reason)
            return result

    def _loop(
        self,
        task: Task,
        run_id: str,
        approval: ApprovalDecision | None,
        crash_at: tuple[str, CrashPoint] | None,
        root: Span | None,
    ) -> RunResult:
        deadline = self.clock.now_ms + self.budget.deadline_ms
        segment_start = self.clock.now_ms
        executor = ToolExecutor(
            self.backend,
            self.clock,
            self.retry,
            seed=run_id,
            rekey=not self.idempotency,
        )
        state = replay(self.log.read(run_id))
        step = 0
        while True:
            state = replay(self.log.read(run_id))
            history = [state.completed[s] for s in sorted(state.completed) if s < step]
            if step in state.completed:
                step += 1
                continue
            stop = self._budget_stop(state, step, deadline)
            if stop is not None:
                return self._finish(run_id, step, stop, "", segment_start)
            decision = state.decisions.get(step)
            if decision is None:
                try:
                    decision = self._decide(task, history, step)
                except NoModelAvailable:
                    return self._degrade(
                        task, run_id, step, executor, deadline, segment_start
                    )
                cost = self.router.models[0].cost(decision)
                for model in self.router.models:
                    if model.name == decision.model:
                        cost = model.cost(decision)
                state = self._record(
                    run_id,
                    "model_decided",
                    step,
                    {"decision": decision.model_dump(mode="json"), "cost_usd": cost},
                )
            if decision.final is not None:
                escalated = any(
                    o.call.tool == "escalate" and o.outcome.ok for o in history
                )
                reason: StopReason = "escalated" if escalated else "completed"
                return self._finish(run_id, step, reason, decision.final, segment_start)
            assert decision.call is not None
            call = decision.call
            errors = validate_call(call.tool, call.args)
            if errors:
                kind = "unknown_tool" if call.tool not in TOOLS else "invalid_arguments"
                outcome = ToolOutcome.model_validate(
                    {"ok": False, "error": kind, "detail": "; ".join(errors)}
                )
                self._complete(run_id, step, call, outcome)
                repairs = self._repairs(run_id)
                if repairs > self.budget.max_repairs:
                    return self._finish(
                        run_id, step + 1, "invalid_output", "", segment_start
                    )
                step += 1
                continue
            if self._is_loop(history, call):
                return self._finish(run_id, step, "loop_detected", "", segment_start)
            if self._needs_approval(call):
                gate = self._approval_gate(run_id, step, call, history, approval)
                if isinstance(gate, RunResult):
                    return gate
                if isinstance(gate, ToolOutcome):
                    self._complete(run_id, step, call, gate)
                    step += 1
                    continue
                call = gate
            state = replay(self.log.read(run_id))
            if step in state.requested:
                call, key = state.requested[step]
            else:
                key = (
                    f"{run_id}:{step}"
                    if TOOLS[call.tool].side_effect == "write"
                    else None
                )
                self._record(
                    run_id,
                    "tool_requested",
                    step,
                    {"call": call.model_dump(mode="json"), "key": key},
                )
            if key is not None and not self.idempotency:
                # Bug switch: a key minted per execution, as a naive client does.
                key = f"{key}:{next(_NAIVE_KEYS)}"
            if crash_at == (call.tool, "before_tool"):
                raise SimulatedCrash(f"before {call.tool} at step {step}")
            outcome = self._execute(executor, call, key, deadline, run_id, step)
            if crash_at == (call.tool, "after_tool"):
                raise SimulatedCrash(
                    f"after {call.tool} at step {step}, before logging"
                )
            self._complete(run_id, step, call, outcome)
            step += 1

    def _decide(self, task: Task, history: list[Observation], step: int) -> Decision:
        if self.tracer is None:
            decision, _ = self.router.decide(task, history, step, self.clock)
            self.clock.advance(decision.latency_ms)
            return decision
        with self.tracer.span("chat", **{"gen_ai.operation.name": "chat"}) as span:
            try:
                decision, _ = self.router.decide(task, history, step, self.clock)
            except NoModelAvailable:
                span.fail("no_model_available")
                raise
            self.clock.advance(decision.latency_ms)
            span.name = f"chat {decision.model}"
            span.set("gen_ai.request.model", decision.model)
            span.set("gen_ai.usage.input_tokens", decision.input_tokens)
            span.set("gen_ai.usage.output_tokens", decision.output_tokens)
            return decision

    def _execute(
        self,
        executor: ToolExecutor,
        call: ToolCall,
        key: str | None,
        deadline: int,
        run_id: str,
        step: int,
    ) -> ToolOutcome:
        if self.tracer is None:
            return executor.execute(call, key, deadline, f"{run_id}:{step}")
        with self.tracer.span(
            f"execute_tool {call.tool}",
            **{
                "gen_ai.operation.name": "execute_tool",
                "gen_ai.tool.name": call.tool,
                "gen_ai.tool.type": "function",
                "gen_ai.tool.call.id": f"{run_id}:{step}",
            },
        ) as span:
            outcome = executor.execute(call, key, deadline, f"{run_id}:{step}")
            span.set("parceldesk.attempts", outcome.attempts)
            span.set("parceldesk.deduplicated", outcome.deduplicated)
            if not outcome.ok:
                span.fail(outcome.error or "_OTHER")
            return outcome

    def _complete(
        self, run_id: str, step: int, call: ToolCall, outcome: ToolOutcome
    ) -> None:
        observation = Observation(call=call, outcome=outcome)
        self._record(
            run_id,
            "tool_completed",
            step,
            {"observation": observation.model_dump(mode="json")},
        )

    def _repairs(self, run_id: str) -> int:
        return sum(
            1
            for obs in replay(self.log.read(run_id)).history
            if obs.outcome.error in ("invalid_arguments", "unknown_tool")
        )

    def _budget_stop(
        self, state: Replay, step: int, deadline: int
    ) -> StopReason | None:
        if step >= self.budget.max_steps:
            return "step_budget"
        if state.cost_usd >= self.budget.max_cost_usd:
            return "cost_budget"
        if self.clock.now_ms >= deadline:
            return "deadline_exceeded"
        return None

    def _is_loop(self, history: list[Observation], call: ToolCall) -> bool:
        same = [
            obs
            for obs in history
            if obs.call.tool == call.tool
            and canonical(obs.call.args) == canonical(call.args)
            and obs.outcome.ok
        ]
        return len(same) >= self.budget.loop_repeats

    @staticmethod
    def _needs_approval(call: ToolCall) -> bool:
        amount = call.args.get("amount_pence")
        return (
            call.tool == "issue_refund"
            and isinstance(amount, int)
            and amount > APPROVAL_THRESHOLD_PENCE
        )

    def _shipment_fingerprint(self, shipment_id: str) -> str:
        shipment = self.backend.shipments.get(shipment_id)
        if shipment is None:
            return "missing"
        return f"{shipment.status}:{shipment.refunded_pence}"

    def _approval_gate(
        self,
        run_id: str,
        step: int,
        call: ToolCall,
        history: list[Observation],
        approval: ApprovalDecision | None,
    ) -> ToolCall | ToolOutcome | RunResult:
        state = replay(self.log.read(run_id))
        decided = state.approvals.get(step)
        request = state.approval_requests.get(step)
        if decided is None and request is None:
            request = {
                "call": call.model_dump(mode="json"),
                "args_hash": args_hash(call.tool, call.args),
                "shipment_state": self._shipment_fingerprint(
                    str(call.args["shipment_id"])
                ),
                "requested_at_ms": self.clock.now_ms,
                "expires_at_ms": self.clock.now_ms + self.approval_ttl_ms,
            }
            self._record(run_id, "approval_requested", step, request)
            # A decision passed to resume answers the request that was pending
            # then, never one created during this segment.
            return self._waiting(run_id, step, request)
        if decided is None:
            if approval is None:
                return self._waiting(run_id, step, request or {})
            self._record(
                run_id,
                "approval_decided",
                step,
                {"decision": approval.model_dump(mode="json")},
            )
            decided = approval
        assert request is not None
        if decided.decided_at_ms > int(str(request["expires_at_ms"])):
            return ToolOutcome(
                ok=False, error="approval_stale", detail="approval expired"
            )
        if decided.action == "reject":
            return ToolOutcome(
                ok=False,
                error="rejected_by_reviewer",
                detail=f"rejected by {decided.reviewer}: {decided.note}",
            )
        current = self._shipment_fingerprint(str(call.args["shipment_id"]))
        if current != request["shipment_state"]:
            return ToolOutcome(
                ok=False,
                error="approval_stale",
                detail=f"shipment changed from {request['shipment_state']} to {current}",
            )
        if decided.action == "edit":
            edited = ToolCall(tool=call.tool, args=dict(decided.edited_args or {}))
            errors = validate_call(edited.tool, edited.args)
            if errors or edited.args.get("shipment_id") != call.args.get("shipment_id"):
                return ToolOutcome(
                    ok=False,
                    error="rejected_by_reviewer",
                    detail="reviewer edit invalid: "
                    + ("; ".join(errors) or "shipment changed"),
                )
            return edited
        return call

    def _waiting(self, run_id: str, step: int, request: dict[str, object]) -> RunResult:
        state = replay(self.log.read(run_id))
        return RunResult(
            run_id=run_id,
            stop_reason="waiting_for_approval",
            reply="Waiting for a reviewer to approve the refund.",
            steps=step,
            tool_calls=tuple(
                state.requested[s][0].tool for s in sorted(state.requested)
            ),
            cost_usd=round(state.cost_usd, 6),
            elapsed_ms=self.clock.now_ms,
            models_used=tuple(sorted({d.model for d in state.decisions.values()})),
            repairs=self._repairs(run_id),
            pending_approval=dict(request),
        )

    def _degrade(
        self,
        task: Task,
        run_id: str,
        step: int,
        executor: ToolExecutor,
        deadline: int,
        segment_start: int,
    ) -> RunResult:
        """No model can serve: hand the case to a person without asking a model."""
        call = ToolCall(
            tool="escalate",
            args={
                "shipment_id": task.shipment_id,
                "summary": "Automated handling unavailable; please take over.",
            },
        )
        key = f"{run_id}:{step}"
        self._record(
            run_id,
            "tool_requested",
            step,
            {"call": call.model_dump(mode="json"), "key": key},
        )
        outcome = self._execute(executor, call, key, deadline, run_id, step)
        self._complete(run_id, step, call, outcome)
        return self._finish(
            run_id,
            step + 1,
            "no_model_available",
            "We are handing your request to a colleague.",
            segment_start,
        )

    def _finish(
        self, run_id: str, step: int, reason: StopReason, reply: str, segment_start: int
    ) -> RunResult:
        state = replay(self.log.read(run_id))
        result = RunResult(
            run_id=run_id,
            stop_reason=reason,
            reply=reply,
            steps=step,
            tool_calls=tuple(
                state.requested[s][0].tool for s in sorted(state.requested)
            ),
            cost_usd=round(state.cost_usd, 6),
            elapsed_ms=self.clock.now_ms - segment_start,
            models_used=tuple(sorted({d.model for d in state.decisions.values()})),
            repairs=self._repairs(run_id),
        )
        payload: dict[str, object] = {
            "result": json.dumps(
                {
                    **result.__dict__,
                    "tool_calls": list(result.tool_calls),
                    "models_used": list(result.models_used),
                    "notes": list(result.notes),
                }
            )
        }
        self._record(run_id, "run_finished", step, payload)
        return result
