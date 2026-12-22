"""Turn documents into a graph: extract, resolve names, connect, cluster.

Sentence patterns stand in for the language model that a real GraphRAG index
would use. They return the same thing: typed entities, relations and the
sentence each one came from.
"""

from __future__ import annotations

import re
from collections import defaultdict, deque
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Literal

from labs.week_44.corpus import Document

EntityType = Literal[
    "company", "site", "part", "symptom", "incident", "turbine", "cause"
]
Resolution = Literal["exact", "first-word", "typed"]

NAME = r"(?:[A-Z][a-z]+ ?)+(?:GmbH|Ltd)?"
PART = r"[A-Z]{2}-\d+ [a-z ]+?"
RELATIONS: tuple[tuple[str, EntityType, str, EntityType], ...] = (
    (rf"^(?P<a>{NAME}?)(?: also)? makes the (?P<b>.+)$", "company", "makes", "part"),
    (
        rf"^(?:From [A-Z][a-z]+, )?(?P<a>{NAME}?)(?: also)? maintains (?P<b>{NAME})$",
        "company",
        "maintains",
        "site",
    ),
    (r"^The (?P<a>.+) contains the (?P<b>.+)$", "part", "contains", "part"),
    (
        r"^(?:An? )?(?P<a>.+?) usually starts? at the (?P<b>.+)$",
        "symptom",
        "starts at",
        "part",
    ),
    (
        rf"claiming .+ from (?P<a>{NAME}?) for failures of the (?P<b>.+)$",
        "company",
        "faces a claim over",
        "part",
    ),
)
USES = re.compile(rf"^(?P<a>{NAME}?) uses the (?P<parts>.+)$")
INCIDENT = re.compile(
    rf"^(?P<id>INC-\d+): (?P<turbine>T\d\d) at (?P<site>{NAME}?) "
    r"stopped for (?P<hours>\d+) hours$"
)
MENTION = re.compile(r"[A-Z]{2}-\d+ (?:hydraulic pump|gearbox|pitch controller)")


@dataclass(frozen=True)
class Mention:
    name: str
    type: EntityType


@dataclass(frozen=True)
class Relation:
    source: Mention
    kind: str
    target: Mention
    document: str
    sentence: str


def sentences(text: str) -> list[str]:
    return re.split(r"(?<=\.) ", text)


def extract(document: Document) -> list[Relation]:
    """Every relation one document states, with the sentence as evidence."""
    out: list[Relation] = []

    def add(a: Mention, kind: str, b: Mention, sentence: str) -> None:
        out.append(Relation(a, kind, b, document.id, sentence))

    incident: Mention | None = None
    for sentence in sentences(document.text):
        plain = sentence.rstrip(".")
        for pattern, left, kind, right in RELATIONS:
            if found := re.search(pattern, plain):
                a, b = found["a"].strip(), found["b"].strip()
                if left == "symptom":
                    a = a[0].upper() + a[1:]
                add(Mention(a, left), kind, Mention(b, right), sentence)
        if found := USES.match(plain):
            for part in re.findall(
                rf"the ({PART})(?:,| and|$)", "the " + found["parts"]
            ):
                add(
                    Mention(found["a"], "site"), "uses", Mention(part, "part"), sentence
                )
        if found := INCIDENT.match(plain):
            incident = Mention(found["id"], "incident")
            add(incident, "at", Mention(found["site"], "site"), sentence)
            add(incident, "stopped", Mention(found["turbine"], "turbine"), sentence)
        elif incident is not None:
            for part in MENTION.findall(plain):
                add(incident, "involved", Mention(part, "part"), sentence)
            if plain.startswith("Cause: "):
                cause = Mention(plain.removeprefix("Cause: "), "cause")
                add(incident, "caused by", cause, sentence)
    return out


class Resolver:
    """Decide which names mean the same real thing.

    ``exact`` never merges. ``first-word`` merges names that start alike, which
    is what careless fuzzy matching does. ``typed`` drops legal suffixes,
    applies the reviewed alias list and only merges within one type.
    """

    def __init__(self, mode: Resolution, aliases: Mapping[str, str]) -> None:
        self.mode = mode
        self.aliases = aliases

    def key(self, mention: Mention) -> str:
        name = mention.name
        if self.mode == "exact":
            return name
        if self.mode == "first-word":
            return name.split()[0] if mention.type in ("company", "site") else name
        name = re.sub(r" (GmbH|Ltd)$", "", name)
        return self.aliases.get(name, name)


@dataclass(frozen=True)
class Edge:
    source: str
    kind: str
    target: str
    document: str
    sentence: str


