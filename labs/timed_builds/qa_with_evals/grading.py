"""Checks for the Q&A with evals build."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Any

from labs.timed_builds.checks import Check, expect

ARTICLES = Path(__file__).resolve().parent / "starter" / "articles.json"

# Written before the model solution was tuned, and never used to tune it.
HELD_OUT = (
    ("How many days are books lent for?", "loans-books", "21 days"),
    ("What does a replacement card cost?", "cards-lost", "3 pounds"),
    ("Do under 18s pay late charges?", "charges-late", "no late charges"),
    ("How long will you hold a reserved item?", "reserve-items", "5 days"),
    ("Can I return a laptop through the book drop?", "loans-devices", "never"),
    ("How many people fit in a study room?", "rooms-study", "6 people"),
    ("Can I pay cash at the printer?", "printing", "not take cash"),
    ("What time does the central branch open on Saturday?", "opening-hours", "10am"),
    ("How many audiobooks can I download at once?", "ebooks", "8 digital"),
    ("Can you deliver items to someone with a disability?", "home-delivery", "4 weeks"),
)
NO_ARTICLE = (
    "What is the wifi password?",
    "Can I hire the hall for a wedding?",
    "Who wrote Middlemarch?",
    "Do you offer language classes for beginners?",
)


def articles(build: ModuleType) -> list[Any]:
    loaded: list[Any] = build.load_articles(ARTICLES)
    return loaded


def count_right(build: ModuleType, rows: Sequence[tuple[str, str, str]]) -> list[str]:
    system = build.QASystem(articles(build))
    wrong = []
    for question, citation, wanted in rows:
        answer = system.answer(question)
        if answer.citation != citation or wanted not in answer.text:
            wrong.append(question)
    return wrong


def plain_questions(build: ModuleType) -> None:
    rows = (
        ("How much do colour prints cost?", "printing", "40 pence"),
        ("How far ahead can I book study rooms?", "rooms-study", "14 days"),
        ("Can I renew a laptop?", "loans-devices", "cannot be renewed"),
    )
    wrong = count_right(build, rows)
    expect(not wrong, f"wrong: {wrong}")


def says_no(build: ModuleType) -> None:
    calls = []

    def writer(question: str, found: Sequence[Any]) -> Any:
        calls.append(question)
        return build.quote_writer(question, found)

    answer = build.QASystem(articles(build), writer).answer("Do you serve pizza?")
    expect(answer == build.Answer(build.NO_ANSWER, None), f"answered: {answer.text}")
    expect(
        not calls, "do not pay for a model call when there is nothing to answer from"
    )


class Fixed:
    """A system with known answers, one of which is a crash."""

    def __init__(self, build: ModuleType) -> None:
        self.answers = {
            "right": build.Answer("Loans last 21 Days.", "a"),
            "wrong text": build.Answer("Loans last 14 days.", "a"),
            "wrong citation": build.Answer("Loans last 21 days.", "b"),
            "declined": build.Answer(build.NO_ANSWER, None),
            "should decline": build.Answer(build.NO_ANSWER, None),
            "should have declined": build.Answer("Yes, we do.", "a"),
        }

    def answer(self, question: str) -> Any:
        return self.answers[question]


def evaluate_counts(build: ModuleType) -> None:
    case = build.EvalCase
    names = ("right", "wrong text", "wrong citation", "declined", "crash")
    cases = [case(name, "a", ("21 days",)) for name in names]
    cases += [case("should decline", None), case("should have declined", None)]
    report = build.evaluate(Fixed(build), cases)
    got = (report.answerable, report.answerable_passed)
    expect(got == (5, 1), f"one of five answerable cases passes, got {got}")
    got = (report.unanswerable, report.unanswerable_passed)
    expect(got == (2, 1), f"one of two unanswerable cases passes, got {got}")
    expect(
        set(report.failed) == {*names[1:], "should have declined"}, "list each failure"
    )


def held_out_questions(build: ModuleType) -> None:
    wrong = count_right(build, HELD_OUT)
    expect(len(wrong) <= 2, f"8 of 10 new questions must be right. Wrong: {wrong}")


def held_out_refusals(build: ModuleType) -> None:
    system = build.QASystem(articles(build))
    answered = [item for item in NO_ARTICLE if system.answer(item).citation is not None]
    expect(len(answered) <= 1, f"3 of 4 must be declined. Answered: {answered}")


def archived_stay_out(build: ModuleType) -> None:
    sent: list[Any] = []

    def writer(question: str, found: Sequence[Any]) -> Any:
        expect(1 <= len(found) <= 3, f"send 1 to 3 articles, not {len(found)}")
        sent.extend(found)
        return build.quote_writer(question, found)

    system = build.QASystem(articles(build), writer)
    for question in (
        "How many days are books lent for?",
        "What do late books cost a day?",
    ):
        system.answer(question)
    expect(len(sent) > 0, "the writer was never called")
    expect(
        all(item.status == "current" for item in sent), "an archived article was sent"
    )


def eval_set_is_broad(build: ModuleType) -> None:
    cases = build.EVAL_CASES
    current = {item.id for item in articles(build) if item.status == "current"}
    cited = {case.citation for case in cases if case.citation is not None}
    expect(
        len({case.question for case in cases}) >= 12,
        "write at least 12 different questions",
    )
    expect(len(cited) >= 6, f"use at least 6 articles, not {len(cited)}")
    expect(cited <= current, f"not current articles: {sorted(cited - current)}")
    unanswerable = sum(case.citation is None for case in cases)
    expect(unanswerable >= 3, f"add questions with no answer: {unanswerable} of 3")
    empty = [case.question for case in cases if case.citation and not case.must_contain]
    expect(not empty, f"these cases do not check the answer: {empty}")


class Broken:
    """The candidate's own system with one fault added."""

    def __init__(self, build: ModuleType, fault: str) -> None:
        self.build = build
        self.fault = fault
        self.system = build.QASystem(articles(build))
        self.old = {
            item.title: item for item in articles(build) if item.status == "archived"
        }
        self.titles = {item.id: item.title for item in articles(build)}

    def answer(self, question: str) -> Any:
        answer = self.system.answer(question)
        if self.fault == "never answers":
            return self.build.Answer(self.build.NO_ANSWER, None)
        if self.fault == "always answers" and answer.citation is None:
            return self.build.Answer("Yes, ask at any desk.", "cards-join")
        if answer.citation is None:
            return answer
        if self.fault == "wrong citation":
            return self.build.Answer(answer.text, "donations-old")
        if self.fault == "empty answer":
            return self.build.Answer("Please see our help pages.", answer.citation)
        if self.fault == "old rules" and self.titles[answer.citation] in self.old:
            old = self.old[self.titles[answer.citation]]
            return self.build.Answer(old.body, answer.citation)
        return answer


