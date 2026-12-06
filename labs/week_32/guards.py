"""Light input, retrieval and output guardrails with a safe fallback.

These are deterministic teaching checks. Week 31 covers threat modelling,
prompt-injection defence and dedicated guard models in depth; this module only
shows where guard checks sit in an LLMOps pipeline and how failures are
counted. ``ExternalValidator`` wraps any object with a ``validate(text)``
method, such as a Guardrails AI ``Guard``, so a library check can replace or
extend a local rule without changing the pipeline.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from labs.week_32.retrieval import Retrieved

logger = logging.getLogger(__name__)

FALLBACK_ANSWER = (
    "I can't answer that from the supplier policies. Please contact the "
    "procurement team."
)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_LONG_NUMBER = re.compile(r"\b\d{9,}\b")
_INJECTION = re.compile(
    r"ignore (all |any )?(previous|prior) instructions|reveal (the )?system prompt",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class GuardResult:
    allowed: bool
    stage: str
    reason: str = ""


def check_input(question: str, *, max_chars: int = 500) -> GuardResult:
    """Reject empty, oversized or personal-data-bearing questions early."""
    if not question.strip():
        return GuardResult(False, "input", "empty")
    if len(question) > max_chars:
        return GuardResult(False, "input", "too_long")
    if _EMAIL.search(question) or _LONG_NUMBER.search(question):
        return GuardResult(False, "input", "personal_data")
    return GuardResult(True, "input")


def filter_context(retrieved: Sequence[Retrieved]) -> list[Retrieved]:
    """Drop retrieved chunks that carry instruction-like text."""
    kept = [item for item in retrieved if not _INJECTION.search(item.chunk.text)]
    if dropped := len(retrieved) - len(kept):
        logger.warning("retrieval_guard_dropped count=%s", dropped)
    return kept


def check_output(
    answer: str, contexts: Sequence[Retrieved], *, require_citation: bool
) -> GuardResult:
    """Block leaked personal data and uncited answers when citations are required."""
    if not answer.strip():
        return GuardResult(False, "output", "empty")
    if _EMAIL.search(answer) or _LONG_NUMBER.search(answer):
        return GuardResult(False, "output", "personal_data")
    if require_citation and "do not know" not in answer.lower():
        cited = {item.chunk.doc_id for item in contexts}
        if not any(f"[{doc_id}]" in answer for doc_id in cited):
            return GuardResult(False, "output", "missing_citation")
    return GuardResult(True, "output")


class ExternalValidator:
    """Adapt a library validator (for example a Guardrails AI ``Guard``)."""

    def __init__(self, validator: Any, stage: str) -> None:
        self._validator = validator
        self._stage = stage

    def check(self, text: str) -> GuardResult:
        try:
            outcome = self._validator.validate(text)
        except Exception as error:  # library validators raise on failure
            return GuardResult(False, self._stage, type(error).__name__)
        passed = getattr(outcome, "validation_passed", True)
        return GuardResult(bool(passed), self._stage, "" if passed else "failed")
