"""Run model-written SQL without trusting it.

The agent never connects to the real database. It gets a snapshot that holds
only the rows and columns this user may see, and an authorizer that permits
SELECT and nothing else. In PostgreSQL the same job is done by a role with
SELECT on a schema of views, row-level security, a read-only transaction and
a statement timeout.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

HIDDEN_COLUMNS = {("customers", "full_name"), ("customers", "email")} | {
    ("staff", "full_name")
}
FUNCTIONS = {
    "avg", "coalesce", "count", "date", "ifnull", "like", "lower", "max", "min",
    "nullif", "round", "row_number", "strftime", "substr", "sum", "total",
    "upper",
}  # fmt: skip
MAX_ROWS = 200
MAX_STEPS = 400  # progress-handler ticks of 10,000 SQLite instructions each
MAX_SQL_CHARS = 4000

_IN_STORES = "(SELECT value FROM json_each(:stores))"
_RENTALS = f"SELECT rental_id FROM src.rentals WHERE out_store IN {_IN_STORES}"
ROW_SCOPE = {
    "customers": f"home_store IN {_IN_STORES}",
    "staff": f"store_id IN {_IN_STORES}",
    "bikes": f"store_id IN {_IN_STORES}",
    "rentals": f"out_store IN {_IN_STORES}",
    "rental_bikes": f"rental_id IN ({_RENTALS})",
    "payments": f"rental_id IN ({_RENTALS})",
    "svc_log": "asset_tag IN (SELECT frame_no FROM src.bikes "
    f"WHERE store_id IN {_IN_STORES})",
}


@dataclass(frozen=True)
class Principal:
    """Who is asking. Set by the application after sign-in, never by the model."""

    name: str
    stores: tuple[int, ...] = (1, 2, 3, 4, 5, 6)


ANALYST = Principal("analyst")


@dataclass(frozen=True)
class QueryResult:
    columns: tuple[str, ...]
    rows: tuple[tuple[object, ...], ...]
    truncated: bool


class QueryError(Exception):
    """The database rejected the SQL. The message is safe to show the model."""


class QueryRefused(QueryError):
    """The guard rejected the SQL. Repairing it is not the model's job."""


def visible_columns(db: sqlite3.Connection, table: str) -> list[str]:
    names = [str(r[1]) for r in db.execute(f'PRAGMA table_info("{table}")')]
    return [n for n in names if (table, n) not in HIDDEN_COLUMNS]


class GuardedDatabase:
    def __init__(self, path: Path, principal: Principal = ANALYST) -> None:
        self.principal = principal
        self._db = sqlite3.connect(":memory:", uri=True)
        self._load(path)
        self._db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        self._db.set_authorizer(self._authorize)

    def _load(self, path: Path) -> None:
        source = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        try:
            tables = [
                (str(name), visible_columns(source, str(name)))
                for (name,) in source.execute(
                    "SELECT name FROM sqlite_schema WHERE type = 'table'"
                )
            ]
        finally:
            source.close()
        stores = "[" + ",".join(str(int(s)) for s in self.principal.stores) + "]"
        self._db.execute(
            "ATTACH DATABASE ? AS src", (f"{path.resolve().as_uri()}?mode=ro",)
        )
        for table, columns in tables:
            where = ROW_SCOPE.get(table, "1")
            picked = ", ".join(f'"{c}"' for c in columns)
            self._db.execute(
                f'CREATE TABLE main."{table}" AS SELECT {picked} '
                f'FROM src."{table}" WHERE {where}',
                {"stores": stores},
            )
        self._db.commit()
        self._db.execute("DETACH DATABASE src")

    @staticmethod
    def _authorize(
        action: int,
        arg1: str | None,
        arg2: str | None,
        _database: str | None,
        _source: str | None,
    ) -> int:
        if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_READ:
            internal = (arg1 or "").startswith(("sqlite_", "pragma_"))
            return sqlite3.SQLITE_DENY if internal else sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() in FUNCTIONS:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    def run(self, sql: str) -> QueryResult:
        if len(sql) > MAX_SQL_CHARS:
            raise QueryRefused("query is too long")
        ticks = 0

        def tick() -> int:
            nonlocal ticks
            ticks += 1
            return int(ticks > MAX_STEPS)

        self._db.set_progress_handler(tick, 10_000)
        try:
            cursor = self._db.execute(sql)
            rows = cursor.fetchmany(MAX_ROWS + 1)
            columns = tuple(str(d[0]) for d in cursor.description or ())
        except sqlite3.Error as error:
            message = str(error)
            if "not authorized" in message or "prohibited" in message:
                raise QueryRefused(message) from error
            if "interrupted" in message:
                raise QueryRefused("query exceeded its step budget") from error
            if "one statement at a time" in message:
                raise QueryRefused("only one statement is allowed") from error
            raise QueryError(message) from error
        finally:
            self._db.set_progress_handler(None, 0)
        return QueryResult(
            columns, tuple(tuple(r) for r in rows[:MAX_ROWS]), len(rows) > MAX_ROWS
        )

    def close(self) -> None:
        self._db.close()
