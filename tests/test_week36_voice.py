"""Week 36 lab contracts: documents, retrieval, speech, endpointing, latency, barge-in, gate."""

from __future__ import annotations

import json
import random
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from labs.week_36.assistant import DocLine
from labs.week_36.audio import (
    UTTERANCES,
    frame_dbfs,
    judge,
    read_wav,
    silence_endpoint,
    smart_endpoint,
    sweep,
    synthesise,
    turn_looks_complete,
    vad,
    write_wav,
)
from labs.week_36.documents import (
    CORPUS,
    TENANT,
    Block,
    IngestOptions,
    image_tokens,
    ingest,
    library,
    reading_order,
    reconcile,
    route_page,
    table_rows,
)
from labs.week_36.evaluate import CASES, VARIANTS, Result, evaluation, gate, run
from labs.week_36.retrieval import NOT_FOUND, Index, answer, terms
from labs.week_36.speech import (
    Transcript,
    align,
    confirmation,
    corpus_wer,
    normalise,
    transcript_from_text,
)
from labs.week_36.spoken import (
    number_words,
    ordinal_words,
    sentences,
    speakable,
    speech_ms,
)
from labs.week_36.voice import (
    BargeIn,
    CallerSound,
    barge_in,
    latency_report,
    load_config,
    percentile,
    turn_timing,
)

ROOT = Path(__file__).resolve().parents[1]
DOC = {d.doc_id: d for d in CORPUS}


# --- spoken text -----------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "words"),
    [
        (0, "zero"),
        (15, "fifteen"),
        (50, "fifty"),
        (99, "ninety-nine"),
        (101, "one hundred and one"),
        (1240, "one thousand two hundred and forty"),
        (1001, "one thousand and one"),
        (205_000, "two hundred and five thousand"),
    ],
)
def test_number_words(value: int, words: str) -> None:
    assert number_words(value) == words


def test_number_words_range() -> None:
    with pytest.raises(ValueError):
        number_words(1_000_000)
    with pytest.raises(ValueError):
        number_words(-1)


@pytest.mark.parametrize(
    ("value", "words"),
    [
        (1, "first"),
        (2, "second"),
        (3, "third"),
        (12, "twelfth"),
        (14, "fourteenth"),
        (20, "twentieth"),
        (21, "twenty-first"),
        (28, "twenty-eighth"),
    ],
)
def test_ordinals(value: int, words: str) -> None:
    assert ordinal_words(value) == words


def test_speakable_reads_money_dates_codes_and_citations() -> None:
    text = speakable(
        "Water: £38.20, due 21 March. Call 0300 555 0142. Account number: 77120458. [Energy and water bill, page 1]"
    )
    assert "thirty-eight pounds twenty" in text
    assert "the twenty-first of March" in text
    assert "zero three zero zero, five five five, zero one four two" in text
    assert "seven seven one two zero four five eight" in text
    assert text.endswith("That's on page one of your energy and water bill.")
    assert "£" not in text and "[" not in text


def test_speakable_percent_and_abbreviations() -> None:
    assert (
        speakable("Up 3.5% to approx. 1,532 kWh")
        == "Up three point five per cent to approximately one thousand five hundred and thirty-two kilowatt hours"
    )
    assert speakable("No. That is fine.").startswith("No. That")


def test_sentences_split_long_clauses_and_merge_fragments() -> None:
    chunks = sentences(
        "Yes. Your water charge is due soon. That's on page one of your bill."
    )
    assert chunks[0] == "Yes. Your water charge is due soon."
    long = "Water charge: period the first of January to the twenty-eighth of February; amount thirty-eight pounds twenty; due soon."
    assert len(sentences(long)) == 3
    assert speech_ms("one two three four five six seven eight nine ten eleven") == 4000


# --- documents ---------------------------------------------------------------


def test_naive_order_interleaves_columns_and_layout_order_does_not() -> None:
    page = DOC["tenancy"].pages[0]
    naive = [b.text for b in reading_order(page.blocks, layout=False)]
    layout = [b.text for b in reading_order(page.blocks, layout=True)]
    rent = naive.index("Rent. The monthly rent is £1,240,")
    assert naive[rent + 1].startswith("Pets.")
    rent = layout.index("Rent. The monthly rent is £1,240,")
    assert layout[rent + 1].startswith("payable on the first day")
    assert layout[0].startswith("Tollgate")


def test_table_rows_carry_their_headers() -> None:
    rows = table_rows("Charge | Amount | Due\nWater | £38.20 | 21 March")
    assert rows == ["Water charge: amount £38.20; due 21 March."]


