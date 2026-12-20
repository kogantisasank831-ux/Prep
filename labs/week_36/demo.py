"""CLI for the Week 36 voice document assistant lab.

python -m labs.week_36.demo ingest                      # pages, VLM routing, image tokens, conflicts
python -m labs.week_36.demo ask "When is my rent due?"  # text question, cited answer, spoken form
python -m labs.week_36.demo call                        # a simulated voice call, turn by turn
python -m labs.week_36.demo endpoint --out runs/w36     # VAD and endpointing sweep (writes WAVs)
python -m labs.week_36.demo vad --wav my_question.wav   # VAD and endpoint on your own 16 kHz mono WAV
python -m labs.week_36.demo latency                     # blocking versus streaming time to first audio
python -m labs.week_36.demo bargein                     # interruptions, coughs and backchannels
python -m labs.week_36.demo eval                        # four variants and the release gate
python -m labs.week_36.demo transcript --file t.json    # answer a real STT transcript (see live/)
python -m labs.week_36.demo smoke                       # everything, offline, for CI
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from labs.week_36.assistant import DocLine
from labs.week_36.audio import (
    UTTERANCES,
    frame_dbfs,
    read_wav,
    silence_endpoint,
    sweep,
    synthesise,
    vad,
    write_wav,
)
from labs.week_36.documents import CORPUS, TENANT, image_tokens, library
from labs.week_36.evaluate import answers_for_latency, evaluation
from labs.week_36.speech import align, load_transcript, transcript_from_text
from labs.week_36.spoken import speakable
from labs.week_36.voice import CallerSound, barge_in, latency_report, load_config


def ingest_payload() -> dict[str, object]:
    report = library(TENANT)
    every_page = sum(
        image_tokens(p.width_px, p.height_px)
        for d in CORPUS
        if d.owner == TENANT
        for p in d.pages
    )
    return {
        "chunks": len(report.chunks),
        "vlm_pages": [
            {"doc": d, "page": p, "reasons": list(r)} for d, p, r in report.vlm_pages
        ],
        "image_tokens_routed": report.image_tokens,
        "image_tokens_if_every_page": every_page,
        "ocr_vlm_conflicts": [
            {"doc": d, "page": p, "kept": "ocr", "vlm_said": v}
            for d, p, _, v in report.conflicts
        ],
        "other_tenants_chunks_visible": sum(
            c.doc_id == "other-tenancy" for c in report.chunks
        ),
    }


def ask_payload(question: str) -> dict[str, object]:
    result = DocLine(TENANT).ask_text(question)
    return {
        "answer": result.text,
        "citation": result.citation,
        "abstained": result.abstained,
        "bm25": round(result.score, 2),
        "coverage": round(result.coverage, 2),
        "spoken": speakable(result.text),
    }


CALL = (
    ("How much do I owe for water?", frozenset[str]()),
    ("How much do I owe for quarter?", frozenset({"quarter"})),
    ("What was my electricity meter reading?", frozenset[str]()),
    ("Can I sublet my flat?", frozenset[str]()),
)


def call_payload() -> list[dict[str, object]]:
    bot = DocLine(TENANT)
    turns: list[dict[str, object]] = []
    for heard, low in CALL:
        reply = bot.turn(transcript_from_text(heard, low))
        turns.append(
            {"caller": heard, "action": reply.action, "tts_chunks": list(reply.spoken)}
        )
    return turns


def endpoint_payload(out: Path | None) -> dict[str, object]:
    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        for utterance in UTTERANCES:
            write_wav(out / f"{utterance.name}.wav", synthesise(utterance.segments))
    return {"sweep": sweep(), "wav_folder": None if out is None else str(out)}


def vad_payload(wav: Path) -> dict[str, object]:
    flags = vad(frame_dbfs(read_wav(wav)))
    return {
        "frames": len(flags),
        "speech_frames": sum(flags),
        "endpoint_ms_at_500ms_silence": silence_endpoint(flags, 500),
    }


def latency_payload() -> dict[str, object]:
    config = load_config()
    report: dict[str, object] = {"budget_p95_ms": config.budget.p95_first_audio_ms}
    report.update(latency_report(answers_for_latency(), config))
    return report


def bargein_payload() -> dict[str, object]:
    config = load_config()
    spoken = speakable(DocLine(TENANT).ask_text("What is my monthly rent?").text)
    sounds = [
        CallerSound(800, 120, ""),
        CallerSound(1500, 400, "mm-hm"),
        CallerSound(3000, 900, "no, the water bill"),
    ]
    result = barge_in(spoken, sounds, config.barge_in)
    return {
        "assistant_said_in_full": spoken,
        "interrupted": result.interrupted,
        "stopped_at_ms": result.stop_ms,
        "history_keeps": result.heard,
        "ignored": list(result.ignored),
    }


def transcript_payload(path: Path) -> dict[str, object]:
    transcript = load_transcript(path)
    reply = DocLine(TENANT).turn(transcript)
    return {
        "heard": transcript.text,
        "action": reply.action,
        "answer": reply.text,
        "tts_chunks": list(reply.spoken),
    }


def smoke() -> dict[str, object]:
    ingest = ingest_payload()
    conflicts = ingest["ocr_vlm_conflicts"]
    assert isinstance(conflicts, list)
    if ingest["other_tenants_chunks_visible"] != 0 or len(conflicts) != 1:
        raise SystemExit(
            "smoke: ingestion must isolate tenants and catch the VLM misread"
        )
    if not ask_payload("What is the wifi password?")["abstained"]:
        raise SystemExit("smoke: an unanswerable question must abstain")
    if align("How much do I owe for water?", "how much do i owe for water").errors:
        raise SystemExit("smoke: WER normalisation should ignore case and punctuation")
    with tempfile.TemporaryDirectory() as folder:
        endpoint = endpoint_payload(Path(folder))
        written = len(list(Path(folder).glob("*.wav")))
        own = vad_payload(Path(folder) / "short-question.wav")
    sweep_result = endpoint["sweep"]
    assert isinstance(sweep_result, dict)
    if written != len(UTTERANCES) or not own["endpoint_ms_at_500ms_silence"]:
        raise SystemExit("smoke: WAV round trip failed")
    if (
        not sweep_result["smart-300-1200"]["cut_offs"]
        < sweep_result["silence-500"]["cut_offs"]
    ):
        raise SystemExit(
            "smoke: smart endpointing should cut off fewer callers than 500 ms silence"
        )
    report = evaluation(load_config())
    variants = report["variants"]
    assert isinstance(variants, dict)
    if (
        not variants["docline"]["gate"]["passed"]
        or variants["layout-vlm-unchecked"]["gate"]["passed"]
    ):
        raise SystemExit(
            "smoke: the gate should pass docline and block the unchecked VLM variant"
        )
    bargein = bargein_payload()
    if not bargein["interrupted"] or len(bargein["ignored"]) != 2:  # type: ignore[arg-type]
        raise SystemExit(
            "smoke: barge-in should ignore a cough and a backchannel, then stop"
        )
    return {
        "ingest": ingest,
        "endpoint": sweep_result,
        "latency": report["latency"],
        "accuracy": {name: v["accuracy"] for name, v in variants.items()},
        "bargein_history": bargein["history_keeps"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "command",
        choices=(
            "ingest",
            "ask",
            "call",
            "endpoint",
            "vad",
            "latency",
            "bargein",
            "eval",
            "transcript",
            "smoke",
        ),
        nargs="?",
        default="smoke",
    )
    parser.add_argument("question", nargs="?", default="When is my rent due?")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--wav", type=Path, default=None)
    parser.add_argument("--file", type=Path, default=None)
    args = parser.parse_args(argv)
    status = 0
    payload: object
    if args.command == "ingest":
        payload = ingest_payload()
    elif args.command == "ask":
        payload = ask_payload(args.question)
    elif args.command == "call":
        payload = call_payload()
    elif args.command == "endpoint":
        payload = endpoint_payload(args.out)
    elif args.command == "vad":
        if args.wav is None:
            parser.error("vad needs --wav")
        payload = vad_payload(args.wav)
    elif args.command == "latency":
        payload = latency_payload()
    elif args.command == "bargein":
        payload = bargein_payload()
    elif args.command == "eval":
        payload = evaluation(load_config())
        variants = payload["variants"]
        assert isinstance(variants, dict)
        status = 0 if variants["docline"]["gate"]["passed"] else 1
    elif args.command == "transcript":
        if args.file is None:
            parser.error("transcript needs --file")
        payload = transcript_payload(args.file)
    else:
        payload = smoke()
    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
