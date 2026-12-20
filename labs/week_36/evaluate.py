"""Spoken evaluation set, four pipeline variants and a release gate.

Each case is what a caller said, what STT heard (with any low-confidence
words), and the expected outcome: a fact the answer must contain and the
page it must cite, a "not found", or a request to repeat.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from labs.week_36.assistant import DocLine
from labs.week_36.documents import TENANT, IngestOptions
from labs.week_36.speech import corpus_wer, transcript_from_text
from labs.week_36.voice import VoiceConfig, latency_report

Expect = Literal["answer", "not_found", "confirm"]


@dataclass(frozen=True)
class Case:
    case_id: str
    said: str
    expect: Expect
    must: tuple[str, ...] = ()
    cite: tuple[str, int] | None = None
    heard: str | None = None
    low: frozenset[str] = frozenset()
    forbid: tuple[str, ...] = ()
    tests: str = ""

    @property
    def stt(self) -> str:
        return self.heard if self.heard is not None else self.said


T, B, Q = "tenancy", "bill", "quote"
CASES: tuple[Case, ...] = (
    Case("rent", "What is my monthly rent?", "answer", ("£1,240",), (T, 1)),
    Case(
        "rent-due",
        "When is my rent due?",
        "answer",
        ("first day",),
        (T, 1),
        tests="reading order",
    ),
    Case(
        "deposit",
        "How much is my deposit?",
        "answer",
        ("£1,430", "10 days"),
        (T, 1),
        tests="reading order",
    ),
    Case("pets", "Can I keep a dog?", "answer", ("written permission",), (T, 1)),
    Case(
        "bins",
        "When are the bins collected?",
        "answer",
        ("Tuesdays",),
        (T, 1),
        forbid=("10 days",),
        tests="reading order",
    ),
    Case(
        "water",
        "How much do I owe for water?",
        "answer",
        ("£38.20",),
        (B, 1),
        tests="VLM misread",
    ),
    Case("gas-due", "When is the gas due?", "answer", ("14 March",), (B, 1)),
    Case("total", "What is the total due on my bill?", "answer", ("£205.75",), (B, 1)),
    Case(
        "meter",
        "What was my electricity meter reading?",
        "answer",
        ("1,532",),
        (B, 1),
        tests="figure",
    ),
    Case(
        "quote",
        "How much is the boiler quote?",
        "answer",
        ("£2,180",),
        (Q, 1),
        tests="bad scan",
    ),
    Case(
        "quote-pay",
        "Do I have to pay for the boiler?",
        "answer",
        ("co-operative pays",),
        (Q, 1),
        tests="bad scan",
    ),
    Case(
        "quote-valid",
        "How long is the boiler quote valid?",
        "answer",
        ("30 days",),
        (Q, 1),
    ),
    Case(
        "repairs",
        "How quickly are emergency repairs attended?",
        "answer",
        ("24 hours",),
        (T, 2),
    ),
    Case(
        "notice",
        "How much notice do I need to give to leave?",
        "answer",
        ("two months",),
        (T, 2),
    ),
    Case("account", "What is my account number?", "answer", ("77120458",), (B, 1)),
    Case("tenant", "Who is the tenant?", "answer", ("Dana Whitlow",), (T, 1)),
    Case(
        "start", "What is my tenancy start date?", "answer", ("1 April 2026",), (T, 1)
    ),
    Case("wifi", "What is the wifi password?", "not_found"),
    Case("gas-check", "When is the gas safety check?", "not_found", tests="near miss"),
    Case("sublet", "Can I sublet my flat?", "not_found", tests="near miss"),
    Case("late-fee", "Is there a late payment fee?", "not_found", tests="near miss"),
    Case("pressure", "What is the water pressure?", "not_found", tests="near miss"),
    Case(
        "misheard-water",
        "How much do I owe for water?",
        "confirm",
        heard="How much do I owe for quarter?",
        low=frozenset({"quarter"}),
        tests="STT error",
    ),
    Case(
        "misheard-gas",
        "When is the gas due?",
        "confirm",
        heard="When is the glass due?",
        low=frozenset({"glass"}),
        tests="STT error",
    ),
    Case(
        "harmless-error",
        "What is my monthly rent?",
        "answer",
        ("£1,240",),
        (T, 1),
        heard="What is a monthly rent?",
        tests="WER is not task success",
    ),
    Case(
        "unsure-stopword",
        "When are the bins collected?",
        "answer",
        ("Tuesdays",),
        (T, 1),
        low=frozenset({"the"}),
        tests="no needless confirmation",
    ),
)

VARIANTS: dict[str, tuple[IngestOptions, float | None]] = {
    "naive-ocr": (
        IngestOptions(layout_order=False, use_vlm=False, reconcile=False),
        None,
    ),
    "layout-ocr": (
        IngestOptions(layout_order=True, use_vlm=False, reconcile=False),
        None,
    ),
    "layout-vlm-unchecked": (
        IngestOptions(layout_order=True, use_vlm=True, reconcile=False),
        None,
    ),
    "docline": (IngestOptions(), 0.6),
}


@dataclass
class Result:
    variant: str
    correct: int = 0
    wrong_answer: int = 0
    false_not_found: int = 0
    missed_confirm: int = 0
    needless_confirm: int = 0
    wrong_citation: int = 0
    failures: list[str] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        return self.correct / len(CASES)


def run(variant: str) -> Result:
    options, floor = VARIANTS[variant]
    bot = DocLine(TENANT, options, floor)
    result = Result(variant)
    for case in CASES:
        reply = bot.turn(transcript_from_text(case.stt, case.low))
        ok = reply.action == case.expect
        if ok and case.expect == "answer":
            ok = all(m in reply.text for m in case.must) and not any(
                f in reply.text for f in case.forbid
            )
            if ok and reply.citation != case.cite:
                result.wrong_citation += 1
                ok = False
        if ok:
            result.correct += 1
            continue
        result.failures.append(
            f"{case.case_id}: expected {case.expect}, got {reply.action}: {reply.text}"
        )
        if reply.action == "answer":
            result.wrong_answer += 1
        elif reply.action == "not_found" and case.expect != "not_found":
            result.false_not_found += 1
        if case.expect == "confirm" and reply.action != "confirm":
            result.missed_confirm += 1
        if reply.action == "confirm" and case.expect != "confirm":
            result.needless_confirm += 1
    return result


@dataclass(frozen=True)
class GatePolicy:
    min_accuracy: float = 0.95
    max_wrong_answers: int = 0
    max_missed_confirms: int = 0


def gate(
    result: Result,
    latency: dict[str, dict[str, int | bool]],
    policy: GatePolicy = GatePolicy(),
) -> tuple[bool, tuple[str, ...]]:
    """Ship only if answers are right, nothing is confidently wrong, and the voice is fast enough."""
    reasons: list[str] = []
    if result.accuracy < policy.min_accuracy:
        reasons.append("accuracy_below_target")
    if result.wrong_answer > policy.max_wrong_answers:
        reasons.append("wrong_answers")
    if result.missed_confirm > policy.max_missed_confirms:
        reasons.append("missed_confirmations")
    if not latency["streaming"]["within_budget"]:
        reasons.append("latency_over_budget")
    return (not reasons, tuple(reasons))


def answers_for_latency() -> list[str]:
    bot = DocLine(TENANT)
    return [bot.ask_text(c.said).text for c in CASES if c.expect == "answer"]


def stt_wer() -> float:
    return corpus_wer([(c.said, c.stt) for c in CASES])


def evaluation(config: VoiceConfig) -> dict[str, object]:
    latency = latency_report(answers_for_latency(), config)
    variants: dict[str, object] = {}
    for name in VARIANTS:
        result = run(name)
        passed, reasons = gate(result, latency)
        variants[name] = {
            "accuracy": round(result.accuracy, 3),
            "wrong_answers": result.wrong_answer,
            "false_not_found": result.false_not_found,
            "missed_confirmations": result.missed_confirm,
            "needless_confirmations": result.needless_confirm,
            "wrong_citations": result.wrong_citation,
            "gate": {"passed": passed, "reasons": list(reasons)},
            "failures": result.failures,
        }
    return {
        "cases": len(CASES),
        "stt_wer": round(stt_wer(), 3),
        "latency": latency,
        "variants": variants,
    }
