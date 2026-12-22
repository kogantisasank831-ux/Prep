"""Turn a structured ask into SQL, using only the context it was given.

The writer stands in for a language model. What it knows is explicit:

* ``names``: table and column names. It joins columns that share a name.
* ``erd``: the reviewed ERD. It joins along real relationships.
* ``notes``: the ERD plus the column notes, so it also knows the codes,
  the sign of refunds and how a typed value is stored.

It writes one flat SELECT, as a first draft usually does, in the dialect it
has seen most. ``split=True`` gives each measure its own subquery instead.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from labs.week_40.erd import Erd, Path as JoinPath, fans_out
from labs.week_40.reader import Ask

Level = Literal["names", "erd", "notes"]
NOTES = tomllib.loads(Path(__file__).with_name("notes.toml").read_text("utf-8"))


class CannotWrite(Exception):
    """No SQL is possible, or none that would be right. The reason is shown."""


@dataclass(frozen=True)
class Measure:
    name: str
    table: str
    expr: str
    time: str | None = None
    needs: tuple[str, ...] = ()


@dataclass(frozen=True)
class Dimension:
    name: str
    column: str
    via: tuple[str, ...] = ()

    @property
    def table(self) -> str:
        return self.column.split(".")[0]


NOT_CANCELLED = "rentals.status <> 'X'"
AMOUNT = "payments.amount_cents"
VALUE = "rental_bikes.day_rate_cents * rental_bikes.days"

# What a reader of names alone would write.
GUESSED = {
    m.name: m
    for m in (
        Measure("net_revenue", "payments", f"SUM({AMOUNT}) / 100.0", "paid_at"),
        Measure("bookings", "rentals", "COUNT(rentals.rental_id)", "started_at"),
        Measure("rentals", "rentals", "COUNT(rentals.rental_id)", "started_at"),
        Measure(
            "cancellation_rate",
            "rentals",
            "AVG(CASE rentals.status WHEN 'cancelled' THEN 1.0 ELSE 0.0 END)",
            "started_at",
        ),
        Measure("hire_value", "rental_bikes", f"SUM({VALUE}) / 100.0"),
        Measure("bikes_hired", "rental_bikes", "COUNT(rental_bikes.bike_id)"),
        Measure(
            "service_cost", "svc_log", "SUM(svc_log.cost_cents) / 100.0", "opened_on"
        ),
        Measure("service_jobs", "svc_log", "COUNT(svc_log.svc_id)", "opened_on"),
        Measure("customers", "customers", "COUNT(customers.customer_id)", "joined_on"),
        Measure("bikes_owned", "bikes", "COUNT(bikes.bike_id)"),
        Measure("average_days", "rental_bikes", "AVG(rental_bikes.days)"),
        Measure("staff_count", "staff", "COUNT(staff.staff_id)"),
    )
}

# What the notes correct.
CORRECTED = {
    "net_revenue": "SUM(CASE payments.kind WHEN 'refund' "
    f"THEN -{AMOUNT} ELSE {AMOUNT} END) / 100.0",
    "rentals": f"COUNT(CASE WHEN {NOT_CANCELLED} THEN rentals.rental_id END)",
    "cancellation_rate": "AVG(CASE rentals.status WHEN 'X' THEN 1.0 ELSE 0.0 END)",
    "hire_value": f"SUM(CASE WHEN {NOT_CANCELLED} THEN {VALUE} ELSE 0 END) / 100.0",
    "bikes_hired": f"COUNT(CASE WHEN {NOT_CANCELLED} THEN rental_bikes.bike_id END)",
    "average_days": f"AVG(CASE WHEN {NOT_CANCELLED} THEN rental_bikes.days END)",
}

DIMENSION_COLUMNS = {
    "store": "stores.name",
    "return_store": "stores.name",
    "region": "stores.region",
    "category": "models.category",
    "tier": "customers.tier",
    "month": "month",
}


def measure_for(name: str, level: Level) -> Measure:
    guess = GUESSED[name]
    needs = ("rentals",) if guess.table == "rental_bikes" else ()
    time = "rentals.started_at" if guess.table == "rental_bikes" else guess.time
    expr = CORRECTED.get(name, guess.expr) if level == "notes" else guess.expr
    return Measure(name, guess.table, expr, time, needs)


def dimension_for(name: str) -> Dimension:
    via = ("rentals.in_store",) if name == "return_store" else ()
    return Dimension(name, DIMENSION_COLUMNS[name], via)


def stored_value(column: str, typed: str, level: Level) -> str:
    if column == "models.category" and level == "notes":
        for word, value in NOTES["values"][column].items():
            if typed.startswith(word):
                return str(value)
    if column.startswith("stores."):
        return typed.title()
    return typed


def choose_path(erd: Erd, start: str, goal: str, via: tuple[str, ...]) -> JoinPath:
    if start == goal:
        return ()
    paths = erd.paths(start, goal)
    if not paths:
        raise CannotWrite(f"no relationship connects {start} to {goal}")
    for wanted in via:
        for path in paths:
            links = {
                f"{s.relationship.many}.{s.relationship.many_column}" for s in path
            }
            if wanted in links:
                return path
    return paths[0]


class _Joins:
    """The FROM clause under construction, one alias per table."""

    def __init__(self, erd: Erd, base: str) -> None:
        self.erd, self.base = erd, base
        self.lines = [f"FROM {base}"]
        self.seen: dict[str, str] = {}
        self.fan_out: list[str] = []

    def reach(self, table: str, via: tuple[str, ...] = ()) -> None:
        path = choose_path(self.erd, self.base, table, via)
        for step in path:
            r = step.relationship
            on = f"{r.many}.{r.many_column} = {r.one}.{r.one_column}"
            if self.seen.setdefault(step.target, on) != on:
                raise CannotWrite(f"{step.target} is needed twice in different roles")
            line = f"LEFT JOIN {step.target} ON {on}"
            if line not in self.lines:
                self.lines.append(line)
        if fans_out(path):
            self.fan_out.append(table)


def _month_expr(measure: Measure, dialect: str) -> str:
    if measure.time is None:
        raise CannotWrite(f"{measure.name} has no date to group or filter by")
    column = measure.time if "." in measure.time else f"{measure.table}.{measure.time}"
    if dialect == "postgres":
        return f"DATE_TRUNC('month', {column})"
    return f"strftime('%Y-%m', {column})"


def _select(
    erd: Erd,
    measures: list[Measure],
    dimensions: list[Dimension],
    filters: list[tuple[Dimension, str]],
    month: str | None,
    dialect: str,
) -> tuple[str, list[str]]:
    """One SELECT whose FROM starts at the first measure's table."""
    first = measures[0]
    joins = _Joins(erd, first.table)
    for measure in measures:
        if measure.table != first.table:
            # Either side of this join is the "many" side for the other one,
            # so whichever way it points, one measure's rows get repeated.
            joins.reach(measure.table)
            if measure.table not in joins.fan_out:
                joins.fan_out.append(measure.table)
        for table in measure.needs:
            joins.reach(table)
    columns, where = [], []
    for d in dimensions:
        if d.name == "month":
            columns.append((_month_expr(first, dialect), d.name))
        else:
            joins.reach(d.table, d.via)
            columns.append((d.column, d.name))
    for d, value in filters:
        joins.reach(d.table, d.via)
        where.append(f"{d.column} = '{value}'")
    if month is not None:
        where.append(f"{_month_expr(first, 'sqlite')} = '{month}'")
    picked = [f"{expr} AS {name}" for expr, name in columns]
    picked += [f"{m.expr} AS {m.name}" for m in measures]
    lines = ["SELECT " + ",\n       ".join(picked), *joins.lines]
    if where:
        lines.append("WHERE " + "\n  AND ".join(where))
    if columns:
        lines.append("GROUP BY " + ", ".join(str(i + 1) for i in range(len(columns))))
    return "\n".join(lines), joins.fan_out


