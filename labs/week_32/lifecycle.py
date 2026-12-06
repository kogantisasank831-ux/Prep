"""Wire the pieces into one offline LLMOps loop.

build golden set -> run champion and challenger several times -> log every
run -> estimate noise -> regression gate -> promotion gate -> move the label.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from labs.week_32.config import load_experiments
from labs.week_32.corpus import DOCUMENTS
from labs.week_32.evaluation import evaluate, failure_summary
from labs.week_32.gates import (
    estimate_noise,
    paired_wins,
    promotion_gate,
    regression_gate,
)
from labs.week_32.golden import (
    HUMAN_CASES,
    approved,
    curate,
    review,
    synthesize_candidates,
)
from labs.week_32.models import (
    EvaluationReport,
    ExperimentConfig,
    GateDecision,
    GoldenCase,
)
from labs.week_32.prompts import PromptRegistry, seeded_registry
from labs.week_32.rag import RAGPipeline
from labs.week_32.retrieval import HashingEmbedder, InMemoryStore, VectorStore
from labs.week_32.tracking import LocalTracker, Tracker

logger = logging.getLogger(__name__)

GATED_METRICS = ("hit_rate", "context_recall", "correctness", "faithfulness")
REGRESSION_FLOORS = {"faithfulness": 0.9}


def build_golden_set() -> tuple[GoldenCase, ...]:
    """Synthesize, curate, then approve: the reviewer step is explicit."""
    curated = curate(synthesize_candidates(DOCUMENTS) + list(HUMAN_CASES), DOCUMENTS)
    decisions = {case.case_id: True for case in curated.kept}
    return approved(review(curated.kept, decisions))


def build_pipeline(
    config: ExperimentConfig,
    registry: PromptRegistry,
    store: VectorStore | None = None,
) -> RAGPipeline:
    if store is None:
        store = InMemoryStore(HashingEmbedder(), config.chunk_sentences)
        store.sync(DOCUMENTS)
    prompt = registry.get(config.prompt_name, label=config.prompt_label)
    return RAGPipeline(store=store, prompt=prompt, config=config)


def repeated_runs(
    pipeline: RAGPipeline,
    cases: tuple[GoldenCase, ...],
    seeds: tuple[int, ...],
    tracker: Tracker | None = None,
    commit: str = "local",
) -> list[EvaluationReport]:
    reports: list[EvaluationReport] = []
    for seed in seeds:
        report = evaluate(pipeline, cases, seed=seed)
        if tracker is not None:
            tracker.log_run(
                pipeline.config, report, {"seed": str(seed), "git_commit": commit}
            )
        reports.append(report)
    return reports


@dataclass(frozen=True, slots=True)
class LifecycleResult:
    challenger: str
    dataset_size: int
    champion_metrics: dict[str, float]
    challenger_metrics: dict[str, float]
    regression: GateDecision
    promotion: GateDecision
    production_version: int
    challenger_failures: dict[str, list[str]]


def run_lifecycle(
    tracking_root: Path,
    *,
    challenger_name: str = "challenger-greedy",
    seeds: tuple[int, ...] = (1, 2, 3, 4, 5),
    config_path: Path | None = None,
) -> LifecycleResult:
    configs = load_experiments(config_path) if config_path else load_experiments()
    registry = seeded_registry()
    tracker = LocalTracker(tracking_root)
    cases = build_golden_set()

    champion = build_pipeline(configs["champion"], registry)
    if challenger_name == "champion" or challenger_name not in configs:
        raise ValueError("challenger_unknown")
    challenger = build_pipeline(configs[challenger_name], registry)
    champion_runs = repeated_runs(champion, cases, seeds, tracker)
    challenger_runs = repeated_runs(challenger, cases, seeds, tracker)

    champion_noise = estimate_noise(champion_runs, GATED_METRICS)
    challenger_noise = estimate_noise(challenger_runs, GATED_METRICS)
    regression = regression_gate(
        challenger_runs[0].metrics, champion_noise, floors=REGRESSION_FLOORS
    )
    promotion = promotion_gate(
        champion_noise,
        challenger_noise,
        primary="correctness",
        guard_metrics=("faithfulness", "hit_rate"),
        wins_losses=paired_wins(champion_runs[0], challenger_runs[0]),
        max_losses=1,
    )
    if regression.passed and promotion.passed:
        registry.set_label(
            challenger.prompt.name, "production", challenger.prompt.version
        )
        logger.info("promoted prompt version=%s", challenger.prompt.version)
    return LifecycleResult(
        challenger=challenger_name,
        dataset_size=len(cases),
        champion_metrics={k: round(v.mean, 4) for k, v in champion_noise.items()},
        challenger_metrics={k: round(v.mean, 4) for k, v in challenger_noise.items()},
        regression=regression,
        promotion=promotion,
        production_version=registry.get("rag-answer").version,
        challenger_failures=failure_summary(challenger_runs[0]),
    )
