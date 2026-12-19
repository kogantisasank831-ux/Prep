"""Agent-run spans named after the OpenTelemetry GenAI semantic conventions.

The conventions are still in Development status, so attribute names can change.
Tool arguments and results are opt-in in the conventions and are not recorded
here by default, because they often carry personal data.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field

from labs.week_34.execution import VirtualClock

AttrValue = str | int | float | bool


@dataclass
class Span:
    name: str
    span_id: str
    parent_id: str | None
    start_ms: int
    end_ms: int = 0
    attributes: dict[str, AttrValue] = field(default_factory=dict)
    status: str = "unset"
    kind: str = "INTERNAL"

    def set(self, key: str, value: AttrValue) -> None:
        self.attributes[key] = value

    def fail(self, error_type: str) -> None:
        self.status = "error"
        self.attributes["error.type"] = error_type

    def as_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "span_id": self.span_id,
            "parent_id": self.parent_id,
            "kind": self.kind,
            "start_ms": self.start_ms,
            "end_ms": self.end_ms,
            "status": self.status,
            "attributes": dict(self.attributes),
        }


class Tracer:
    """Collect nested spans in memory on the virtual clock."""

    def __init__(self, clock: VirtualClock, trace_id: str) -> None:
        self.clock = clock
        self.trace_id = trace_id
        self.spans: list[Span] = []
        self._stack: list[Span] = []

    @contextmanager
    def span(self, name: str, **attributes: AttrValue) -> Iterator[Span]:
        parent = self._stack[-1].span_id if self._stack else None
        current = Span(
            name=name,
            span_id=f"{self.trace_id}-{len(self.spans) + 1:03d}",
            parent_id=parent,
            start_ms=self.clock.now_ms,
            attributes=dict(attributes),
        )
        self.spans.append(current)
        self._stack.append(current)
        try:
            yield current
        finally:
            self._stack.pop()
            current.end_ms = self.clock.now_ms
            if current.status == "unset":
                current.status = "ok"


def tool_error_counts(spans: list[Span]) -> Counter[tuple[str, str]]:
    """Count (tool, error.type) pairs over execute_tool spans: a failure taxonomy."""
    counts: Counter[tuple[str, str]] = Counter()
    for span in spans:
        if span.attributes.get("gen_ai.operation.name") != "execute_tool":
            continue
        error = span.attributes.get("error.type")
        if error is not None:
            counts[(str(span.attributes["gen_ai.tool.name"]), str(error))] += 1
    return counts


def critical_path_ms(spans: list[Span]) -> dict[str, int]:
    """Time spent per operation under the root span."""
    totals: Counter[str] = Counter()
    for span in spans:
        operation = str(span.attributes.get("gen_ai.operation.name", "other"))
        if operation == "invoke_agent":
            continue
        totals[operation] += span.end_ms - span.start_ms
    return dict(totals)
