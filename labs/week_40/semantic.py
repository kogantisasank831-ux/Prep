"""The semantic layer: agreed metrics and dimensions, compiled to SQL.

It refuses more than it guesses. A metric it does not define, a word it
cannot map and a breakdown that would double count are all refusals with a
reason, which is what makes its answers worth trusting.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from labs.week_40.erd import Erd
from labs.week_40.reader import Ask
from labs.week_40.writer import (
    CannotWrite,
    Dimension,
    Measure,
    compile_sql,
    stored_value,
)

DEFAULT_PATH = Path(__file__).with_name("semantic.toml")


class NotCovered(CannotWrite):
    """The layer has no definition for this. Another route may still answer."""


class UnsafeGrain(CannotWrite):
    """The breakdown is not defined for this metric. No route should answer."""


class MetricSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    description: str
    owner: str
    table: str
    time: str
    expr: str
    needs: tuple[str, ...] = ()


class DimensionSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    column: str
    via: tuple[str, ...] = ()


class SemanticLayer(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    metrics: dict[str, MetricSpec]
    dimensions: dict[str, DimensionSpec]

    def measure(self, name: str) -> Measure:
        if name not in self.metrics:
            raise NotCovered(f"no metric called {name}")
        m = self.metrics[name]
        return Measure(name, m.table, m.expr, m.time, m.needs)

    def dimension(self, name: str) -> Dimension:
        d = self.dimensions[name]
        return Dimension(name, d.column, d.via)

    def compile(self, ask: Ask, erd: Erd) -> str:
        if ask.columns:
            raise NotCovered("the layer returns metrics, not raw personal columns")
        if ask.unread:
            raise NotCovered("I don't know what this means: " + ", ".join(ask.unread))
        if not ask.metrics:
            raise NotCovered("the question names no metric")
        measures = [self.measure(m) for m in ask.metrics]
        filters = []
        for name, value in ask.filters:
            d = self.dimension(name)
            filters.append((d, stored_value(d.column, value, "notes")))
        dimensions = [self.dimension(d) for d in ask.dimensions]
        sql, risks = compile_sql(
            erd, measures, dimensions, filters, ask.month, ask.top, split=True
        )
        if risks:
            raise UnsafeGrain(double_count_reason(ask, risks))
        return sql


def double_count_reason(ask: Ask, risks: list[str]) -> str:
    return (
        f"{' and '.join(ask.metrics)} cannot be split by {', '.join(risks)}: "
        "one row would be counted once for every matching row there"
    )


def load(path: Path = DEFAULT_PATH) -> SemanticLayer:
    return SemanticLayer.model_validate(tomllib.loads(path.read_text("utf-8")))
