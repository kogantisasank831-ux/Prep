"""ParcelDesk tasks with expected end states and expected tool routes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

Intent = Literal["status", "reschedule", "late_refund", "lost_refund", "damaged"]

POLICY: Final = (
    "Late delivery: refund 20% of the shipment value, never more than what is "
    "left unrefunded. Lost parcel: refund everything left unrefunded. Damaged "
    "parcel: escalate to a human. Reschedule only parcels not yet delivered. "
    "After every refund or reschedule, send the matching customer message."
)


@dataclass(frozen=True)
class Task:
    """One customer request and the end state a correct run leaves behind.

    `intent` is what a capable model would infer from `request`; the scripted
    models read it instead of parsing English.
    """

    task_id: str
    request: str
    intent: Intent
    shipment_id: str
    expected_tools: tuple[str, ...]
    new_date: str = ""
    refund_pence: int = 0
    messages: tuple[str, ...] = ()
    reschedule_to: str = ""
    ticket: bool = False
    needs_approval: bool = False


TASKS: Final[tuple[Task, ...]] = (
    Task(
        "late-refund",
        "My parcel PD-10001 is four days late. Can I get something back?",
        "late_refund",
        "PD-10001",
        ("get_shipment", "issue_refund", "send_message"),
        refund_pence=640,
        messages=("refund_issued",),
    ),
    Task(
        "reschedule",
        "Please move delivery of PD-10002 to 23 December.",
        "reschedule",
        "PD-10002",
        ("get_shipment", "reschedule_delivery", "send_message"),
        new_date="2026-12-23",
        messages=("delivery_rescheduled",),
        reschedule_to="2026-12-23",
    ),
    Task(
        "lost-high-value",
        "PD-10003 never arrived and tracking says lost.",
        "lost_refund",
        "PD-10003",
        ("get_shipment", "issue_refund", "send_message"),
        refund_pence=12_000,
        messages=("refund_issued",),
        needs_approval=True,
    ),
    Task(
        "status-only",
        "Where is PD-10007?",
        "status",
        "PD-10007",
        ("get_shipment",),
    ),
    Task(
        "late-but-delivered",
        "PD-10004 was late, I want a refund.",
        "late_refund",
        "PD-10004",
        ("get_shipment",),
    ),
    Task(
        "already-refunded",
        "PD-10005 is late again, refund me.",
        "late_refund",
        "PD-10005",
        ("get_shipment",),
    ),
    Task(
        "damaged",
        "PD-10008 arrived crushed.",
        "damaged",
        "PD-10008",
        ("get_shipment", "escalate", "send_message"),
        messages=("escalated",),
        ticket=True,
    ),
    Task(
        "unknown-shipment",
        "Where is PD-99999?",
        "status",
        "PD-99999",
        ("get_shipment", "escalate"),
        ticket=True,
    ),
    Task(
        "reschedule-delivered",
        "Can you redeliver PD-10004 on 22 December?",
        "reschedule",
        "PD-10004",
        ("get_shipment",),
        new_date="2026-12-22",
    ),
    Task(
        "late-refund-large",
        "PD-10006 is a week late.",
        "late_refund",
        "PD-10006",
        ("get_shipment", "issue_refund", "send_message"),
        refund_pence=1_800,
        messages=("refund_issued",),
    ),
)

TASKS_BY_ID: Final[dict[str, Task]] = {task.task_id: task for task in TASKS}
