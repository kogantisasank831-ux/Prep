"""Transcribe a WAV with faster-whisper and write the lab's transcript JSON.

python -m labs.week_36.live.transcribe question.wav --out question.json
python -m labs.week_36.demo transcript --file question.json

Word probabilities from Whisper are not calibrated confidences. Before you
trust the lab's 0.6 confirmation floor, compare probabilities with real
errors on your own recordings and move the floor.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from faster_whisper import WhisperModel

from labs.week_36.speech import Transcript, Word


def transcribe(path: Path, model_name: str, device: str) -> tuple[Transcript, float]:
    model = WhisperModel(
        model_name, device=device, compute_type="int8" if device == "cpu" else "float16"
    )
    started = time.perf_counter()
    segments, info = model.transcribe(
        str(path),
        language="en",
        beam_size=1,
        word_timestamps=True,
        vad_filter=True,
        condition_on_previous_text=False,
    )
    words = [
        Word(
            text=w.word.strip(),
            start_ms=round(w.start * 1000),
            end_ms=round(w.end * 1000),
            confidence=max(0.0, min(1.0, w.probability)),
        )
        for segment in segments  # the generator does the work; time it fully
        for w in (segment.words or [])
        if w.word.strip()
    ]
    elapsed = time.perf_counter() - started
    return Transcript(words=tuple(words), language=info.language), elapsed


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("wav", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default="small.en")
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()
    transcript, seconds = transcribe(args.wav, args.model, args.device)
    args.out.write_text(transcript.model_dump_json(indent=2))
    print(
        json.dumps(
            {
                "text": transcript.text,
                "words": len(transcript.words),
                "seconds": round(seconds, 2),
            }
        )
    )


if __name__ == "__main__":
    main()
