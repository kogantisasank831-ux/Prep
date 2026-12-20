"""BM25 over a small passage collection: the plain retriever every pipeline shares."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from labs.week_39.corpus import Passage
from labs.week_39.text import STOPWORDS, tokens


@dataclass(frozen=True)
class Hit:
    passage: Passage
    score: float


class BM25:
    def __init__(self, passages: Sequence[Passage], k1: float = 1.2, b: float = 0.75):
        if not passages:
            raise ValueError("BM25 needs at least one passage")
        self.passages = tuple(passages)
        self.k1, self.b = k1, b
        self.docs = [
            [t for t in tokens(p.full_text) if t not in STOPWORDS] for p in passages
        ]
        self.avg_len = sum(len(d) for d in self.docs) / len(self.docs)
        df: Counter[str] = Counter()
        for doc in self.docs:
            df.update(set(doc))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int) -> list[Hit]:
        q = [t for t in tokens(query) if t not in STOPWORDS]
        scored: list[Hit] = []
        for passage, doc in zip(self.passages, self.docs, strict=True):
            counts = Counter(doc)
            norm = self.k1 * (1 - self.b + self.b * len(doc) / self.avg_len)
            score = sum(
                self.idf.get(t, 0.0) * counts[t] * (self.k1 + 1) / (counts[t] + norm)
                for t in q
                if counts[t]
            )
            if score > 0:
                scored.append(Hit(passage, round(score, 4)))
        scored.sort(key=lambda h: (-h.score, h.passage.id))
        return scored[:k]
