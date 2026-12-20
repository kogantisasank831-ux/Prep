"""BM25 over a caller's own chunks, and an extractive, cited answerer.

A production assistant would hand the retrieved chunks to an LLM. The lab
keeps the answer step extractive so it is deterministic: it returns the
chunk sentence that best matches the question, with its citation, or
abstains when nothing matches well enough.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from labs.week_36.documents import Chunk

STOPWORDS = frozenset(
    "a an and are as at be by can could do does for from how i in is it its me my "
    "of on or our please say tell that the their there this to was what when "
    "where which who will with would you your much many have need any keep give long get".split()
)
SYNONYMS = {
    "owe": "due",
    "payable": "due",
    "cost": "total",
    "price": "total",
    "electric": "electricity",
    "rubbish": "waste",
    "end": "notice",
    "leave": "notice",
    "fix": "repair",
    "broken": "repair",
    "landlord": "co-operative",
}
AMOUNT_WORDS = ("how much", "cost", "price", "owe", "total")


def stem(word: str) -> str:
    """A deliberately tiny stemmer: pays -> pay, payment -> pay, dogs -> dog."""
    if word.endswith("ment") and len(word) > 6:
        word = word[:-4]
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        word = word[:-1]
    return word


def terms(text: str) -> list[str]:
    """Lower-case content words with a light synonym map; no stemming library."""
    words = re.findall(r"[a-z0-9][a-z0-9'-]*", text.lower())
    out: list[str] = []
    for word in words:
        word = word.strip("'-")
        if word in STOPWORDS or not word:
            continue
        out.append(stem(SYNONYMS.get(word, word)))
    return out


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


class Index:
    """A small BM25 index (k1=1.2, b=0.75) over one caller's chunks."""

    def __init__(self, chunks: list[Chunk], k1: float = 1.2, b: float = 0.75) -> None:
        self.chunks = chunks
        self.k1, self.b = k1, b
        self.docs = [Counter(terms(c.text)) for c in chunks]
        self.avg_len = sum(sum(d.values()) for d in self.docs) / max(len(self.docs), 1)
        df: Counter[str] = Counter()
        for doc in self.docs:
            df.update(doc.keys())
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, question: str, k: int = 3) -> list[Hit]:
        query = terms(question)
        hits: list[Hit] = []
        for chunk, doc in zip(self.chunks, self.docs, strict=True):
            length = sum(doc.values())
            score = 0.0
            for term in query:
                tf = doc.get(term, 0)
                if tf:
                    norm = tf + self.k1 * (1 - self.b + self.b * length / self.avg_len)
                    score += self.idf[term] * tf * (self.k1 + 1) / norm
            if score > 0:
                hits.append(Hit(chunk, score))
        hits.sort(key=lambda h: (-h.score, h.chunk.doc_id, h.chunk.page))
        return hits[:k]


@dataclass(frozen=True)
class Answer:
    text: str
    citation: tuple[str, int] | None
    abstained: bool
    score: float
    coverage: float


NOT_FOUND = "I can't find that in the documents you uploaded."


def best_sentence(chunk: Chunk, question: str) -> str:
    """The sentence of a text chunk that best matches the question.

    Table rows and key-value pairs are already one fact each and are returned
    whole. A one-word heading such as "Rent." stays attached to its sentence.
    When the question asks for an amount, sentences with money win ties.
    """
    if chunk.kind != "text":
        return chunk.text
    parts: list[str] = []
    for part in re.split(r"(?<=\.)\s+", chunk.text):
        if parts and len(parts[-1].split()) == 1:
            parts[-1] = f"{parts[-1]} {part}"
        elif part.strip():
            parts.append(part.strip())
    wanted = set(terms(question))
    amount = any(word in question.lower() for word in AMOUNT_WORDS)

    def rank(i: int) -> tuple[int, int, int]:
        has_money = int(amount and "£" in parts[i])
        return (len(wanted & set(terms(parts[i]))) + has_money, has_money, -i)

    return parts[max(range(len(parts)), key=rank)]


def coverage(chunk: Chunk, question: str) -> float:
    """Share of the question's distinct content terms that the chunk contains."""
    wanted = set(terms(question))
    return len(wanted & set(terms(chunk.text))) / len(wanted) if wanted else 0.0


def answer(
    index: Index, question: str, min_score: float = 1.5, min_coverage: float = 0.6
) -> Answer:
    """Answer from the best chunk, with a citation, or abstain.

    BM25 alone will happily return the gas row for "when is the gas safety
    check?". Requiring most of the question's terms to appear in the chunk is
    a cheap grounding check that turns those near misses into abstentions.
    """
    hits = index.search(question, k=1)
    if not hits:
        return Answer(NOT_FOUND, None, True, 0.0, 0.0)
    top = hits[0]
    covered = coverage(top.chunk, question)
    if top.score < min_score or covered < min_coverage:
        return Answer(NOT_FOUND, None, True, top.score, covered)
    sentence = best_sentence(top.chunk, question).rstrip(".;,")
    return Answer(
        f"{sentence}. {top.chunk.cite}",
        (top.chunk.doc_id, top.chunk.page),
        False,
        top.score,
        covered,
    )
