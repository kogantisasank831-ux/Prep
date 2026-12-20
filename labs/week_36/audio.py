"""Synthetic 16 kHz audio, an energy VAD, and silence versus smart endpointing.

The "speech" here is seeded noise shaped into syllable-like bursts. It is
not intelligible, but it has the property that matters for turn-taking:
loud stretches separated by short gaps inside words and longer pauses
between phrases. A real deployment uses a trained VAD (for example Silero)
on the same 20-30 ms frames; the endpointing logic around it is the same.
"""

from __future__ import annotations

import math
import random
import struct
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

RATE = 16_000
FRAME_MS = 20
FRAME = RATE * FRAME_MS // 1000

Segment = tuple[Literal["speech", "pause"], int]


@dataclass(frozen=True)
class Utterance:
    """One caller turn: speech and pauses, and what STT has heard at each pause."""

    name: str
    segments: tuple[Segment, ...]
    partials: tuple[str, ...]  # partial transcript at the end of each speech segment

    @property
    def speech_end_ms(self) -> int:
        """When the caller actually finishes (end of the last speech segment)."""
        total, end = 0, 0
        for kind, ms in self.segments:
            total += ms
            if kind == "speech":
                end = total
        return end

    @property
    def pauses(self) -> list[tuple[int, int]]:
        """Mid-turn pauses as (start_ms, length_ms), excluding trailing silence."""
        out: list[tuple[int, int]] = []
        t = 0
        for i, (kind, ms) in enumerate(self.segments):
            if kind == "pause" and i < len(self.segments) - 1:
                out.append((t, ms))
            t += ms
        return out


UTTERANCES: tuple[Utterance, ...] = (
    Utterance(
        "short-question", (("speech", 1400), ("pause", 1600)), ("what's my rent",)
    ),
    Utterance(
        "reads-a-number",
        (("speech", 1100), ("pause", 700), ("speech", 1300), ("pause", 1600)),
        ("my account number is", "seven seven one two oh four five eight"),
    ),
    Utterance(
        "hesitates",
        (("speech", 800), ("pause", 450), ("speech", 1200), ("pause", 1600)),
        ("when is the um", "gas bill due"),
    ),
    Utterance(
        "thinks-aloud",
        (("speech", 900), ("pause", 900), ("speech", 1000), ("pause", 1600)),
        ("I want to ask about the", "boiler quote"),
    ),
    Utterance("one-word", (("speech", 350), ("pause", 1600)), ("yes",)),
    Utterance(
        "two-sentences",
        (("speech", 1200), ("pause", 600), ("speech", 1100), ("pause", 1600)),
        ("I got a bill today.", "how much is the water"),
    ),
)


def synthesise(segments: tuple[Segment, ...], seed: int = 36) -> list[int]:
    """Make 16-bit PCM samples: noisy syllable bursts for speech, a noise floor for pauses."""
    rng = random.Random(seed)
    samples: list[int] = []
    for kind, ms in segments:
        n = RATE * ms // 1000
        for i in range(n):
            if kind == "speech":
                # ~5 syllables a second; the envelope dips between them.
                envelope = 0.35 + 0.65 * abs(math.sin(math.pi * 5 * i / RATE))
                value = rng.gauss(0, 6000 * envelope)
            else:
                value = rng.gauss(0, 60)
            samples.append(max(-32768, min(32767, round(value))))
    return samples


def write_wav(path: Path, samples: list[int]) -> None:
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def read_wav(path: Path) -> list[int]:
    with wave.open(str(path), "rb") as src:
        if (
            src.getnchannels() != 1
            or src.getsampwidth() != 2
            or src.getframerate() != RATE
        ):
            raise ValueError("expected 16 kHz mono 16-bit PCM")
        raw = src.readframes(src.getnframes())
    return list(struct.unpack(f"<{len(raw) // 2}h", raw))


def frame_dbfs(samples: list[int]) -> list[float]:
    """RMS level of each 20 ms frame in dBFS (0 is full scale)."""
    levels: list[float] = []
    for start in range(0, len(samples) - FRAME + 1, FRAME):
        frame = samples[start : start + FRAME]
        rms = math.sqrt(sum(s * s for s in frame) / FRAME)
        levels.append(20 * math.log10(max(rms, 1.0) / 32768))
    return levels


