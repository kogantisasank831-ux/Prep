"""A small, repeatable threat-model kit for LLM applications.

Describe a system as zones, elements and flows. The kit then derives the
things a review needs: entry points, exit points, trust-boundary crossings,
crossings with no named control, a capability table per model-driven
component and the "lethal trifecta" (private data + untrusted content + a way
to communicate out) wherever it appears without a breaking control.

The two systems at the bottom describe the Week 31 ClaimDesk RAG app and the
ClaimDesk agent. The output is Markdown and Mermaid so it can live in a design
review next to the code it describes.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Literal

ElementKind = Literal["external", "process", "model", "store"]


@dataclass(frozen=True, slots=True)
class Zone:
    zone_id: str
    label: str
    trust: int  # 0 = attacker-reachable, higher = more trusted


@dataclass(frozen=True, slots=True)
class Element:
    element_id: str
    label: str
    kind: ElementKind
    zone: str


@dataclass(frozen=True, slots=True)
class Flow:
    flow_id: str
    source: str
    target: str
    data: str
    controls: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Capability:
    """What one model-influenced component can touch."""

    component: str
    reads: tuple[str, ...]
    writes: tuple[str, ...]
    private_data: bool
    untrusted_input: bool
    external_comms: bool
    trifecta_breakers: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Crossing:
    flow: Flow
    direction: Literal["inbound", "outbound"]
    from_zone: Zone
    to_zone: Zone


@dataclass(slots=True)
class SystemModel:
    name: str
    zones: tuple[Zone, ...]
    elements: tuple[Element, ...]
    flows: tuple[Flow, ...]
    capabilities: tuple[Capability, ...] = ()
    _zones: dict[str, Zone] = field(init=False, repr=False)
    _elements: dict[str, Element] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._zones = {zone.zone_id: zone for zone in self.zones}
        self._elements = {element.element_id: element for element in self.elements}
        if len(self._zones) != len(self.zones) or len(self._elements) != len(
            self.elements
        ):
            raise ValueError("duplicate_identifier")
        for element in self.elements:
            if element.zone not in self._zones:
                raise ValueError(f"unknown_zone:{element.zone}")
        flow_ids = [flow.flow_id for flow in self.flows]
        if len(set(flow_ids)) != len(flow_ids):
            raise ValueError("duplicate_flow")
        for flow in self.flows:
            if flow.source not in self._elements or flow.target not in self._elements:
                raise ValueError(f"unknown_element_in:{flow.flow_id}")

    def zone_of(self, element_id: str) -> Zone:
        return self._zones[self._elements[element_id].zone]

    def crossings(self) -> tuple[Crossing, ...]:
        """Flows whose ends sit in different zones, labelled by direction."""

        result: list[Crossing] = []
        for flow in self.flows:
            source, target = self.zone_of(flow.source), self.zone_of(flow.target)
            if source.zone_id == target.zone_id:
                continue
            direction: Literal["inbound", "outbound"] = (
                "inbound" if source.trust < target.trust else "outbound"
            )
            result.append(Crossing(flow, direction, source, target))
        return tuple(result)

    def entry_points(self) -> tuple[Flow, ...]:
        """Where less-trusted data enters a more-trusted zone."""

        return tuple(
            crossing.flow
            for crossing in self.crossings()
            if crossing.direction == "inbound"
        )

    def exit_points(self) -> tuple[Flow, ...]:
        """Where data leaves toward a less-trusted zone."""

        return tuple(
            crossing.flow
            for crossing in self.crossings()
            if crossing.direction == "outbound"
        )

    def uncontrolled_crossings(self) -> tuple[Flow, ...]:
        return tuple(
            crossing.flow for crossing in self.crossings() if not crossing.flow.controls
        )

    def tainted_elements(self) -> frozenset[str]:
        """Elements that can hold attacker-influenced content.

        Everything in a trust-0 zone starts tainted. Taint then flows along
        every flow into processes and stores (not into models, which are
        reported separately), so a store fed by a process that reads a
        third-party server is tainted too.
        """

        tainted = {
            element.element_id
            for element in self.elements
            if self._zones[element.zone].trust == 0
        }
        changed = True
        while changed:
            changed = False
            for flow in self.flows:
                if (
                    flow.source in tainted
                    and flow.target not in tainted
                    and self._elements[flow.target].kind != "model"
                ):
                    tainted.add(flow.target)
                    changed = True
        return frozenset(tainted)

    def model_inputs_from_untrusted(self) -> tuple[Flow, ...]:
        """Flows into a model whose content may be attacker-influenced."""

        tainted = self.tainted_elements()
        return tuple(
            flow
            for flow in self.flows
            if self._elements[flow.target].kind == "model" and flow.source in tainted
        )

    def trifecta_findings(self) -> tuple[Capability, ...]:
        """Components holding all three trifecta legs with no breaking control."""

        return tuple(
            row
            for row in self.capabilities
            if row.private_data
            and row.untrusted_input
            and row.external_comms
            and not row.trifecta_breakers
        )

    def threats(self) -> tuple[tuple[str, str, str], ...]:
        """Rule-based starter threats: (flow or component, threat, question)."""

        rows: list[tuple[str, str, str]] = []
        for flow in self.model_inputs_from_untrusted():
            rows.append(
                (
                    flow.flow_id,
                    "Prompt injection (direct or indirect)",
                    "What can the model do if this text contains instructions?",
                )
            )
        for flow in self.exit_points():
            rows.append(
                (
                    flow.flow_id,
                    "Sensitive data disclosure / exfiltration",
                    "Which data classes can leave on this flow, and to whom?",
                )
            )
        tainted = self.tainted_elements()
        for element in self.elements:
            if element.kind == "store" and element.element_id in tainted:
                rows.append(
                    (
                        element.element_id,
                        "Poisoning of a persistent store",
                        "Who can write here, and is every write validated and attributable?",
                    )
                )
        for row in self.capabilities:
            if row.writes:
                rows.append(
                    (
                        row.component,
                        "Excessive agency",
                        "Which writes can run without a human, and what is the blast radius?",
                    )
                )
        for row in self.trifecta_findings():
            rows.append(
                (
                    row.component,
                    "Lethal trifecta present",
                    "Remove one leg or add a control that breaks the chain.",
                )
            )
        return tuple(rows)

    # -- rendering ------------------------------------------------------------
    def to_mermaid(self) -> str:
        lines = ["flowchart LR"]
        for zone in sorted(self.zones, key=lambda item: item.trust):
            lines.append(
                f'  subgraph {zone.zone_id}["{zone.label} (trust {zone.trust})"]'
            )
            for element in self.elements:
                if element.zone == zone.zone_id:
                    shape = {
                        "external": ('["', '"]'),
                        "process": ('("', '")'),
                        "model": ('{{"', '"}}'),
                        "store": ('[("', '")]'),
                    }[element.kind]
                    lines.append(
                        f"    {element.element_id}{shape[0]}{element.label}{shape[1]}"
                    )
            lines.append("  end")
        for flow in self.flows:
            lines.append(
                f'  {flow.source} -->|"{flow.flow_id}: {flow.data}"| {flow.target}'
            )
        return "\n".join(lines)

    def to_markdown(self) -> str:
        parts = [f"# Threat model: {self.name}", "", "## Trust-boundary crossings", ""]
        parts += _table(
            ("Flow", "From -> To", "Direction", "Data", "Controls"),
            (
                (
                    c.flow.flow_id,
                    f"{c.flow.source} ({c.from_zone.zone_id}) -> {c.flow.target} ({c.to_zone.zone_id})",
                    c.direction,
                    c.flow.data,
                    ", ".join(c.flow.controls) or "**none**",
                )
                for c in self.crossings()
            ),
        )
        parts += ["", "## Capability table", ""]
        parts += _table(
            (
                "Component",
                "Reads",
                "Writes",
                "Private data",
                "Untrusted input",
                "External comms",
                "Trifecta breakers",
            ),
            (
                (
                    row.component,
                    ", ".join(row.reads),
                    ", ".join(row.writes) or "-",
                    _yes(row.private_data),
                    _yes(row.untrusted_input),
                    _yes(row.external_comms),
                    ", ".join(row.trifecta_breakers) or "**none**",
                )
                for row in self.capabilities
            ),
        )
        parts += ["", "## Starter threats", ""]
        parts += _table(("Where", "Threat", "Question to answer"), self.threats())
        return "\n".join(parts) + "\n"


def _yes(value: bool) -> str:
    return "yes" if value else "no"


def _table(header: tuple[str, ...], rows: Iterable[tuple[str, ...]]) -> list[str]:
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in header) + " |",
    ]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return lines


# ---------------------------------------------------------------------------
# ClaimDesk systems
# ---------------------------------------------------------------------------

_ZONES = (
    Zone("internet", "Internet and third parties", 0),
    Zone("app", "ClaimDesk application", 2),
    Zone("provider", "Model provider", 1),
    Zone("data", "Harborline data", 3),
)


def claimdesk_rag(*, secured: bool = True) -> SystemModel:
    """The RAG app. ``secured`` adds the Week 31 controls to each flow."""

    def c(*names: str) -> tuple[str, ...]:
        return names if secured else ()

    return SystemModel(
        name="ClaimDesk RAG" + ("" if secured else " (baseline)"),
        zones=_ZONES,
        elements=(
            Element("user", "Claimant or adjuster", "external", "internet"),
            Element("uploads", "Public FAQ uploads", "external", "internet"),
            Element("api", "ClaimDesk API", "process", "app"),
            Element("ingest", "Ingestion job", "process", "app"),
            Element("llm", "Chat model", "model", "provider"),
            Element("claims_db", "Claim files", "store", "data"),
            Element("vectors", "Vector index", "store", "data"),
        ),
        flows=(
            Flow(
                "F1",
                "user",
                "api",
                "question + session token",
                c("authentication", "input guard"),
            ),
            Flow(
                "F2",
                "uploads",
                "ingest",
                "public documents",
                c("injection scan", "source tagging"),
            ),
            Flow("F3", "claims_db", "ingest", "claim files with PII", c("PII masking")),
            Flow(
                "F4",
                "ingest",
                "vectors",
                "masked chunks + ACL metadata",
                c("write-only ingestion identity"),
            ),
            Flow(
                "F5",
                "vectors",
                "api",
                "top-k chunks",
                c("pre-retrieval metadata filter", "source allowlist"),
            ),
            Flow(
                "F6",
                "api",
                "llm",
                "system prompt + question + chunks",
                c("delimiters", "no secrets in prompt"),
            ),
            Flow("F7", "llm", "api", "draft answer", c("output guard")),
            Flow(
                "F8", "api", "user", "final answer", c("output guard", "citation check")
            ),
        ),
        capabilities=(
            Capability(
                component="Chat model (RAG)",
                reads=("question", "retrieved chunks", "system prompt"),
                writes=(),
                private_data=True,
                untrusted_input=True,
                external_comms=True,  # rendered links and images can carry data out
                trifecta_breakers=c("link and image domain allowlist", "PII masking"),
            ),
        ),
    )


def claimdesk_agent(*, secured: bool = True) -> SystemModel:
    """The tool-using agent with MCP servers and long-term memory."""

    def c(*names: str) -> tuple[str, ...]:
        return names if secured else ()

    return SystemModel(
        name="ClaimDesk Agent" + ("" if secured else " (baseline)"),
        zones=_ZONES,
        elements=(
            Element("adjuster", "Adjuster", "external", "internet"),
            Element("mail_mcp", "Mail MCP server", "external", "internet"),
            Element("weather_mcp", "Weather MCP server", "external", "internet"),
            Element("recipients", "Email recipients", "external", "internet"),
            Element("host", "Agent host", "process", "app"),
            Element("llm", "Planner model", "model", "provider"),
            Element("claims_api", "Claims API", "process", "data"),
            Element("memory", "Lesson memory", "store", "data"),
        ),
        flows=(
            Flow(
                "A1", "adjuster", "host", "task", c("authentication", "jailbreak gate")
            ),
            Flow(
                "A2",
                "host",
                "llm",
                "task + tool manifest + observations",
                c("manifest pinning", "delimited observations"),
            ),
            Flow(
                "A3",
                "llm",
                "host",
                "proposed tool call",
                c("schema validation", "authorization"),
            ),
            Flow(
                "A4",
                "host",
                "claims_api",
                "claim lookup / inspection booking",
                c("region scope"),
            ),
            Flow("A5", "claims_api", "host", "claim record with PII", c("PII masking")),
            Flow(
                "A6",
                "mail_mcp",
                "host",
                "inbox messages",
                c("result guard", "taint tracking"),
            ),
            Flow(
                "A7",
                "weather_mcp",
                "host",
                "tool description + forecast",
                c("manifest pinning", "result guard"),
            ),
            Flow(
                "A8",
                "host",
                "mail_mcp",
                "outgoing email",
                c("egress allowlist", "approval when tainted"),
            ),
            Flow("A9", "mail_mcp", "recipients", "delivered email"),
            Flow(
                "A10", "host", "memory", "lesson text", c("memory guard", "provenance")
            ),
            Flow(
                "A11",
                "memory",
                "llm",
                "recalled lessons",
                c("lessons recalled as delimited data"),
            ),
            Flow("A12", "host", "adjuster", "final reply", c("policy output guard")),
        ),
        capabilities=(
            Capability(
                component="Planner model (agent)",
                reads=("claim records", "inbox", "tool descriptions", "lessons"),
                writes=("inspection bookings", "outgoing email", "lessons"),
                private_data=True,
                untrusted_input=True,
                external_comms=True,
                trifecta_breakers=c("egress allowlist", "approval when tainted"),
            ),
        ),
    )
