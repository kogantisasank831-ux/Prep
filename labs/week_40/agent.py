"""Five ways to answer the same question, from bare names to a checked agent."""

from __future__ import annotations

import sqlite3
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Self, get_args

from labs.week_40 import database, semantic
from labs.week_40.erd import Erd, guess_by_name, read_declared, read_reviewed
from labs.week_40.guard import (
    ANALYST,
    GuardedDatabase,
    Principal,
    QueryError,
    QueryRefused,
    QueryResult,
)
from labs.week_40.reader import Ask, read
from labs.week_40.writer import CannotWrite, Level, write

PIPELINES = ("names", "erd", "notes", "semantic", "agent")
MAX_REPAIRS = 1


@dataclass
class Answer:
    pipeline: str
    sql: str | None = None
    result: QueryResult | None = None
    reason: str | None = None
    route: str = "sql"
    steps: list[str] = field(default_factory=list)

    @property
    def abstained(self) -> bool:
        return self.result is None


class DataAgent:
    def __init__(self, path: Path | None = None, principal: Principal = ANALYST):
        self._folder: tempfile.TemporaryDirectory[str] | None = None
        if path is None:
            self._folder = tempfile.TemporaryDirectory(prefix="week40-")
            path = Path(self._folder.name) / "fernhill.db"
            database.build(path)
        self.path = path
        # The ERD is built once, offline, by a trusted job. Questions never
        # reach this connection.
        source = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        try:
            self.declared = read_declared(source)
            self.erd = read_reviewed(source)
        finally:
            source.close()
        self.names = guess_by_name(self.erd)
        self.layer = semantic.load()
        self.guard = GuardedDatabase(path, principal)

    def close(self) -> None:
        self.guard.close()
        if self._folder is not None:
            self._folder.cleanup()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def answer(self, question: str, pipeline: str = "agent") -> Answer:
        ask = read(question)
        out = Answer(pipeline)
        out.steps.append(
            f"read: metrics={list(ask.metrics)} by={list(ask.dimensions)} "
            f"filters={[f'{k}={v}' for k, v in ask.filters]} month={ask.month} "
            f"unread={list(ask.unread)}"
        )
        try:
            if pipeline == "semantic":
                self._semantic(ask, out)
            elif pipeline == "agent":
                self._agent(ask, out)
            elif pipeline in get_args(Level):
                level: Level = pipeline  # type: ignore[assignment]
                erd = self.names if level == "names" else self.erd
                self._draft_and_repair(ask, erd, level, out)
            else:
                raise ValueError(f"unknown pipeline: {pipeline}")
        except (CannotWrite, QueryError) as stop:
            out.reason = str(stop)
            out.steps.append(f"stop: {stop}")
        return out

    def _semantic(self, ask: Ask, out: Answer) -> None:
        out.route = "semantic layer"
        out.sql = self.layer.compile(ask, self.erd)
        out.steps.append("compile: metric definitions to SQL")
        self._run(out)

    def _agent(self, ask: Ask, out: Answer) -> None:
        """Governed metrics first, then checked SQL, otherwise say why not."""
        try:
            self._semantic(ask, out)
            return
        except semantic.NotCovered as gap:
            out.steps.append(f"semantic layer: {gap}")
        out.route = "sql"
        if ask.unread:
            raise CannotWrite("I don't know what this means: " + ", ".join(ask.unread))
        if not ask.metrics and not ask.columns:
            raise CannotWrite("the question names nothing I can measure")
        _, risks = write(ask, self.erd, "notes", split=False, dialect="sqlite")
        if risks:
            out.steps.append(f"fan-out check: {', '.join(risks)} would repeat rows")
            _, risks = write(ask, self.erd, "notes", split=True, dialect="sqlite")
            if risks:
                raise semantic.UnsafeGrain(semantic.double_count_reason(ask, risks))
            out.steps.append("rewrite: total each measure on its own, then join")
        self._draft_and_repair(ask, self.erd, "notes", out, split=True)

    def _draft_and_repair(
        self, ask: Ask, erd: Erd, level: Level, out: Answer, *, split: bool = False
    ) -> None:
        dialect = "postgres"
        for attempt in range(MAX_REPAIRS + 1):
            out.sql, _ = write(ask, erd, level, split=split, dialect=dialect)
            out.steps.append(f"write x{attempt + 1}: {' '.join(out.sql.split())}")
            try:
                self._run(out)
                return
            except QueryRefused:
                raise
            except QueryError as error:
                out.steps.append(f"error: {error}")
                if attempt == MAX_REPAIRS or "DATE_TRUNC" not in str(error):
                    raise
                dialect = "sqlite"  # the error names the problem, so fix that

    def _run(self, out: Answer) -> None:
        assert out.sql is not None
        out.result = self.guard.run(out.sql)
        shown = len(out.result.rows)
        out.steps.append(
            f"run: {shown} row(s){', cut off' if out.result.truncated else ''}"
        )
