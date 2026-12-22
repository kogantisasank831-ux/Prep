"""A small word-vector embedding model, and a from-scratch fine-tuning loop.

The model averages one vector per word, so every step of training can be read.
Real embedding models are transformers, but the loss, the batches, the hard
negatives and the evaluation are the same.
"""

from __future__ import annotations

import hashlib
import math
import random
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field

from labs.week_44.corpus import Document, Pair, RetrievalCase, TrainingSettings

DIMENSIONS = 48
NESTED = (8, 16, DIMENSIONS)
Vector = list[float]

STOP = frozenset(
    "a an and any are at be by can do does down for from has have how i in is it its "
    "long me much my no not of on one or our out should so that the their there this "
    "to until up us was we what when where which who whose will with you".split()
)
# What the "pretrained" model already knows: groups of everyday words with one
# meaning. It has never seen the technicians' slang.
KNOWN_SYNONYMS: tuple[tuple[str, ...], ...] = (
    ("leak", "leaking", "leaked", "wet"),
    ("noise", "noisy", "loud", "whine", "whined", "tone", "tonal"),
    ("repair", "fix", "replace", "swap"),
    ("make", "supplier", "supplies", "company"),
    ("maintain", "contractor", "contract"),
    ("hot", "overheating", "temperature"),
    ("ice", "icing", "snow"),
    ("stop", "stopped", "trip"),
    ("oil", "hydraulic"),
    ("vibration", "rumble"),
    ("network", "communications", "link"),
    ("output", "power", "energy"),
    ("damage", "damaged", "erosion"),
    ("front", "edge", "leading"),
    ("borrow", "loan"),
    ("anemometer", "sensor"),
)
_CONCEPT = {w: group[0] for group in KNOWN_SYNONYMS for w in group}


def words(text: str) -> list[str]:
    out = []
    for word in re.findall(r"[a-z]+-?\d+|[a-z]+", text.lower()):
        if word in STOP:
            continue
        if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        out.append(word)
    return out


def _seeded(name: str) -> Vector:
    seed = int.from_bytes(hashlib.sha256(name.encode()).digest()[:8], "big")
    rng = random.Random(seed)
    return [rng.gauss(0.0, 1.0) / math.sqrt(DIMENSIONS) for _ in range(DIMENSIONS)]


def _start(word: str) -> Vector:
    own = _seeded(word)
    concept = _CONCEPT.get(word)
    if concept is None:
        return own
    shared = _seeded("concept:" + concept)
    return [0.35 * a + 0.94 * b for a, b in zip(own, shared, strict=True)]


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


@dataclass
class EmbeddingModel:
    """Weighted mean of word vectors, scaled to length 1."""

    version: str = "base"
    table: dict[str, Vector] = field(default_factory=dict)
    weights: dict[str, float] = field(default_factory=dict)

    def vector(self, word: str) -> Vector:
        if word not in self.table:
            self.table[word] = _start(word)
        return self.table[word]

    def weight(self, word: str) -> float:
        return self.weights.get(word, 1.0)

    def raw(self, text: str) -> tuple[list[str], Vector]:
        tokens = words(text)
        total = [0.0] * DIMENSIONS
        for token in tokens:
            w = self.weight(token)
            for i, x in enumerate(self.vector(token)):
                total[i] += w * x
        return tokens, total

    def encode(self, text: str, dimensions: int = DIMENSIONS) -> Vector:
        _, total = self.raw(text)
        cut = total[:dimensions]
        length = math.sqrt(dot(cut, cut)) or 1.0
        return [x / length for x in cut]

    def copy(self, version: str) -> EmbeddingModel:
        table = {word: list(vector) for word, vector in self.table.items()}
        return EmbeddingModel(version, table, dict(self.weights))


def base_model(documents: Iterable[Document]) -> EmbeddingModel:
    """The starting model. Common words in the collection count for less."""
    texts = [set(words(d.title + " " + d.text)) for d in documents]
    weights: dict[str, float] = {}
    for word in set().union(*texts):
        seen = sum(word in text for text in texts)
        weights[word] = math.log(1 + len(texts) / seen) / math.log(1 + len(texts))
    return EmbeddingModel("base", {}, weights)


@dataclass
class VectorIndex:
    """Document vectors, stamped with the model version that made them."""

    version: str
    dimensions: int
    vectors: dict[str, Vector]

    @classmethod
    def build(
        cls,
        model: EmbeddingModel,
        documents: Iterable[Document],
        dimensions: int = DIMENSIONS,
    ) -> VectorIndex:
        vectors = {
            d.id: model.encode(d.title + ". " + d.text, dimensions) for d in documents
        }
        return cls(model.version, dimensions, vectors)

    def search(
        self, model: EmbeddingModel, query: str, k: int
    ) -> list[tuple[str, float]]:
        if model.version != self.version:
            raise ValueError(
                f"index was built with {self.version!r}, query model is {model.version!r}"
            )
        return self.rank(model.encode(query, self.dimensions))[:k]

    def rank(self, vector: Vector) -> list[tuple[str, float]]:
        scored = [(doc, dot(vector, v)) for doc, v in self.vectors.items()]
        return sorted(scored, key=lambda item: (-item[1], item[0]))


# --- training ---------------------------------------------------------------


@dataclass(frozen=True)
class Example:
    query: str
    positive: str
    negatives: tuple[str, ...] = ()


