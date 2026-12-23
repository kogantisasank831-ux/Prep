"""Check a written role-play reply for habits that can be seen in the text.

It looks for words and order. It cannot tell whether you sound sincere, or
whether your options are any good. Read the reply aloud to a person as well.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_PROMISES = (
    "guarantee",
    "100%",
    "one hundred percent",
    "never fail",
    "no problem",
    "definitely",
    "always right",
    "trust me",
)
_BLAME = (
    "not our fault",
    "not my fault",
    "your fault",
    "you should have",
    "your team failed",
    "their fault",
    "nobody told",
)
_JARGON = (
    "rag",
    "embedding",
    "vector",
    "token",
    "hallucinat",
    "latency",
    "f1",
    "recall",
    "llm",
    "fine-tun",
    "inference",
    "pipeline",
    "endpoint",
)
_WHEN = re.compile(
    r"\b(today|tomorrow|tonight|monday|tuesday|wednesday|thursday|friday|"
    r"by noon|this afternoon|this morning|end of (the )?(day|week)|\d{1,2} ?(am|pm))\b"
)
_OWNER = re.compile(r"\b(i will|i'll|i am going to|i'm going to)\b")
_OPTION = re.compile(r"\b(option|either|or we|instead|alternatively|we can|we could)\b")
MAX_WORDS = 170


@dataclass(frozen=True)
class Finding:
    check: str
    ok: bool
    note: str


def _found(text: str, phrases: tuple[str, ...]) -> list[str]:
    return [p for p in phrases if re.search(rf"(?<!\w){re.escape(p)}", text)]


def first_words(text: str, count: int = 40) -> str:
    return " ".join(text.split()[:count])


def check_reply(
    text: str, headline: tuple[str, ...], technical_listener: bool = False
) -> tuple[Finding, ...]:
    """Seven checks. `headline` holds words of which one must come early."""
    if not text.strip():
        raise ValueError("the reply is empty")
    lower = text.lower().replace("’", "'")
    words = len(text.split())
    promises = _found(lower, _PROMISES)
    blame = _found(lower, _BLAME)
    jargon = [] if technical_listener else _found(lower, _JARGON)
    early = any(word in first_words(lower) for word in headline)
    owned = bool(_OWNER.search(lower)) and bool(_WHEN.search(lower))
    choices = len(_OPTION.findall(lower)) >= 2
    return (
        Finding(
            "headline first",
            early,
            "say the main point in the first 40 words: " + " / ".join(headline),
        ),
        Finding(
            "names a next step",
            owned,
            "say 'I will ...' and when",
        ),
        Finding("offers a choice", choices, "give at least two ways forward"),
        Finding(
            "asks something",
            "?" in text,
            "ask at least one question, then stop talking",
        ),
        Finding(
            "no empty promise",
            not promises,
            "remove: " + ", ".join(promises),
        ),
        Finding("no blame", not blame, "remove: " + ", ".join(blame)),
        Finding(
            "short and plain",
            words <= MAX_WORDS and not jargon,
            f"{words} words (limit {MAX_WORDS})"
            + (f"; say these in plain words: {', '.join(jargon)}" if jargon else ""),
        ),
    )
