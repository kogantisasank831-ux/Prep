"""Turn written text into speakable text, and split it for streaming TTS.

The same number expansion is used in two places: the TTS front end (so the
voice says "thirty-eight pounds twenty" instead of spelling out symbols) and
WER normalisation (so "£38.20" and "thirty-eight pounds twenty" are not
counted as different words).
"""

from __future__ import annotations

import re

ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve "
    "thirteen fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
ORDINALS = {
    "one": "first",
    "two": "second",
    "three": "third",
    "five": "fifth",
    "eight": "eighth",
    "nine": "ninth",
    "twelve": "twelfth",
}
ABBREVIATIONS = (
    (r"\bapprox\.", "approximately"),
    (r"\bNo\.(?= ?\d)", "number"),
    (r"\be\.g\.", "for example"),
    (r"\bi\.e\.", "that is"),
    (r"\bkWh\b", "kilowatt hours"),
)
WORDS_PER_MINUTE = 165


def number_words(value: int) -> str:
    """Spell a whole number from 0 to 999,999 in British English."""
    if not 0 <= value <= 999_999:
        raise ValueError("number_words supports 0 to 999,999")
    if value < 20:
        return ONES[value]
    if value < 100:
        tens, ones = divmod(value, 10)
        return TENS[tens] + ("" if ones == 0 else "-" + ONES[ones])
    if value < 1000:
        hundreds, rest = divmod(value, 100)
        head = ONES[hundreds] + " hundred"
        return head if rest == 0 else f"{head} and {number_words(rest)}"
    thousands, rest = divmod(value, 1000)
    head = number_words(thousands) + " thousand"
    if rest == 0:
        return head
    joiner = " and " if rest < 100 else " "
    return head + joiner + number_words(rest)


def ordinal_words(value: int) -> str:
    """Spell an ordinal such as 14 -> fourteenth, 21 -> twenty-first."""
    words = number_words(value)
    head, sep, last = words.rpartition("-") if "-" in words else ("", "", words)
    if " " in last:
        head2, _, last = last.rpartition(" ")
        head = f"{head}{sep}{head2}" if head else head2
        sep = " "
    if last in ORDINALS:
        last = ORDINALS[last]
    elif last.endswith("y"):
        last = last[:-1] + "ieth"
    else:
        last += "th"
    return f"{head}{sep}{last}" if head else last


MONTHS = (
    "January February March April May June July August September October "
    "November December"
).split()

_MONEY = re.compile(r"£(\d{1,3}(?:,\d{3})*|\d+)(?:\.(\d{2}))?")
_PERCENT = re.compile(r"(\d+(?:\.\d+)?)%")
_DAY_MONTH = re.compile(r"\b(\d{1,2}) (" + "|".join(MONTHS) + r")\b")
_NUMBER = re.compile(r"\b\d{1,3}(?:,\d{3})+\b|\b\d+\b")
_IDENTIFIER = re.compile(
    r"\b(No\.|number|reference|account|meter|serial):? ?(\d{3,})\b", re.IGNORECASE
)
_PHONE = re.compile(r"\b0\d{2,4}(?: \d{3,4}){1,2}\b")
_CITATION = re.compile(r"\s*\[([^\]]+?), page (\d+)\]")


def _money(match: re.Match[str]) -> str:
    pounds = int(match.group(1).replace(",", ""))
    pence = int(match.group(2) or 0)
    unit = "pound" if pounds == 1 else "pounds"
    spoken = f"{number_words(pounds)} {unit}"
    if pence:
        spoken += f" {number_words(pence)}"
    return spoken


def _percent(match: re.Match[str]) -> str:
    whole, _, frac = match.group(1).partition(".")
    spoken = number_words(int(whole))
    if frac:
        spoken += " point " + " ".join(ONES[int(d)] for d in frac)
    return spoken + " per cent"


def _day_month(match: re.Match[str]) -> str:
    return f"the {ordinal_words(int(match.group(1)))} of {match.group(2)}"


def _citation(match: re.Match[str]) -> str:
    """Citations move to their own closing sentence so the answer itself comes first."""
    return f" That's on page {number_words(int(match.group(2)))} of your {match.group(1).lower()}."


def _identifier(match: re.Match[str]) -> str:
    """Identifiers are read digit by digit: 'meter 4471' is not a quantity."""
    digits = " ".join(ONES[int(d)] for d in match.group(2))
    return f"{match.group(1)} {digits}"


def expand_numbers(text: str) -> str:
    """Expand money, percentages, day-month dates and plain numbers to words."""
    text = _PHONE.sub(
        lambda m: ", ".join(
            " ".join(ONES[int(d)] for d in g) for g in m.group(0).split()
        ),
        text,
    )
    text = _IDENTIFIER.sub(_identifier, text)
    text = _MONEY.sub(_money, text)
    text = _PERCENT.sub(_percent, text)
    text = _DAY_MONTH.sub(_day_month, text)
    return _NUMBER.sub(_plain_number, text)


def _plain_number(match: re.Match[str]) -> str:
    """Quantities become words; codes (leading zero, or too long) become digits."""
    raw = match.group(0).replace(",", "")
    if raw.startswith("0") and len(raw) > 1 or int(raw) > 999_999:
        return " ".join(ONES[int(d)] for d in raw)
    return number_words(int(raw))


def speakable(text: str) -> str:
    """Rewrite answer text for a voice: citations, symbols and numbers become words."""
    text = _CITATION.sub(_citation, text)
    text = re.sub(r"[*_`#]", "", text)
    for pattern, long in ABBREVIATIONS:
        text = re.sub(pattern, long, text)
    text = expand_numbers(text)
    return re.sub(r"\s+", " ", text).strip()


_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
_CLAUSE_END = re.compile(r"(?<=[;:])\s+")


def sentences(text: str, min_chars: int = 20, max_words: int = 12) -> list[str]:
    """Split text into chunks for streaming TTS.

    TTS can start on the first chunk while the model is still writing the
    rest, so chunks end at sentence boundaries, long sentences are split
    again at semicolons and colons, and very short fragments are merged so
    the voice does not sound clipped.
    """
    pieces: list[str] = []
    for sentence in _SENTENCE_END.split(text):
        sentence = sentence.strip()
        if not sentence:
            continue
        if len(sentence.split()) > max_words:
            pieces.extend(p.strip() for p in _CLAUSE_END.split(sentence) if p.strip())
        else:
            pieces.append(sentence)
    merged: list[str] = []
    for piece in pieces:
        if merged and len(merged[-1]) < min_chars:
            merged[-1] = f"{merged[-1]} {piece}"
        else:
            merged.append(piece)
    return merged


def speech_ms(text: str, words_per_minute: int = WORDS_PER_MINUTE) -> int:
    """Estimate how long a voice takes to say text, in milliseconds."""
    words = len(re.findall(r"[A-Za-z0-9'-]+", text))
    return round(words * 60_000 / words_per_minute)
