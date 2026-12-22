"""Score every pipeline on the same questions: quality, calls, latency, cost."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

from labs.week_39.config import Costs, LabConfig
from labs.week_39.corpus import Category, Question, questions
from labs.week_39.pipelines import PIPELINES, Answer, RagLab, Trace

Outcome = Literal["correct", "abstained", "wrong"]
CATEGORIES: tuple[Category, ...] = (
    "no-retrieval",
    "handbook",
    "multi-hop",
    "web",
    "unanswerable",
)


def outcome(q: Question, answer: Answer) -> Outcome:
    """Correct, a safe abstention, or a wrong answer a user would act on."""
    if not q.answerable:
        return "correct" if answer.abstained else "wrong"
    if answer.abstained:
        return "abstained"
    text = answer.text.lower()
    if all(t.lower() in text for t in q.answer_terms) and not any(
        t.lower() in text for t in q.wrong_terms
    ):
        return "correct"
    return "wrong"


def latency_ms(trace: Trace, costs: Costs) -> int:
    per_step = {
        "classify": costs.classify_ms,
        "retrieve": costs.retrieve_ms,
        "web": costs.web_search_ms,
        "grade": costs.grade_ms,
        "rewrite": costs.rewrite_ms,
        "generate": costs.generate_ms,
        "critique": costs.critique_ms,
    }
    return sum(per_step[s.kind] for s in trace.steps)


def tokens_used(trace: Trace, costs: Costs) -> int:
    per_call = {
        "grade": costs.grade_tokens,
        "rewrite": costs.rewrite_tokens,
        "generate": costs.generate_tokens,
        "critique": costs.critique_tokens,
    }
    return sum(per_call.get(s.kind, 0) * s.calls for s in trace.steps)


def percentile(values: Sequence[float], pct: float) -> float:
    """Nearest-rank percentile; ``pct`` in (0, 100]."""
    if not values:
        raise ValueError("no values")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


@dataclass
class Report:
    pipeline: str
    outcomes: dict[str, Outcome] = field(default_factory=dict)
    by_category: dict[str, Counter[str]] = field(default_factory=dict)
    calls: list[int] = field(default_factory=list)
    latencies: list[int] = field(default_factory=list)
    tokens: list[int] = field(default_factory=list)

    def count(self, kind: Outcome) -> int:
        return sum(1 for o in self.outcomes.values() if o == kind)

    def summary(self, costs: Costs) -> dict[str, object]:
        n = len(self.outcomes)
        return {
            "correct": self.count("correct"),
            "abstained": self.count("abstained"),
            "wrong": self.count("wrong"),
            "of": n,
            "model_calls_mean": round(sum(self.calls) / n, 2),
            "latency_ms_mean": round(sum(self.latencies) / n),
            "latency_ms_p95": percentile(self.latencies, 95),
            "usd_per_1000_questions": round(
                sum(self.tokens) / n * 1000 * costs.usd_per_million_tokens / 1e6, 2
            ),
        }


def evaluate(
    lab: RagLab,
    pipelines: Sequence[str] = PIPELINES,
    which: str = "tuning",
) -> list[Report]:
    qs = questions(which)
    reports = []
    for name in pipelines:
        report = Report(name)
        for q in qs:
            answer = lab.run(name, q)
            result = outcome(q, answer)
            report.outcomes[q.id] = result
            report.by_category.setdefault(q.category, Counter())[result] += 1
            report.calls.append(answer.trace.model_calls())
            report.latencies.append(latency_ms(answer.trace, lab.config.costs))
            report.tokens.append(tokens_used(answer.trace, lab.config.costs))
        reports.append(report)
    return reports


def router_confusion(lab: RagLab, which: str = "tuning") -> dict[str, dict[str, int]]:
    """Rows are the labelled route, columns what the classifier said."""
    table: dict[str, dict[str, int]] = {
        k: {"none": 0, "single": 0, "multi": 0} for k in ("none", "single", "multi")
    }
    for q in questions(which):
        table[q.kind][lab.classify(q.question)] += 1
    return table


@dataclass(frozen=True)
class Pair:
    question: str
    passage: str
    relevant: bool
    score: float


def labelled_pairs(lab: RagLab, which: str = "tuning") -> list[Pair]:
    """Grader calibration data: every retrieved (question, passage) pair for
    answerable handbook questions, labelled relevant if it is a gold passage."""
    pairs = []
    for q in questions(which):
        if q.category not in ("handbook", "multi-hop"):
            continue
        for hit in lab.bm25.search(q.question, lab.config.retrieval.k):
            pairs.append(
                Pair(
                    q.id,
                    hit.passage.id,
                    hit.passage.id in q.gold,
                    lab.graders.relevance(q.question, hit.passage.full_text),
                )
            )
    return pairs


def threshold_sweep(
    pairs: Sequence[Pair], thresholds: Sequence[float]
) -> list[dict[str, float]]:
    """Precision and recall of "score >= t means relevant" at each threshold."""
    rows = []
    positives = sum(p.relevant for p in pairs)
    for t in thresholds:
        kept = [p for p in pairs if p.score >= t]
        hits = sum(p.relevant for p in kept)
        rows.append(
            {
                "threshold": t,
                "precision": round(hits / len(kept), 3) if kept else 1.0,
                "recall": round(hits / positives, 3) if positives else 1.0,
                "kept": len(kept),
            }
        )
    return rows


def crag_sweep(
    config: LabConfig, bands: Sequence[tuple[float, float]], which: str = "tuning"
) -> list[dict[str, object]]:
    """Re-run the adaptive pipeline with other (lower, upper) bands."""
    rows: list[dict[str, object]] = []
    for lower, upper in bands:
        variant = config.model_copy(
            update={
                "crag": config.crag.model_copy(update={"lower": lower, "upper": upper})
            }
        )
        lab = RagLab(variant)
        report = evaluate(lab, ["adaptive"], which)[0]
        actions = Counter(
            lab.run("adaptive", q).action or "-" for q in questions(which)
        )
        rows.append(
            {
                "lower": lower,
                "upper": upper,
                "correct": report.count("correct"),
                "abstained": report.count("abstained"),
                "wrong": report.count("wrong"),
                "web_searches": actions["ambiguous"] + actions["incorrect"],
                "latency_ms_mean": report.summary(variant.costs)["latency_ms_mean"],
            }
        )
    return rows