def test_route_page_sends_figures_and_bad_scans_to_the_vlm() -> None:
    assert route_page(DOC["tenancy"].pages[0]) == ()
    assert route_page(DOC["bill"].pages[0]) == ("figure",)
    assert route_page(DOC["quote"].pages[0]) == ("low_ocr_confidence",)


def test_image_tokens_tiles_and_downscales() -> None:
    assert image_tokens(512, 512) == 64 + 256
    assert image_tokens(1240, 1754) == 64 + 3 * 4 * 256
    assert image_tokens(4096, 2048) == image_tokens(2048, 1024)
    with pytest.raises(ValueError):
        image_tokens(0, 100)


def test_reconcile_keeps_confident_ocr_numbers() -> None:
    confident = Block("kv", (0, 0, 1, 1), "Total £38.20", 0.97, vlm_text="Total £36.20")
    assert reconcile(confident) == ("Total £38.20", "Total £36.20")
    shaky = Block("kv", (0, 0, 1, 1), "Tota1 £3B.20", 0.5, vlm_text="Total £38.20")
    assert reconcile(shaky) == ("Total £38.20", None)
    words_only = Block("text", (0, 0, 1, 1), "HoIlin", 0.97, vlm_text="Hollin")
    assert reconcile(words_only) == ("Hollin", None)


def test_ingest_routes_only_needed_pages_and_records_conflict() -> None:
    report = library(TENANT)
    assert [(d, p) for d, p, _ in report.vlm_pages] == [("bill", 1), ("quote", 1)]
    assert report.image_tokens == 2 * image_tokens(1240, 1754)
    assert len(report.conflicts) == 1 and "£36.20" in report.conflicts[0][3]
    assert any("1,532 kWh" in c.text and c.source == "vlm" for c in report.chunks)
    unchecked = ingest(DOC["bill"], IngestOptions(reconcile=False))
    assert any("£36.20" in c.text for c in unchecked.chunks)


def test_ocr_only_drops_the_figure() -> None:
    report = ingest(DOC["bill"], IngestOptions(use_vlm=False))
    assert report.image_tokens == 0
    assert not any(c.kind == "figure" for c in report.chunks)


def test_library_isolates_callers() -> None:
    mine = library(TENANT)
    assert {c.doc_id for c in mine.chunks} == {"tenancy", "bill", "quote"}
    theirs = library("tenant-9a")
    assert {c.doc_id for c in theirs.chunks} == {"other-tenancy"}
    reply = DocLine("tenant-9a").ask_text("What is my monthly rent?")
    # One chunk gives BM25 almost no IDF, so this caller gets "not found":
    # absolute score floors do not transfer between corpora of different sizes.
    assert reply.abstained and "£1,240" not in reply.text


# --- retrieval and answers --------------------------------------------------


def test_terms_stem_and_map_synonyms() -> None:
    assert terms("How much do I owe for the dogs?") == ["due", "dog"]
    assert terms("Payment pays") == ["pay", "pay"]


def test_answer_cites_and_abstains() -> None:
    index = Index(library(TENANT).chunks)
    rent = answer(index, "When is my rent due?")
    assert not rent.abstained and "first day" in rent.text
    assert rent.citation == ("tenancy", 1) and rent.text.endswith(
        "[Tenancy agreement, page 1]"
    )
    near_miss = answer(index, "When is the gas safety check?")
    assert near_miss.abstained and near_miss.text == NOT_FOUND
    assert near_miss.score > 1.5  # BM25 alone would have answered
    assert answer(index, "What is the wifi password?").abstained


def test_amount_questions_prefer_the_sentence_with_money() -> None:
    index = Index(library(TENANT).chunks)
    assert "£2,180" in answer(index, "How much is the boiler quote?").text


# --- speech -------------------------------------------------------------------


def test_wer_counts_substitutions_deletions_insertions() -> None:
    result = align("when is the gas due", "when is a glass due today")
    assert (result.substitutions, result.deletions, result.insertions) == (2, 0, 1)
    assert result.wer == pytest.approx(3 / 5)
    assert align("", "").wer == 0.0
    assert align("a b c", "").deletions == 3


def test_wer_normalises_numbers_case_and_punctuation() -> None:
    assert normalise("It's £38.20!") == ["it's", "thirty", "eight", "pounds", "twenty"]
    assert align("You owe £38.20.", "you owe thirty-eight pounds twenty").errors == 0


def test_corpus_wer_weights_by_words() -> None:
    pairs = [("a", "b"), ("a b c d e f g h i j", "a b c d e f g h i j")]
    assert corpus_wer(pairs) == pytest.approx(1 / 11)


