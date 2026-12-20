"""Speak an answer with Piper, one chunk at a time, and time the first audio.

python -m piper_tts.download_voices en_US-lessac-medium --download-dir voices
python -m labs.week_36.live.speak "When is my rent due?" --voice voices/en_US-lessac-medium.onnx --out answer.wav

The answer comes from the offline assistant; the text is made speakable and
split into the same chunks a streaming pipeline would send to TTS.
"""

from __future__ import annotations

import argparse
import json
import time
import wave
from pathlib import Path

from piper_tts import PiperVoice

from labs.week_36.assistant import DocLine
from labs.week_36.documents import TENANT
from labs.week_36.spoken import sentences, speakable


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("question")
    parser.add_argument("--voice", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    answer = DocLine(TENANT).ask_text(args.question).text
    chunks = sentences(speakable(answer))
    voice = PiperVoice.load(args.voice)
    started = time.perf_counter()
    first_audio_ms: float | None = None
    with wave.open(str(args.out), "wb") as out:
        configured = False
        for text in chunks:
            for audio in voice.synthesize(text):
                if not configured:
                    out.setframerate(audio.sample_rate)
                    out.setsampwidth(audio.sample_width)
                    out.setnchannels(audio.sample_channels)
                    configured = True
                if first_audio_ms is None:
                    first_audio_ms = (time.perf_counter() - started) * 1000
                out.writeframes(audio.audio_int16_bytes)
    total_ms = (time.perf_counter() - started) * 1000
    print(
        json.dumps(
            {
                "answer": answer,
                "chunks": chunks,
                "first_audio_ms": round(first_audio_ms or 0.0),
                "all_audio_ms": round(total_ms),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
