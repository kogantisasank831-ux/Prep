"""Optional adapter: the same scoped, guarded semantic cache on RedisVL.

The lab's in-memory ``SemanticCache`` is enough to learn the rules. In
production a shared store lets every gateway replica see the same entries.
This adapter keeps the two rules that matter: filter by scope *before* the
vector search, and refuse hits whose numbers or qualifiers differ.

    pip install redisvl
    from redisvl.extensions.cache.llm import SemanticCache
    from redisvl.utils.vectorize import HFTextVectorizer
    store = SemanticCache(
        name="supplier-answers",
        distance_threshold=0.1,
        ttl=600,
        vectorizer=HFTextVectorizer(model="sentence-transformers/all-MiniLM-L6-v2"),
        filterable_fields=[
            {"name": "tenant", "type": "tag"},
            {"name": "kb_version", "type": "tag"},
            {"name": "prompt_version", "type": "tag"},
        ],
    )
    cache = RedisSemanticCache(store)

Check names against the RedisVL version you install; the import path above
matches the documentation checked on 2026-12-19.
"""

from __future__ import annotations

from typing import Any, Protocol

from labs.week_33.cache import Scope, critical_terms


class SemanticStore(Protocol):
    """The two RedisVL ``SemanticCache`` methods this adapter needs."""

    def check(self, *args: Any, **kwargs: Any) -> list[dict[str, Any]]: ...

    def store(self, *args: Any, **kwargs: Any) -> str: ...


def scope_filter(scope: Scope) -> Any:
    """Build a RedisVL tag filter for one scope (imported lazily)."""
    from redisvl.query.filter import Tag  # type: ignore[import-not-found]

    return (
        (Tag("tenant") == scope.tenant)
        & (Tag("kb_version") == scope.kb_version)
        & (Tag("prompt_version") == scope.prompt_version)
    )


class RedisSemanticCache:
    def __init__(
        self,
        store: SemanticStore,
        entity_guard: bool = True,
        filter_builder: Any = scope_filter,
    ) -> None:
        self.store = store
        self.entity_guard = entity_guard
        self.filter_builder = filter_builder

    def lookup(self, scope: Scope, text: str) -> str | None:
        hits = self.store.check(
            prompt=text,
            num_results=3,
            return_fields=["prompt", "response", "vector_distance"],
            filter_expression=self.filter_builder(scope),
        )
        terms = critical_terms(text)
        for hit in hits:
            if self.entity_guard and critical_terms(str(hit["prompt"])) != terms:
                continue
            return str(hit["response"])
        return None

    def put(self, scope: Scope, text: str, response: str) -> str:
        return self.store.store(
            prompt=text,
            response=response,
            filters={
                "tenant": scope.tenant,
                "kb_version": scope.kb_version,
                "prompt_version": scope.prompt_version,
            },
        )
