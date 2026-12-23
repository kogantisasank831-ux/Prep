"""Turn event logs into one row per customer per snapshot, using only the past.

A snapshot is a day on which the model would have been run. Features may use events
up to and including that day. The label looks at the 30 days after it.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from functools import cache

import numpy as np
import pandas as pd  # type: ignore[import-untyped]

from labs.week_46.simulate import Warehouse, build_warehouse

HORIZON = 30
WINDOW = 28
SNAPSHOTS = tuple(range(60, 391, 30))

NUMERIC = [
    "tenure_days",
    "visits_28d",
    "visits_change",
    "days_since_visit",
    "skipped_28d",
    "late_28d",
    "failed_28d",
    "tickets_28d",
]
CATEGORICAL = ["plan", "channel"]


@dataclass(frozen=True)
class Peek:
    """Mistakes to switch on. All False is the honest table."""

    future_tickets: bool = False  # count tickets from the label window too
    todays_customer_table: bool = False  # read a column that is overwritten later


HONEST = Peek()


def _count(log: pd.DataFrame, after: int, upto: int) -> pd.Series:
    window = log[(log["day"] > after) & (log["day"] <= upto)]
    return window.groupby("customer_id").size()


def snapshot(warehouse: Warehouse, day: int, peek: Peek = HONEST) -> pd.DataFrame:
    """Every customer active on `day`, what was known that day, and what came next."""
    people = warehouse.customers.set_index("customer_id")
    closed = warehouse.cancellations.set_index("customer_id")["day"]
    closed_on = people.index.to_series().map(closed)
    # Seven days of history at least, and still a customer at the end of the day.
    active = (people["joined_day"] <= day - 7) & ~(closed_on <= day)
    rows = people.loc[active, ["plan", "channel", "area"]].copy()

    def put(name: str, counts: pd.Series) -> None:
        rows[name] = counts.reindex(rows.index).fillna(0).astype(float)

    rows["snapshot"] = day
    rows["tenure_days"] = (day - people.loc[active, "joined_day"]).astype(float)
    put("visits_28d", _count(warehouse.visits, day - WINDOW, day))
    put("before", _count(warehouse.visits, day - 2 * WINDOW, day - WINDOW))
    rows["visits_change"] = rows["visits_28d"] - rows.pop("before")
    past = warehouse.visits[warehouse.visits["day"] <= day]
    last = past.groupby("customer_id")["day"].max()
    # Missing on purpose for people who never opened the app: the pipeline handles it.
    rows["days_since_visit"] = (day - last).reindex(rows.index).astype(float)
    boxes = warehouse.boxes
    put("skipped_28d", _count(boxes[boxes["skipped"]], day - WINDOW, day))
    put("late_28d", _count(boxes[boxes["late"]], day - WINDOW, day))
    put("failed_28d", _count(warehouse.payments, day - WINDOW, day))
    upto = day + HORIZON if peek.future_tickets else day
    put("tickets_28d", _count(warehouse.tickets, day - WINDOW, upto))
    source = "email_opt_in" if peek.todays_customer_table else "email_opt_in_at_signup"
    rows["email_opt_in"] = people.loc[active, source].astype(float)

    leaves = (closed_on > day) & (closed_on <= day + HORIZON)
    rows["churned"] = leaves.loc[rows.index].astype(int)
    return rows.reset_index()


@cache
def build_table(peek: Peek = HONEST) -> pd.DataFrame:
    warehouse = build_warehouse()
    return pd.concat(
        [snapshot(warehouse, day, peek) for day in SNAPSHOTS], ignore_index=True
    )


POINT_IN_TIME_SQL = """
SELECT s.customer_id,
       s.snapshot,
       COUNT(t.day) AS tickets_28d
FROM snapshots AS s
LEFT JOIN tickets AS t
       ON t.customer_id = s.customer_id
      AND t.day >  s.snapshot - 28
      AND t.day <= s.snapshot          -- the line that prevents leakage
GROUP BY s.customer_id, s.snapshot
ORDER BY s.snapshot, s.customer_id
"""


def tickets_by_sql(table: pd.DataFrame) -> list[int]:
    """The same ticket feature, written as the query an interviewer would ask for."""
    with sqlite3.connect(":memory:") as db:
        table[["customer_id", "snapshot"]].to_sql("snapshots", db, index=False)
        build_warehouse().tickets.to_sql("tickets", db, index=False)
        db.execute("CREATE INDEX by_customer ON tickets (customer_id, day)")
        return [int(row[2]) for row in db.execute(POINT_IN_TIME_SQL)]


def months(table: pd.DataFrame, days: tuple[int, ...]) -> pd.DataFrame:
    return table[table["snapshot"].isin(days)].reset_index(drop=True)


def labels(table: pd.DataFrame) -> np.ndarray:
    return np.asarray(table["churned"], dtype=int)
