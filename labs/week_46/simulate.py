"""Invent Kettleby's customers and the event tables a real warehouse would hold.

Time is counted in days from day 0. Every table is a plain log: one row per event,
with the day it happened. The model is never shown the hidden causes used here.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

import numpy as np
import pandas as pd  # type: ignore[import-untyped]

WEEKS = 60
AREAS = 400
PRICE_RISE_DAY = 270  # the Classic plan gets dearer
STILL_HERE = -9999  # no closing day


@dataclass(frozen=True)
class Warehouse:
    """Tables as they look on the last day, which is not how they looked before."""

    customers: pd.DataFrame  # one row per customer, overwritten in place
    boxes: pd.DataFrame  # weekly boxes: day, skipped, late
    visits: pd.DataFrame  # days on which the customer opened the app
    payments: pd.DataFrame  # failed payments only
    tickets: pd.DataFrame  # support tickets, including "cancel" ones
    cancellations: pd.DataFrame  # the day an account closed


@cache
def build_warehouse(customers: int = 9000, seed: int = 46) -> Warehouse:
    rng = np.random.default_rng(seed)
    ids = np.arange(customers)
    # Most customers joined before day 0, and the rest arrive over the year.
    joined = rng.integers(-300, 400, customers)
    plan = rng.choice(["Classic", "Family", "Taster"], customers, p=[0.55, 0.25, 0.2])
    channel = rng.choice(
        ["search", "friend", "voucher", "social"], customers, p=[0.35, 0.25, 0.25, 0.15]
    )
    area = rng.integers(0, AREAS, customers)
    courier = np.clip(rng.gamma(2.0, 0.035, AREAS), 0.01, 0.4)[area]
    opted_in = rng.random(customers) < 0.8

    keen = rng.normal(0, 1, customers)
    late_mood = np.zeros(customers)
    card_trouble = np.zeros(customers)
    active = np.ones(customers, dtype=bool)
    closed_day = np.full(customers, STILL_HERE)
    boxes, visits, payments, tickets = [], [], [], []

    for week in range(-8, WEEKS):
        start = week * 7
        here = active & (joined <= start)
        keen = 0.96 * keen + rng.normal(0, 0.28, customers)
        skipped = here & (rng.random(customers) < 1 / (1 + np.exp(1.9 + 1.0 * keen)))
        late = here & ~skipped & (rng.random(customers) < courier)
        failed = here & (rng.random(customers) < 0.02)
        opened = np.where(here, rng.poisson(np.exp(0.4 + 0.75 * keen)), 0)
        late_mood = 0.8 * late_mood + late
        card_trouble = 0.6 * card_trouble + failed

        who = ids[here]
        boxes.append(
            pd.DataFrame(
                {
                    "customer_id": who,
                    "day": start,
                    "skipped": skipped[here],
                    "late": late[here],
                }
            )
        )
        repeat = np.repeat(ids, opened)
        visits.append(
            pd.DataFrame(
                {
                    "customer_id": repeat,
                    "day": start + rng.integers(0, 7, len(repeat)),
                }
            )
        )
        payments.append(pd.DataFrame({"customer_id": ids[failed], "day": start}))
        complains = here & (rng.random(customers) < 0.015 + 0.25 * late)
        tickets.append(
            pd.DataFrame(
                {"customer_id": ids[complains], "day": start + 2, "topic": "delivery"}
            )
        )

        tenure = np.clip(start - joined, 0, 720) / 30
        dearer = (plan == "Classic") & (start >= PRICE_RISE_DAY)
        score = (
            -6.3
            - 1.5 * keen
            + 1.2 * late_mood
            + 2.0 * card_trouble
            + 0.8 * (channel == "voucher") * (tenure < 6)
            - 0.05 * np.minimum(tenure, 12)
            + 0.7 * dearer
        )
        leaves = here & (rng.random(customers) < 1 / (1 + np.exp(-score)))
        day = start + 3 + rng.integers(0, 4, customers)
        closed_day = np.where(leaves, day, closed_day)
        active &= ~leaves
        # Most people who leave write in first, a day or two before the account closes.
        writes = leaves & (rng.random(customers) < 0.6)
        tickets.append(
            pd.DataFrame(
                {
                    "customer_id": ids[writes],
                    "day": day[writes] - rng.integers(0, 3, int(writes.sum())),
                    "topic": "cancel",
                }
            )
        )

    closed = closed_day != STILL_HERE
    table = pd.DataFrame(
        {
            "customer_id": ids,
            "joined_day": joined,
            "plan": plan,
            "channel": channel,
            "area": [f"A{a:03d}" for a in area],
            # Closing an account clears marketing consent, in place, with no history.
            "email_opt_in": opted_in & ~closed,
            "email_opt_in_at_signup": opted_in,
        }
    )

    def log(parts: list[pd.DataFrame]) -> pd.DataFrame:
        joined_up = pd.concat(parts, ignore_index=True)
        return joined_up.sort_values(["day", "customer_id"]).reset_index(drop=True)

    return Warehouse(
        customers=table,
        boxes=log(boxes),
        visits=log(visits),
        payments=log(payments),
        tickets=log(tickets),
        cancellations=pd.DataFrame(
            {"customer_id": ids[closed], "day": closed_day[closed]}
        ).reset_index(drop=True),
    )