def test_transcript_validation_rejects_bad_engine_output() -> None:
    good = {
        "words": [{"text": "rent", "start_ms": 0, "end_ms": 300, "confidence": 0.9}]
    }
    assert Transcript.model_validate(good).text == "rent"
    with pytest.raises(ValidationError):
        Transcript.model_validate(
            {
                "words": [
                    {"text": "rent", "start_ms": 300, "end_ms": 100, "confidence": 0.9}
                ]
            }
        )
    with pytest.raises(ValidationError):
        Transcript.model_validate(
            {
                "words": [
                    {"text": "rent", "start_ms": 0, "end_ms": 100, "confidence": 1.4}
                ]
            }
        )
    with pytest.raises(ValidationError):
        Transcript.model_validate({"words": [], "extra": 1})
    out_of_order = [
        {"text": "a", "start_ms": 500, "end_ms": 600, "confidence": 0.9},
        {"text": "b", "start_ms": 100, "end_ms": 200, "confidence": 0.9},
    ]
    with pytest.raises(ValidationError):
        Transcript.model_validate({"words": out_of_order})


def test_confirmation_ignores_unsure_function_words() -> None:
    unsure_content = confirmation(
        transcript_from_text("When is the glass due?", frozenset({"glass"}))
    )
    assert unsure_content.needed and unsure_content.words == ("glass",)
    assert "glass" in unsure_content.prompt
    unsure_stopword = confirmation(
        transcript_from_text("When is the gas due?", frozenset({"the"}))
    )
    assert not unsure_stopword.needed


# --- audio, VAD, endpointing -----------------------------------------------


def test_wav_round_trip(tmp_path: Path) -> None:
    samples = synthesise((("speech", 200), ("pause", 100)))
    write_wav(tmp_path / "a.wav", samples)
    assert read_wav(tmp_path / "a.wav") == samples
    assert len(samples) == 16_000 * 300 // 1000


def test_vad_debounces_clicks_and_bridges_syllables() -> None:
    click = [-20.0, -90.0, -90.0, -90.0, -90.0]
    assert not any(vad(click))
    speech = [-20.0] * 5 + [-90.0] * 2 + [-20.0] * 5 + [-90.0] * 10
    flags = vad(speech)
    assert flags[2] and flags[6] and flags[8]
    assert not flags[-1]


def test_silence_endpoint_timing() -> None:
    utterance = UTTERANCES[0]
    flags = vad(frame_dbfs(synthesise(utterance.segments)))
    end = silence_endpoint(flags, 500)
    assert end is not None
    assert utterance.speech_end_ms + 500 <= end <= utterance.speech_end_ms + 700


def test_turn_completion_rule() -> None:
    assert not turn_looks_complete("my account number is")
    assert not turn_looks_complete("when is the um")
    assert turn_looks_complete("gas bill due")
    assert not turn_looks_complete("")


def test_smart_endpoint_waits_through_unfinished_phrases() -> None:
    reads = next(u for u in UTTERANCES if u.name == "reads-a-number")
    flags = vad(frame_dbfs(synthesise(reads.segments)))
    assert judge(reads, silence_endpoint(flags, 500)).cut_off
    assert not judge(reads, smart_endpoint(reads, flags)).cut_off


def test_sweep_shows_the_trade_off_and_the_known_failure() -> None:
    result = sweep()
    assert result["silence-200"]["cut_offs"] > result["silence-900"]["cut_offs"] == 0
    assert (
        result["silence-200"]["mean_added_ms"] < result["silence-1200"]["mean_added_ms"]
    )
    smart = result["smart-300-1200"]
    assert smart["cut_offs"] == 1  # "I got a bill today." sounds complete
    assert smart["mean_added_ms"] < result["silence-900"]["mean_added_ms"]


# --- voice timing and barge-in ----------------------------------------------


def test_config_is_validated(tmp_path: Path) -> None:
    config = load_config()
    assert config.budget.p95_first_audio_ms == 1500
    bad = (
        (ROOT / "labs/week_36/voice.toml")
        .read_text()
        .replace("jitter = 0.25", "jitter = 1.5")
    )
    (tmp_path / "bad.toml").write_text(bad)
    with pytest.raises(ValidationError):
        load_config(tmp_path / "bad.toml")


def test_percentile_nearest_rank() -> None:
    assert percentile([5, 1, 3, 2, 4], 50) == 3
    assert percentile(list(range(1, 101)), 95) == 95
    with pytest.raises(ValueError):
        percentile([], 50)


