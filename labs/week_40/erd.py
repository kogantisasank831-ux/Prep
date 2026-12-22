"""Read an entity relationship diagram out of a live database.

An ERD here is data, not a picture: tables, their keys, and the relationships
between them with cardinality. The join planner walks it as a graph.
"""

from __future__ import annotations

import sqlite3
from collections import deque
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Column:
    name: str
    type: str
    key: bool


@dataclass(frozen=True)
class Relationship:
    """``many.many_column`` points at the unique ``one.one_column``."""

    many: str
    many_column: str
    one: str
    one_column: str
    origin: Literal["declared", "inferred"] = "declared"

    @property
    def label(self) -> str:
        return f"{self.many}.{self.many_column} -> {self.one}.{self.one_column}"


@dataclass(frozen=True)
class Step:
    """One hop. ``up`` goes many-to-one and is safe; down can repeat rows."""

    relationship: Relationship
    up: bool

    @property
    def target(self) -> str:
        return self.relationship.one if self.up else self.relationship.many


Path = tuple[Step, ...]


@dataclass(frozen=True)
class Candidate:
    relationship: Relationship
    inclusion: float
    name_match: bool

    @property
    def convincing(self) -> bool:
        return self.inclusion >= 0.95 and self.name_match


@dataclass(frozen=True)
class Erd:
    tables: dict[str, tuple[Column, ...]]
    relationships: tuple[Relationship, ...]

    def paths(self, start: str, goal: str, max_hops: int = 5) -> list[Path]:
        """Every shortest path from start to goal, in schema order."""
        found: list[Path] = []
        queue: deque[tuple[str, Path]] = deque([(start, ())])
        while queue:
            table, path = queue.popleft()
            if found and len(path) >= len(found[0]):
                break
            for step in self._steps(table):
                visited = {start, *(s.target for s in path)}
                if step.target in visited or len(path) >= max_hops:
                    continue
                longer = (*path, step)
                if step.target == goal:
                    found.append(longer)
                else:
                    queue.append((step.target, longer))
        return found

    def _steps(self, table: str) -> list[Step]:
        ups = [Step(r, True) for r in self.relationships if r.many == table]
        downs = [Step(r, False) for r in self.relationships if r.one == table]
        return [s for s in ups + downs if s.target != table]

    def mermaid(self) -> str:
        lines = ["erDiagram"]
        for r in self.relationships:
            # Mermaid's solid line means the link is part of the child's key.
            keys = {c.name for c in self.tables[r.many] if c.key}
            link = "||--o{" if r.many_column in keys else "||..o{"
            note = " (inferred)" if r.origin == "inferred" else ""
            lines.append(f'  {r.one} {link} {r.many} : "{r.many_column}{note}"')
        for table, columns in self.tables.items():
            lines.append(f"  {table} {{")
            for c in columns:
                lines.append(f"    {c.type} {c.name}{' PK' if c.key else ''}")
            lines.append("  }")
        return "\n".join(lines)


def fans_out(path: Path) -> bool:
    """True when following the path can repeat a row of the starting table."""
    return any(not step.up for step in path)


def _tables(db: sqlite3.Connection) -> list[str]:
    rows = db.execute(
        "SELECT name FROM sqlite_schema WHERE type = 'table' ORDER BY rootpage"
    )
    return [str(name) for (name,) in rows if not str(name).startswith("sqlite_")]


def read_declared(db: sqlite3.Connection) -> Erd:
    """Tables, primary keys and the foreign keys the schema declares."""
    tables: dict[str, tuple[Column, ...]] = {}
    relationships: list[Relationship] = []
    for table in _tables(db):
        info = db.execute(f'PRAGMA table_info("{table}")').fetchall()
        tables[table] = tuple(Column(r[1], r[2], bool(r[5])) for r in info)
        order = {str(r[1]): int(r[0]) for r in info}
        links = [
            Relationship(table, str(r[3]), str(r[2]), str(r[4]))
            for r in db.execute(f'PRAGMA foreign_key_list("{table}")')
        ]
        relationships += sorted(links, key=lambda r: order[r.many_column])
    return Erd(tables, tuple(relationships))


# Words people use for the same identifier. A reviewer owns this list.
IDENTIFIER_WORDS = {"frame_no": {"frame", "asset", "tag", "serial"}}


def _unique_columns(db: sqlite3.Connection, erd: Erd) -> list[tuple[str, str]]:
    result = []
    for table, columns in erd.tables.items():
        for c in columns:
            total, distinct = db.execute(
                f'SELECT COUNT(*), COUNT(DISTINCT "{c.name}") FROM "{table}"'
            ).fetchone()
            if total and total == distinct:
                result.append((table, c.name))
    return result


def infer_relationships(db: sqlite3.Connection, erd: Erd) -> list[Candidate]:
    """Undeclared links: values of one column all found in a unique column.

    Overlap alone is weak evidence, because small integers match everything,
    so a candidate also needs a name match and then a person's approval.
    """
    declared = {(r.many, r.many_column) for r in erd.relationships}
    candidates = []
    for one, one_column in _unique_columns(db, erd):
        for many, columns in erd.tables.items():
            for c in columns:
                if many == one or c.key or (many, c.name) in declared:
                    continue
                total, hits = db.execute(
                    f'SELECT COUNT(*), SUM("{c.name}" IN '
                    f'(SELECT "{one_column}" FROM "{one}")) FROM "{many}"'
                ).fetchone()
                inclusion = round((hits or 0) / total, 3) if total else 0.0
                if inclusion < 0.95:
                    continue
                words = IDENTIFIER_WORDS.get(one_column, set())
                candidates.append(
                    Candidate(
                        Relationship(many, c.name, one, one_column, "inferred"),
                        inclusion,
                        c.name == one_column or bool(words & set(c.name.split("_"))),
                    )
                )
    return candidates


def read_reviewed(db: sqlite3.Connection) -> Erd:
    """Declared relationships plus the convincing inferred ones."""
    erd = read_declared(db)
    extra = [c.relationship for c in infer_relationships(db, erd) if c.convincing]
    return Erd(erd.tables, (*erd.relationships, *extra))


def guess_by_name(erd: Erd) -> Erd:
    """What is left without keys: join columns that happen to share a name."""
    guessed = []
    for one, columns in erd.tables.items():
        keys = [c.name for c in columns if c.key]
        if len(keys) != 1:
            continue
        for many, others in erd.tables.items():
            if many != one and keys[0] in {c.name for c in others}:
                guessed.append(Relationship(many, keys[0], one, keys[0], "inferred"))
    return Erd(erd.tables, tuple(guessed))