def vad(
    levels: list[float],
    threshold_db: float = -40.0,
    min_speech_frames: int = 3,
    hangover_frames: int = 4,
) -> list[bool]:
    """Energy VAD with onset debouncing and a short hangover.

    A frame counts as speech after ``min_speech_frames`` loud frames in a row
    (so a click does not start a turn) and stays speech for
    ``hangover_frames`` quiet frames (so the gap between syllables does not
    end it).
    """
    flags: list[bool] = []
    run, hang, speaking = 0, 0, False
    for level in levels:
        loud = level > threshold_db
        run = run + 1 if loud else 0
        if run >= min_speech_frames:
            speaking, hang = True, hangover_frames
        elif speaking and not loud:
            hang -= 1
            if hang < 0:
                speaking = False
        flags.append(speaking)
    return flags


def silence_endpoint(flags: list[bool], silence_ms: int) -> int | None:
    """Time (ms) at which a fixed silence timeout declares the turn over."""
    needed = silence_ms // FRAME_MS
    heard, quiet = False, 0
    for i, speaking in enumerate(flags):
        if speaking:
            heard, quiet = True, 0
        elif heard:
            quiet += 1
            if quiet >= needed:
                return (i + 1) * FRAME_MS
    return None


INCOMPLETE_ENDINGS = frozenset(
    "a an the and or but to of for is are my your um uh er about with on in at from".split()
)


def turn_looks_complete(partial: str) -> bool:
    """A cheap stand-in for a semantic turn detector.

    Production systems use a small model over the transcript (and sometimes
    prosody). This rule only checks whether the words so far end like an
    unfinished phrase.
    """
    words = partial.lower().strip(" .?!").split()
    return bool(words) and words[-1] not in INCOMPLETE_ENDINGS


def smart_endpoint(
    utterance: Utterance, flags: list[bool], short_ms: int = 300, long_ms: int = 1200
) -> int | None:
    """Wait ``short_ms`` after a complete-sounding phrase, ``long_ms`` after an unfinished one."""
    segment, quiet, previous = -1, 0, False
    for i, speaking in enumerate(flags):
        if speaking and not previous:
            segment += 1
        previous = speaking
        if speaking:
            quiet = 0
            continue
        if segment < 0:
            continue
        quiet += 1
        partial = utterance.partials[min(segment, len(utterance.partials) - 1)]
        wait = short_ms if turn_looks_complete(partial) else long_ms
        if quiet * FRAME_MS >= wait:
            return (i + 1) * FRAME_MS
    return None


@dataclass(frozen=True)
class EndpointResult:
    utterance: str
    endpoint_ms: int | None
    cut_off: bool
    added_ms: int


def judge(utterance: Utterance, endpoint_ms: int | None) -> EndpointResult:
    """Cut off if the turn ended before the caller finished; otherwise the wait added."""
    if endpoint_ms is None:
        return EndpointResult(utterance.name, None, False, 0)
    end = utterance.speech_end_ms
    cut = endpoint_ms < end
    return EndpointResult(
        utterance.name, endpoint_ms, cut, 0 if cut else endpoint_ms - end
    )


def sweep(
    silences: tuple[int, ...] = (200, 300, 500, 700, 900, 1200),
) -> dict[str, dict[str, float]]:
    """Compare fixed silence timeouts with the smart endpoint on every utterance."""
    flags = {u.name: vad(frame_dbfs(synthesise(u.segments))) for u in UTTERANCES}
    out: dict[str, dict[str, float]] = {}

    def summarise(results: list[EndpointResult]) -> dict[str, float]:
        kept = [r.added_ms for r in results if not r.cut_off]
        return {
            "cut_offs": float(sum(r.cut_off for r in results)),
            "mean_added_ms": round(sum(kept) / len(kept), 1) if kept else 0.0,
        }

    for silence in silences:
        out[f"silence-{silence}"] = summarise(
            [judge(u, silence_endpoint(flags[u.name], silence)) for u in UTTERANCES]
        )
    out["smart-300-1200"] = summarise(
        [judge(u, smart_endpoint(u, flags[u.name])) for u in UTTERANCES]
    )
    return out
