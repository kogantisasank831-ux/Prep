"""Invent four months of card payments, some of them fraud, in time order.

Fraud comes in bursts on one stolen card. Three patterns exist, and the third starts
late, after any model trained on the early days has already been built.
"""

from __future__ import annotations

from functools import cache

import numpy as np
import pandas as pd  # type: ignore[import-untyped]

DAYS = 120
NEW_SCAM_DAY = 105
SHOPS = 600
BURSTS = 420  # stolen cards
KINDS = ("grocery", "fuel", "travel", "electronics", "gift cards", "restaurants")

NUMERIC = [
    "amount",
    "times_usual",
    "hour",
    "payments_last_hour",
    "hours_since_last",
    "device_age_days",
    "online",
    "abroad",
    "new_shop",
]
CATEGORICAL = ["kind"]
FEATURES = [*NUMERIC, *CATEGORICAL]


def _everyday(rng: np.random.Generator, cards: int) -> pd.DataFrame:
    usual = np.exp(rng.normal(3.2, 0.5, cards))
    traveller = rng.random(cards) < 0.12
    counts = rng.poisson(rng.gamma(3.0, 7.0, cards))
    card = np.repeat(np.arange(cards), counts)
    n = len(card)
    hour = np.clip(rng.normal(14.5, 4.2, n), 0, 23.99)
    night = rng.random(n) < 0.06
    hour = np.where(night, rng.uniform(0, 6, n), hour)
    treat = rng.random(n) < 0.08  # honest people buy sofas too
    amount = usual[card] * np.exp(
        rng.normal(0, 0.6, n) + treat * rng.uniform(1, 2.4, n)
    )
    device_birth = rng.integers(-900, 0, cards)
    day = rng.integers(0, DAYS, n)
    new_phone = rng.random(n) < 0.1
    return pd.DataFrame(
        {
            "card": card,
            "time": day * 24 + hour,
            "amount": amount,
            "online": rng.random(n) < 0.35,
            "abroad": traveller[card] & (rng.random(n) < 0.3),
            "kind": rng.choice(KINDS, n, p=[0.36, 0.14, 0.07, 0.1, 0.03, 0.3]),
            "shop": rng.integers(0, SHOPS, n),
            "new_shop": rng.random(n) < 0.3,
            "device_age_days": np.where(
                new_phone, rng.integers(0, 30, n), day - device_birth[card]
            ),
            "usual": usual[card],
            "fraud": 0,
            "pattern": "",
        }
    )


def _bursts(rng: np.random.Generator, cards: int) -> pd.DataFrame:
    usual = np.exp(rng.normal(3.2, 0.5, cards))
    rows = []
    for _ in range(BURSTS):
        start = float(rng.uniform(0, DAYS * 24 - 12))
        late = start >= NEW_SCAM_DAY * 24
        pattern = str(rng.choice(["cloned", "online"]))
        if late and rng.random() < 0.6:
            pattern = "refund scam"
        card = int(rng.integers(0, cards))
        size = int(rng.integers(1, 5))
        times = start + np.cumsum(rng.exponential(3.0, size))
        for step, time in enumerate(times):
            row = {
                "card": card,
                "time": float(time),
                "usual": usual[card],
                "fraud": 1,
                "pattern": pattern,
                "shop": int(rng.integers(0, SHOPS)),
                "new_shop": bool(rng.random() < 0.75),
                "online": True,
                "abroad": False,
                "kind": str(rng.choice(KINDS, p=[0.12, 0.08, 0.2, 0.3, 0.15, 0.15])),
                "device_age_days": int(rng.integers(0, 30)),
            }
            typical = usual[card]
            if pattern == "online":  # a tiny test payment, then bigger ones
                row["amount"] = (
                    float(rng.uniform(0.5, 3))
                    if step == 0 and size > 1
                    else typical * float(np.exp(rng.normal(0.9, 0.7)))
                )
            elif pattern == "cloned":  # a copied card used in shops in another country
                row["online"] = False
                row["abroad"] = bool(rng.random() < 0.65)
                row["device_age_days"] = int(rng.integers(100, 900))
                row["amount"] = typical * float(np.exp(rng.normal(0.8, 0.7)))
            else:  # the owner is tricked into paying, on their own phone
                row["kind"] = "gift cards"
                row["device_age_days"] = int(rng.integers(100, 900))
                row["amount"] = typical * float(np.exp(rng.normal(0.4, 0.4)))
            rows.append(row)
    return pd.DataFrame(rows)


@cache
def payments(cards: int = 5000, seed: int = 47) -> pd.DataFrame:
    """One row per payment, with features that use earlier payments only."""
    rng = np.random.default_rng(seed)
    everyday = _everyday(rng, cards)
    fraud = _bursts(rng, cards)
    usual = everyday.groupby("card")["usual"].first()
    # A burst scales with the victim's own spending, so reuse their usual amount.
    own = fraud["card"].map(usual).fillna(fraud["usual"])
    fraud["amount"] = np.where(
        fraud["amount"] < 3, fraud["amount"], fraud["amount"] * own / fraud["usual"]
    )
    fraud["usual"] = own
    table = pd.concat([everyday, fraud], ignore_index=True)
    table = table[table["time"] < DAYS * 24]
    table = table.sort_values(["time", "card"], kind="stable").reset_index(drop=True)

    table["day"] = (table["time"] // 24).astype(int)
    table["hour"] = table["time"] % 24
    table["times_usual"] = table["amount"] / table["usual"]
    gap = table.groupby("card")["time"].diff()
    table["hours_since_last"] = gap  # missing for a card's first payment
    recent = np.zeros(len(table))
    for rows in table.groupby("card").indices.values():
        times = np.asarray(table["time"])[rows]
        recent[rows] = np.arange(len(rows)) - np.searchsorted(times, times - 1.0)
    table["payments_last_hour"] = recent
    for name in NUMERIC:
        table[name] = table[name].astype(float)
    table["kind"] = pd.Categorical(table["kind"], categories=list(KINDS))
    return table.drop(columns=["usual"])
