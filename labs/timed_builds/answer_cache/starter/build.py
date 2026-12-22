"""Timed build: add an answer cache. 60 minutes, AI allowed.

This is the assistant service at Stonebridge, which sells software to law firms.
You did not write it. The ticket says:

    Half of our model spend is the same questions asked again. Cache answers so
    a repeated question does not call the model twice. Two people who would get
    the same answer should share it. Keep at most ``cache_size`` answers and
    drop the least recently used. Nobody may ever see an answer they could not
    have got without the cache. Every question must still be in the audit log.

Change ``Assistant`` so that Reply.cached is True when the model was not called.
"The same question" ignores case and extra spaces, and nothing else. You may add
code anywhere, but the public names and signatures must keep working.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, replace

Model = Callable[[str], str]

NO_SOURCES = "No document you can open covers that."


@dataclass(frozen=True)
class User:
    id: str
    tenant: str
    groups: frozenset[str]
    language: str = "English"


@dataclass(frozen=True)
class Document:
    id: str
    tenant: str
    group: str
    text: str
    version: int = 1


@dataclass
class Reply:
    text: str
    sources: list[str]
    cached: bool = False


@dataclass(frozen=True)
class AuditEntry:
    user_id: str
    question: str
    sources: tuple[str, ...]
    cached: bool


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class DocumentStore:
    def __init__(self) -> None:
        self._documents: dict[tuple[str, str], Document] = {}

    def put(self, document: Document) -> None:
        """Add a document, or replace it and raise its version."""
        key = (document.tenant, document.id)
        current = self._documents.get(key)
        version = current.version + 1 if current else 1
        self._documents[key] = replace(document, version=version)

    def delete(self, tenant: str, document_id: str) -> None:
        self._documents.pop((tenant, document_id), None)

    def search(self, user: User, question: str, limit: int = 3) -> list[Document]:
        """Documents the user may open, best match first."""
        asked = words(question)
        allowed = [
            document
            for document in self._documents.values()
            if document.tenant == user.tenant and document.group in user.groups
        ]
        scored = [(len(asked & words(document.text)), document) for document in allowed]
        matches = [(score, document) for score, document in scored if score > 0]
        matches.sort(key=lambda pair: (-pair[0], pair[1].id))
        return [document for _, document in matches[:limit]]


class Assistant:
    def __init__(
        self, store: DocumentStore, model: Model, cache_size: int = 1000
    ) -> None:
        self._store = store
        self._model = model
        self._cache_size = cache_size
        self.audit: list[AuditEntry] = []

    def ask(self, user: User, question: str) -> Reply:
        documents = self._store.search(user, question)
        if documents:
            text = self._model(self._prompt(user, question, documents))
            reply = Reply(text, [document.id for document in documents])
        else:
            reply = Reply(NO_SOURCES, [])
        self.audit.append(
            AuditEntry(user.id, question, tuple(reply.sources), reply.cached)
        )
        return reply

    def _prompt(self, user: User, question: str, documents: list[Document]) -> str:
        sources = "\n".join(
            f"[{document.id}] {document.text}" for document in documents
        )
        return f"Answer in {user.language}.\nSOURCES\n{sources}\nQUESTION\n{question}"
