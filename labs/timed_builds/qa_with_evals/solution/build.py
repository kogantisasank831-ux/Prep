"""Model solution: a small Q&A system with an eval set that can fail it."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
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


STOP_WORDS = frozenset(
    "a an and any are as at be by can do does for from get go have how i if in is it long many "
    "me much my now of old on one or our out should somebody the take there to up us was we what when "
    "where which who will with you your".split()
)
# Members' words on the left, the articles' words on the right. Each entry is here
# because an eval case fails without it.
SYNONYMS = {
    "donation": "donating",
    "extend": "renew",
    "fine": "charge",
    "ipad": "tablet",
    "keep": "borrow",
    "stole": "stolen",
}
MAX_ARTICLES = 3
MIN_COVERAGE = 0.45


def stem(word: str) -> str:
    """Cut common endings, so that "borrowed" and "borrowing" meet."""
    for ending in ("ing", "ed", "es", "s"):
        if word.endswith(ending) and len(word) - len(ending) >= 3:
            word = word[: -len(ending)]
            break
    return word.rstrip("e") if len(word) > 3 else word


def terms(text: str) -> list[str]:
    words = [
        word
        for word in re.findall(r"[a-z0-9]+", text.lower())
        if word not in STOP_WORDS
    ]
    return [stem(word) for word in words]


def rewrite(question: str) -> str:
    """Put the question into the articles' words, for retrieval and the writer."""
    return " ".join(
        SYNONYMS.get(word, word) for word in re.findall(r"[a-z0-9]+", question.lower())
    )


class QASystem:
    def __init__(
        self, articles: Sequence[Article], writer: Writer = quote_writer
    ) -> None:
        # Filter here, once, so no later step can see an archived rule.
        self._articles = [item for item in articles if item.status == "current"]
        self._writer = writer
        self._titles = [set(terms(item.title)) for item in self._articles]
        self._terms = [
            set(terms(f"{item.title} {item.body}")) for item in self._articles
        ]
        self._seen_in = Counter(term for found in self._terms for term in found)

    def _weight(self, term: str) -> float:
        """Rare words say more. A word no article uses gets the highest weight."""
        return math.log(1 + (len(self._articles) + 1) / (self._seen_in[term] + 0.5))

    def retrieve(self, question: str) -> list[Article]:
        """Articles that cover enough of the question, best first."""
        asked = set(terms(question))
        total = sum(self._weight(term) for term in asked)
        if not total:
            return []
        scored = []
        for article, title, words in zip(
            self._articles, self._titles, self._terms, strict=True
        ):
            coverage = sum(self._weight(term) for term in asked & words) / total
            in_title = sum(self._weight(term) for term in asked & title) / total
            if coverage >= MIN_COVERAGE:
                scored.append((coverage + 0.5 * in_title, article))
        scored.sort(key=lambda pair: (-pair[0], pair[1].id))
        return [article for _, article in scored[:MAX_ARTICLES]]

    def answer(self, question: str) -> Answer:
        question = rewrite(question)
        found = self.retrieve(question)
        if not found:
            return Answer(NO_ANSWER, None)
        return self._writer(question, found)


EVAL_CASES = (
    # Everyday wording, one fact each.
    EvalCase("How long can I keep a book?", "loans-books", ("21 days",)),
    EvalCase("How many books can I take out in one go?", "loans-books", ("15",)),
    EvalCase("Can I extend my book loan?", "loans-books", ("twice",)),
    EvalCase("What is the fine for an overdue book?", "charges-late", ("20 pence",)),
    EvalCase("How much is a colour print?", "printing", ("40 pence",)),
    EvalCase("Somebody stole my card, what now?", "cards-lost", ("block",)),
    EvalCase("How long do I get to keep an iPad?", "loans-devices", ("7 days",)),
    EvalCase("Is the library open on Sunday?", "opening-hours", ("closed on Sunday",)),
    EvalCase("How far ahead can I book a study room?", "rooms-study", ("14 days",)),
    EvalCase("What do I need to bring to join?", "cards-join", ("photo ID",)),
    EvalCase(
        "Will you take old textbooks as a donation?", "donations", ("cannot accept",)
    ),
    # Shares words with an article, but the article does not answer it.
    EvalCase("Can I park my car at the library?", None),
    EvalCase("Do you sell coffee?", None),
    EvalCase("Is there a job going at the central branch?", None),
    EvalCase("Can I bring my dog into a study room?", None),
)


def passes(case: EvalCase, answer: Answer) -> bool:
    if case.citation is None:
        return answer.citation is None and answer.text == NO_ANSWER
    text = answer.text.casefold()
    return answer.citation == case.citation and all(
        wanted.casefold() in text for wanted in case.must_contain
    )


def evaluate(system: Answerer, cases: Sequence[EvalCase]) -> Report:
    totals = Counter(case.citation is not None for case in cases)
    passed: Counter[bool] = Counter()
    failed = []
    for case in cases:
        try:
            ok = passes(case, system.answer(case.question))
        except Exception:  # a crash is a failed case, not a failed eval run
            ok = False
        if ok:
            passed[case.citation is not None] += 1
        else:
            failed.append(case.question)
    return Report(
        totals[True], passed[True], totals[False], passed[False], tuple(failed)
    )
