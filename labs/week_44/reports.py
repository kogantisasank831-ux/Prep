"""Community reports, and the three ways this lab answers whole-collection questions."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from labs.week_44.corpus import Document
from labs.week_44.graph import INCIDENT, Graph, Resolver, extract, sentences

Measure = Literal["stoppages", "hours"]
Field = Literal["causes", "components"]


@dataclass(frozen=True)
class Incident:
    """One row of the table that extraction can fill as well as a graph."""

    id: str
    site: str
    hours: int
    cause: str
    components: tuple[str, ...]


def incident_table(
    documents: Iterable[Document], resolver: Resolver
) -> dict[str, Incident]:
    rows = {}
    for document in documents:
        found = INCIDENT.match(sentences(document.text)[0].rstrip("."))
        if found is None:
            continue
        links = [(r.kind, resolver.key(r.target)) for r in extract(document)]
        rows[found["id"]] = Incident(
            found["id"],
            next(name for kind, name in links if kind == "at"),
            int(found["hours"]),
            next(name for kind, name in links if kind == "caused by"),
            tuple(name for kind, name in links if kind == "involved"),
        )
    return rows


@dataclass(frozen=True)
class Ask:
    """What a whole-collection question wants counted."""

    field: Field
    measure: Measure
    site: str | None


BROAD = re.compile(r"\b(across|overall|main|top|most often)\b", re.IGNORECASE)


def read_broad(question: str, sites: Iterable[str]) -> Ask | None:
    """The question as a count, or None if it is not about the whole collection."""
    if not BROAD.search(question):
        return None
    text = question.lower()
    return Ask(
        "components" if "component" in text else "causes",
        "hours" if "hours" in text else "stoppages",
        next((s for s in sorted(sites) if s.lower() in text), None),
    )


def tally(rows: Iterable[Incident], ask: Ask) -> Counter[str]:
    counts: Counter[str] = Counter()
    for row in rows:
        if ask.site is not None and row.site != ask.site:
            continue
        names = (row.cause,) if ask.field == "causes" else row.components
        for name in names:
            counts[name] += row.hours if ask.measure == "hours" else 1
    return counts


def top(counts: Mapping[str, int], n: int) -> dict[str, int]:
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return dict(ranked[:n])


@dataclass(frozen=True)
class Report:
    """A summary written once per community, before anyone asks anything.

    Like a model-written report it has limited space: each list keeps only its
    largest entries, and nothing records which cause happened at which site.
    """

    members: frozenset[str]
    title: str
    stoppages: int
    sites: tuple[str, ...]
    lines: Mapping[tuple[Field, Measure], Mapping[str, int]]

    @property
    def text(self) -> str:
        parts = [
            f"{self.title}. {self.stoppages} stoppages at {', '.join(self.sites)}."
        ]
        for (name, measure), counts in self.lines.items():
            if counts:
                listed = ", ".join(f"{k} {v}" for k, v in counts.items())
                parts.append(f"{name} by {measure}: {listed}.")
        return " ".join(parts)

    @property
    def words(self) -> int:
        return len(self.text.split())


def write_reports(
    graph: Graph,
    groups: Sequence[frozenset[str]],
    table: Mapping[str, Incident],
    lines_per_field: int,
) -> list[Report]:
    reports = []
    for group in groups:
        rows = [table[n] for n in sorted(group) if n in table]
        busiest = sorted(
            (n for n in group if graph.types[n] not in ("incident", "turbine")),
            key=lambda n: (-len(graph.neighbours[n]), n),
        )
        lines: dict[tuple[Field, Measure], Mapping[str, int]] = {}
        fields: tuple[Field, ...] = ("causes", "components")
        measures: tuple[Measure, ...] = ("stoppages", "hours")
        for name in fields:
            for measure in measures:
                counts = tally(rows, Ask(name, measure, None))
                lines[name, measure] = top(counts, lines_per_field)
        reports.append(
            Report(
                group,
                " and ".join(busiest[:2]) or min(group),
                len(rows),
                tuple(sorted({row.site for row in rows})) or ("no site",),
                lines,
            )
        )
    return reports


def reduce_reports(reports: Iterable[Report], ask: Ask) -> tuple[Counter[str], int]:
    """Map: take the relevant line from each report. Reduce: add them up.

    Returns the totals and the number of words read. A question about one site
    can only choose reports that mention the site; it cannot split them.
    """
    totals: Counter[str] = Counter()
    read = 0
    for report in reports:
        read += report.words
        if ask.site is not None and ask.site not in report.sites:
            continue
        totals.update(report.lines[ask.field, ask.measure])
    return totals, read


def stale_reports(before: Sequence[Report], after: Sequence[Report]) -> int:
    """Reports that must be written again: no earlier report has the same text."""
    known = {(r.members, r.text) for r in before}
    return sum((r.members, r.text) not in known for r in after)
