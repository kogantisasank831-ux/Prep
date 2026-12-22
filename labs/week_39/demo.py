"""CLI for the Week 39 advanced RAG lab (offline, deterministic).

python -m labs.week_39.demo ask "Is there Wi-Fi on the Orla ferry?"   # every pipeline, one question
python -m labs.week_39.demo trace q22 --pipeline adaptive            # each step a pipeline took
python -m labs.week_39.demo compare                  # all pipelines on the tuning set
python -m labs.week_39.demo compare --set heldout    # ... and on the held-out set
python -m labs.week_39.demo router                   # route classifier confusion matrix
python -m labs.week_39.demo calibrate                # grader precision/recall and CRAG bands
python -m labs.week_39.demo smoke                    # everything, with assertions, for CI
"""

from __future__ import annotations

import argparse
import json
import sys

from labs.week_39.corpus import question
from labs.week_39.evaluate import (
    CATEGORIES,
    crag_sweep,
    evaluate,
    labelled_pairs,
    latency_ms,
    router_confusion,
    threshold_sweep,
)
from labs.week_39.pipelines import PIPELINES, Answer, RagLab

BANDS = [(0.3, 0.6), (0.1, 0.3), (0.5, 0.8), (0.0, 0.0)]


def _answer(lab: RagLab, answer: Answer) -> dict[str, object]:
    return {
        "answer": answer.text,
        "route": answer.route,
        "crag_action": answer.action,
        "model_calls": answer.trace.model_calls(),
        "latency_ms": latency_ms(answer.trace, lab.config.costs),
    }


def ask_payload(lab: RagLab, text: str) -> dict[str, object]:
    return {name: _answer(lab, lab.run(name, text)) for name in PIPELINES}


def trace_payload(lab: RagLab, qid: str, pipeline: str) -> dict[str, object]:
    q = question(qid)
    answer = lab.run(pipeline, q)
    return {
        "question": q.question,
        "pipeline": pipeline,
        "steps": [
            f"{s.kind}{f' x{s.calls}' if s.calls else ''}: {s.detail}"
            for s in answer.trace.steps
        ],
        **_answer(lab, answer),
    }


def compare_payload(lab: RagLab, which: str) -> dict[str, object]:
    reports = evaluate(lab, PIPELINES, which)
    return {
        "set": which,
        "pipelines": {r.pipeline: r.summary(lab.config.costs) for r in reports},
        "correct_by_category": {
            r.pipeline: {
                c: f"{r.by_category[c]['correct']}/{sum(r.by_category[c].values())}"
                for c in CATEGORIES
                if c in r.by_category
            }
            for r in reports
        },
    }


def calibrate_payload(lab: RagLab) -> dict[str, object]:
    pairs = labelled_pairs(lab)
    return {
        "labelled_pairs": len(pairs),
        "relevant_pairs": sum(p.relevant for p in pairs),
        "grader_threshold_sweep": threshold_sweep(
            pairs, [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]
        ),
        "adaptive_with_other_crag_bands": crag_sweep(lab.config, BANDS),
    }


def smoke(lab: RagLab) -> dict[str, object]:
    def check(condition: bool, message: str) -> None:
        if not condition:
            raise SystemExit(f"smoke: {message}")

    tuning = {r.pipeline: r for r in evaluate(lab, PIPELINES, "tuning")}
    heldout = {r.pipeline: r for r in evaluate(lab, PIPELINES, "heldout")}
    check(
        tuning["naive"].count("wrong") > tuning["crag"].count("wrong"),
        "CRAG should cut wrong answers",
    )
    check(
        tuning["self-rag"].count("wrong") < tuning["crag"].count("wrong"),
        "Self-RAG should abstain instead",
    )
    check(
        tuning["adaptive"].count("wrong") == 0,
        "adaptive should make no wrong answers in-sample",
    )
    check(
        heldout["adaptive"].count("correct") >= heldout["naive"].count("correct"),
        "held-out regression",
    )
    check(
        sum(tuning["adaptive"].latencies) > sum(tuning["naive"].latencies),
        "corrections should cost latency",
    )
    wifi = lab.run("crag", question("q27"))
    check(
        wifi.action in ("ambiguous", "incorrect") and "nt-wifi" in wifi.sources,
        "Wi-Fi comes from the web",
    )
    pier = lab.run("adaptive", question("q26"))
    check("South Quay again" not in pier.text, "the forum post must be filtered out")
    bridge = lab.run("adaptive", question("q22"))
    check(
        bridge.route == "multi" and "£52" in bridge.text,
        "multi-hop finds the Cove route pass",
    )
    unanswerable = lab.run("self-rag", question("q31"))
    check(unanswerable.abstained, "Self-RAG should abstain on the student discount")
    confusion = router_confusion(lab)
    check(
        all(confusion[k][k] == sum(confusion[k].values()) for k in confusion), "router"
    )
    sweep = calibrate_payload(lab)
    return {
        "tuning": {k: v.summary(lab.config.costs) for k, v in tuning.items()},
        "heldout": {k: v.summary(lab.config.costs) for k, v in heldout.items()},
        "calibration_pairs": sweep["labelled_pairs"],
        "ok": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    ask = sub.add_parser("ask", help="run every pipeline on one question")
    ask.add_argument("text")
    trace = sub.add_parser("trace", help="show one pipeline's steps for a lab question")
    trace.add_argument("qid")
    trace.add_argument("--pipeline", choices=PIPELINES, default="adaptive")
    compare = sub.add_parser("compare", help="score every pipeline")
    compare.add_argument("--set", choices=("tuning", "heldout"), default="tuning")
    sub.add_parser("router", help="route classifier confusion matrices")
    sub.add_parser("calibrate", help="grader threshold and CRAG band sweeps")
    sub.add_parser("smoke", help="run everything with assertions")
    args = parser.parse_args(argv)

    lab = RagLab()
    payload: dict[str, object]
    if args.command == "ask":
        payload = ask_payload(lab, args.text)
    elif args.command == "trace":
        payload = trace_payload(lab, args.qid, args.pipeline)
    elif args.command == "compare":
        payload = compare_payload(lab, args.set)
    elif args.command == "router":
        payload = {w: router_confusion(lab, w) for w in ("tuning", "heldout")}
    elif args.command == "calibrate":
        payload = calibrate_payload(lab)
    else:
        payload = smoke(lab)
    json.dump(payload, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
