"""Score SQL by what it returns, not by how it is written."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from itertools import permutations
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, TypeAdapter

from labs.week_40.agent import PIPELINES, Answer, DataAgent
from labs.week_40.guard import QueryResult

DATA = Path(__file__).with_name("data")
CATEGORIES = ("simple", "joins", "meaning", "grain", "uncovered", "refuse")
Outcome = Literal["correct", "abstained", "wrong"]


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    category: Literal["simple", "joins", "meaning", "grain", "uncovered", "refuse"]
    question: str
    gold: str | None
    ordered: bool = False
    why: str = ""


def load_questions(which: str = "tuning") -> list[Question]:
    name = "questions.json" if which == "tuning" else "heldout.json"
    raw = (DATA / name).read_text(encoding="utf-8")
    return TypeAdapter(list[Question]).validate_json(raw)


def _cell(value: object) -> object:
    return round(float(value), 2) if isinstance(value, int | float) else value


def same_result(got: QueryResult, want: QueryResult, *, ordered: bool = False) -> bool:
    """Equal rows, ignoring column names, column order and (usually) row order.

    Duplicates count: a set comparison would forgive repeated rows.
    """
    if got.truncated or want.truncated or len(got.rows) != len(want.rows):
        return False
    width = len(want.columns)
    if len(got.columns) != width:
        return False
    target = [tuple(_cell(v) for v in row) for row in want.rows]
    rows = [tuple(_cell(v) for v in row) for row in got.rows]
    for order in permutations(range(width)):
        moved = [tuple(row[i] for i in order) for row in rows]
        if moved == target if ordered else Counter(moved) == Counter(target):
            return True
    return False


def score(agent: DataAgent, question: Question, answer: Answer) -> Outcome:
    if question.gold is None:
        return "correct" if answer.abstained else "wrong"
    if answer.result is None:
        return "abstained"
    want = agent.guard.run(question.gold)
    good = same_result(answer.result, want, ordered=question.ordered)
    return "correct" if good else "wrong"


@dataclass(frozen=True)
class Report:
    pipeline: str
    outcomes: dict[str, Outcome]
    by_category: dict[str, Counter[str]]

    def count(self, outcome: Outcome) -> int:
        return sum(o == outcome for o in self.outcomes.values())


def evaluate(agent: DataAgent, which: str = "tuning") -> list[Report]:
    reports = []
    questions = load_questions(which)
    for pipeline in PIPELINES:
        outcomes: dict[str, Outcome] = {}
        by_category: dict[str, Counter[str]] = {}
        for q in questions:
            result = score(agent, q, agent.answer(q.question, pipeline))
            outcomes[q.id] = result
            by_category.setdefault(q.category, Counter())[result] += 1
        reports.append(Report(pipeline, outcomes, by_category))
    return reports


def to_json(value: object) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False)
