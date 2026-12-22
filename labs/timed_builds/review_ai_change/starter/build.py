"""Timed build: review and repair an AI-written change. 45 minutes, AI allowed.

A teammate asked a coding assistant for a ticket triage module for Brightwater
Broadband. It passes its three tests, and the teammate wants to merge today.
You are the reviewer. The module sends live customer tickets to teams.

    1. List what is wrong in REVIEW.md, worst first: what happens to a customer
       or to a number someone trusts, and the line that causes it.
    2. Fix what you found here. Keep the names and signatures.

What the module is meant to do
    - The model gets the JSON from build_prompt and returns a JSON list of
      {"id": ..., "label": ...}. The list can be in any order.
    - A ticket the model did not label clearly goes to NEEDS_HUMAN.
    - evaluate reports accuracy on labelled tickets. A manager will use the
      number to decide whether triage runs without a person.
    - Tickets contain names, addresses and phone numbers.
"""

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


def parse_label(raw: str) -> str:
    """Normalise the label returned by the model."""
    cleaned = raw.strip().lower()
    for label in LABELS:
        if label in cleaned:
            return label
    return NEEDS_HUMAN


def label_batch(
    tickets: Sequence[Ticket], model: Model, examples: Sequence[Labelled]
) -> dict[str, str]:
    """Label one batch of tickets with a single model call."""
    logger.info("labelling tickets: %s", [ticket.text for ticket in tickets])
    reply = model(build_prompt(tickets, examples))
    try:
        rows = json.loads(reply)
        return {
            ticket.id: parse_label(row["label"])
            for ticket, row in zip(tickets, rows, strict=False)
        }
    except (json.JSONDecodeError, KeyError, TypeError, AttributeError):
        # Fall back to the most common label so the queue keeps moving.
        return {ticket.id: "billing" for ticket in tickets}


def triage(
    tickets: Sequence[Ticket],
    model: Model,
    examples: Sequence[Labelled] = (),
    cache: MutableMapping[str, str] = {},  # noqa: B006
) -> dict[str, str]:
    """Return a label for every ticket, reusing cached labels when possible."""
    waiting = [ticket for ticket in tickets if ticket.id not in cache]
    for start in range(0, len(waiting) - BATCH_SIZE + 1, BATCH_SIZE):
        batch = waiting[start : start + BATCH_SIZE]
        cache.update(label_batch(batch, model, examples))
    return {ticket.id: cache[ticket.id] for ticket in tickets if ticket.id in cache}


def score(labels: Mapping[str, str], truth: Sequence[Labelled]) -> Evaluation:
    """Compare predicted labels with the true ones."""
    predicted = [
        item for item in truth if labels.get(item.ticket.id, NEEDS_HUMAN) != NEEDS_HUMAN
    ]
    correct = sum(labels[item.ticket.id] == item.label for item in predicted)
    return Evaluation(scored=len(predicted), correct=correct)


def evaluate(labelled: Sequence[Labelled], model: Model) -> Evaluation:
    """Measure accuracy on labelled tickets with few-shot examples."""
    # A fixed seed keeps the reported number the same from run to run.
    examples = random.Random(7).sample(list(labelled), EXAMPLE_COUNT)
    labels = triage([item.ticket for item in labelled], model, examples)
    return score(labels, labelled)
