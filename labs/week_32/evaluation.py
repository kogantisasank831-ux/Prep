"""Offline evaluation: retriever and generator scored separately, per case.

The generator metrics here are lexical proxies so the lab runs without a judge
model. They mirror what an LLM-as-judge metric would ask (is the answer right,
and is every claim supported by the retrieved context?) but are cheaper,
deterministic and easier to fool. ``deepeval_test_cases`` shows how to hand the
same records to DeepEval's judge-based metrics when a model is available.
"""

from __future__ import annotations

from importlib import import_module
import logging
import statistics
from collections.abc import Callable, Sequence
from typing import Any

from labs.week_32.corpus import tokens
from labs.week_32.golden import dataset_fingerprint
from labs.week_32.models import CaseResult, EvaluationReport, FailureKind, GoldenCase
from labs.week_32.rag import Answer, RAGPipeline

logger = logging.getLogger(__name__)

CORRECTNESS_PASS = 0.99
FAITHFULNESS_PASS = 0.8

CustomCriterion = Callable[[GoldenCase, Answer], bool]


def coverage(reference: str, text: str) -> float:
    """Share of the reference's content tokens that appear in ``text``."""
    wanted = set(tokens(reference))
    if not wanted:
        return 1.0
    return len(wanted & set(tokens(text))) / len(wanted)


def retriever_scores(case: GoldenCase, answer: Answer) -> tuple[bool, float, float]:
    """Hit, reciprocal rank of the first source chunk, and context recall."""
    ranks = [
        position
        for position, item in enumerate(answer.contexts, 1)
        if item.chunk.doc_id == case.source_doc_id
    ]
    joined = " ".join(item.chunk.text for item in answer.contexts)
    recall = coverage(case.expected_answer, joined)
    return bool(ranks), (1.0 / ranks[0]) if ranks else 0.0, recall


def generator_scores(case: GoldenCase, answer: Answer) -> tuple[float, float]:
    """Answer correctness and faithfulness to the retrieved context."""
    correctness = coverage(case.expected_answer, answer.text)
    without_citations = " ".join(
        word for word in answer.text.split() if not word.startswith("[")
    )
    context = " ".join(item.chunk.text for item in answer.contexts)
    faithfulness = coverage(without_citations, context) if answer.contexts else 0.0
    return correctness, faithfulness


def classify(
    answer: Answer, hit: bool, correctness: float, faithfulness: float
) -> FailureKind:
    """Name the first stage that lost the answer."""
    if answer.guarded:
        return "guarded"
    if not hit:
        return "retrieval_miss"
    if faithfulness < FAITHFULNESS_PASS:
        return "unfaithful_answer"
    if correctness < CORRECTNESS_PASS:
        return "incomplete_answer"
    return "passed"


def cites_source(case: GoldenCase, answer: Answer) -> bool:
    """A custom criterion for this use case: the answer names its source."""
    return f"[{case.source_doc_id}]" in answer.text


def evaluate(
    pipeline: RAGPipeline,
    cases: Sequence[GoldenCase],
    *,
    seed: int = 0,
    criteria: dict[str, CustomCriterion] | None = None,
) -> EvaluationReport:
    """Run every case once and aggregate retriever, generator and custom metrics."""
    if not cases:
        raise ValueError("dataset_empty")
    if any(case.review_status != "approved" for case in cases):
        raise ValueError("dataset_contains_unreviewed_cases")
    extra = criteria or {}
    results: list[CaseResult] = []
    custom: dict[str, list[float]] = {name: [] for name in extra}
    for case in cases:
        answer = pipeline.answer(case.question, seed=seed)
        hit, rr, recall = retriever_scores(case, answer)
        correctness, faithfulness = generator_scores(case, answer)
        results.append(
            CaseResult(
                case_id=case.case_id,
                hit=hit,
                reciprocal_rank=rr,
                context_recall=recall,
                correctness=correctness,
                faithfulness=faithfulness,
                cites_source=cites_source(case, answer),
                failure=classify(answer, hit, correctness, faithfulness),
            )
        )
        for name, criterion in extra.items():
            custom[name].append(1.0 if criterion(case, answer) else 0.0)
    metrics = {
        "hit_rate": statistics.fmean(1.0 if r.hit else 0.0 for r in results),
        "mrr": statistics.fmean(r.reciprocal_rank for r in results),
        "context_recall": statistics.fmean(r.context_recall for r in results),
        "correctness": statistics.fmean(r.correctness for r in results),
        "faithfulness": statistics.fmean(r.faithfulness for r in results),
        "citation_rate": statistics.fmean(
            1.0 if r.cites_source else 0.0 for r in results
        ),
        "pass_rate": statistics.fmean(
            1.0 if r.failure == "passed" else 0.0 for r in results
        ),
    }
    metrics.update({name: statistics.fmean(values) for name, values in custom.items()})
    logger.info("evaluation metrics=%s", metrics)
    return EvaluationReport(
        dataset_fingerprint=dataset_fingerprint(cases),
        prompt_fingerprint=pipeline.prompt.fingerprint,
        metrics=metrics,
        cases=tuple(results),
    )


def failure_summary(report: EvaluationReport) -> dict[str, list[str]]:
    """Group failing case ids by the stage that lost the answer."""
    summary: dict[str, list[str]] = {}
    for case in report.cases:
        if case.failure != "passed":
            summary.setdefault(case.failure, []).append(case.case_id)
    return summary


def deepeval_test_cases(
    pipeline: RAGPipeline, cases: Sequence[GoldenCase]
) -> list[Any]:
    """Build DeepEval ``LLMTestCase`` objects (``pip install deepeval``).

    Score them with retriever metrics (ContextualPrecisionMetric,
    ContextualRecallMetric, ContextualRelevancyMetric) and generator metrics
    (AnswerRelevancyMetric, FaithfulnessMetric, or a GEval rubric). Those
    metrics call a judge model, so they are not run in CI here.
    """
    test_case: Any = import_module("deepeval.test_case")  # optional dependency

    built: list[Any] = []
    for case in cases:
        answer = pipeline.answer(case.question)
        built.append(
            test_case.LLMTestCase(
                input=case.question,
                actual_output=answer.text,
                expected_output=case.expected_answer,
                retrieval_context=[item.chunk.text for item in answer.contexts],
            )
        )
    return built