@dataclass
class Graph:
    types: dict[str, EntityType] = field(default_factory=dict)
    names: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    edges: list[Edge] = field(default_factory=list)
    neighbours: dict[str, list[Edge]] = field(default_factory=lambda: defaultdict(list))

    @classmethod
    def build(cls, documents: Iterable[Document], resolver: Resolver) -> Graph:
        graph = cls()
        for document in documents:
            for relation in extract(document):
                graph._add(relation, resolver)
        return graph

    def _add(self, relation: Relation, resolver: Resolver) -> None:
        a, b = resolver.key(relation.source), resolver.key(relation.target)
        for key, mention in ((a, relation.source), (b, relation.target)):
            self.types.setdefault(key, mention.type)
            self.names[key].add(mention.name)
        edge = Edge(a, relation.kind, b, relation.document, relation.sentence)
        self.edges.append(edge)
        self.neighbours[a].append(edge)
        self.neighbours[b].append(edge)

    def between(self, a: str, b: str) -> list[Edge]:
        """Everything any document says about this pair."""
        return [e for e in self.neighbours[a] if {e.source, e.target} == {a, b}]

    def paths(self, start: str, wanted: EntityType, max_hops: int) -> list[list[Edge]]:
        """Shortest path from ``start`` to every node of the wanted type.

        Incidents are never walked through. They touch everything, so a path
        through one links two parts only because both once broke.
        """
        via: dict[str, list[Edge]] = {start: []}
        queue = deque([start])
        while queue:
            node = queue.popleft()
            if len(via[node]) == max_hops:
                continue
            for edge in self.neighbours[node]:
                other = edge.target if edge.source == node else edge.source
                if other in via or self.types[other] == "incident":
                    continue
                via[other] = [*via[node], edge]
                queue.append(other)
        found = [
            p for n, p in via.items() if p and self.types[n] == wanted and n != start
        ]
        return sorted(found, key=len)


# --- communities ------------------------------------------------------------

Weights = dict[str, dict[str, float]]


def _weights(graph: Graph) -> Weights:
    weights: Weights = {node: defaultdict(float) for node in sorted(graph.types)}
    for edge in graph.edges:
        weights[edge.source][edge.target] += 1.0
        weights[edge.target][edge.source] += 1.0
    return weights


def _move_nodes(weights: Weights) -> dict[str, str]:
    """Move each node to the neighbouring community that raises modularity most."""
    home = {node: node for node in weights}
    degree = {node: sum(links.values()) for node, links in weights.items()}
    total = sum(degree.values())
    size = dict(degree)
    moved = True
    while moved:
        moved = False
        for node, links in weights.items():
            old = home[node]
            size[old] -= degree[node]
            pull: dict[str, float] = defaultdict(float)
            for other, weight in links.items():
                if other != node:
                    pull[home[other]] += weight
            best = old
            best_gain = pull[old] - size[old] * degree[node] / total
            for group in sorted(pull):
                gain = pull[group] - size[group] * degree[node] / total
                if gain > best_gain + 1e-9:
                    best, best_gain = group, gain
            size[best] += degree[node]
            if best != old:
                home[node], moved = best, True
    return home


def communities(graph: Graph) -> list[list[frozenset[str]]]:
    """Levels of communities, coarsest first (the Louvain method).

    Microsoft's GraphRAG uses Leiden, which adds a step that keeps every
    community connected.
    """
    weights = _weights(graph)
    members = {node: frozenset({node}) for node in weights}
    levels: list[list[frozenset[str]]] = []
    while True:
        home = _move_nodes(weights)
        groups: dict[str, list[str]] = defaultdict(list)
        for node, group in home.items():
            groups[group].append(node)
        if len(groups) == len(weights):
            break
        members = {
            group: frozenset().union(*(members[n] for n in nodes))
            for group, nodes in groups.items()
        }
        merged: Weights = {group: defaultdict(float) for group in sorted(groups)}
        for node, links in weights.items():
            for other, weight in links.items():
                merged[home[node]][home[other]] += weight
        weights = merged
        levels.append(sorted(members.values(), key=lambda m: (-len(m), min(m))))
    return levels[::-1]


def modularity(graph: Graph, groups: Sequence[frozenset[str]]) -> float:
    weights = _weights(graph)
    total = sum(sum(links.values()) for links in weights.values())
    score = 0.0
    for group in groups:
        inside = sum(w for n in group for o, w in weights[n].items() if o in group)
        degree = sum(sum(weights[n].values()) for n in group)
        score += inside / total - (degree / total) ** 2
    return round(score, 3)