def compile_sql(
    erd: Erd,
    measures: list[Measure],
    dimensions: list[Dimension],
    filters: list[tuple[Dimension, str]],
    month: str | None,
    top: int | None,
    *,
    split: bool,
    dialect: str = "sqlite",
) -> tuple[str, list[str]]:
    """SQL plus the tables that a one-to-many step reached (the fan-out risk)."""
    tail = f"\nORDER BY {len(dimensions) + 1} DESC\nLIMIT {top}" if top else ""
    if not split or len(measures) == 1:
        sql, fan = _select(erd, measures, dimensions, filters, month, dialect)
        return sql + tail, fan
    parts, risks = [], []
    for m in measures:
        sql, fan = _select(erd, [m], dimensions, filters, month, dialect)
        parts.append((m.name, sql))
        risks += fan
    body = ",\n".join(f"{name}_part AS (\n{sql}\n)" for name, sql in parts)
    names = [d.name for d in dimensions]
    first = parts[0][0]
    if not names:
        picked = ", ".join(f"{n}_part.{n}" for n, _ in parts)
        joined = " CROSS JOIN ".join(f"{n}_part" for n, _ in parts)
        return f"WITH {body}\nSELECT {picked}\nFROM {joined}{tail}", risks
    keys = [f"{first}_part.{n}" for n in names]
    joined = f"{first}_part"
    for other, _ in parts[1:]:
        on = " AND ".join(f"{first}_part.{n} IS {other}_part.{n}" for n in names)
        joined += f"\nFULL JOIN {other}_part ON {on}"
        keys = [
            f"COALESCE({k}, {other}_part.{n})" for k, n in zip(keys, names, strict=True)
        ]
    picked = ", ".join(f"{k} AS {n}" for k, n in zip(keys, names, strict=True))
    picked += "".join(f", {n}_part.{n}" for n, _ in parts)
    return f"WITH {body}\nSELECT {picked}\nFROM {joined}{tail}", risks


def write(
    ask: Ask, erd: Erd, level: Level, *, split: bool, dialect: str
) -> tuple[str, list[str]]:
    if ask.columns:
        joins = _Joins(erd, ask.columns[0].split(".")[0])
        where = []
        for name, value in ask.filters:
            d = dimension_for(name)
            joins.reach(d.table, d.via)
            where.append(f"{d.column} = '{stored_value(d.column, value, level)}'")
        clause = "\nWHERE " + " AND ".join(where) if where else ""
        picked = ", ".join(ask.columns)
        return f"SELECT {picked}\n" + "\n".join(joins.lines) + clause, []
    if not ask.metrics:
        raise CannotWrite("the question names nothing I can measure")
    filters = []
    for name, value in ask.filters:
        d = dimension_for(name)
        filters.append((d, stored_value(d.column, value, level)))
    return compile_sql(
        erd,
        [measure_for(m, level) for m in ask.metrics],
        [dimension_for(d) for d in ask.dimensions],
        filters,
        ask.month,
        ask.top,
        split=split,
        dialect=dialect,
    )
