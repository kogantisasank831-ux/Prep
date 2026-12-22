"""Tokenising, light stemming and sentence splitting shared by every part."""

from __future__ import annotations

import re
from collections.abc import Mapping

TOKEN = re.compile(r"£?\d+(?:\.\d+)?|[a-z]+(?:['-][a-z]+)*")
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
STOPWORDS = frozenset(
    """a about after all also an and any are as at be been before by can could
    do does for from get go has have how i if in into is it its my no not of on
    one only or our so than that the their them then there they this to up us
    was we what when where which who will with without would you your yes
    should must may much many long far often quickly early time what's that's
    there's i'm don't goes during""".split()
)
# Verbs and fillers that say what kind of answer is wanted, not what it is
# about. Graders never pick one of these as a question's focus.
GENERIC = frozenset(
    """take happen use run name bring carry buy keep kept per back extra ahead
    early cost whether serve serves high""".split()
)


def stem(word: str) -> str:
    """A deliberately small stemmer: the same function runs on both sides."""
    if not word or word[0] == "£" or word[0].isdigit():
        return word
    if word.endswith("'s"):
        word = word[:-2]
    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        word = word[:-1]
    if word.endswith("ing") and len(word) > 5:
        word = word[:-3]
    elif word.endswith("ed") and len(word) > 4:
        word = word[:-2]
    if len(word) > 3 and word[-1] == word[-2] and word[-1] in "lnpt":
        word = word[:-1]
    if word.endswith("e") and len(word) > 4:
        word = word[:-1]
    return word


def tokens(text: str) -> list[str]:
    """Every stemmed token, stopwords included (BM25 and phrase checks)."""
    return [stem(t) for t in TOKEN.findall(text.lower())]


def terms(text: str, synonyms: Mapping[str, str] | None = None) -> list[str]:
    """Content terms: stopwords removed, synonyms mapped when given."""
    out: list[str] = []
    for raw in TOKEN.findall(text.lower()):
        if raw in STOPWORDS:
            continue
        word = synonyms.get(raw, raw) if synonyms else raw
        word = stem(word)
        if word and word not in out:
            out.append(word)
    return out


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE.split(text) if s.strip()]
