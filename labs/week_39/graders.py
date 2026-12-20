"""Deterministic stand-ins for the model graders used by advanced RAG.

In production each of these is a model call with a short, fixed prompt (see
``prompts.py``) or a small fine-tuned classifier. Here they are
transparent term-overlap rules, so every decision in the lab can be traced
and tested. They are deliberately *better* than BM25 in one way a model
grader is: they understand the synonyms in ``rag.toml``.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Literal

from labs.week_39.corpus import Passage
from labs.week_39.text import GENERIC, stem, terms, tokens

Support = Literal["full", "partial", "none"]
SUPPORT_VALUE: dict[Support, float] = {"full": 1.0, "partial": 0.5, "none": 0.0}


def _has_digit(term: str) -> bool:
    return any(c.isdigit() for c in term)


@dataclass(frozen=True)
class Graders:
    synonyms: Mapping[str, str]
    idf: Mapping[str, float]

    @classmethod
    def build(cls, passages: Iterable[Passage], synonyms: Mapping[str, str]) -> Graders:
        docs = [set(terms(p.full_text, synonyms)) for p in passages]
        df: Counter[str] = Counter()
        for doc in docs:
            df.update(doc)
        n = max(len(docs), 1)
        idf = {t: math.log(1 + n / f) for t, f in df.items()}
        return cls(dict(synonyms), idf)

    def weight(self, term: str) -> float:
        # A term the corpus never uses (a number like "10", a name nobody
        # wrote down) gets the average weight: it matters, but no passage
        # can contain it, so it must not swamp the terms that can match.
        if term in self.idf:
            return self.idf[term]
        return sum(self.idf.values()) / max(len(self.idf), 1)

    def query_terms(self, text: str) -> list[str]:
        return terms(text, self.synonyms)

    def coverage(self, question: str, text: str) -> float:
        """IDF-weighted share of the question's terms that ``text`` contains."""
        wanted = self.query_terms(question)
        if not wanted:
            return 0.0
        have = set(terms(text, self.synonyms))
        total = sum(self.weight(t) for t in wanted)
        return round(sum(self.weight(t) for t in wanted if t in have) / total, 3)

    def focus(self, question: str) -> str | None:
        """The term the question is really about: its rarest non-number term.

        A term no passage uses at all ("captain", "museum") is the rarest of
        all, which is the point: nothing in the collection can answer it.
        """
        best: tuple[float, str] | None = None
        generic = {stem(w) for w in GENERIC}
        for term in self.query_terms(question):
            if _has_digit(term) or term in generic:
                continue
            rarity = self.idf.get(term, math.inf)
            if best is None or rarity > best[0]:
                best = (rarity, term)
        return best[1] if best else None

    def relevance(self, question: str, passage_text: str) -> float:
        """CRAG's retrieval evaluator / Self-RAG's IsRel, as a 0-1 score.

        Term coverage, halved when the passage misses the question's focus:
        a passage about the right ferry that never mentions Wi-Fi is on
        topic, not relevant.
        """
        score = self.coverage(question, passage_text)
        focus = self.focus(question)
        if focus and focus not in terms(passage_text, self.synonyms):
            score /= 2
        return round(score, 3)

    def support(self, claim: str, evidence: str) -> Support:
        """Self-RAG's IsSup: is every part of the claim in the evidence?"""
        claim_terms = terms(claim, self.synonyms)
        if not claim_terms or not evidence:
            return "none"
        have = set(terms(evidence, self.synonyms)) | set(tokens(evidence))
        share = sum(t in have for t in claim_terms) / len(claim_terms)
        numbers_ok = all(t in have for t in claim_terms if _has_digit(t))
        if share >= 0.9 and numbers_ok:
            return "full"
        if share >= 0.5:
            return "partial"
        return "none"

    def usefulness(self, question: str, answer: str) -> int:
        """Self-RAG's IsUse on a 1-5 scale."""
        return 1 + round(4 * self.coverage(question, answer))

    def rewrite(self, question: str, keep: int) -> str:
        """CRAG-style keyword rewrite: the ``keep`` rarest terms, synonyms applied."""
        generic = {stem(w) for w in GENERIC}
        wanted = [t for t in self.query_terms(question) if t not in generic]
        ranked = sorted(wanted, key=lambda t: (-self.weight(t), wanted.index(t)))
        chosen = set(ranked[:keep])
        return " ".join(t for t in wanted if t in chosen)

    def expand(self, question: str) -> str:
        """Self-RAG retry rewrite: the question in the corpus's own words."""
        return " ".join(self.query_terms(question))
