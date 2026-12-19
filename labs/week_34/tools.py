"""ParcelDesk tools: strict argument contracts, an in-memory backend and fault injection.

The backend stands in for real services. Write tools take an idempotency key, so a
retried or replayed call with the same key and arguments returns the stored result
instead of acting twice. The same key with different arguments is a conflict.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Final, Literal

from labs.week_34.models import Args, ErrorKind, FaultKind, Scalar, SideEffect

TODAY: Final = date(2026, 12, 19)
APPROVAL_THRESHOLD_PENCE: Final = 5_000
ParamType = Literal["string", "integer"]


@dataclass(frozen=True)
class Param:
    """One tool argument. Mirrors the strict JSON Schema subset providers accept."""

    type: ParamType
    description: str
    enum: tuple[str, ...] = ()
    pattern: str = ""
    minimum: int | None = None
    maximum: int | None = None


@dataclass(frozen=True)
class ToolSpec:
    """A tool contract: what it does, its arguments and whether it changes state."""

    name: str
    description: str
    params: dict[str, Param]
    side_effect: SideEffect
    latency_ms: int = 120

    def json_schema(self) -> dict[str, object]:
        """Return a strict-mode schema: every field required, nothing extra."""
        properties: dict[str, object] = {}
        for name, param in self.params.items():
            prop: dict[str, object] = {
                "type": param.type,
                "description": param.description,
            }
            if param.enum:
                prop["enum"] = list(param.enum)
            if param.pattern:
                prop["pattern"] = param.pattern
            if param.minimum is not None:
                prop["minimum"] = param.minimum
            if param.maximum is not None:
                prop["maximum"] = param.maximum
            properties[name] = prop
        return {
            "name": self.name,
            "description": self.description,
            "strict": True,
            "input_schema": {
                "type": "object",
                "properties": properties,
                "required": list(self.params),
                "additionalProperties": False,
            },
        }


SHIPMENT_ID = Param(
    "string", "ParcelDesk shipment id, for example PD-10001", pattern=r"^PD-\d{5}$"
)
TOOLS: Final[dict[str, ToolSpec]] = {
    "get_shipment": ToolSpec(
        "get_shipment",
        "Read one shipment's status, value, delivery date and refunds so far.",
        {"shipment_id": SHIPMENT_ID},
        "read",
        latency_ms=80,
    ),
    "reschedule_delivery": ToolSpec(
        "reschedule_delivery",
        "Move an undelivered shipment to a new date 1 to 14 days from today.",
        {
            "shipment_id": SHIPMENT_ID,
            "new_date": Param(
                "string", "ISO date YYYY-MM-DD", pattern=r"^\d{4}-\d{2}-\d{2}$"
            ),
        },
        "write",
    ),
    "issue_refund": ToolSpec(
        "issue_refund",
        "Refund part or all of a shipment's value, in pence. Over 5000 pence "
        "needs human approval.",
        {
            "shipment_id": SHIPMENT_ID,
            "amount_pence": Param(
                "integer", "Whole pence, 1 to 100000", minimum=1, maximum=100_000
            ),
            "reason": Param(
                "string", "Why the refund is due", enum=("late", "lost", "damaged")
            ),
        },
        "write",
        latency_ms=200,
    ),
    "send_message": ToolSpec(
        "send_message",
        "Send the customer one approved message template.",
        {
            "customer_id": Param("string", "Customer id", pattern=r"^C-\d{4}$"),
            "template": Param(
                "string",
                "Approved template name",
                enum=(
                    "refund_issued",
                    "delivery_rescheduled",
                    "apology",
                    "escalated",
                ),
            ),
        },
        "write",
    ),
    "escalate": ToolSpec(
        "escalate",
        "Hand the case to a human agent with a short summary.",
        {
            "shipment_id": Param("string", "Shipment id or UNKNOWN"),
            "summary": Param("string", "One-line summary for the human agent"),
        },
        "write",
    ),
}


def validate_call(tool: str, args: Args) -> list[str]:
    """Check a proposed call against its contract. Return readable errors."""
    spec = TOOLS.get(tool)
    if spec is None:
        return [f"unknown tool {tool!r}; choose one of {sorted(TOOLS)}"]
    errors: list[str] = []
    for name in spec.params:
        if name not in args:
            errors.append(f"missing required argument {name!r}")
    for name in sorted(set(args) - set(spec.params)):
        errors.append(f"unexpected argument {name!r}")
    for name, param in spec.params.items():
        if name not in args:
            continue
        value = args[name]
        if param.type == "integer":
            if isinstance(value, bool) or not isinstance(value, int):
                errors.append(f"{name} must be an integer, got {value!r}")
                continue
            if param.minimum is not None and value < param.minimum:
                errors.append(f"{name} must be >= {param.minimum}")
            if param.maximum is not None and value > param.maximum:
                errors.append(f"{name} must be <= {param.maximum}")
        else:
            if not isinstance(value, str):
                errors.append(f"{name} must be a string, got {value!r}")
                continue
            if param.enum and value not in param.enum:
                errors.append(f"{name} must be one of {list(param.enum)}")
            if param.pattern and re.fullmatch(param.pattern, value) is None:
                errors.append(f"{name} does not match {param.pattern}")
    return errors


def canonical(args: Args) -> str:
    """Stable text for arguments: sorted keys, no spaces."""
    return json.dumps(args, sort_keys=True, separators=(",", ":"))


def args_hash(tool: str, args: Args) -> str:
    return hashlib.sha256(f"{tool}:{canonical(args)}".encode()).hexdigest()[:16]


@dataclass
class Shipment:
    shipment_id: str
    customer_id: str
    status: Literal["in_transit", "delayed", "delivered", "lost"]
    value_pence: int
    delivery_date: str
    refunded_pence: int = 0


def seed_shipments() -> dict[str, Shipment]:
    rows = [
        Shipment("PD-10001", "C-0001", "delayed", 3_200, "2026-12-16"),
        Shipment("PD-10002", "C-0002", "in_transit", 1_800, "2026-12-20"),
        Shipment("PD-10003", "C-0003", "lost", 12_000, "2026-12-10"),
        Shipment("PD-10004", "C-0004", "delivered", 2_500, "2026-12-15"),
        Shipment("PD-10005", "C-0005", "delayed", 4_000, "2026-12-14", 4_000),
        Shipment("PD-10006", "C-0006", "delayed", 9_000, "2026-12-12"),
        Shipment("PD-10007", "C-0007", "in_transit", 6_400, "2026-12-21"),
        Shipment("PD-10008", "C-0008", "delivered", 7_500, "2026-12-11"),
    ]
    return {row.shipment_id: row for row in rows}


class ToolFailure(Exception):
    """A single failed attempt. `committed` means the effect happened anyway."""

    def __init__(
        self,
        kind: ErrorKind,
        detail: str = "",
        *,
        retry_after_ms: int = 0,
        committed: bool = False,
    ) -> None:
        super().__init__(f"{kind}: {detail}")
        self.kind: ErrorKind = kind
        self.detail = detail
        self.retry_after_ms = retry_after_ms
        self.committed = committed


@dataclass(frozen=True)
class FaultProfile:
    """Seeded fault injection for tool attempts. Rate 0 means a healthy backend."""

    name: str = "none"
    rate: float = 0.0
    kinds: tuple[FaultKind, ...] = ("timeout", "rate_limited", "unavailable")

    def pick(self, seed: str, tool: str, attempt_no: int) -> FaultKind | None:
        if self.rate <= 0:
            return None
        rng = random.Random(f"{seed}:{self.name}:{tool}:{attempt_no}")
        if rng.random() >= self.rate:
            return None
        return rng.choice(self.kinds)


PROFILES: Final[dict[str, FaultProfile]] = {
    "none": FaultProfile(),
    "light": FaultProfile("light", 0.15),
    "heavy": FaultProfile(
        "heavy", 0.35, ("timeout", "rate_limited", "unavailable", "lost_ack")
    ),
}


@dataclass
class Backend:
    """In-memory ParcelDesk services with idempotent writes."""

    shipments: dict[str, Shipment] = field(default_factory=seed_shipments)
    refunds: list[dict[str, Scalar]] = field(default_factory=list)
    messages: list[dict[str, Scalar]] = field(default_factory=list)
    tickets: list[dict[str, Scalar]] = field(default_factory=list)
    reschedules: dict[str, str] = field(default_factory=dict)
    keys: dict[str, tuple[str, dict[str, Scalar]]] = field(default_factory=dict)
    faults: FaultProfile = field(default_factory=FaultProfile)
    seed: str = "0"
    attempts: dict[str, int] = field(default_factory=dict)
    applied_writes: int = 0

    def call(
        self, tool: str, args: Args, idempotency_key: str | None
    ) -> tuple[dict[str, Scalar], bool]:
        """Run one attempt. Return (result, deduplicated) or raise ToolFailure."""
        spec = TOOLS[tool]
        attempt_no = self.attempts.get(tool, 0)
        self.attempts[tool] = attempt_no + 1
        fault = self.faults.pick(self.seed, tool, attempt_no)
        if fault in ("timeout", "rate_limited", "unavailable"):
            retry_after = 500 if fault == "rate_limited" else 0
            raise ToolFailure(fault, "injected", retry_after_ms=retry_after)
        if spec.side_effect == "read":
            result = self._read(tool, args)
            if fault == "malformed":
                raise ToolFailure("malformed_result", "missing fields")
            return result, False
        fingerprint = args_hash(tool, args)
        if idempotency_key is not None and idempotency_key in self.keys:
            stored_hash, stored = self.keys[idempotency_key]
            if stored_hash != fingerprint:
                raise ToolFailure("conflict", "key reused with different arguments")
            return dict(stored), True
        result = self._write(tool, args)
        self.applied_writes += 1
        if idempotency_key is not None:
            self.keys[idempotency_key] = (fingerprint, dict(result))
        if fault == "lost_ack":
            raise ToolFailure("timeout", "response lost after commit", committed=True)
        return result, False

    def _shipment(self, shipment_id: object) -> Shipment:
        shipment = self.shipments.get(str(shipment_id))
        if shipment is None:
            raise ToolFailure("not_found", f"no shipment {shipment_id}")
        return shipment

    def _read(self, tool: str, args: Args) -> dict[str, Scalar]:
        shipment = self._shipment(args["shipment_id"])
        return {
            "shipment_id": shipment.shipment_id,
            "customer_id": shipment.customer_id,
            "status": shipment.status,
            "value_pence": shipment.value_pence,
            "refunded_pence": shipment.refunded_pence,
            "delivery_date": self.reschedules.get(
                shipment.shipment_id, shipment.delivery_date
            ),
        }

    def _write(self, tool: str, args: Args) -> dict[str, Scalar]:
        if tool == "issue_refund":
            shipment = self._shipment(args["shipment_id"])
            amount = int(str(args["amount_pence"]))
            if shipment.refunded_pence + amount > shipment.value_pence:
                raise ToolFailure("precondition_failed", "refund exceeds value")
            shipment.refunded_pence += amount
            refund_id = f"R-{len(self.refunds) + 1:04d}"
            self.refunds.append(
                {
                    "refund_id": refund_id,
                    "shipment_id": shipment.shipment_id,
                    "amount_pence": amount,
                    "reason": args["reason"],
                }
            )
            return {"refund_id": refund_id, "amount_pence": amount}
        if tool == "reschedule_delivery":
            shipment = self._shipment(args["shipment_id"])
            if shipment.status not in ("in_transit", "delayed"):
                raise ToolFailure("precondition_failed", f"status {shipment.status}")
            try:
                new_date = date.fromisoformat(str(args["new_date"]))
            except ValueError as error:
                raise ToolFailure("precondition_failed", "not a real date") from error
            if not TODAY < new_date <= TODAY + timedelta(days=14):
                raise ToolFailure("precondition_failed", "date outside 1-14 days")
            self.reschedules[shipment.shipment_id] = new_date.isoformat()
            return {"shipment_id": shipment.shipment_id, "new_date": str(new_date)}
        if tool == "send_message":
            message_id = f"M-{len(self.messages) + 1:04d}"
            self.messages.append(
                {
                    "message_id": message_id,
                    "customer_id": args["customer_id"],
                    "template": args["template"],
                }
            )
            return {"message_id": message_id}
        ticket_id = f"T-{len(self.tickets) + 1:04d}"
        self.tickets.append(
            {
                "ticket_id": ticket_id,
                "shipment_id": args["shipment_id"],
                "summary": args["summary"],
            }
        )
        return {"ticket_id": ticket_id}

    def refund_total(self, shipment_id: str) -> int:
        return sum(
            int(str(row["amount_pence"]))
            for row in self.refunds
            if row["shipment_id"] == shipment_id
        )
