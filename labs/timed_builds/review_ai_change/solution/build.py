"""Model solution: the ticket triage module after review."""

from __future__ import annotations

import json
import logging
import random
from collections.abc import Callable, Mapping, MutableMapping, Sequence
from dataclasses import dataclass

logger = logging.getLogger(__name__)

LABELS = ("billing", "outage", "access")
NEEDS_HUMAN = "needs_human"
BATCH_SIZE = 4
EXAMPLE_COUNT = 2

Model = Callable[[str], str]


@dataclass(frozen=True)
class Ticket:
    id: str
    text: str


@dataclass(frozen=True)
class Labelled:
    ticket: Ticket
    label: str


@dataclass(frozen=True)
class Evaluation:
    scored: int
    correct: int

    @property
    def accuracy(self) -> float:
        return self.correct / self.scored if self.scored else 0.0


def build_prompt(tickets: Sequence[Ticket], examples: Sequence[Labelled]) -> str:
    return json.dumps(
        {
            "instruction": f"Label each ticket with one of: {', '.join(LABELS)}.",
            "examples": [
                {"text": item.ticket.text, "label": item.label} for item in examples
            ],
            "tickets": [{"id": ticket.id, "text": ticket.text} for ticket in tickets],
        }
    )


def parse_label(raw: object) -> str:
    """Accept a label only when it is exactly one of ours.

    "not billing" contains "billing", so a substring match would route it wrongly.
    """
    cleaned = raw.strip().lower() if isinstance(raw, str) else ""
    return cleaned if cleaned in LABELS else NEEDS_HUMAN


def parse_reply(reply: str) -> dict[str, str]:
    """Read labels by ticket id. Anything malformed is left out."""
    try:
        rows = json.loads(reply)
    except json.JSONDecodeError:
        return {}
    labels: dict[str, str] = {}
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            continue
        label = parse_label(row.get("label"))
        # Two different labels for one ticket is not a clear answer.
        known = labels.setdefault(row["id"], label)
        if known != label:
            labels[row["id"]] = NEEDS_HUMAN
    return labels


def label_batch(
    tickets: Sequence[Ticket], model: Model, examples: Sequence[Labelled]
) -> dict[str, str]:
    """Label one batch with a single model call. Unclear tickets need a person."""
    # Ids only: ticket text holds names, addresses and phone numbers.
    logger.info("labelling tickets: %s", [ticket.id for ticket in tickets])
    labels = parse_reply(model(build_prompt(tickets, examples)))
    return {ticket.id: labels.get(ticket.id, NEEDS_HUMAN) for ticket in tickets}


def cache_key(ticket: Ticket) -> str:
    """Change when the text changes, because customers edit open tickets."""
    return json.dumps([ticket.id, ticket.text])


def triage(
    tickets: Sequence[Ticket],
    model: Model,
    examples: Sequence[Labelled] = (),
    cache: MutableMapping[str, str] | None = None,
) -> dict[str, str]:
    """Return a label for every ticket, reusing cached labels when possible."""
    cache = {} if cache is None else cache
    result: dict[str, str] = {}
    waiting = []
    for ticket in tickets:
        known = cache.get(cache_key(ticket))
        if known is None:
            waiting.append(ticket)
        else:
            result[ticket.id] = known
    for start in range(0, len(waiting), BATCH_SIZE):
        batch = waiting[start : start + BATCH_SIZE]
        labels = label_batch(batch, model, examples)
        result.update(labels)
        for ticket in batch:
            # Do not remember a failure: the next run may get a clear answer.
            if labels[ticket.id] != NEEDS_HUMAN:
                cache[cache_key(ticket)] = labels[ticket.id]
    return {ticket.id: result[ticket.id] for ticket in tickets}


def score(labels: Mapping[str, str], truth: Sequence[Labelled]) -> Evaluation:
    """Compare with the true labels. An unlabelled ticket counts as not correct."""
    correct = sum(labels.get(item.ticket.id) == item.label for item in truth)
    return Evaluation(scored=len(truth), correct=correct)


def evaluate(labelled: Sequence[Labelled], model: Model) -> Evaluation:
    """Measure accuracy on tickets the model has not been shown the answer to."""
    # A fixed seed keeps the reported number the same from run to run.
    examples = random.Random(7).sample(list(labelled), EXAMPLE_COUNT)
    shown = {item.ticket.text for item in examples}
    held_out = [item for item in labelled if item.ticket.text not in shown]
    labels = triage([item.ticket for item in held_out], model, examples)
    return score(labels, held_out)
