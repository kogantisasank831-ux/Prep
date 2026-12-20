"""DocLine: the voice assistant that answers questions about a caller's uploaded documents.

One turn: transcript -> confirmation check -> retrieval over this caller's
chunks -> cited answer -> speakable text split into sentences for TTS.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from labs.week_36.documents import IngestOptions, IngestReport, library
from labs.week_36.retrieval import Answer, Index, answer
from labs.week_36.speech import Transcript, confirmation
from labs.week_36.spoken import sentences, speakable

Action = Literal["answer", "not_found", "confirm"]


@dataclass(frozen=True)
class Reply:
    action: Action
    text: str
    spoken: tuple[str, ...]
    citation: tuple[str, int] | None


class DocLine:
    def __init__(
        self,
        owner: str,
        options: IngestOptions = IngestOptions(),
        confirm_floor: float | None = 0.6,
    ) -> None:
        self.owner = owner
        self.report: IngestReport = library(owner, options)
        self.index = Index(self.report.chunks)
        self.confirm_floor = confirm_floor

    def ask_text(self, question: str) -> Answer:
        return answer(self.index, question)

    def turn(self, transcript: Transcript) -> Reply:
        if self.confirm_floor is not None:
            check = confirmation(transcript, self.confirm_floor)
            if check.needed:
                return Reply(
                    "confirm", check.prompt, tuple(sentences(check.prompt)), None
                )
        result = self.ask_text(transcript.text)
        spoken = tuple(sentences(speakable(result.text)))
        action: Action = "not_found" if result.abstained else "answer"
        return Reply(action, result.text, spoken, result.citation)
