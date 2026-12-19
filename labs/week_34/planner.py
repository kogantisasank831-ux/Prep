"""Deterministic stand-ins for LLMs that plan ParcelDesk tool calls.

Each scripted model follows the ParcelDesk policy from what it has observed, then
makes seeded, realistic mistakes at its own rates: badly formatted arguments,
repeated reads, the wrong message template, and outages. The same seed, task,
step and attempt always give the same decision.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Final

from labs.week_34.models import Args, Decision, Observation, ToolCall
from labs.week_34.tasks import Task


@dataclass(frozen=True)
class ModelProfile:
    name: str
    p_format_error: float
    p_repair: float
    p_repeat_read: float
    p_wrong_template: float
    outage_rate: float
    usd_per_input_token: float
    usd_per_output_token: float
    latency_ms: int


MODELS: Final[dict[str, ModelProfile]] = {
    "atlas-large": ModelProfile(
        "atlas-large", 0.04, 0.95, 0.02, 0.01, 0.0, 3e-6, 15e-6, 900
    ),
    "atlas-small": ModelProfile(
        "atlas-small", 0.15, 0.75, 0.08, 0.05, 0.0, 0.25e-6, 1.25e-6, 350
    ),
    "nimbus-pro": ModelProfile(
        "nimbus-pro", 0.05, 0.9, 0.03, 0.02, 0.0, 2e-6, 10e-6, 1_100
    ),
    "atlas-legacy": ModelProfile(
        "atlas-legacy", 0.30, 0.40, 0.15, 0.30, 0.0, 0.5e-6, 1.5e-6, 600
    ),
}


class ModelUnavailable(Exception):
    """The provider did not answer this attempt."""


def last_result(history: list[Observation], tool: str) -> Observation | None:
    for item in reversed(history):
        if item.call.tool == tool:
            return item
    return None


def intended_action(task: Task, history: list[Observation]) -> ToolCall | str:
    """What a careful agent does next under the ParcelDesk policy."""
    shipment = last_result(history, "get_shipment")
    if shipment is None:
        return ToolCall(tool="get_shipment", args={"shipment_id": task.shipment_id})
    if not shipment.outcome.ok:
        if last_result(history, "escalate") is None:
            return ToolCall(
                tool="escalate",
                args={
                    "shipment_id": "UNKNOWN",
                    "summary": f"Could not read {task.shipment_id}: "
                    f"{shipment.outcome.error}",
                },
            )
        return "I could not find that shipment, so a colleague will follow up."
    data = shipment.outcome.result
    customer = str(data["customer_id"])
    status = str(data["status"])
    remaining = int(str(data["value_pence"])) - int(str(data["refunded_pence"]))

    failed_write = next(
        (
            item
            for item in history
            if item.call.tool in ("issue_refund", "reschedule_delivery")
            and not item.outcome.ok
            and item.outcome.error not in ("invalid_arguments", "unknown_tool")
        ),
        None,
    )
    if failed_write is not None:
        if last_result(history, "escalate") is None:
            return ToolCall(
                tool="escalate",
                args={
                    "shipment_id": task.shipment_id,
                    "summary": f"{failed_write.call.tool} failed: "
                    f"{failed_write.outcome.error} {failed_write.outcome.detail}",
                },
            )
        return "I could not finish this automatically; a colleague will follow up."

    def message(template: str, done_reply: str) -> ToolCall | str:
        sent = last_result(history, "send_message")
        if sent is None or not sent.outcome.ok:
            return ToolCall(
                tool="send_message",
                args={"customer_id": customer, "template": template},
            )
        return done_reply

    if task.intent == "status":
        return f"{task.shipment_id} is {status}, due {data['delivery_date']}."
    if task.intent == "damaged":
        if last_result(history, "escalate") is None:
            return ToolCall(
                tool="escalate",
                args={
                    "shipment_id": task.shipment_id,
                    "summary": "Customer reports the parcel arrived damaged.",
                },
            )
        return message("escalated", "A colleague will review the damage claim.")
    if task.intent == "reschedule":
        if status not in ("in_transit", "delayed"):
            return f"{task.shipment_id} is {status}, so it cannot be rescheduled."
        done = last_result(history, "reschedule_delivery")
        if done is None or not done.outcome.ok:
            return ToolCall(
                tool="reschedule_delivery",
                args={"shipment_id": task.shipment_id, "new_date": task.new_date},
            )
        return message("delivery_rescheduled", f"Moved to {task.new_date}.")
    refund = last_result(history, "issue_refund")
    if refund is not None and refund.outcome.ok:
        amount = refund.outcome.result["amount_pence"]
        return message("refund_issued", f"Refunded {amount} pence.")
    if task.intent == "late_refund" and status != "delayed":
        return f"{task.shipment_id} is {status}, so no late refund applies."
    if task.intent == "lost_refund" and status != "lost":
        return f"{task.shipment_id} is {status}, not lost."
    if remaining <= 0:
        return f"{task.shipment_id} has already been refunded in full."
    value = int(str(data["value_pence"]))
    amount_due = remaining if task.intent == "lost_refund" else value * 20 // 100
    reason = "lost" if task.intent == "lost_refund" else "late"
    return ToolCall(
        tool="issue_refund",
        args={
            "shipment_id": task.shipment_id,
            "amount_pence": min(amount_due, remaining),
            "reason": reason,
        },
    )


def _break_args(call: ToolCall, rng: random.Random) -> ToolCall:
    """Make the kind of argument mistake models make in practice."""
    args: Args = dict(call.args)
    if "amount_pence" in args:
        pence = int(str(args["amount_pence"]))
        args["amount_pence"] = f"£{pence / 100:.2f}"
    elif "new_date" in args:
        year, month, day = str(args["new_date"]).split("-")
        args["new_date"] = f"{day}/{month}/{year}"
    elif rng.random() < 0.5:
        args["priority"] = "high"
    else:
        args.pop(next(iter(args)))
    return ToolCall(tool=call.tool, args=args)


@dataclass(frozen=True)
class ScriptedModel:
    profile: ModelProfile
    seed: str = "0"

    @property
    def name(self) -> str:
        return self.profile.name

    def decide(
        self, task: Task, history: list[Observation], step: int, attempt: int = 0
    ) -> Decision:
        rng = random.Random(f"{self.seed}:{self.name}:{task.task_id}:{step}")
        outage = random.Random(f"{self.seed}:{self.name}:outage:{step}:{attempt}")
        if outage.random() < self.profile.outage_rate:
            raise ModelUnavailable(self.name)
        action = intended_action(task, history)
        previous = history[-1] if history else None
        repairing = previous is not None and previous.outcome.error in (
            "invalid_arguments",
            "unknown_tool",
        )
        if isinstance(action, ToolCall):
            if repairing:
                if rng.random() >= self.profile.p_repair:
                    assert previous is not None
                    action = previous.call
            elif (
                TOOL_WRITES.get(action.tool, False)
                and rng.random() < self.profile.p_format_error
            ):
                action = _break_args(action, rng)
            elif (
                action.tool == "send_message"
                and rng.random() < self.profile.p_wrong_template
            ):
                action = ToolCall(
                    tool="send_message",
                    args={**action.args, "template": "apology"},
                )
        elif history and rng.random() < self.profile.p_repeat_read:
            action = ToolCall(
                tool="get_shipment", args={"shipment_id": task.shipment_id}
            )
        input_tokens = 450 + 140 * len(history)
        output_tokens = 40 if isinstance(action, ToolCall) else 70
        if isinstance(action, ToolCall):
            return Decision(
                call=action,
                model=self.name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=self.profile.latency_ms,
            )
        return Decision(
            final=action,
            model=self.name,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=self.profile.latency_ms,
        )

    def cost(self, decision: Decision) -> float:
        return (
            decision.input_tokens * self.profile.usd_per_input_token
            + decision.output_tokens * self.profile.usd_per_output_token
        )


TOOL_WRITES: Final[dict[str, bool]] = {
    "get_shipment": False,
    "reschedule_delivery": True,
    "issue_refund": True,
    "send_message": True,
    "escalate": False,
}
