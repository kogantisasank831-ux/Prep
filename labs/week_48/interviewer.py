"""An interviewer that answers a question only when it is about something it knows.

It matches words, not meaning. A question that it misses may still be a good
question: put it another way, or state an assumption, as you would in the room.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from labs.week_48.cases import TOPICS, Case, Fact, Topic

UNKNOWN = "Good question. I don't have that. What would you assume?"
PITCH = "Hold on. What else would you want to know before you build anything?"
_PITCH = re.compile(
    r"^(i would|i'd|let's|we should|we could|i suggest|i propose)\b.*"
    r"\b(build|use|train|deploy|fine-tune|create)\b"
)


# Words that suit any case. Each fact adds its own on top.
_COMMON: dict[Topic, tuple[str, ...]] = {
    "goal": ("goal", "improve", "achieve", "outcome", "succe", "matter most", "target"),
    "people": ("who ", "whose", "users", "speak to", "talk to", "roles"),
    "money": ("cost", "worth", "money", "spend", "save", "pay for"),
    "process": ("walk me", "last time", "the last", "an example", "how do", "step by"),
    "data": ("data", "recorded", "written down", "stored", "systems", "look at"),
    "limits": ("never", "must not", "rules", "law", "safe", "risk", "constraint"),
}


def _matches(question: str, keyword: str) -> bool:
    # A keyword matches at the start of a word, so "regulat" finds "regulator".
    return re.search(rf"\b{re.escape(keyword)}", question) is not None


def _words(fact: Fact) -> set[str]:
    return {*fact.keywords, *_COMMON[fact.topic]}


def find_facts(case: Case, question: str) -> tuple[Fact, ...]:
    """The best-matching fact, or two when they match equally well."""
    text = question.lower()
    scored = [
        (sum(_matches(text, word) for word in _words(fact)), fact)
        for fact in case.facts
    ]
    best = max(score for score, _ in scored)
    if best == 0:
        return ()
    return tuple(fact for score, fact in scored if score == best)[:2]


@dataclass
class Interview:
    case: Case
    heard: set[Topic] = field(default_factory=set)
    asked: int = 0
    pitched_early: bool = False

    def ask(self, question: str) -> str:
        if _PITCH.search(question.lower()) and len(self.heard) < 3:
            self.pitched_early = True
            return PITCH
        self.asked += 1
        facts = find_facts(self.case, question)
        if not facts:
            return UNKNOWN
        self.heard.update(fact.topic for fact in facts)
        return " ".join(fact.text for fact in facts)

    def missed(self) -> tuple[Topic, ...]:
        return tuple(topic for topic in TOPICS if topic not in self.heard)

    def debrief(self) -> tuple[str, ...]:
        lines = [
            f"You asked {self.asked} questions and covered {len(self.heard)} of {len(TOPICS)} topics."
        ]
        if self.pitched_early:
            lines.append("You proposed a solution before you knew three topics.")
        for fact in self.case.facts:
            if fact.topic not in self.heard:
                lines.append(f"Missed ({fact.topic}): {fact.text}")
        lines.append(f"The trap: {self.case.trap}")
        lines.append(f"One good first version: {self.case.first_slice}")
        return tuple(lines)


def run_interview(case: Case, questions: Iterable[str]) -> Interview:
    interview = Interview(case)
    for question in questions:
        interview.ask(question)
    return interview
