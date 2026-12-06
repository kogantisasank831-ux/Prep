"""CLI for the Week 32 LLMOps lab.

python -m labs.week_32.demo golden            # synthesize, curate, review
python -m labs.week_32.demo evaluate          # one champion run, per-case failures
python -m labs.week_32.demo gate --challenger challenger-greedy   # CI gate
python -m labs.week_32.demo sync              # incremental knowledge-base update
python -m labs.week_32.demo smoke             # everything, offline, for CI
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

from labs.week_32.config import load_experiments
from labs.week_32.corpus import DOCUMENTS
from labs.week_32.evaluation import evaluate, failure_summary
from labs.week_32.golden import HUMAN_CASES, curate, synthesize_candidates
from labs.week_32.lifecycle import (
    LifecycleResult,
    build_golden_set,
    build_pipeline,
    run_lifecycle,
)
from labs.week_32.metrics import MetricsRegistry
from labs.week_32.models import Document
from labs.week_32.prompts import seeded_registry
from labs.week_32.retrieval import HashingEmbedder, InMemoryStore


def golden_payload() -> dict[str, object]:
    candidates = synthesize_candidates(DOCUMENTS) + list(HUMAN_CASES)
    report = curate(candidates, DOCUMENTS)
    return {
        "candidates": len(candidates),
        "kept": len(report.kept),
        "rejected": [list(item) for item in report.rejected],
        "examples": [case.model_dump(mode="json") for case in report.kept[:3]],
    }


def evaluate_payload() -> dict[str, object]:
    config = load_experiments()["champion"]
    report = evaluate(build_pipeline(config, seeded_registry()), build_golden_set())
    return {
        "metrics": {key: round(value, 4) for key, value in report.metrics.items()},
        "failures": failure_summary(report),
    }


def lifecycle_payload(result: LifecycleResult) -> dict[str, object]:
    return {
        "challenger": result.challenger,
        "dataset_size": result.dataset_size,
        "champion_mean": result.champion_metrics,
        "challenger_mean": result.challenger_metrics,
        "regression": result.regression.model_dump(mode="json"),
        "promotion": result.promotion.model_dump(mode="json"),
        "production_prompt_version": result.production_version,
        "challenger_failures": result.challenger_failures,
    }


def sync_payload() -> dict[str, object]:
    store = InMemoryStore(HashingEmbedder(), sentences_per_chunk=2)
    first = store.sync(DOCUMENTS)
    edited = [
        document.model_copy(
            update={"text": document.text.replace("45 days", "40 days")}
        )
        if document.doc_id == "payment-terms"
        else document
        for document in DOCUMENTS
        if document.doc_id != "expenses"
    ]
    edited.append(
        Document(
            doc_id="data-sharing",
            title="Supplier data sharing",
            text="Supplier data is shared only under a signed data processing agreement.",
        )
    )
    second = store.sync(edited)
    return {"initial": asdict(first), "after_edit": asdict(second)}


def smoke() -> dict[str, object]:
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        blocked = run_lifecycle(root, challenger_name="challenger-wide")
        promoted = run_lifecycle(root, challenger_name="challenger-greedy")
        logged = sum(1 for _ in root.glob("*/*/metrics.json"))
    if blocked.promotion.passed or blocked.production_version != 1:
        raise SystemExit("smoke: challenger-wide should be blocked")
    if not (promoted.promotion.passed and promoted.regression.passed):
        raise SystemExit("smoke: challenger-greedy should be promoted")
    if promoted.production_version != 2 or logged != 20:
        raise SystemExit("smoke: promotion or tracking record is wrong")
    registry = MetricsRegistry()
    pipeline = build_pipeline(load_experiments()["champion"], seeded_registry())
    for question in ("How fast are small-business suppliers paid?", "mail me@x.io"):
        answer = pipeline.answer(question)
        registry.inc("rag_requests_total", {"outcome": answer.guard_reason or "ok"})
        registry.observe("rag_request_latency_ms", answer.latency_ms)
    exposition = registry.render()
    if 'outcome="personal_data"' not in exposition:
        raise SystemExit("smoke: input guard was not counted")
    return {
        "golden": golden_payload()["kept"],
        "blocked": lifecycle_payload(blocked)["promotion"],
        "promoted": lifecycle_payload(promoted)["promotion"],
        "runs_logged": logged,
        "sync": sync_payload(),
        "metrics_lines": len(exposition.splitlines()),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=("golden", "evaluate", "gate", "sync", "smoke"),
        nargs="?",
        default="smoke",
    )
    parser.add_argument("--challenger", default="challenger-greedy")
    parser.add_argument("--tracking-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    status = 0
    if args.command == "golden":
        payload: object = golden_payload()
    elif args.command == "evaluate":
        payload = evaluate_payload()
    elif args.command == "sync":
        payload = sync_payload()
    elif args.command == "gate":
        root = args.tracking_dir or Path(tempfile.mkdtemp(prefix="w32-runs-"))
        result = run_lifecycle(root, challenger_name=args.challenger)
        payload = lifecycle_payload(result) | {"tracking_dir": str(root)}
        status = 0 if result.regression.passed and result.promotion.passed else 1
    else:
        payload = smoke()
    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
