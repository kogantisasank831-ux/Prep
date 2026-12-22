"""Model solution: an answer cache keyed on everything the model reads."""

from __future__ import annotations

import re
from collections import OrderedDict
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


def same_question(question: str) -> str:
    """Ignore case and extra spaces, and nothing else."""
    return " ".join(question.split()).casefold()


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
        self._answers: OrderedDict[tuple[str, str], str] = OrderedDict()
        self.audit: list[AuditEntry] = []

    def ask(self, user: User, question: str) -> Reply:
        # Search on every request. It is cheap, and it applies today's permissions
        # and today's documents before the cache is even looked at.
        documents = self._store.search(user, question)
        if documents:
            prompt = self._prompt(user, same_question(question), documents)
            text, cached = self._answer(user.tenant, prompt)
            # A new list each time, so a caller cannot edit a cached answer.
            reply = Reply(text, [document.id for document in documents], cached)
        else:
            reply = Reply(NO_SOURCES, [])
        self.audit.append(
            AuditEntry(user.id, question, tuple(reply.sources), reply.cached)
        )
        return reply

    def _answer(self, tenant: str, prompt: str) -> tuple[str, bool]:
        """Look up by the whole prompt: the same input may share the same answer.

        The prompt already holds the language and the text of every source the user
        may open, so a change to any of them is a different key. The tenant is in the
        key as well, so a future change to the prompt cannot mix two customers.
        """
        key = (tenant, prompt)
        if key in self._answers:
            self._answers.move_to_end(key)
            return self._answers[key], True
        text = self._model(prompt)  # if this raises, nothing is stored
        self._answers[key] = text
        if len(self._answers) > self._cache_size:
            self._answers.popitem(last=False)
        return text, False

    def _prompt(self, user: User, question: str, documents: list[Document]) -> str:
        sources = "\n".join(
            f"[{document.id}] {document.text}" for document in documents
        )
        return f"Answer in {user.language}.\nSOURCES\n{sources}\nQUESTION\n{question}"
