"""An ontology for the lab's graph: check proposed facts and use the type tree.

The graph holds facts. The ontology in ``ontology.toml`` holds the rules those
facts must follow. No pipeline in this lab depends on this module.
"""

from __future__ import annotations

import tomllib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import cache
from typing import Literal, Self

from pydantic import Field, TypeAdapter, model_validator

from labs.week_44.corpus import DATA, HERE, Strict
from labs.week_44.graph import Graph

Triple = tuple[str, str, str]
Decision = Literal["added", "already known", "rejected", "needs review"]


class Rule(Strict):
    source: str = Field(alias="from")
    target: str = Field(alias="to")
    also: tuple[str, ...] = ()
    reverse: tuple[str, ...] = ()
    only_one: Literal["from", "to"] | None = None


class Ontology(Strict):
    types: dict[str, str]
    relations: dict[str, Rule]

    @model_validator(mode="after")
    def _check(self) -> Self:
        for name in self.types:
            seen = {name}
            while name := self.types[name]:
                if name not in self.types:
                    raise ValueError(f"unknown broader type {name!r}")
                if name in seen:
                    raise ValueError(f"type {name!r} is a kind of itself")
                seen.add(name)
        wordings: list[str] = []
        for link, rule in self.relations.items():
            for end in (rule.source, rule.target):
                if end not in self.types:
                    raise ValueError(f"{link!r} uses unknown type {end!r}")
            wordings += [link, *rule.also, *rule.reverse]
        if len(wordings) != len(set(wordings)):
            raise ValueError("one wording is listed for two links")
        return self

    def is_a(self, narrow: str, broad: str) -> bool:
        """True when ``narrow`` is ``broad`` or any kind of it."""
        while narrow:
            if narrow == broad:
                return True
            narrow = self.types.get(narrow, "")
        return False

    def standard(self, triple: Triple) -> Triple | None:
        """Use the agreed link name and direction, or None for an unknown link."""
        source, link, target = triple
        for name, rule in self.relations.items():
            if link == name or link in rule.also:
                return source, name, target
            if link in rule.reverse:
                return target, name, source
        return None


class ProposedFact(Strict):
    """One fact as a model might write it. Treat it as untrusted input."""

    source: str
    source_type: str
    link: str
    target: str
    target_type: str
    sentence: str

    @property
    def triple(self) -> Triple:
        return self.source, self.link, self.target


@dataclass(frozen=True)
class Outcome:
    proposed: Triple
    decision: Decision
    stored: Triple | None
    reason: str


@cache
def load_ontology() -> Ontology:
    with (HERE / "ontology.toml").open("rb") as handle:
        return Ontology.model_validate(tomllib.load(handle))


def load_proposed() -> list[ProposedFact]:
    raw = (DATA / "proposed_facts.json").read_text(encoding="utf-8")
    return TypeAdapter(list[ProposedFact]).validate_json(raw)


def follow(triples: Iterable[Triple], start: str, links: Sequence[str]) -> list[str]:
    """Follow named links from ``start``. A leading ``<`` walks one backwards.

    This matches link names exactly, as a query in Cypher or SPARQL does.
    """
    known = list(triples)
    here = {start}
    for link in links:
        if link.startswith("<"):
            here = {s for s, k, t in known if k == link[1:] and t in here}
        else:
            here = {t for s, k, t in known if k == link and s in here}
    return sorted(here)


class CheckedFacts:
    """Facts that follow the ontology, starting from the lab's own graph."""

    def __init__(self, graph: Graph, ontology: Ontology) -> None:
        self.ontology = ontology
        self.types = {n: self._narrow(n, t) for n, t in graph.types.items()}
        self.triples: set[Triple] = {(e.source, e.kind, e.target) for e in graph.edges}

    def _narrow(self, name: str, broad: str) -> str:
        """'NR-6 seal' is stored as a part. Its name says it is also a seal."""
        for candidate in self.ontology.types:
            if name.endswith(f" {candidate}") and self.ontology.is_a(candidate, broad):
                return candidate
        return broad

    def problem(self, triple: Triple, types: dict[str, str]) -> str | None:
        """Why the types at the two ends do not fit this link, if they do not."""
        source, link, target = triple
        rule = self.ontology.relations[link]
        for name, wanted in ((source, rule.source), (target, rule.target)):
            if not self.ontology.is_a(types[name], wanted):
                return f"'{link}' needs type {wanted}: {name} is type {types[name]}"
        return None

    def conflict(self, triple: Triple) -> Triple | None:
        """A stored fact that cannot be true together with this one."""
        source, link, target = triple
        only_one = self.ontology.relations[link].only_one
        for other in sorted(self.triples):
            if other[1] != link or other == triple:
                continue
            if only_one == "from" and other[2] == target:
                return other
            if only_one == "to" and other[0] == source:
                return other
        return None

    def add(self, fact: ProposedFact) -> Outcome:
        triple = self.ontology.standard(fact.triple)
        if triple is None:
            reason = f"'{fact.link}' is not a link in the ontology"
            return Outcome(fact.triple, "rejected", None, reason)
        # A type already in the graph wins over the type the model proposed.
        types = {
            fact.source: fact.source_type,
            fact.target: fact.target_type,
        } | self.types
        if problem := self.problem(triple, types):
            return Outcome(fact.triple, "rejected", None, problem)
        if triple in self.triples:
            return Outcome(fact.triple, "already known", triple, "same fact, one link")
        if other := self.conflict(triple):
            reason = f"conflicts with: {' '.join(other)}"
            return Outcome(fact.triple, "needs review", None, reason)
        self.triples.add(triple)
        self.types |= {name: types[name] for name in (fact.source, fact.target)}
        return Outcome(fact.triple, "added", triple, "follows every rule")

    def members(self, broad: str) -> list[str]:
        """Everything of this type or any narrower type."""
        return sorted(n for n, t in self.types.items() if self.ontology.is_a(t, broad))

    def makers_of(self, broad: str) -> dict[str, list[str]]:
        return {
            name: follow(self.triples, name, ["<makes"]) for name in self.members(broad)
        }
