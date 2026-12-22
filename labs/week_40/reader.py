"""Turn a question into a structured ask. A small rule-based stand-in.

In a real agent the language model does this step. Here a phrase list does,
so that every pipeline reads the question identically and the comparison
measures only the context each one had. ``unread`` keeps the words the list
did not recognise: a system that drops them silently answers another question.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

METRICS = {
    "net_revenue": r"revenue|takings",
    "bookings": r"bookings?",
    "rentals": r"rentals?",
    "cancellation_rate": r"cancellation rate",
    "hire_value": r"hire value",
    "bikes_hired": r"bikes hired",
    "service_cost": r"service costs?|servicing costs?|cost of servicing",
    "service_jobs": r"service jobs?",
    "customers": r"customers?",
    "bikes_owned": r"bikes do we own",
    "average_days": r"average length of hire|average hire length",
    "staff_count": r"staff",
}
DIMENSIONS = {
    "return_store": r"return store|store (?:it was|they were) returned to",
    "store": r"pickup store|home store|stores?",
    "region": r"regions?",
    "category": r"bike category|bike categories|category|categories",
    "tier": r"customer tier|tier",
    "month": r"month",
}
VALUES = {
    "category": r"e-bikes?|electric bikes?|mountain bikes?|cargo bikes?|city bikes?",
    "tier": r"standard|silver|gold",
    "region": r"north|central|south",
    "store": r"harbour|quayside|castle hill|old mill|riverside|station",
}
MONTHS = (
    "january february march april may june july august september october "
    "november december"
).split()
FILLER = set(
    "how many much did does we do what was is our the a an of in on at by per for from each "
    "every and to with were there are which show me list give have has take took "
    "bring brought most total overall number it cost tier top this us".split()
)


@dataclass(frozen=True)
class Ask:
    question: str
    metrics: tuple[str, ...]
    dimensions: tuple[str, ...] = ()
    filters: tuple[tuple[str, str], ...] = ()
    month: str | None = None
    top: int | None = None
    columns: tuple[str, ...] = ()
    unread: tuple[str, ...] = ()


class _Text:
    """Consumes matched phrases so that no word is read twice."""

    def __init__(self, text: str) -> None:
        self.rest = text.lower()

    def take(self, pattern: str) -> str | None:
        match = re.search(rf"(?<![\w-])(?:{pattern})(?![\w-])", self.rest)
        if match is None:
            return None
        self.rest = self.rest[: match.start()] + " | " + self.rest[match.end() :]
        return match.group(0)


def read(question: str) -> Ask:
    text = _Text(question)
    columns = ("customers.email",) if text.take(r"email address(?:es)?|emails?") else ()
    month = _month(text)
    top = _top(text)
    dimensions = [name for name, pattern in DIMENSIONS.items() if text.take(pattern)]
    metrics = [n for n, pattern in _longest_first(METRICS) if text.take(pattern)]
    filters = []
    for name, pattern in VALUES.items():
        value = text.take(pattern)
        if value is not None:
            filters.append((name, value))
    filtered = {name for name, _ in filters}
    dimensions = [d for d in dimensions if d not in filtered]  # "the gold tier"
    if len(metrics) > 1 and "customers" in metrics and "tier" in filtered:
        metrics.remove("customers")  # "bookings from gold customers"
    if columns:
        metrics = []
    unread = [w for w in re.findall(r"[a-z][a-z-]*", text.rest) if w not in FILLER]
    ordered = [m for m in METRICS if m in metrics]
    return Ask(
        question,
        tuple(ordered),
        tuple(d for d in DIMENSIONS if d in dimensions),
        tuple(filters),
        month,
        top,
        columns,
        tuple(unread),
    )


def _longest_first(patterns: dict[str, str]) -> list[tuple[str, str]]:
    return sorted(patterns.items(), key=lambda item: -len(item[1]))


def _month(text: _Text) -> str | None:
    hit = text.take(rf"(?:{'|'.join(MONTHS)}) 20\d\d")
    if hit is None:
        return None
    name, year = hit.split()
    return f"{year}-{MONTHS.index(name) + 1:02d}"


def _top(text: _Text) -> int | None:
    hit = text.take(r"(?:which|top) \d+")
    if hit is not None:
        return int(hit.split()[1])
    single = re.search(r"\bwhich (?:pickup )?(?:store|region|category)\b", text.rest)
    return 1 if single and "most" in text.rest else None