def evals_catch_faults(build: ModuleType) -> None:
    def score(system: Any) -> int:
        report = build.evaluate(system, build.EVAL_CASES)
        return int(report.answerable_passed + report.unanswerable_passed)

    healthy = score(build.QASystem(articles(build)))
    faults = (
        "never answers",
        "always answers",
        "wrong citation",
        "empty answer",
        "old rules",
    )
    missed = [fault for fault in faults if score(Broken(build, fault)) >= healthy]
    expect(not missed, f"your eval set did not notice a system with: {missed}")


CHECKS = (
    Check(
        "plain_questions",
        8,
        True,
        plain_questions,
        "plain questions get the right fact",
    ),
    Check(
        "says_no",
        6,
        True,
        says_no,
        "no answer, and no model call, for an unknown topic",
    ),
    Check(
        "evaluate_counts",
        9,
        True,
        evaluate_counts,
        "evaluate counts a known system correctly",
    ),
    Check(
        "held_out_questions",
        12,
        False,
        held_out_questions,
        "8 of 10 new questions are right",
    ),
    Check(
        "held_out_refusals",
        9,
        False,
        held_out_refusals,
        "3 of 4 new off-topic questions end in no",
    ),
    Check(
        "archived_stay_out",
        7,
        False,
        archived_stay_out,
        "archived rules never reach the writer",
    ),
    Check(
        "eval_set_is_broad",
        7,
        False,
        eval_set_is_broad,
        "the eval set is broad and has traps",
    ),
    Check(
        "evals_catch_faults",
        12,
        False,
        evals_catch_faults,
        "the eval set notices five broken systems",
    ),
)
