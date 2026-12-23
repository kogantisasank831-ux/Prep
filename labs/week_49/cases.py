"""Four invented weeks at Tokrigo, a fictional grocery delivery app.

Each case opens with one alarming sentence. The rows behind it hold the reason.
"""

from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import dataclass, replace
from functools import cache
from itertools import product

CITIES = {"Bengaluru": 0.34, "Mumbai": 0.28, "Pune": 0.21, "Hyderabad": 0.17}
PLATFORMS = {"android": 0.62, "ios": 0.26, "web": 0.12}
CUSTOMERS = {"returning": 0.80, "new": 0.20}
DIMENSIONS = ("city", "platform", "customer")
STEPS = ("sessions", "carts", "checkouts", "orders")
WEEKLY_SESSIONS = 400_000

# Chance of moving to the next step: session to cart, cart to checkout, checkout to order.
RATES = {"returning": (0.42, 0.72, 0.88), "new": (0.17, 0.50, 0.80)}
PLATFORM_LIFT = {"android": 1.00, "ios": 1.05, "web": 0.82}

PERIODS = ("usual", "before", "after")


@dataclass(frozen=True)
class Row:
    period: str
    city: str
    platform: str
    customer: str
    sessions: int
    carts: int
    checkouts: int
    orders: int
    ledger_orders: int


@dataclass(frozen=True)
class Case:
    name: str
    prompt: str
    calendar: tuple[str, ...]
    answer: str


@dataclass(frozen=True)
class Segment:
    """What makes one segment differ from an ordinary week."""

    traffic: float = 1.0
    cart: float = 1.0
    pay: float = 1.0
    logged: float = 1.0


CASES = {
    case.name: case
    for case in (
        Case(
            "case-1",
            "Orders fell this week. What happened?",
            (
                "Tuesday: a rival launched in Mumbai with a week of free delivery",
                "Wednesday: the Android app was updated to version 7.4",
                "Friday: heavy rain in Hyderabad",
            ),
            "Payments on Android broke in every city. People reach checkout as "
            "before and then fail to pay, so look at the 7.4 update first.",
        ),
        Case(
            "case-2",
            "Conversion fell this week, and the product head wants last week's "
            "home page back. Should we roll it back?",
            (
                "Monday: a new home page went live for everyone",
                "Monday: a cricket sponsorship began, aimed at people new to the app",
            ),
            "No. New and returning customers each convert as well as before. The "
            "sponsorship brought many new visitors, who always convert less, and "
            "total orders rose.",
        ),
        Case(
            "case-3",
            "The dashboard says that iOS orders collapsed. Is the iOS app broken?",
            (
                "Tuesday: a rival's app was featured in the App Store",
                "Thursday: the iOS analytics library was replaced",
            ),
            "The app is fine and the tracking is not. The payment ledger shows the "
            "usual number of iOS orders, so the missing ones were never logged.",
        ),
        Case(
            "case-4",
            "Orders are down sharply on last week. Do we need a rescue discount?",
            (
                "Last week: the festival of Diwali",
                "Tuesday: delivery fees rose by 5 rupees in Pune",
            ),
            "No. Last week was a festival peak. Against an ordinary week, orders "
            "are flat in every city, Pune included.",
        ),
    )
}


def effect(case: str, period: str, platform: str, customer: str) -> Segment:
    """The planted cause. Everything else in a case is noise or a distraction."""
    if case == "case-1" and period == "after" and platform == "android":
        return Segment(pay=0.76)
    if case == "case-2" and period == "after" and customer == "new":
        return Segment(traffic=2.6)
    if case == "case-3" and period == "after" and platform == "ios":
        return Segment(logged=0.45)
    if case == "case-4" and period == "before":
        return Segment(traffic=1.22, cart=1.06)
    return Segment()


def draw(rng: random.Random, trials: int, chance: float) -> int:
    """A binomial count, by its normal approximation."""
    spread = (trials * chance * (1 - chance)) ** 0.5
    return min(trials, max(0, round(rng.gauss(trials * chance, spread))))


@cache
def rows(case: str) -> tuple[Row, ...]:
    if case not in CASES:
        raise ValueError(f"unknown case: {case}")
    rng = random.Random(f"tokrigo:{case}")
    out = []
    for period, city, platform, customer in product(
        PERIODS, CITIES, PLATFORMS, CUSTOMERS
    ):
        change = effect(case, period, platform, customer)
        cart, checkout, pay = RATES[customer]
        share = CITIES[city] * PLATFORMS[platform] * CUSTOMERS[customer]
        wobble = rng.gauss(1.0, 0.012)
        sessions = round(WEEKLY_SESSIONS * share * change.traffic * wobble)
        carts = draw(rng, sessions, cart * PLATFORM_LIFT[platform] * change.cart)
        checkouts = draw(rng, carts, checkout)
        paid = draw(rng, checkouts, pay * change.pay)
        logged = paid if change.logged == 1.0 else draw(rng, paid, change.logged)
        out.append(
            Row(
                period,
                city,
                platform,
                customer,
                sessions,
                carts,
                checkouts,
                logged,
                paid,
            )
        )
    return tuple(out)


def total(picked: Iterable[Row]) -> Row:
    """Add rows up. The labels of the result mean nothing."""
    answer = Row("", "", "", "", 0, 0, 0, 0, 0)
    for row in picked:
        answer = replace(
            answer,
            sessions=answer.sessions + row.sessions,
            carts=answer.carts + row.carts,
            checkouts=answer.checkouts + row.checkouts,
            orders=answer.orders + row.orders,
            ledger_orders=answer.ledger_orders + row.ledger_orders,
        )
    return answer


def select(case: str, period: str, **labels: str) -> Row:
    return total(
        row
        for row in rows(case)
        if row.period == period
        and all(getattr(row, key) == value for key, value in labels.items())
    )
