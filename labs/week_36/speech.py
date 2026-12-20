"""Speech-to-text outputs: validated transcripts, WER and a confirmation policy.

The lab does not run a speech model in CI. Transcripts arrive in the shape
most STT engines return: words with start and end times and a confidence.
``live/transcribe.py`` writes the same shape from a real engine.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

from labs.week_36.retrieval import STOPWORDS
from labs.week_36.spoken import expand_numbers


class Word(BaseModel):
    """One recognised word. Engines disagree on scales, so ours is 0-1."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    text: str = Field(min_length=1, max_length=64)
    start_ms: int = Field(ge=0)
    end_ms: int = Field(ge=0)
    confidence: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def ordered(self) -> Word:
        if self.end_ms < self.start_ms:
            raise ValueError("word ends before it starts")
        return self


class Transcript(BaseModel):
    """A final transcript for one user turn: untrusted input from an engine."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    words: tuple[Word, ...] = Field(max_length=400)
    language: str = Field(default="en", pattern=r"^[a-z]{2}(-[A-Z]{2})?$")

    @model_validator(mode="after")
    def monotonic(self) -> Transcript:
        for before, after in zip(self.words, self.words[1:], strict=False):
            if after.start_ms < before.start_ms:
                raise ValueError("words are out of time order")
        return self

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)


def load_transcript(path: Path) -> Transcript:
    return Transcript.model_validate(json.loads(path.read_text()))


def transcript_from_text(
    text: str, low: frozenset[str] = frozenset(), ms_per_word: int = 320
) -> Transcript:
    """Build a fixture transcript; words listed in ``low`` get confidence 0.42."""
    words = []
    for i, token in enumerate(text.split()):
        bare = token.strip("?,.!").lower()
        words.append(
            Word(
                text=token,
                start_ms=i * ms_per_word,
                end_ms=i * ms_per_word + ms_per_word - 40,
                confidence=0.42 if bare in low else 0.95,
            )
        )
    return Transcript(words=tuple(words))


def normalise(text: str) -> list[str]:
    """WER normalisation: numbers to words, lower case, no punctuation.

    Without this, "£38.20" against "thirty-eight pounds twenty" counts as
    errors that no listener would hear. Apply the same function to both
    sides, and report which normaliser you used next to every WER.
    """
    text = expand_numbers(text).lower().replace("-", " ")
    text = re.sub(r"[^a-z0-9' ]+", " ", text)
    return [w for w in text.split() if w]


@dataclass(frozen=True)
class Alignment:
    substitutions: int
    deletions: int
    insertions: int
    reference_words: int

    @property
    def errors(self) -> int:
        return self.substitutions + self.deletions + self.insertions

    @property
    def wer(self) -> float:
        if self.reference_words == 0:
            return 0.0 if self.errors == 0 else float(self.errors)
        return self.errors / self.reference_words


def align(reference: str, hypothesis: str) -> Alignment:
    """Levenshtein alignment over normalised words, counting S, D and I."""
    ref, hyp = normalise(reference), normalise(hypothesis)
    # cost, substitutions, deletions, insertions
    rows: list[list[tuple[int, int, int, int]]] = [
        [(j, 0, 0, j) for j in range(len(hyp) + 1)]
    ]
    for i in range(1, len(ref) + 1):
        row = [(i, 0, i, 0)]
        for j in range(1, len(hyp) + 1):
            diag = rows[i - 1][j - 1]
            if ref[i - 1] == hyp[j - 1]:
                best = diag
            else:
                up, left = rows[i - 1][j], row[j - 1]
                best = min(
                    (diag[0] + 1, diag[1] + 1, diag[2], diag[3]),
                    (up[0] + 1, up[1], up[2] + 1, up[3]),
                    (left[0] + 1, left[1], left[2], left[3] + 1),
                )
            row.append(best)
        rows.append(row)
    _, s, d, n_ins = rows[-1][-1]
    return Alignment(s, d, n_ins, len(ref))


def corpus_wer(pairs: list[tuple[str, str]]) -> float:
    """Total errors over total reference words: not the mean of per-turn WERs."""
    alignments = [align(r, h) for r, h in pairs]
    words = sum(a.reference_words for a in alignments)
    return sum(a.errors for a in alignments) / words if words else 0.0


@dataclass(frozen=True)
class Confirmation:
    needed: bool
    words: tuple[str, ...]
    prompt: str


def confirmation(transcript: Transcript, floor: float = 0.6) -> Confirmation:
    """Ask the caller to repeat when a content word was recognised with low confidence.

    Low-confidence function words ("the", "is") rarely change the answer, so
    asking about them only slows the call down.
    """
    unsure = tuple(
        w.text.strip("?,.!")
        for w in transcript.words
        if w.confidence < floor and w.text.strip("?,.!").lower() not in STOPWORDS
    )
    if not unsure:
        return Confirmation(False, (), "")
    quoted = ", ".join(f"'{w}'" for w in unsure)
    return Confirmation(
        True, unsure, f"Sorry, I didn't catch {quoted}. Could you say that again?"
    )