def test_streaming_beats_blocking_on_first_audio() -> None:
    stages = load_config().stages.model_copy(update={"jitter": 0.0})
    long_answer = (
        "Your rent is £1,240. " + "It is paid by standing order every month. " * 6
    )
    blocking = turn_timing(long_answer, stages, "blocking", random.Random(1))
    streaming = turn_timing(long_answer, stages, "streaming", random.Random(1))
    assert streaming.first_audio_ms < blocking.first_audio_ms
    assert "tts" in blocking.parts and "llm_rest" in blocking.parts
    assert "llm_first_sentence" in streaming.parts


def test_latency_report_is_reproducible_and_gated() -> None:
    config = load_config()
    answers = ["Your rent is £1,240. That's on page one."]
    first = latency_report(answers, config, repeats=10)
    assert first == latency_report(answers, config, repeats=10)
    assert first["streaming"]["p95_ms"] < first["blocking"]["p95_ms"]


def test_barge_in_ignores_noise_and_backchannels_then_truncates_history() -> None:
    policy = BargeIn(min_speech_ms=250, backchannels=("mm-hm", "yeah"))
    spoken = " ".join(f"w{i}" for i in range(40))
    result = barge_in(
        spoken,
        [
            CallerSound(300, 100, ""),
            CallerSound(900, 500, "Yeah."),
            CallerSound(2000, 800, "no, the water bill"),
        ],
        policy,
    )
    assert result.interrupted and result.stop_ms == 2250
    assert result.heard == " ".join(f"w{i}" for i in range(int(2250 // (60_000 / 165))))
    assert len(result.ignored) == 2
    untouched = barge_in(spoken, [CallerSound(300, 100, "")], policy)
    assert not untouched.interrupted and untouched.heard == spoken


# --- evaluation and gate ---------------------------------------------------


def test_case_set_covers_each_failure_mode() -> None:
    kinds = {c.expect for c in CASES}
    assert kinds == {"answer", "not_found", "confirm"}
    assert {c.tests for c in CASES} >= {
        "reading order",
        "VLM misread",
        "figure",
        "bad scan",
        "near miss",
        "STT error",
    }
    assert len({c.case_id for c in CASES}) == len(CASES)


def test_each_variant_fails_for_its_reason() -> None:
    naive = run("naive-ocr")
    assert any(f.startswith("rent-due") for f in naive.failures)
    layout = run("layout-ocr")
    assert any(f.startswith("meter") for f in layout.failures)
    assert not any(f.startswith("rent-due") for f in layout.failures)
    unchecked = run("layout-vlm-unchecked")
    assert [f.split(":")[0] for f in unchecked.failures if "£36.20" in f] == ["water"]
    docline = run("docline")
    assert docline.failures == [] and docline.accuracy == 1.0
    assert set(VARIANTS) == {
        "naive-ocr",
        "layout-ocr",
        "layout-vlm-unchecked",
        "docline",
    }


def test_gate_reasons() -> None:
    ok_latency: dict[str, dict[str, int | bool]] = {
        "streaming": {"within_budget": True}
    }
    slow: dict[str, dict[str, int | bool]] = {"streaming": {"within_budget": False}}
    perfect = Result("x", correct=len(CASES))
    assert gate(perfect, ok_latency) == (True, ())
    assert gate(perfect, slow) == (False, ("latency_over_budget",))
    risky = Result("x", correct=len(CASES) - 1, wrong_answer=1)
    assert gate(risky, ok_latency) == (False, ("wrong_answers",))


def test_evaluation_payload() -> None:
    report = evaluation(load_config())
    variants = report["variants"]
    assert isinstance(variants, dict)
    assert variants["docline"]["gate"]["passed"]
    assert not any(v["gate"]["passed"] for k, v in variants.items() if k != "docline")
    assert 0 < float(report["stt_wer"]) < 0.1  # type: ignore[arg-type]


def test_cli_smoke_and_transcript(tmp_path: Path) -> None:
    done = subprocess.run(
        [sys.executable, "-m", "labs.week_36.demo", "smoke"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(done.stdout)["accuracy"]["docline"] == 1.0
    transcript = transcript_from_text("What was my electricity meter reading?")
    (tmp_path / "t.json").write_text(transcript.model_dump_json())
    done = subprocess.run(
        [
            sys.executable,
            "-m",
            "labs.week_36.demo",
            "transcript",
            "--file",
            str(tmp_path / "t.json"),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(done.stdout)
    assert payload["action"] == "answer" and "1,532" in payload["answer"]
    assert any(
        "one thousand five hundred and thirty-two" in c for c in payload["tts_chunks"]
    )