def mine_hard_negatives(
    model: EmbeddingModel,
    pairs: Sequence[Pair],
    documents: Sequence[Document],
    count: int,
    *,
    filter_same_topic: bool = True,
) -> list[Example]:
    """The closest wrong documents to each query, according to ``model``.

    A document about the same topic may also answer the query, so by default it
    is skipped: training must not push a right answer away.
    """
    by_id = {d.id: d for d in documents}
    index = VectorIndex.build(model, documents)
    examples = []
    for pair in pairs:
        negatives: list[str] = []
        for doc, _ in index.search(model, pair.query, len(documents)):
            same = pair.topic is not None and by_id[doc].topic == pair.topic
            if doc == pair.positive or (filter_same_topic and same):
                continue
            negatives.append(doc)
            if len(negatives) == count:
                break
        examples.append(Example(pair.query, pair.positive, tuple(negatives)))
    return examples


def batches(
    examples: Sequence[Example], size: int, rng: random.Random
) -> list[list[Example]]:
    """Shuffled batches in which no two examples share a positive.

    Every other positive in the batch is used as a negative, so a repeated
    positive would be scored as right and wrong at once.
    """
    waiting = list(examples)
    rng.shuffle(waiting)
    out: list[list[Example]] = []
    while waiting:
        batch: list[Example] = []
        left: list[Example] = []
        for example in waiting:
            taken = {e.positive for e in batch}
            clash = example.positive in taken
            (left if clash or len(batch) == size else batch).append(example)
        out.append(batch)
        waiting = left
    return out


def _step(
    model: EmbeddingModel,
    batch: Sequence[Example],
    texts: dict[str, str],
    dimensions: int,
    scale: float,
    rate: float,
) -> float:
    """One gradient step of the multiple-negatives ranking loss."""
    queries = [model.raw(e.query) for e in batch]
    ids = [e.positive for e in batch]
    ids += [n for e in batch for n in e.negatives]
    passages = [model.raw(texts[i]) for i in ids]

    def unit(raw: Vector) -> tuple[Vector, float]:
        cut = raw[:dimensions]
        length = math.sqrt(dot(cut, cut)) or 1.0
        return [x / length for x in cut], length

    q = [unit(raw) for _, raw in queries]
    p = [unit(raw) for _, raw in passages]
    q_grad = [[0.0] * dimensions for _ in q]
    p_grad = [[0.0] * dimensions for _ in p]
    loss = 0.0
    for i, (u, _) in enumerate(q):
        scores = [scale * dot(u, v) for v, _ in p]
        top = max(scores)
        exps = [math.exp(s - top) for s in scores]
        total = sum(exps)
        loss -= math.log(exps[i] / total)
        for j, (v, _) in enumerate(p):
            error = scale * (exps[j] / total - (i == j)) / len(q)
            if abs(error) < 1e-6:
                continue
            for d in range(dimensions):
                q_grad[i][d] += error * v[d]
                p_grad[j][d] += error * u[d]

    for sides, units, grads in ((queries, q, q_grad), (passages, p, p_grad)):
        for (tokens, _), (u, length), grad in zip(sides, units, grads, strict=True):
            along = dot(grad, u)  # only the part that turns the vector matters
            step = [
                rate * (g - along * x) / length for g, x in zip(grad, u, strict=True)
            ]
            for token in tokens:
                w, vector = model.weight(token), model.vector(token)
                for d in range(dimensions):
                    vector[d] -= w * step[d]
    return loss / len(q)


def train(
    base: EmbeddingModel,
    examples: Sequence[Example],
    documents: Sequence[Document],
    settings: TrainingSettings,
    *,
    version: str = "tuned",
    nested: bool = False,
) -> tuple[EmbeddingModel, list[float]]:
    """Fine-tune a copy of ``base``. Returns it with the mean loss per epoch."""
    texts = {d.id: d.title + ". " + d.text for d in documents}
    model = base.copy(version)
    rng = random.Random(settings.seed)
    history = []
    for _ in range(settings.epochs):
        losses = []
        for batch in batches(examples, settings.batch_size, rng):
            if len(batch) < 2:
                continue  # one example has nothing to be compared with
            widths = NESTED if nested else (DIMENSIONS,)
            rate = settings.learning_rate / len(widths)
            for width in widths:
                losses.append(_step(model, batch, texts, width, settings.scale, rate))
        history.append(sum(losses) / len(losses))
    return model, history


# --- evaluation -------------------------------------------------------------


@dataclass(frozen=True)
class Retrieval:
    hit_1: float
    hit_3: float
    mrr: float


Ranker = Callable[[str], list[str]]


def evaluate_ranker(rank: Ranker, cases: Sequence[RetrievalCase]) -> Retrieval:
    places = [rank(c.query).index(c.relevant) + 1 for c in cases]
    n = len(places)
    return Retrieval(
        round(sum(p == 1 for p in places) / n, 3),
        round(sum(p <= 3 for p in places) / n, 3),
        round(sum(1 / p for p in places) / n, 3),
    )


def model_ranker(
    model: EmbeddingModel, documents: Sequence[Document], dimensions: int = DIMENSIONS
) -> Ranker:
    index = VectorIndex.build(model, documents, dimensions)
    return lambda query: [d for d, _ in index.search(model, query, len(documents))]


def bm25_ranker(documents: Sequence[Document]) -> Ranker:
    texts = {d.id: words(d.title + " " + d.text) for d in documents}
    mean = sum(map(len, texts.values())) / len(texts)

    def rank(query: str) -> list[str]:
        scores = dict.fromkeys(texts, 0.0)
        for term in set(words(query)):
            seen = sum(term in t for t in texts.values())
            idf = math.log(1 + (len(texts) - seen + 0.5) / (seen + 0.5))
            for doc, tokens in texts.items():
                tf = tokens.count(term)
                norm = tf + 1.2 * (0.25 + 0.75 * len(tokens) / mean)
                scores[doc] += idf * tf * 2.2 / norm
        return sorted(scores, key=lambda d: (-scores[d], d))

    return rank
