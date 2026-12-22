"""Checks for the noisy extraction build."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from types import ModuleType
from typing import Any

from labs.timed_builds.checks import Check, expect

EMAIL = (
    "Hello Tidewell,\nThanks for the photos. Kestrel Marine can replace the\n"
    "rudder bearing for GBP 1,250.00 including parts. Payment is due 1 March 2027.\nRuth"
)
GOOD: dict[str, Any] = {
    "supplier": "Kestrel Marine",
    "total": "1250.00",
    "currency": "GBP",
    "due": "2027-03-01",
    "evidence": {
        "supplier": "Kestrel Marine",
        "total": "GBP 1,250.00",
        "currency": "GBP",
        "due": "due 1 March 2027",
    },
}


def reply(**changes: object) -> str:
    return json.dumps(GOOD | changes)


def quotes(**changes: str) -> str:
    return reply(evidence=GOOD["evidence"] | changes)


class Script:
    """A model that returns the given replies in order and keeps the prompts."""

    def __init__(self, *replies: str) -> None:
        self.replies = list(replies)
        self.prompts: list[str] = []

    def __call__(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.replies[min(len(self.prompts), len(self.replies)) - 1]


def is_good(result: Any, calls: int) -> None:
    expect(
        result.status == "ok", f"expected ok, got {result.status}: {result.problems}"
    )
    expect(result.quote.supplier == "Kestrel Marine", "wrong supplier")
    expect(result.quote.total == Decimal("1250.00"), "wrong total")
    expect(isinstance(result.quote.total, Decimal), "total must be a Decimal")
    expect(result.quote.currency == "GBP", "wrong currency")
    expect(result.quote.due == date(2027, 3, 1), "wrong due date")
    expect(result.model_calls == calls, f"expected {calls} model call(s)")


def bare_json(build: ModuleType) -> None:
    is_good(build.extract(EMAIL, Script(reply())), 1)


def wrapped_json(build: ModuleType) -> None:
    fence = "`" * 3
    for text in (
        f"{fence}json\n{reply()}\n{fence}",
        f"Here is the quote you asked for:\n{reply()}\nLet me know if {{anything}} is off.",
        f"I filled in {{supplier}} and the rest.\n{reply()}",
    ):
        is_good(build.extract(EMAIL, Script(text)), 1)


def repairs_once(build: ModuleType) -> None:
    model = Script(reply(currency="pounds"), reply())
    is_good(build.extract(EMAIL, model), 2)
    expect(
        "Kestrel Marine can replace" in model.prompts[1],
        "the repair prompt lost the email",
    )
    expect(
        "currency" in model.prompts[1].replace(model.prompts[0], "").lower(),
        "say what failed",
    )


def gives_up(build: ModuleType) -> None:
    model = Script("Sorry, I cannot help with that.")
    result = build.extract(EMAIL, model)
    expect(result.status == "needs_review", "two bad replies must go to review")
    expect(result.quote is None, "never return a partial quote")
    expect(len(result.problems) > 0, "list the problems")
    expect(
        len(model.prompts) == 2 and result.model_calls == 2,
        "call the model exactly twice",
    )


def rejects(*bad: str) -> Callable[[ModuleType], None]:
    def run(build: ModuleType) -> None:
        for text in bad:
            result = build.extract(EMAIL, Script(text))
            expect(result.status == "needs_review", f"accepted {text[:110]}")
            expect(result.quote is None, "never return a partial quote")

    return run


def spacing_is_ignored(build: ModuleType) -> None:
    is_good(build.extract(EMAIL, Script(quotes(supplier="KESTREL  marine"))), 1)
    line_break = quotes(supplier="Kestrel Marine can replace the rudder bearing")
    is_good(build.extract(EMAIL, Script(line_break)), 1)


def batch_survives(build: ModuleType) -> None:
    def model(prompt: str) -> str:
        if "TIMEOUT" in prompt:
            raise TimeoutError("model timed out")
        return "no idea" if "Kestrel" not in prompt else reply()

    results = build.extract_all(
        [EMAIL, "TIMEOUT please", "Lunch on Friday?", EMAIL], model
    )
    expect(
        [item.status for item in results]
        == ["ok", "needs_review", "needs_review", "ok"],
        "keep the order, and send only the failures to review",
    )
    expect(
        all(item.problems for item in results[1:3]), "a failed email needs a problem"
    )


CHECKS = (
    Check("bare_json", 8, True, bare_json, "a clean reply becomes a typed quote"),
    Check(
        "wrapped_json", 9, True, wrapped_json, "JSON in a fence or in prose is found"
    ),
    Check(
        "repairs_once",
        8,
        True,
        repairs_once,
        "one repair call that says what was wrong",
    ),
    Check(
        "gives_up", 7, False, gives_up, "two bad replies go to review, with no quote"
    ),
    Check(
        "rejects_types",
        10,
        False,
        rejects(
            reply(total="NaN"),
            reply(total="-1250.00"),
            reply(total="Infinity"),
            reply(due="2027-02-30"),
            reply(due="01/03/2027"),
            reply(supplier="   "),
            reply(evidence=None),
            json.dumps([GOOD["supplier"], 1250]),
        ),
        "wrong types and impossible values are rejected",
    ),
    Check(
        "rejects_invented_quotes",
        10,
        False,
        rejects(
            quotes(supplier="Kestrel Marine Ltd"), quotes(due="due 3 January 2027")
        ),
        "a quote that is not in the email is rejected",
    ),
    Check(
        "rejects_wrong_total",
        8,
        False,
        rejects(
            reply(total="9250.00"),
            reply(total="250.00"),
            quotes(total="including parts"),
        ),
        "a real quote that does not support the total is rejected",
    ),
    Check(
        "spacing_is_ignored",
        4,
        False,
        spacing_is_ignored,
        "case and line breaks are ignored",
    ),
    Check(
        "batch_survives",
        6,
        False,
        batch_survives,
        "one failure does not stop the batch",
    ),
)
