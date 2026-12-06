"""Chunking, offline embeddings and two interchangeable vector stores.

``HashingEmbedder`` is a deterministic bag-of-words stand-in so the lab runs
without downloading a model. ``ChromaStore`` uses the same embeddings but keeps
them in Chroma, which shows the real client API without needing network access.
"""

from __future__ import annotations

from importlib import import_module
import logging
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from labs.week_32.corpus import fingerprint, sentences, tokens
from labs.week_32.models import Document

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Chunk:
    chunk_id: str
    doc_id: str
    text: str
    content_hash: str


@dataclass(frozen=True, slots=True)
class Retrieved:
    chunk: Chunk
    score: float


@dataclass(frozen=True, slots=True)
class SyncReport:
    added: int
    updated: int
    removed: int
    unchanged: int


def chunk_document(document: Document, sentences_per_chunk: int) -> list[Chunk]:
    """Group consecutive sentences; ids are stable for unchanged positions."""
    if sentences_per_chunk < 1:
        raise ValueError("sentences_per_chunk_invalid")
    parts = sentences(document.text)
    chunks: list[Chunk] = []
    for start in range(0, len(parts), sentences_per_chunk):
        text = " ".join(parts[start : start + sentences_per_chunk])
        chunks.append(
            Chunk(
                chunk_id=f"{document.doc_id}#{start // sentences_per_chunk}",
                doc_id=document.doc_id,
                text=text,
                content_hash=fingerprint(document.doc_id, text),
            )
        )
    return chunks


class HashingEmbedder:
    """Map tokens into a fixed-size vector with a stable hash, then L2-normalise."""

    def __init__(self, dimensions: int = 256) -> None:
        if dimensions < 8:
            raise ValueError("dimensions_invalid")
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in tokens(text):
            bucket = int(fingerprint(token)[:8], 16) % self.dimensions
            vector[bucket] += 1.0
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector] if norm else vector


class VectorStore(Protocol):
    def sync(self, documents: Iterable[Document]) -> SyncReport: ...

    def search(self, query: str, top_k: int) -> list[Retrieved]: ...


def _plan_sync(
    current: dict[str, str], incoming: Sequence[Chunk]
) -> tuple[list[Chunk], list[str], int, int]:
    """Return chunks to upsert, ids to delete, and added/unchanged counts."""
    upserts: list[Chunk] = []
    added = unchanged = 0
    for chunk in incoming:
        known = current.get(chunk.chunk_id)
        if known == chunk.content_hash:
            unchanged += 1
            continue
        if known is None:
            added += 1
        upserts.append(chunk)
    incoming_ids = {chunk.chunk_id for chunk in incoming}
    removed = sorted(set(current) - incoming_ids)
    return upserts, removed, added, unchanged


class InMemoryStore:
    """Exact cosine search over an in-process dictionary."""

    def __init__(self, embedder: HashingEmbedder, sentences_per_chunk: int) -> None:
        self._embedder = embedder
        self._per_chunk = sentences_per_chunk
        self._chunks: dict[str, Chunk] = {}
        self._vectors: dict[str, list[float]] = {}

    def sync(self, documents: Iterable[Document]) -> SyncReport:
        incoming = [
            chunk
            for document in documents
            for chunk in chunk_document(document, self._per_chunk)
        ]
        current = {key: chunk.content_hash for key, chunk in self._chunks.items()}
        upserts, removed, added, unchanged = _plan_sync(current, incoming)
        for chunk in upserts:
            self._chunks[chunk.chunk_id] = chunk
            self._vectors[chunk.chunk_id] = self._embedder.embed(chunk.text)
        for chunk_id in removed:
            del self._chunks[chunk_id]
            del self._vectors[chunk_id]
        report = SyncReport(added, len(upserts) - added, len(removed), unchanged)
        logger.info("store_sync %s", report)
        return report

    def search(self, query: str, top_k: int) -> list[Retrieved]:
        if top_k < 1:
            raise ValueError("top_k_invalid")
        query_vector = self._embedder.embed(query)
        scored = [
            Retrieved(
                self._chunks[chunk_id],
                sum(a * b for a, b in zip(query_vector, vector, strict=True)),
            )
            for chunk_id, vector in self._vectors.items()
        ]
        scored.sort(key=lambda item: (-item.score, item.chunk.chunk_id))
        return scored[:top_k]


class ChromaStore:
    """The same contract backed by Chroma (``pip install chromadb``).

    Embeddings are passed explicitly, so Chroma never downloads its default
    embedding model. Use ``chromadb.PersistentClient(path=...)`` to keep data.
    """

    def __init__(
        self,
        embedder: HashingEmbedder,
        sentences_per_chunk: int,
        client: Any | None = None,
        collection: str = "week32-policies",
    ) -> None:
        if client is None:
            client = import_module("chromadb").EphemeralClient()  # optional
        self._embedder = embedder
        self._per_chunk = sentences_per_chunk
        self._collection = client.get_or_create_collection(
            name=collection, metadata={"hnsw:space": "cosine"}
        )

    def sync(self, documents: Iterable[Document]) -> SyncReport:
        incoming = [
            chunk
            for document in documents
            for chunk in chunk_document(document, self._per_chunk)
        ]
        existing = self._collection.get(include=["metadatas"])
        current = {
            chunk_id: str(metadata["content_hash"])
            for chunk_id, metadata in zip(
                existing["ids"], existing["metadatas"] or [], strict=True
            )
        }
        upserts, removed, added, unchanged = _plan_sync(current, incoming)
        if upserts:
            self._collection.upsert(
                ids=[chunk.chunk_id for chunk in upserts],
                documents=[chunk.text for chunk in upserts],
                embeddings=[self._embedder.embed(chunk.text) for chunk in upserts],
                metadatas=[
                    {"doc_id": chunk.doc_id, "content_hash": chunk.content_hash}
                    for chunk in upserts
                ],
            )
        if removed:
            self._collection.delete(ids=removed)
        return SyncReport(added, len(upserts) - added, len(removed), unchanged)

    def search(self, query: str, top_k: int) -> list[Retrieved]:
        result = self._collection.query(
            query_embeddings=[self._embedder.embed(query)],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        found: list[Retrieved] = []
        for chunk_id, text, metadata, distance in zip(
            result["ids"][0],
            (result["documents"] or [[]])[0],
            (result["metadatas"] or [[]])[0],
            (result["distances"] or [[]])[0],
            strict=True,
        ):
            chunk = Chunk(
                chunk_id=chunk_id,
                doc_id=str(metadata["doc_id"]),
                text=text,
                content_hash=str(metadata["content_hash"]),
            )
            found.append(Retrieved(chunk, 1.0 - float(distance)))
        return found
