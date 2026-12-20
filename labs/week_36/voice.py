"""Voice turn timing (blocking versus streaming) and barge-in handling.

Time to first audio is measured from the moment the caller stops speaking
to the moment they hear the assistant. Each stage's time comes from
``voice.toml`` with seeded jitter, so runs are reproducible.
"""

from __future__ import annotations

import random
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from labs.week_36.spoken import sentences, speakable, speech_ms

DEFAULT_PATH = Path(__file__).with_name("voice.toml")
Mode = Literal["blocking", "streaming"]


class Stages(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    endpoint_ms: int = Field(ge=0, le=3000)
    vad_hangover_ms: int = Field(ge=0, le=1000)
    stt_final_ms: int = Field(ge=0, le=3000)
    retrieval_ms: int = Field(ge=0, le=3000)
    llm_ttft_ms: int = Field(ge=0, le=10_000)
    llm_tokens_per_s: float = Field(gt=0, le=10_000)
    tts_first_audio_ms: int = Field(ge=0, le=5000)
    tts_realtime_factor: float = Field(gt=0, le=5)
    network_ms: int = Field(ge=0, le=2000)
    jitter: float = Field(ge=0, lt=1)


class Budget(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    p95_first_audio_ms: int = Field(gt=0)
    max_answer_words: int = Field(gt=0)


class BargeIn(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    min_speech_ms: int = Field(ge=0, le=2000)
    backchannels: tuple[str, ...]


class VoiceConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    stages: Stages
    budget: Budget
    barge_in: BargeIn


def load_config(path: Path = DEFAULT_PATH) -> VoiceConfig:
    return VoiceConfig.model_validate(tomllib.loads(path.read_text()))


def tokens_for(text: str) -> int:
    """Rough planning estimate: about 1.3 tokens per English word."""
    return max(1, round(len(text.split()) * 1.3))


@dataclass(frozen=True)
class TurnTiming:
    mode: Mode
    first_audio_ms: int
    parts: dict[str, int]


def turn_timing(
    answer: str, stages: Stages, mode: Mode, rng: random.Random
) -> TurnTiming:
    """Time from end of speech to first audio for one answer.

    Blocking waits for the whole answer, then synthesises all of it before
    playing. Streaming sends the first sentence to TTS as soon as the LLM has
    written it, and plays the first audio packet while the rest is generated.
    """

    def vary(ms: float) -> int:
        return round(ms * (1 + rng.uniform(-stages.jitter, stages.jitter)))

    spoken = speakable(answer)
    written = sentences(answer)
    first = written[0] if written else ""
    parts = {
        "vad_hangover": stages.vad_hangover_ms,
        "endpoint": vary(stages.endpoint_ms),
        "stt_final": vary(stages.stt_final_ms),
        "retrieval": vary(stages.retrieval_ms),
        "llm_first_token": vary(stages.llm_ttft_ms),
        "network": vary(stages.network_ms),
    }
    if mode == "blocking":
        parts["llm_rest"] = vary(1000 * tokens_for(answer) / stages.llm_tokens_per_s)
        parts["tts"] = vary(speech_ms(spoken) * stages.tts_realtime_factor)
    else:
        parts["llm_first_sentence"] = vary(
            1000 * tokens_for(first) / stages.llm_tokens_per_s
        )
        parts["tts"] = vary(stages.tts_first_audio_ms)
    return TurnTiming(mode, sum(parts.values()), parts)


def percentile(values: list[int], q: float) -> int:
    """Nearest-rank percentile (q in 0-100)."""
    if not values:
        raise ValueError("no values")
    ordered = sorted(values)
    rank = max(1, -(-len(ordered) * q // 100))
    return ordered[int(rank) - 1]


def latency_report(
    answers: list[str], config: VoiceConfig, repeats: int = 20, seed: int = 36
) -> dict[str, dict[str, int | bool]]:
    rng = random.Random(seed)
    out: dict[str, dict[str, int | bool]] = {}
    for mode in ("blocking", "streaming"):
        values = [
            turn_timing(a, config.stages, mode, rng).first_audio_ms
            for _ in range(repeats)
            for a in answers
        ]
        p95 = percentile(values, 95)
        out[mode] = {
            "p50_ms": percentile(values, 50),
            "p95_ms": p95,
            "within_budget": p95 <= config.budget.p95_first_audio_ms,
        }
    return out


@dataclass(frozen=True)
class CallerSound:
    """Something the microphone picked up while the assistant was talking."""

    start_ms: int  # from the start of assistant playback
    duration_ms: int
    transcript: str


@dataclass(frozen=True)
class BargeInResult:
    interrupted: bool
    stop_ms: int | None
    heard: str
    ignored: tuple[str, ...]


def barge_in(
    spoken_answer: str,
    sounds: list[CallerSound],
    policy: BargeIn,
    words_per_minute: int = 165,
) -> BargeInResult:
    """Decide whether the caller interrupted, and what they actually heard.

    Short sounds and backchannels ("mm-hm") do not stop playback. A real
    interruption stops TTS once ``min_speech_ms`` of speech is confirmed,
    and the conversation history keeps only the words already played, so
    the model does not believe it said things the caller never heard.
    """
    words = spoken_answer.split()
    ms_per_word = 60_000 / words_per_minute
    ignored: list[str] = []
    for sound in sorted(sounds, key=lambda s: s.start_ms):
        text = sound.transcript.lower().strip(" .!?")
        if sound.duration_ms < policy.min_speech_ms:
            ignored.append(f"too short: {sound.transcript or 'noise'}")
            continue
        if text in policy.backchannels:
            ignored.append(f"backchannel: {sound.transcript}")
            continue
        stop = sound.start_ms + policy.min_speech_ms
        played = min(len(words), int(stop // ms_per_word))
        return BargeInResult(True, stop, " ".join(words[:played]), tuple(ignored))
    return BargeInResult(False, None, spoken_answer, tuple(ignored))
