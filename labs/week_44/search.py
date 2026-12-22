"""Answer pipelines: vector, graph, both, community reports, table and routed."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

from labs.week_44.corpus import Document, Settings, load_documents, load_settings
from labs.week_44.embedding import EmbeddingModel, VectorIndex, base_model, dot
from labs.week_44.graph import (
    EntityType,
    Graph,
    Resolution,
    Resolver,
    communities,
)
from labs.week_44.reports import (
    incident_table,
    read_broad,
    reduce_reports,
    tally,
    top,
    write_reports,
)

Pipeline = Literal["vector", "graph", "both", "reports", "table", "routed"]
PIPELINES: tuple[Pipeline, ...] = (
    "vector",
    "graph",
    "both",
    "reports",
    "table",
    "routed",
)

# Words that say what kind of thing the answer is. A model would infer this.
WANTED: tuple[tuple[str, EntityType, str | None], ...] = (
    (r"\b(maintains?|contractors?|looks? after)\b", "company", "maintains"),
    (r"^(which|what) sites?\b", "site", None),
    (r"\b(company|supplier|supplies|whose|who makes)\b", "company", "makes"),
)


@dataclass
class Context:
    """What the generator would be given."""

    route: str
    facts: list[str] = field(default_factory=list)
    documents: list[str] = field(default_factory=list)
    totals: dict[str, int] | None = None
    words_read: int = 0
    steps: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join([*self.facts, *self.documents])

    @property
    def words(self) -> int:
        return self.words_read + len(self.text.split())


class KnowledgeBase:
    """One set of documents, indexed as vectors, a graph, reports and a table."""

    def __init__(
        self,
        model: EmbeddingModel | None = None,
        *,
        resolution: Resolution = "typed",
        documents: list[Document] | None = None,
        settings: Settings | None = None,
        report_level: int = 0,
    ) -> None:
        self.settings = settings or load_settings()
        self.documents = load_documents() if documents is None else documents
        self.by_id = {d.id: d for d in self.documents}
        self.model = model or base_model(self.documents)
        self.index = VectorIndex.build(self.model, self.documents)
        self.resolver = Resolver(resolution, self.settings.aliases)
        self.graph = Graph.build(self.documents, self.resolver)
        self.table = incident_table(self.documents, self.resolver)
        self.levels = communities(self.graph)
        self.reports = write_reports(
            self.graph,
            self.levels[report_level],
            self.table,
            self.settings.global_.lines_per_field,
        )
        self.sites = {n for n, t in self.graph.types.items() if t == "site"}
        self.symptoms = {
            edge.document: edge.source
            for edge in self.graph.edges
            if edge.kind == "starts at"
        }

    # --- entity linking ------------------------------------------------------

    def link(self, question: str) -> tuple[list[str], list[str]]:
        """Entities named in the question, then a symptom matched by meaning."""
        text = question.lower()
        steps: list[str] = []
        found: list[str] = []
        for key in sorted(self.graph.types):
            names = {key, *self.graph.names[key]}
            names |= {n.split()[0] for n in names if re.match(r"[A-Z]{2}-\d+ ", n)}
            if any(re.search(rf"\b{re.escape(n.lower())}\b", text) for n in names):
                found.append(key)
                steps.append(f"named: {key}")
        if not any(self.graph.types[k] == "symptom" for k in found):
            vector = self.model.encode(question)
            procedures = [d.id for d in self.documents if d.kind == "procedure"]
            score, best = max(
                (dot(vector, self.index.vectors[d]), d) for d in procedures
            )
            linked = score >= self.settings.local.link_threshold
            verdict = "accepted" if linked else "too weak"
            steps.append(
                f"by meaning: {self.by_id[best].title} {score:.2f} ({verdict})"
            )
            if linked and best in self.symptoms:
                found.append(self.symptoms[best])
        return found, steps

    # --- pipelines -----------------------------------------------------------

    def vector(self, question: str) -> Context:
        k = self.settings.vector.top_k
        hits = [d for d, _ in self.index.search(self.model, question, k)]
        context = Context("vector", documents=[self.by_id[d].text for d in hits])
        context.steps.append("top documents: " + ", ".join(hits))
        ask = read_broad(question, self.sites)
        if ask is not None:  # count what the retrieved documents show
            rows = [self.table[d.upper()] for d in hits if d.upper() in self.table]
            context.totals = dict(tally(rows, ask))
        return context

    def local(self, question: str) -> Context:
        """Graph search: link entities, walk to the wanted type, add sources."""
        settings = self.settings.local
        seeds, steps = self.link(question)
        context = Context("graph", steps=steps)
        wanted = next(
            ((t, k) for p, t, k in WANTED if re.search(p, question, re.IGNORECASE)),
            None,
        )
        if wanted is not None:
            kind_of_answer, last = wanted
            for seed in seeds:
                paths = self.graph.paths(seed, kind_of_answer, settings.max_hops)
                if last is not None:
                    paths = [p for p in paths if p[-1].kind == last]
                if not paths:
                    continue
                limit = len(paths[0]) + settings.extra_hops
                for path in paths:
                    if len(path) > limit:
                        break
                    hops = [f"{e.source} {e.kind} {e.target}" for e in path]
                    context.steps.append("path: " + "; ".join(hops))
                    for step in path:
                        for edge in self.graph.between(step.source, step.target):
                            if edge.sentence not in context.facts:
                                context.facts.append(edge.sentence)
        near = {e.document for s in seeds for e in self.graph.neighbours[s]}
        ranked = self.index.rank(self.model.encode(question))
        chosen = [d for d, _ in ranked if d in near][: settings.text_units]
        context.documents = [self.by_id[d].text for d in chosen]
        context.steps.append("sources: " + (", ".join(chosen) or "none"))
        return context

    def both(self, question: str) -> Context:
        graph, vector = self.local(question), self.vector(question)
        documents = list(dict.fromkeys([*graph.documents, *vector.documents]))
        steps = [*graph.steps, *vector.steps]
        return Context("both", graph.facts, documents, vector.totals, steps=steps)

    def community(self, question: str) -> Context:
        ask = read_broad(question, self.sites)
        if ask is None:
            return Context("reports", steps=["not a whole-collection question"])
        totals, read = reduce_reports(self.reports, ask)
        steps = [f"read {len(self.reports)} reports"]
        return Context("reports", totals=dict(totals), words_read=read, steps=steps)

    def count(self, question: str) -> Context:
        ask = read_broad(question, self.sites)
        if ask is None:
            return Context("table", steps=["not a count over the table"])
        totals = dict(tally(self.table.values(), ask))
        return Context("table", totals=totals, steps=[f"count {ask}"])

    def routed(self, question: str) -> Context:
        """Counts to the table, relationships to both, the rest to vectors."""
        if read_broad(question, self.sites) is not None:
            context = self.count(question)
        elif any(re.search(p, question, re.IGNORECASE) for p, _, _ in WANTED):
            context = self.both(question)
        else:
            context = self.vector(question)
        context.route = f"routed to {context.route}"
        return context

    def answer(self, question: str, pipeline: Pipeline) -> Context:
        run = {
            "vector": self.vector,
            "graph": self.local,
            "both": self.both,
            "reports": self.community,
            "table": self.count,
            "routed": self.routed,
        }[pipeline]
        context = run(question)
        if context.totals is not None:
            context.totals = top(context.totals, 3)
        return context
