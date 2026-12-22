"""Timed build: extract fields from a noisy model. 45 minutes, no AI.

Tidewell Boatyard receives repair quotes by email. A model reads each email and
should return JSON with four fields. It is right most of the time. The rest of
the time it adds prose, wraps the JSON in a code fence, gets a type wrong, or
invents a value that is not in the email.

Write ``extract`` and ``extract_all``. Do not change the data classes.

The model contract
    model(prompt) returns a string. The string should contain:
    {"supplier": str, "total": str, "currency": str, "due": "YYYY-MM-DD",
     "evidence": {"supplier": str, "total": str, "currency": str, "due": str}}
    Each evidence value is a quote copied from the email.

Rules
    1. Accept a JSON object that is bare, inside a code fence, or inside prose.
    2. Validate: supplier is not blank, total is a finite Decimal above zero,
       currency is one of CURRENCIES, due is a real ISO date.
    3. Every evidence quote must appear in the email, ignoring case and runs of
       whitespace. The total's quote must also contain the total. An email may
       write 1,250.00 where the field says 1250.00.
    4. If the reply is not valid, call the model once more. The second prompt
       must contain the email and what was wrong with the first reply.
    5. If the second reply is not valid either, return status "needs_review"
       with no quote and the list of problems. Never return a partial quote.
    6. extract_all keeps input order. One email that raises must not stop the
       others: it becomes "needs_review" too.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal

Model = Callable[[str], str]

CURRENCIES = frozenset({"GBP", "EUR", "USD"})


@dataclass(frozen=True)
class Quote:
    supplier: str
    total: Decimal
    currency: str
    due: date


@dataclass(frozen=True)
class Extraction:
    status: Literal["ok", "needs_review"]
    quote: Quote | None
    problems: tuple[str, ...]
    model_calls: int


def extract(email: str, model: Model) -> Extraction:
    raise NotImplementedError


def extract_all(emails: Sequence[str], model: Model) -> list[Extraction]:
    raise NotImplementedError
