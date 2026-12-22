"""Checks for the review build. The first three are the tests the change came with."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from types import ModuleType
from typing import Any

from labs.timed_builds.checks import Check, expect


def right_label(text: str) -> str:
    """The true label of the test tickets, which name their topic."""
    if "bill" in text:
        return "billing"
    return "outage" if "offline" in text else "access"


class FakeModel:
    def __init__(
        self, reply: Callable[[list[dict[str, str]]], object] | None = None
    ) -> None:
        self.reply = reply or (
            lambda tickets: [
                {"id": t["id"], "label": right_label(t["text"])} for t in tickets
            ]
        )
        self.requests: list[dict[str, Any]] = []

    def __call__(self, prompt: str) -> str:
        request = json.loads(prompt)
        self.requests.append(request)
        reply = self.reply(request["tickets"])
        return reply if isinstance(reply, str) else json.dumps(reply)


def garbled(reply: str) -> FakeModel:
    """A model that always returns this text."""
    return FakeModel(lambda tickets: reply)


TOPICS = ("my bill is wrong", "the line is offline", "I cannot log in")


def make(build: ModuleType, count: int, prefix: str) -> list[Any]:
    return [
        build.Ticket(f"{prefix}{n}", f"{TOPICS[n % 3]}, case {prefix}{n}")
        for n in range(count)
    ]


def expected(tickets: list[Any]) -> dict[str, str]:
    return {ticket.id: right_label(ticket.text) for ticket in tickets}


def one_full_batch(build: ModuleType) -> None:
    tickets = make(build, 4, "a")
    expect(
        build.triage(tickets, FakeModel(), (), {}) == expected(tickets), "wrong labels"
    )


def cache_saves_a_call(build: ModuleType) -> None:
    tickets, model = make(build, 4, "b"), FakeModel()
    cache: dict[str, str] = {}
    build.triage(tickets, model, (), cache)
    expect(
        build.triage(tickets, model, (), cache) == expected(tickets),
        "wrong cached labels",
    )
    expect(len(model.requests) == 1, "the second run should use the cache")


def score_counts_right(build: ModuleType) -> None:
    truth = [build.Labelled(ticket, "billing") for ticket in make(build, 4, "c")]
    result = build.score(
        {"c0": "billing", "c1": "outage", "c2": "access", "c3": "billing"}, truth
    )
    expect(result.accuracy == 0.5, f"two of four are right, got {result.accuracy}")


def no_ticket_is_dropped(build: ModuleType) -> None:
    for count in (1, 5, 11):
        tickets = make(build, count, f"d{count}-")
        got = build.triage(tickets, FakeModel(), (), {})
        expect(got == expected(tickets), f"{count} tickets in, {len(got)} labels out")


def order_does_not_matter(build: ModuleType) -> None:
    def backwards(tickets: list[dict[str, str]]) -> object:
        return [
            {"id": t["id"], "label": right_label(t["text"])} for t in reversed(tickets)
        ]

    tickets = make(build, 4, "e")
    got = build.triage(tickets, FakeModel(backwards), (), {})
    expect(
        got == expected(tickets),
        "labels went to the wrong tickets when the reply was reordered",
    )


def unclear_labels_need_a_human(build: ModuleType) -> None:
    said = {
        "f0": "not billing",
        "f1": "billing or outage",
        "f2": " Outage ",
        "f3": "refund",
    }
    model = FakeModel(
        lambda tickets: [{"id": t["id"], "label": said[t["id"]]} for t in tickets]
    )
    got = build.triage(make(build, 4, "f"), model, (), {})
    human = build.NEEDS_HUMAN
    expect(got == {"f0": human, "f1": human, "f2": "outage", "f3": human}, f"got {got}")


def failures_need_a_human(build: ModuleType) -> None:
    human = build.NEEDS_HUMAN
    for number, reply in enumerate(
        ("Sorry, I am overloaded", '{"error": "busy"}', "[1, null]")
    ):
        tickets = make(build, 4, f"g{number}-")
        got = build.triage(tickets, garbled(reply), (), {})
        expect(
            set(got.values()) == {human} and len(got) == 4, f"{reply!r} became {got}"
        )
    model = FakeModel(lambda tickets: [{"id": tickets[0]["id"], "label": "billing"}])
    got = build.triage(make(build, 4, "h"), model, (), {})
    want = {"h0": "billing", "h1": human, "h2": human, "h3": human}
    expect(got == want, "tickets missing from the reply need a human")


def unlabelled_counts_as_wrong(build: ModuleType) -> None:
    truth = [build.Labelled(ticket, "billing") for ticket in make(build, 4, "i")]
    result = build.score(
        {"i0": "billing", "i1": build.NEEDS_HUMAN, "i2": "outage"}, truth
    )
    expect(result.scored == 4 and result.correct == 1, f"1 of 4, got {result}")


def examples_are_not_scored(build: ModuleType) -> None:
    labelled = [build.Labelled(t, right_label(t.text)) for t in make(build, 14, "j")]
    model = FakeModel()
    result = build.evaluate(labelled, model)
    expect(len(model.requests) > 0, "evaluate did not call the model")
    shown = {item["text"] for request in model.requests for item in request["examples"]}
    asked = {item["text"] for request in model.requests for item in request["tickets"]}
    expect(len(shown) > 0, "keep the few-shot examples")
    expect(
        not shown & asked, "the model was shown the answers to tickets it was scored on"
    )
    expect(result.scored == 14 - len(shown), f"scored {result.scored} tickets")
    expect(
        build.evaluate(labelled, FakeModel()) == result, "the number must be repeatable"
    )


def cache_is_not_stale_or_shared(build: ModuleType) -> None:
    before = [build.Ticket(f"k{n}", "my bill is wrong") for n in range(4)]
    after = [build.Ticket(f"k{n}", "the line is offline") for n in range(4)]
    cache: dict[str, str] = {}
    build.triage(before, FakeModel(), (), cache)
    got = build.triage(after, FakeModel(), (), cache)
    expect(set(got.values()) == {"outage"}, "an edited ticket kept its old label")
    first, second = FakeModel(), FakeModel()
    tickets = make(build, 4, "l")
    build.triage(tickets, first)
    build.triage(tickets, second)
    expect(len(second.requests) == 1, "two callers with no cache share hidden state")


def logs_hold_no_ticket_text(build: ModuleType) -> None:
    messages: list[str] = []

    class Keep(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            messages.append(record.getMessage())

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    root.addHandler(Keep())
    secret = "call me on 07700 900123, my bill is wrong"
    got = build.triage(
        [build.Ticket(f"m{n}", secret) for n in range(4)], FakeModel(), (), {}
    )
    expect(len(got) == 4, "four tickets need four labels")
    expect(
        not any("900123" in text for text in messages),
        "a phone number reached the logs",
    )


CHECKS = (
    Check("one_full_batch", 4, True, one_full_batch, "a full batch is labelled"),
    Check(
        "cache_saves_a_call",
        3,
        True,
        cache_saves_a_call,
        "a repeated ticket uses the cache",
    ),
    Check(
        "score_counts",
        3,
        True,
        score_counts_right,
        "accuracy on fully labelled tickets",
    ),
    Check(
        "no_ticket_dropped", 9, False, no_ticket_is_dropped, "every ticket gets a label"
    ),
    Check(
        "any_order", 9, False, order_does_not_matter, "labels follow ids, not positions"
    ),
    Check(
        "unclear_labels",
        8,
        False,
        unclear_labels_need_a_human,
        "an unclear label needs a human",
    ),
    Check("failures", 8, False, failures_need_a_human, "a failed reply needs a human"),
    Check(
        "honest_accuracy",
        8,
        False,
        unlabelled_counts_as_wrong,
        "unlabelled is not left out",
    ),
    Check(
        "no_leak",
        7,
        False,
        examples_are_not_scored,
        "few-shot examples are never scored",
    ),
    Check(
        "cache",
        6,
        False,
        cache_is_not_stale_or_shared,
        "the cache is not stale or shared",
    ),
    Check(
        "private_logs",
        5,
        False,
        logs_hold_no_ticket_text,
        "ticket text stays out of the logs",
    ),
)
