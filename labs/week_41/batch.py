"""A batch pipeline that survives partial failure, shuffled results and a crash.

The provider here is a fake with the documented contract: results come back in
any order, each request succeeds, errors or expires by itself, and creating a
batch can succeed even though the caller never sees the reply.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import sqlite3
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from labs.week_41.config import Provider

CUSTOM_ID = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
Fault = Literal["drain", "pump", "heater", "door", "electronics", "none"]


class Label(BaseModel):
    """What the model must return. Model output is untrusted input."""

    model_config = ConfigDict(extra="forbid")
    fault: Fault
    safety_risk: bool


@dataclass(frozen=True)
class Item:
    custom_id: str
    text: str

    def size(self) -> int:
        line = json.dumps({"custom_id": self.custom_id, "text": self.text})
        return len(line.encode()) + 1


@dataclass(frozen=True)
class Result:
    custom_id: str
    kind: Literal["succeeded", "errored", "expired"]
    body: str = ""
    stop_reason: str = "end_turn"
    error: str = ""


def custom_id(report_id: str, prompt_version: str, text: str) -> str:
    """Same report, prompt and text give the same id, so a rerun is a no-op and
    a changed prompt or report is new work."""
    digest = hashlib.sha256(text.encode()).hexdigest()[:10]
    value = f"{report_id}_{prompt_version}_{digest}"
    if not CUSTOM_ID.fullmatch(value):
        raise ValueError(f"not a valid custom_id: {value!r}")
    return value


def pack(items: Iterable[Item], max_requests: int, max_bytes: int) -> list[list[Item]]:
    """Split items into batches that respect both limits, keeping order."""
    batches: list[list[Item]] = []
    used = 0
    for item in items:
        size = item.size()
        if size > max_bytes:
            raise ValueError(f"{item.custom_id} alone exceeds the size limit")
        if not batches or len(batches[-1]) == max_requests or used + size > max_bytes:
            batches.append([])
            used = 0
        batches[-1].append(item)
        used += size
    return batches


# ----- fake provider ----------------------------------------------------------


class LostReply(ConnectionError):
    """The batch was created but the response never arrived."""


class FakeBatches:
    """Deterministic for a seed. ``faults`` maps custom_id to its first outcomes."""

    def __init__(
        self,
        seed: int = 41,
        faults: Mapping[str, Sequence[str]] | None = None,
        lose_reply_on: int | None = None,
    ) -> None:
        self._random = random.Random(seed)
        self._faults = {k: list(v) for k, v in (faults or {}).items()}
        self._lose_reply_on = lose_reply_on
        self._batches: dict[str, list[Item]] = {}
        self.billed: Counter[str] = Counter()

    def create(self, items: Sequence[Item]) -> str:
        ids = [i.custom_id for i in items]
        if len(set(ids)) != len(ids):
            raise ValueError("custom_id must be unique within a batch")
        batch_id = f"batch_{len(self._batches) + 1:03d}"
        self._batches[batch_id] = list(items)
        if self._lose_reply_on == len(self._batches):
            raise LostReply(batch_id)
        return batch_id

    def list_batches(self) -> dict[str, frozenset[str]]:
        return {k: frozenset(i.custom_id for i in v) for k, v in self._batches.items()}

    def results(self, batch_id: str) -> Iterator[Result]:
        items = list(self._batches[batch_id])
        self._random.shuffle(items)
        for item in items:
            queue = self._faults.get(item.custom_id)
            yield self._outcome(item, queue.pop(0) if queue else "ok")

    def _outcome(self, item: Item, fault: str) -> Result:
        if fault == "expired":
            return Result(item.custom_id, "expired")
        if fault in ("api_error", "invalid_request_error"):
            return Result(item.custom_id, "errored", error=fault)
        self.billed[item.custom_id] += 1  # only a produced message is billed
        body = json.dumps(_label(item.text))
        if fault == "truncated":
            return Result(item.custom_id, "succeeded", body[:12], "max_tokens")
        if fault == "bad_label":
            return Result(item.custom_id, "succeeded", '{"fault": "gremlins"}')
        return Result(item.custom_id, "succeeded", body)


def _label(text: str) -> dict[str, object]:
    lowered = text.lower()
    faults = ("drain", "pump", "heater", "door", "electronics")
    found = next((f for f in faults if f in lowered), "none")
    return {"fault": found, "safety_risk": "smoke" in lowered or "burn" in lowered}


# ----- ledger and pipeline ----------------------------------------------------


class Ledger:
    """One row per custom_id. States: pending, submitting, submitted, done,
    review (needs a person)."""

    def __init__(self, path: str = ":memory:") -> None:
        self._db = sqlite3.connect(path)
        self._db.execute(
            "create table if not exists items (custom_id text primary key, text text"
            " not null, state text not null default 'pending', attempts integer not"
            " null default 0, batch_id text, outcome text)"
        )
        self._db.execute("create table if not exists batches (id text primary key)")

    def add(self, items: Iterable[Item]) -> int:
        """Insert new work and ignore work already known. Returns rows added."""
        before = self._db.total_changes
        with self._db:
            self._db.executemany(
                "insert or ignore into items (custom_id, text) values (?, ?)",
                [(i.custom_id, i.text) for i in items],
            )
        return self._db.total_changes - before

    def in_state(self, state: str) -> list[Item]:
        rows = self._db.execute(
            "select custom_id, text from items where state = ? order by rowid", (state,)
        )
        return [Item(*row) for row in rows]

    def counts(self) -> dict[str, int]:
        rows = self._db.execute("select state, count(*) from items group by state")
        return dict(rows.fetchall())

    def outcomes(self, state: str) -> dict[str, str]:
        rows = self._db.execute(
            "select custom_id, outcome from items where state = ?", (state,)
        )
        return dict(rows.fetchall())

    def open_batches(self) -> list[str]:
        rows = self._db.execute(
            "select distinct batch_id from items where state = 'submitted' order by 1"
        )
        return [row[0] for row in rows]

    def begin(self, items: Sequence[Item]) -> None:
        with self._db:
            self._db.executemany(
                "update items set state = 'submitting', attempts = attempts + 1"
                " where custom_id = ? and state = 'pending'",
                [(i.custom_id,) for i in items],
            )

    def submitted(self, ids: Iterable[str], batch_id: str) -> None:
        with self._db:
            self._db.execute("insert into batches (id) values (?)", (batch_id,))
            self._db.executemany(
                "update items set state = 'submitted', batch_id = ?"
                " where custom_id = ? and state = 'submitting'",
                [(batch_id, i) for i in ids],
            )

    def known_batches(self) -> set[str]:
        return {row[0] for row in self._db.execute("select id from batches")}

    def reset(self, ids: Iterable[str]) -> None:
        with self._db:
            self._db.executemany(
                "update items set state = 'pending', attempts = attempts - 1"
                " where custom_id = ? and state = 'submitting'",
                [(i,) for i in ids],
            )

    def settle(self, cid: str, batch_id: str, state: str, outcome: str) -> bool:
        """Apply one result once. A replayed or foreign result changes nothing."""
        with self._db:
            done = self._db.execute(
                "update items set state = ?, outcome = ?"
                " where custom_id = ? and state = 'submitted' and batch_id = ?",
                (state, outcome, cid, batch_id),
            )
        return done.rowcount == 1

    def attempts(self, cid: str) -> int:
        row = self._db.execute(
            "select attempts from items where custom_id = ?", (cid,)
        ).fetchone()
        if row is None:
            raise KeyError(cid)
        return int(row[0])


def judge(result: Result) -> tuple[str, str]:
    """Next state and reason for one result: done, pending (retry) or review."""
    if result.kind == "expired":
        return "pending", "expired"
    if result.kind == "errored":
        if result.error == "invalid_request_error":
            return "review", "invalid request: resending it cannot help"
        return "pending", result.error
    if result.stop_reason != "end_turn":
        return "review", f"stopped early: {result.stop_reason}"
    try:
        label = Label.model_validate_json(result.body)
    except ValidationError:
        return "review", "output failed validation"
    return "done", label.model_dump_json()


def submit(ledger: Ledger, provider: FakeBatches, limits: Provider) -> list[str]:
    created = []
    for chunk in pack(
        ledger.in_state("pending"),
        limits.batch_max_requests,
        limits.batch_max_mb * 1_000_000,
    ):
        ledger.begin(chunk)  # record the intent before the network call
        batch_id = provider.create(chunk)
        ledger.submitted((i.custom_id for i in chunk), batch_id)
        created.append(batch_id)
    return created


def recover(ledger: Ledger, provider: FakeBatches) -> list[str]:
    """After a crash, adopt batches that exist instead of sending them again."""
    waiting = {i.custom_id for i in ledger.in_state("submitting")}
    adopted = []
    known = ledger.known_batches()
    for batch_id, ids in provider.list_batches().items():
        if batch_id not in known and ids <= waiting:
            ledger.submitted(ids, batch_id)
            waiting -= ids
            adopted.append(batch_id)
    ledger.reset(waiting)
    return adopted


def collect(
    ledger: Ledger, provider: FakeBatches, max_attempts: int = 3
) -> Counter[str]:
    seen: Counter[str] = Counter()
    for batch_id in ledger.open_batches():
        for result in provider.results(batch_id):
            state, reason = judge(result)
            if state == "pending" and ledger.attempts(result.custom_id) >= max_attempts:
                state, reason = "review", f"gave up after {max_attempts}: {reason}"
            if ledger.settle(result.custom_id, batch_id, state, reason):
                seen[state] += 1
    return seen


def run(
    ledger: Ledger, provider: FakeBatches, limits: Provider, max_rounds: int = 5
) -> int:
    """Submit and collect until nothing is pending. Returns rounds used."""
    for round_number in range(1, max_rounds + 1):
        recover(ledger, provider)
        submit(ledger, provider, limits)
        collect(ledger, provider)
        if not ledger.in_state("pending"):
            return round_number
    raise RuntimeError(f"work still pending after {max_rounds} rounds")
