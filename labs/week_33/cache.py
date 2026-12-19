"""Exact and semantic response caches, scoped and time-aware.

Both caches key every entry by a *scope*: tenant, knowledge-base version and
prompt version. Anything that can change the right answer must be in the
scope, or the cache will serve one tenant's answer to another, or yesterday's
answer after the policy changed.

Entries become visible only when the response that filled them has finished
(``available_ms``), so a request that arrives while the first identical
request is still generating does not get a hit from the future.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import OrderedDict
from dataclasses import dataclass

_WORD = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    "a an the do does i we you our your us is are to of for in on and or be can"
    " what which when how my me it".split()
)
# Words that flip an answer while barely moving an embedding.
QUALIFIERS = frozenset(
    "under over above below before after small large standard new old not no"
    " without with minimum maximum first last".split()
)


@dataclass(frozen=True)
class Scope:
    """Everything besides the question that can change the correct answer."""

    tenant: str
    kb_version: str
    prompt_version: str


@dataclass(frozen=True)
class CachedAnswer:
    prompt: str
    intent: str
    correct: bool
    output_tokens: int
    available_ms: float


def normalise(text: str) -> str:
    """Lowercase, collapse spaces and drop trailing punctuation."""
    return " ".join(text.lower().split()).rstrip(" ?!.")


def exact_key(scope: Scope, text: str) -> str:
    raw = "\x1f".join(
        (scope.tenant, scope.kb_version, scope.prompt_version, normalise(text))
    )
    return hashlib.sha256(raw.encode()).hexdigest()


def tokens(text: str) -> list[str]:
    words = _WORD.findall(text.lower())
    return [
        word[:-1] if len(word) > 3 and word.endswith("s") else word for word in words
    ]


def critical_terms(text: str) -> frozenset[str]:
    """Numbers and qualifier words: if these differ, the answer may differ."""
    return frozenset(
        token for token in tokens(text) if token.isdigit() or token in QUALIFIERS
    )


class HashingEmbedder:
    """Offline stand-in for an embedding model: hashed unigrams and bigrams.

    Real embedding models capture paraphrase far better. This one is
    deterministic and good enough to show the failure that matters: near-miss
    questions land close together.
    """

    def __init__(self, dimensions: int = 512) -> None:
        self.dimensions = dimensions

    def embed(self, text: str) -> tuple[float, ...]:
        content = [token for token in tokens(text) if token not in _STOPWORDS]
        features = content + [
            f"{a}_{b}" for a, b in zip(content, content[1:], strict=False)
        ]
        vector = [0.0] * self.dimensions
        for feature in features:
            digest = hashlib.blake2b(feature.encode(), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign * (0.5 if "_" in feature else 1.0)
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return tuple(value / norm for value in vector)


def cosine_distance(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    """1 - cosine similarity, for unit vectors. 0 is identical."""
    return 1.0 - sum(a * b for a, b in zip(left, right, strict=True))


class ExactCache:
    """Hash-keyed cache with TTL and least-recently-used eviction."""

    def __init__(self, ttl_ms: float, capacity: int) -> None:
        self.ttl_ms = ttl_ms
        self.capacity = capacity
        self._entries: OrderedDict[str, CachedAnswer] = OrderedDict()

    def get(self, scope: Scope, text: str, now_ms: float) -> CachedAnswer | None:
        key = exact_key(scope, text)
        entry = self._entries.get(key)
        if entry is None or entry.available_ms > now_ms:
            return None
        if now_ms - entry.available_ms > self.ttl_ms:
            del self._entries[key]
            return None
        self._entries.move_to_end(key)
        return entry

    def put(self, scope: Scope, text: str, answer: CachedAnswer) -> None:
        key = exact_key(scope, text)
        self._entries[key] = answer
        self._entries.move_to_end(key)
        while len(self._entries) > self.capacity:
            self._entries.popitem(last=False)

    def __len__(self) -> int:
        return len(self._entries)


@dataclass(frozen=True)
class SemanticHit:
    answer: CachedAnswer
    distance: float


class SemanticCache:
    """Nearest-neighbour cache over embeddings, filtered by scope first.

    A hit needs (1) the same scope, (2) cosine distance at or below
    ``max_distance`` and, when ``entity_guard`` is on, (3) the same numbers
    and qualifier words. The guard is cheap and catches the near-misses an
    embedding cannot see.
    """

    def __init__(
        self,
        embedder: HashingEmbedder,
        max_distance: float,
        ttl_ms: float,
        capacity: int,
        entity_guard: bool = True,
    ) -> None:
        self.embedder = embedder
        self.max_distance = max_distance
        self.ttl_ms = ttl_ms
        self.capacity = capacity
        self.entity_guard = entity_guard
        self._entries: OrderedDict[
            tuple[Scope, str], tuple[tuple[float, ...], frozenset[str], CachedAnswer]
        ] = OrderedDict()
        self.guard_blocks = 0

    def lookup(self, scope: Scope, text: str, now_ms: float) -> SemanticHit | None:
        query = self.embedder.embed(text)
        terms = critical_terms(text)
        best: tuple[float, tuple[Scope, str]] | None = None
        expired: list[tuple[Scope, str]] = []
        for key, (vector, entry_terms, answer) in self._entries.items():
            if key[0] != scope or answer.available_ms > now_ms:
                continue
            if now_ms - answer.available_ms > self.ttl_ms:
                expired.append(key)
                continue
            distance = cosine_distance(query, vector)
            if distance > self.max_distance:
                continue
            if self.entity_guard and entry_terms != terms:
                self.guard_blocks += 1
                continue
            if best is None or distance < best[0]:
                best = (distance, key)
        for key in expired:
            del self._entries[key]
        if best is None:
            return None
        self._entries.move_to_end(best[1])
        return SemanticHit(answer=self._entries[best[1]][2], distance=best[0])

    def put(self, scope: Scope, text: str, answer: CachedAnswer) -> None:
        key = (scope, normalise(text))
        self._entries[key] = (self.embedder.embed(text), critical_terms(text), answer)
        self._entries.move_to_end(key)
        while len(self._entries) > self.capacity:
            self._entries.popitem(last=False)

    def __len__(self) -> int:
        return len(self._entries)
