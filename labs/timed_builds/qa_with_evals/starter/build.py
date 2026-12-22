"""Timed build: a Q&A system and its eval set. 90 minutes, no AI.

Fernhill Library wants its help articles to answer members' questions. The last
attempt demoed well and then told a member the wrong late charge. This time the
library wants an answer system and proof that it works.

Write three things: ``QASystem``, ``EVAL_CASES`` and ``evaluate``. The articles
are in articles.json. ``quote_writer`` stands in for the model. Like a real
model, it always writes something, even when the articles do not help.

Rules for QASystem
    1. Only current articles may reach the writer. Archived ones hold old rules.
    2. Send the writer at most 3 articles, best first.
    3. If no article supports an answer, return Answer(NO_ANSWER, None) and do
       not call the writer.
    4. ``citation`` is the id of the article that the answer came from.

Rules for the evals
    5. EVAL_CASES has at least 12 cases, uses at least 6 different articles, and
       has at least 3 questions the articles cannot answer. Write questions the
       way members ask them, not in the words of the article.
    6. A case with a citation passes when the citation matches and every string
       in must_contain is in the answer, ignoring case. A case with
       citation=None passes only when the system does not answer.
    7. evaluate works for any object with an ``answer`` method. It counts
       answerable and unanswerable cases separately, and lists the question of
       every case that failed. A system that raises has failed that case.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

NO_ANSWER = "I could not find that in the help articles."


@dataclass(frozen=True)
class Article:
    id: str
    title: str
    status: str
    body: str


@dataclass(frozen=True)
class Answer:
    text: str
    citation: str | None


@dataclass(frozen=True)
class EvalCase:
    question: str
    citation: str | None
    must_contain: tuple[str, ...] = ()


@dataclass(frozen=True)
class Report:
    answerable: int
    answerable_passed: int
    unanswerable: int
    unanswerable_passed: int
    failed: tuple[str, ...]


class Answerer(Protocol):
    def answer(self, question: str) -> Answer: ...


Writer = Callable[[str, Sequence[Article]], Answer]


def load_articles(path: Path) -> list[Article]:
    return [Article(**row) for row in json.loads(path.read_text(encoding="utf-8"))]


def quote_writer(question: str, articles: Sequence[Article]) -> Answer:
    """Quote the sentence that shares most words with the question, plus the next one."""
    asked = set(re.findall(r"[a-z0-9]+", question.lower()))
    best = Answer("", None)
    most = -1
    for article in articles:
        sentences = re.split(r"(?<=\.)\s+", article.body)
        for index, sentence in enumerate(sentences):
            shared = len(asked & set(re.findall(r"[a-z0-9]+", sentence.lower())))
            if shared > most:
                best, most = (
                    Answer(" ".join(sentences[index : index + 2]), article.id),
                    shared,
                )
    return best


class QASystem:
    def __init__(
        self, articles: Sequence[Article], writer: Writer = quote_writer
    ) -> None:
        raise NotImplementedError

    def answer(self, question: str) -> Answer:
        raise NotImplementedError


EVAL_CASES: tuple[EvalCase, ...] = ()


def evaluate(system: Answerer, cases: Sequence[EvalCase]) -> Report:
    raise NotImplementedError
