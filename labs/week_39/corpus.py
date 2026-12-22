"""Passages and labelled questions for AskLarkspur (fictional Larkspur Ferries)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

DATA = Path(__file__).with_name("data")
Kind = Literal["none", "single", "multi"]
Category = Literal["no-retrieval", "handbook", "multi-hop", "web", "unanswerable"]


@dataclass(frozen=True)
class Passage:
    id: str
    title: str
    text: str
    site: str = "handbook"

    @property
    def full_text(self) -> str:
        return f"{self.title}. {self.text}"


@dataclass(frozen=True)
class Question:
    id: str
    kind: Kind
    question: str
    answer_terms: tuple[str, ...]
    gold: tuple[str, ...]
    closed_book: str
    wrong_terms: tuple[str, ...] = field(default=())

    @property
    def answerable(self) -> bool:
        return self.kind == "none" or bool(self.answer_terms)

    @property
    def category(self) -> Category:
        if self.kind == "none":
            return "no-retrieval"
        if not self.answer_terms:
            return "unanswerable"
        if self.kind == "multi":
            return "multi-hop"
        if any(g.startswith("nt-") for g in self.gold):
            return "web"
        return "handbook"


def _passages(name: str) -> tuple[Passage, ...]:
    raw = json.loads((DATA / name).read_text(encoding="utf-8"))
    return tuple(
        Passage(p["id"], p["title"], p["text"], p.get("site", "handbook"))
        for p in raw["passages"]
    )


def handbook() -> tuple[Passage, ...]:
    return _passages("handbook.json")


def web_pages() -> tuple[Passage, ...]:
    return _passages("notices.json")


QUESTION_SETS = {"tuning": "questions.json", "heldout": "heldout.json"}


def questions(which: str = "tuning") -> tuple[Question, ...]:
    """The tuning set (rules were written against it) or the held-out set."""
    if which not in QUESTION_SETS:
        raise ValueError(f"unknown question set {which!r}")
    raw = json.loads((DATA / QUESTION_SETS[which]).read_text(encoding="utf-8"))
    return tuple(
        Question(
            id=q["id"],
            kind=q["kind"],
            question=q["question"],
            answer_terms=tuple(q["answer_terms"]),
            gold=tuple(q["gold"]),
            closed_book=q["closed_book"],
            wrong_terms=tuple(q.get("wrong_terms", ())),
        )
        for q in raw["questions"]
    )


def question(qid: str) -> Question:
    for q in (*questions("tuning"), *questions("heldout")):
        if q.id == qid:
            return q
    raise KeyError(qid)
