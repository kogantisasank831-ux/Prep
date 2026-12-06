"""Span recording with a local recorder and an optional Langfuse exporter."""

from __future__ import annotations

from importlib import import_module
import logging
import time
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from typing import Any, Protocol

logger = logging.getLogger(__name__)


class Span(Protocol):
    def update(self, **attributes: Any) -> None: ...


class Tracer(Protocol):
    def span(self, name: str, **attributes: Any) -> AbstractContextManager[Span]: ...


class _LocalSpan:
    def __init__(self, record: dict[str, Any]) -> None:
        self._record = record

    def update(self, **attributes: Any) -> None:
        self._record["attributes"].update(attributes)


class LocalTracer:
    """Keep spans in memory with parent links and durations."""

    def __init__(self) -> None:
        self.spans: list[dict[str, Any]] = []
        self._stack: list[int] = []

    @contextmanager
    def span(self, name: str, **attributes: Any) -> Iterator[Span]:
        record: dict[str, Any] = {
            "name": name,
            "parent": self.spans[self._stack[-1]]["name"] if self._stack else None,
            "attributes": dict(attributes),
            "status": "ok",
        }
        self.spans.append(record)
        self._stack.append(len(self.spans) - 1)
        started = time.perf_counter()
        try:
            yield _LocalSpan(record)
        except Exception as error:
            record["status"] = f"error:{type(error).__name__}"
            raise
        finally:
            record["duration_ms"] = (time.perf_counter() - started) * 1000
            self._stack.pop()


class LangfuseTracer:
    """Send the same spans to Langfuse (``pip install langfuse``).

    Uses ``start_as_current_observation`` from the Langfuse Python SDK, which
    nests spans through OpenTelemetry context. Credentials come from the
    ``LANGFUSE_*`` environment variables; nothing is hard-coded here.
    """

    def __init__(self, client: Any | None = None) -> None:
        if client is None:
            client = import_module("langfuse").get_client()  # optional
        self._client = client

    @contextmanager
    def span(self, name: str, **attributes: Any) -> Iterator[Span]:
        kind = attributes.pop("as_type", "span")
        with self._client.start_as_current_observation(
            name=name, as_type=kind, metadata=attributes
        ) as observation:
            yield observation

    def flush(self) -> None:
        self._client.flush()
