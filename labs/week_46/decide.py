"""From a probability to a list of people to call, and what the list is worth."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd  # type: ignore[import-untyped]
from pydantic import BaseModel, ConfigDict, Field

from labs.week_46.features import labels
from labs.week_46.metrics import average_precision


class Economics(BaseModel):
    """Agreed with the retention team before any threshold is chosen."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    call_cost: float = Field(default=6.0, gt=0)  # pounds for each person called
    save_rate: float = Field(default=0.2, gt=0, le=1)  # leavers who stay after a call
    value_saved: float = Field(default=300.0, gt=0)  # margin from one saved customer

    @property
    def threshold(self) -> float:
        """Call when chance x save_rate x value_saved is more than call_cost."""
        return self.call_cost / (self.save_rate * self.value_saved)


@dataclass(frozen=True)
class Outcome:
    policy: str
    calls: int
    leavers_reached: int
    profit: float

    @property
    def precision(self) -> float:
        return self.leavers_reached / self.calls if self.calls else 0.0


def outcome(
    policy: str, y: np.ndarray, called: np.ndarray, money: Economics
) -> Outcome:
    calls, reached = int(called.sum()), int(y[called].sum())
    gained = reached * money.save_rate * money.value_saved
    return Outcome(policy, calls, reached, round(gained - calls * money.call_cost, 2))


def top_each_month(rows: pd.DataFrame, scores: np.ndarray, k: int) -> np.ndarray:
    """The k highest scores in each snapshot, because the team has k slots a month."""
    if k < 1:
        raise ValueError("k must be at least 1")
    months = np.asarray(rows["snapshot"])
    called = np.zeros(len(rows), dtype=bool)
    for month in np.unique(months):
        where = np.flatnonzero(months == month)
        called[where[np.argsort(-scores[where], kind="stable")[:k]]] = True
    return called


def interval_for_gain(
    rows: pd.DataFrame,
    better: np.ndarray,
    worse: np.ndarray,
    *,
    runs: int = 300,
    seed: int = 0,
) -> tuple[float, float, float]:
    """The gain in average precision, with a 95% interval from redrawing customers.

    One customer appears in several months, so whole customers are drawn, not rows.
    """
    rng = np.random.default_rng(seed)
    y = labels(rows)
    groups = list(rows.groupby("customer_id").indices.values())
    gains = []
    for _ in range(runs):
        drawn = rng.integers(0, len(groups), len(groups))
        pick = np.concatenate([groups[i] for i in drawn])
        gains.append(
            average_precision(y[pick], better[pick])
            - average_precision(y[pick], worse[pick])
        )
    low, high = np.quantile(gains, [0.025, 0.975])
    gain = average_precision(y, better) - average_precision(y, worse)
    return gain, float(low), float(high)
