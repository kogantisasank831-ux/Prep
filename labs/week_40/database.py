"""Build the fictional Fernhill Bikes database. Same rows on every run."""

from __future__ import annotations

import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql")
SEED = 40

STORES = [
    (1, "Harbour", "North"),
    (2, "Quayside", "North"),
    (3, "Castle Hill", "Central"),
    (4, "Old Mill", "Central"),
    (5, "Riverside", "South"),
    (6, "Station", "South"),
]
MODELS = [
    (1, "Tern Lite", "city"),
    (2, "Heron", "city"),
    (3, "Volt 3", "ebike"),
    (4, "Volt Max", "ebike"),
    (5, "Ridgeback", "mtb"),
    (6, "Scree", "mtb"),
    (7, "Packhorse", "cargo"),
]
DAY_RATE_CENTS = {"city": 1800, "ebike": 3900, "mtb": 3200, "cargo": 4500}
REASONS = ("brakes", "tyres", "battery", "drivetrain")


def _pick(rng: random.Random, options: list[int], weights: list[int]) -> int:
    return rng.choices(options, weights)[0]


def build(path: Path) -> None:
    """Create the database file. The caller owns the path; it must not exist."""
    rng = random.Random(SEED)
    db = sqlite3.connect(path)
    try:
        db.executescript(SCHEMA.read_text(encoding="utf-8"))
        db.executemany("INSERT INTO stores VALUES (?, ?, ?)", STORES)
        db.executemany("INSERT INTO models VALUES (?, ?, ?)", MODELS)
        _people(db, rng)
        _bikes(db, rng)
        _rentals(db, rng)
        db.commit()
    finally:
        db.close()


def _people(db: sqlite3.Connection, rng: random.Random) -> None:
    for i in range(1, 19):
        store = (i - 1) % 6 + 1
        manager = None if i <= 6 else store
        db.execute(
            "INSERT INTO staff VALUES (?, ?, ?, ?)",
            (i, f"Staff {i:02d}", store, manager),
        )
    for i in range(1, 121):
        tier = rng.choices(["standard", "silver", "gold"], [6, 3, 1])[0]
        store = _pick(rng, [1, 2, 3, 4, 5, 6], [5, 3, 4, 2, 3, 1])
        joined = date(2024, 1, 1) + timedelta(days=rng.randrange(700))
        db.execute(
            "INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?)",
            (
                i,
                f"Customer {i:03d}",
                f"customer{i:03d}@mail.example",
                tier,
                store,
                joined.isoformat(),
            ),
        )


def _bikes(db: sqlite3.Connection, rng: random.Random) -> None:
    tags = []
    for i in range(1, 61):
        tag = f"FH-{rng.randrange(1000, 9999)}-{i:02d}"
        model = _pick(rng, [1, 2, 3, 4, 5, 6, 7], [4, 3, 4, 2, 3, 2, 2])
        store = _pick(rng, [1, 2, 3, 4, 5, 6], [4, 3, 3, 2, 3, 2])
        db.execute("INSERT INTO bikes VALUES (?, ?, ?, ?)", (i, tag, model, store))
        tags.append(tag)
    for i in range(1, 141):
        opened = date(2026, 1, 1) + timedelta(days=rng.randrange(181))
        db.execute(
            "INSERT INTO svc_log VALUES (?, ?, ?, ?, ?)",
            (
                i,
                rng.choice(tags),
                opened.isoformat(),
                rng.choice(REASONS),
                rng.randrange(8, 95) * 100,
            ),
        )


def _rentals(db: sqlite3.Connection, rng: random.Random) -> None:
    category: dict[int, str] = {
        int(bike): str(name)
        for bike, name in db.execute(
            "SELECT b.bike_id, m.category FROM bikes b JOIN models m USING (model_id)"
        )
    }
    payment_id = 0
    for rental in range(1, 601):
        out_store = _pick(rng, [1, 2, 3, 4, 5, 6], [6, 3, 5, 2, 3, 2])
        in_store = out_store if rng.random() < 0.8 else rng.randrange(1, 7)
        # Most staff serve at their own store, but some cover shifts elsewhere.
        at_store = out_store if rng.random() < 0.8 else rng.randrange(1, 7)
        staff = at_store + 6 * rng.randrange(3)
        started = datetime(2026, 1, 1, 9) + timedelta(
            days=rng.randrange(181), minutes=15 * rng.randrange(36)
        )
        status = rng.choices(["R", "O", "B", "X"], [80, 4, 4, 12])[0]
        db.execute(
            "INSERT INTO rentals VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                rental,
                rng.randrange(1, 121),
                out_store,
                in_store,
                staff,
                started.strftime("%Y-%m-%d %H:%M"),
                status,
            ),
        )
        total = 0
        bikes = rng.sample(range(1, 61), rng.choices([1, 2, 3, 4], [5, 3, 1, 1])[0])
        days = rng.randrange(1, 6)
        for bike in bikes:
            rate = DAY_RATE_CENTS[category[bike]]
            total += rate * days
            db.execute(
                "INSERT INTO rental_bikes VALUES (?, ?, ?, ?)",
                (rental, bike, days, rate),
            )

        for kind, cents, when in _payments(rng, total, status, started):
            payment_id += 1
            db.execute(
                "INSERT INTO payments VALUES (?, ?, ?, ?, ?)",
                (payment_id, rental, kind, cents, when.strftime("%Y-%m-%d %H:%M")),
            )


def _payments(
    rng: random.Random, total: int, status: str, started: datetime
) -> list[tuple[str, int, datetime]]:
    """Deposit plus balance, or one charge; cancelled rentals are mostly refunded."""
    if rng.random() < 0.4:
        deposit = total * 3 // 10
        paid = [
            ("charge", deposit, started),
            ("charge", total - deposit, started + timedelta(hours=1)),
        ]
    else:
        paid = [("charge", total, started)]
    if status == "X":
        paid.append(("refund", total * 9 // 10, started + timedelta(hours=2)))
    elif rng.random() < 0.06:
        paid.append(("refund", total // 5, started + timedelta(hours=3)))
    return paid
