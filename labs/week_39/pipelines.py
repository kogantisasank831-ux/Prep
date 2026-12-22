"""Five ways to answer a question, from closed-book to adaptive RAG.

Every pipeline returns an :class:`Answer` with its claims, the sources
they cite and a :class:`Trace` of the steps it took, so the evaluation can
compare quality, model calls and simulated latency on the same questions.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

from labs.week_39.config import LabConfig, load_config
from labs.week_39.corpus import Passage, Question, handbook, questions, web_pages
from labs.week_39.graders import SUPPORT_VALUE, Graders, Support
from labs.week_39.retriever import BM25
from labs.week_39.text import sentences, stem, tokens

ABSTAIN = "I can't find that in the handbook or official notices, so I won't guess."
Action = Literal["correct", "ambiguous", "incorrect"]
Route = Literal["none", "single", "multi"]
StepKind = Literal[
    "classify", "retrieve", "web", "grade", "rewrite", "generate", "critique"
]
PIPELINES = ("closed-book", "naive", "crag", "self-rag", "adaptive")


@dataclass(frozen=True)
class Step:
    kind: StepKind
    detail: str
    calls: int = 0  # model calls made in this step (run in parallel)


@dataclass
class Trace:
    steps: list[Step] = field(default_factory=list)

    def add(self, kind: StepKind, detail: str, calls: int = 0) -> None:
        self.steps.append(Step(kind, detail, calls))

    def model_calls(self) -> int:
        return sum(s.calls for s in self.steps)


@dataclass(frozen=True)
class Claim:
    text: str
    source: str | None  # passage id, or None for the model's own memory


@dataclass(frozen=True)
class Knowledge:
    source: str
    text: str


@dataclass
class Answer:
    pipeline: str
    claims: list[Claim]
    trace: Trace
    abstained: bool = False
    route: Route | None = None
    action: Action | None = None

    @property
    def text(self) -> str:
        if self.abstained:
            return ABSTAIN
        return " ".join(
            f"{c.text} [{c.source}]" if c.source else c.text for c in self.claims
        )

    @property
    def sources(self) -> list[str]:
        return [c.source for c in self.claims if c.source]


class RagLab:
    def __init__(self, config: LabConfig | None = None) -> None:
        self.config = config or load_config()
        self.handbook = handbook()
        self.web = web_pages()
        self.passages = {p.id: p for p in (*self.handbook, *self.web)}
        self.graders = Graders.build((*self.handbook, *self.web), self.config.synonyms)
        r = self.config.retrieval
        self.bm25 = BM25(self.handbook, r.bm25_k1, r.bm25_b)
        self.web_bm25 = BM25(self.web, r.bm25_k1, r.bm25_b)
        self.memory = {
            q.question: q.closed_book
            for q in (*questions("tuning"), *questions("heldout"))
        }
        self.domain = {stem(t) for t in self.config.router.domain_terms}
        self.multi_hop = re.compile(self.config.router.multi_hop_pattern, re.I)

    # ----- shared building blocks -------------------------------------

    def closed_book(self, question: str) -> str:
        return self.memory.get(question, "I'm not sure, but I think it is fine.")

    def generate(
        self,
        question: str,
        knowledge: Sequence[Knowledge],
        trace: Trace,
        *,
        fallback: bool,
        calls: int = 1,
    ) -> Claim | None:
        """Extractive generator: the best-matching sentence, with its source.

        With nothing good enough to quote, ``fallback`` decides what a plain
        LLM would do: answer from memory anyway, still citing the top
        passage, which is how ungrounded answers end up with citations.
        """
        trace.add("generate", f"{len(knowledge)} knowledge item(s)", calls)
        best: tuple[float, str, str] | None = None
        for item in knowledge:
            for sentence in sentences(item.text):
                score = self.graders.coverage(question, sentence)
                if best is None or score > best[0]:
                    best = (score, sentence, item.source)
        if best and best[0] >= self.config.generator.min_sentence_score:
            return Claim(best[1], best[2])
        if not fallback:
            return None
        return Claim(self.closed_book(question), best[2] if best else None)

    def needs_retrieval(self, question: str) -> bool:
        return any(t in self.domain for t in tokens(question))

    def classify(self, question: str) -> Route:
        """Stand-in for Adaptive-RAG's small query-complexity classifier."""
        if not self.needs_retrieval(question):
            return "none"
        if self.multi_hop.search(question):
            return "multi"
        return "single"

    def evidence(self, source: str | None) -> str:
        return self.passages[source].full_text if source in self.passages else ""

    def supported(self, claim: Claim) -> Support:
        return self.graders.support(claim.text, self.evidence(claim.source))

    # ----- baselines ---------------------------------------------------

    def run_closed_book(self, q: str) -> Answer:
        trace = Trace()
        trace.add("generate", "no retrieval", 1)
        return Answer("closed-book", [Claim(self.closed_book(q), None)], trace)

    def run_naive(self, q: str) -> Answer:
        trace = Trace()
        hits = self.bm25.search(q, self.config.retrieval.k)
        trace.add("retrieve", "top: " + ", ".join(h.passage.id for h in hits))
        knowledge = [Knowledge(h.passage.id, h.passage.text) for h in hits]
        claim = self.generate(q, knowledge, trace, fallback=True)
        assert claim is not None
        return Answer("naive", [claim], trace)

    # ----- corrective RAG ----------------------------------------------

    def refine(
        self, q: str, passages: Sequence[Passage], trace: Trace
    ) -> list[Knowledge]:
        """Decompose passages into sentence strips and keep the relevant ones.

        A strip is judged on the share of the question it covers, without
        the focus rule: the passage already passed the evaluator, and one
        sentence rarely repeats the passage's topic word.
        """
        strips = [(p.id, s) for p in passages for s in sentences(p.text)]
        if not strips:
            return []
        threshold = self.config.crag.strip_threshold
        kept = [
            Knowledge(pid, s)
            for pid, s in strips
            if self.graders.coverage(q, s) >= threshold
        ]
        trace.add(
            "grade", f"refine: kept {len(kept)}/{len(strips)} strips", len(strips)
        )
        return kept

    def web_search(self, q: str, trace: Trace) -> list[Passage]:
        cfg = self.config
        query = self.graders.rewrite(q, cfg.crag.rewrite_terms)
        trace.add("rewrite", f"web query: {query!r}", 1)
        hits = self.web_bm25.search(query, cfg.retrieval.web_k)
        allowed = [
            h.passage for h in hits if h.passage.site in cfg.retrieval.allowed_sites
        ]
        dropped = [
            h.passage.id
            for h in hits
            if h.passage.site not in cfg.retrieval.allowed_sites
        ]
        trace.add(
            "web",
            f"found {[h.passage.id for h in hits]}; dropped untrusted {dropped}",
        )
        if not allowed:
            return []
        scores = {p.id: self.graders.relevance(q, p.full_text) for p in allowed}
        trace.add("grade", f"web results: {scores}", len(allowed))
        return [p for p in allowed if scores[p.id] >= cfg.crag.lower]

    def run_crag(
        self,
        q: str,
        *,
        final_check: bool = False,
        retry_internal: bool = False,
        name: str = "crag",
    ) -> Answer:
        """Corrective RAG. ``final_check`` and ``retry_internal`` are the two
        Self-RAG ideas the adaptive pipeline adds: check the answer's support
        and abstain, and re-query the handbook in its own words before
        going to the web."""
        cfg = self.config.crag
        trace = Trace()
        hits = self.bm25.search(q, self.config.retrieval.k)
        trace.add("retrieve", "top: " + ", ".join(h.passage.id for h in hits))
        scores = {
            h.passage.id: self.graders.relevance(q, h.passage.full_text) for h in hits
        }
        trace.add("grade", f"evaluator: {scores}", len(hits))
        best = max(scores.values(), default=0.0)
        if retry_internal and best < cfg.lower:
            query = self.graders.expand(q)
            trace.add("rewrite", f"handbook retry: {query!r}", 1)
            retry = [
                h
                for h in self.bm25.search(query, self.config.retrieval.k)
                if h.passage.id not in scores
            ]
            trace.add(
                "retrieve", "retry top: " + ", ".join(h.passage.id for h in retry)
            )
            if retry:
                more = {
                    h.passage.id: self.graders.relevance(q, h.passage.full_text)
                    for h in retry
                }
                trace.add("grade", f"evaluator: {more}", len(retry))
                scores.update(more)
                hits = [*hits, *retry]
                best = max(scores.values())
        action: Action = (
            "correct"
            if best >= cfg.upper
            else "incorrect"
            if best < cfg.lower
            else "ambiguous"
        )
        passages: list[Passage] = []
        if action != "incorrect":
            passages += [h.passage for h in hits if scores[h.passage.id] >= cfg.lower]
        if action != "correct":
            passages += self.web_search(q, trace)
        knowledge = self.refine(q, passages, trace)
        claim = self.generate(q, knowledge, trace, fallback=not final_check)
        answer = Answer(
            name, [claim] if claim else [], trace, claim is None, action=action
        )
        if final_check and claim is not None:
            verdict = self.supported(claim)
            trace.add("critique", f"support check: {verdict}", 1)
            if verdict != "full":
                answer.claims, answer.abstained = [], True
        return answer

    # ----- self-reflective RAG -----------------------------------------

    def run_self_rag(self, q: str) -> Answer:
        cfg = self.config.self_rag
        trace = Trace()
        if not self.needs_retrieval(q):
            trace.add("classify", "Retrieve = no")
            trace.add("generate", "no retrieval", 1)
            return Answer(
                "self-rag", [Claim(self.closed_book(q), None)], trace, route="none"
            )
        trace.add("classify", "Retrieve = yes")
        query = q
        for attempt in range(cfg.max_retries + 1):
            if attempt:
                query = self.graders.expand(q)
                trace.add("rewrite", f"retry query: {query!r}", 1)
            hits = self.bm25.search(query, self.config.retrieval.k)
            trace.add("retrieve", "top: " + ", ".join(h.passage.id for h in hits))
            rel = {
                h.passage.id: self.graders.relevance(q, h.passage.full_text)
                for h in hits
            }
            trace.add("grade", f"IsRel: {rel}", len(hits))
            kept = [h.passage for h in hits if rel[h.passage.id] >= cfg.relevance]
            scored: list[tuple[float, Claim]] = []
            candidates: list[tuple[Passage, Claim]] = []
            for p in kept:
                claim = self.generate(
                    q, [Knowledge(p.id, p.text)], Trace(), fallback=False
                )
                if claim:
                    candidates.append((p, claim))
            if kept:
                trace.add(
                    "generate", f"{len(kept)} candidate(s), one per passage", len(kept)
                )
            notes = []
            for p, claim in candidates:
                support = self.graders.support(claim.text, p.full_text)
                use = self.graders.usefulness(q, claim.text)
                score = (
                    cfg.w_relevance * rel[p.id]
                    + cfg.w_support * SUPPORT_VALUE[support]
                    + cfg.w_usefulness * use / 5
                )
                ok = use >= cfg.min_usefulness and (
                    support == "full" or not cfg.require_full_support
                )
                notes.append(
                    f"{p.id}: IsSup={support} IsUse={use} score={score:.2f}{'' if ok else ' rejected'}"
                )
                if ok:
                    scored.append((score, claim))
            if candidates:
                trace.add("critique", "; ".join(notes), 2 * len(candidates))
            if scored:
                scored.sort(key=lambda pair: -pair[0])
                return Answer("self-rag", [scored[0][1]], trace, route="single")
        return Answer("self-rag", [], trace, abstained=True, route="single")

    # ----- adaptive RAG -------------------------------------------------

    def run_adaptive(self, q: str) -> Answer:
        trace = Trace()
        route = self.classify(q)
        trace.add("classify", f"route = {route}")
        if route == "none":
            trace.add("generate", "no retrieval", 1)
            return Answer(
                "adaptive", [Claim(self.closed_book(q), None)], trace, route=route
            )
        if route == "multi":
            answer = self.multi_hop_answer(q, trace)
            if answer is not None:
                return answer
        single = self.run_crag(
            q, final_check=True, retry_internal=True, name="adaptive"
        )
        single.trace.steps[:0] = trace.steps
        single.route = route
        return single

    def multi_hop_answer(self, q: str, trace: Trace) -> Answer | None:
        match = self.multi_hop.search(q)
        assert match is not None
        place = match.group(1)
        hop1 = f"Which route goes to {place}?"
        hits = self.bm25.search(hop1, self.config.retrieval.k)
        trace.add(
            "retrieve", f"hop 1 {hop1!r}: " + ", ".join(h.passage.id for h in hits)
        )
        bridge: tuple[str, Claim] | None = None
        for hit in hits:
            for sentence in sentences(hit.passage.text):
                low = sentence.lower()
                if place.lower() not in low:
                    continue
                for name in self.config.router.route_names:
                    if name in low:
                        bridge = (name, Claim(sentence, hit.passage.id))
                        break
                if bridge:
                    break
            if bridge:
                break
        trace.add("grade", f"bridge: {bridge[0] if bridge else 'not found'}", 1)
        if bridge is None:
            return None
        route_name = bridge[0].title().replace(" Route", " route")
        hop2 = q[: match.start()] + route_name + q[match.end() :]
        trace.add("rewrite", f"hop 2 question: {hop2!r}", 1)
        inner = self.run_crag(
            hop2, final_check=True, retry_internal=True, name="adaptive"
        )
        trace.steps.extend(inner.trace.steps)
        if inner.abstained:
            return Answer(
                "adaptive", [], trace, True, route="multi", action=inner.action
            )
        return Answer(
            "adaptive",
            [bridge[1], *inner.claims],
            trace,
            route="multi",
            action=inner.action,
        )

    def run(self, pipeline: str, q: str | Question) -> Answer:
        text = q.question if isinstance(q, Question) else q
        runners = {
            "closed-book": self.run_closed_book,
            "naive": self.run_naive,
            "crag": self.run_crag,
            "self-rag": self.run_self_rag,
            "adaptive": self.run_adaptive,
        }
        if pipeline not in runners:
            raise ValueError(f"unknown pipeline {pipeline!r}; choose from {PIPELINES}")
        return runners[pipeline](text)
