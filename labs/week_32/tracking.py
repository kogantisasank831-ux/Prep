"""Experiment tracking: a local JSON tracker and an MLflow tracker.

Both record the same four things for every run: parameters (the validated
config), metrics, tags (dataset and prompt fingerprints, git commit) and
artefacts (per-case results). Point MLflow at a shared server, or at a hosted
one such as DagsHub, by setting ``MLFLOW_TRACKING_URI`` and its credentials in
the environment, never in code.
"""

from __future__ import annotations

from importlib import import_module
import json
import logging
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from labs.week_32.models import EvaluationReport, ExperimentConfig

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class RunRecord:
    run_id: str
    experiment: str
    params: dict[str, str]
    metrics: dict[str, float]
    tags: dict[str, str]


class Tracker(Protocol):
    def log_run(
        self,
        config: ExperimentConfig,
        report: EvaluationReport,
        tags: dict[str, str],
    ) -> str: ...


def run_params(config: ExperimentConfig) -> dict[str, str]:
    """Flatten the config to strings, the common denominator of trackers."""
    return {key: str(value) for key, value in config.model_dump().items()}


def run_tags(report: EvaluationReport, extra: dict[str, str]) -> dict[str, str]:
    return {
        "dataset_fingerprint": report.dataset_fingerprint,
        "prompt_fingerprint": report.prompt_fingerprint,
        **extra,
    }


class LocalTracker:
    """One directory per run: params.json, metrics.json, tags.json, cases.json."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir(parents=True, exist_ok=True)

    def log_run(
        self,
        config: ExperimentConfig,
        report: EvaluationReport,
        tags: dict[str, str],
    ) -> str:
        run_id = uuid.uuid4().hex[:12]
        folder = self.root / config.experiment / run_id
        folder.mkdir(parents=True)
        files: dict[str, Any] = {
            "params.json": run_params(config),
            "metrics.json": report.metrics,
            "tags.json": run_tags(report, tags),
            "cases.json": [case.model_dump(mode="json") for case in report.cases],
        }
        for name, payload in files.items():
            (folder / name).write_text(json.dumps(payload, indent=2, sort_keys=True))
        logger.info("run_logged experiment=%s run=%s", config.experiment, run_id)
        return run_id

    def runs(self, experiment: str) -> list[RunRecord]:
        records: list[RunRecord] = []
        for folder in sorted((self.root / experiment).glob("*")):
            records.append(
                RunRecord(
                    run_id=folder.name,
                    experiment=experiment,
                    params=json.loads((folder / "params.json").read_text()),
                    metrics=json.loads((folder / "metrics.json").read_text()),
                    tags=json.loads((folder / "tags.json").read_text()),
                )
            )
        return records


class MLflowTracker:
    """Log the same record to MLflow (``pip install mlflow``)."""

    def __init__(self, tracking_uri: str | None = None) -> None:
        mlflow: Any = import_module("mlflow")  # optional dependency
        if tracking_uri:
            mlflow.set_tracking_uri(tracking_uri)
        self._mlflow = mlflow

    def log_run(
        self,
        config: ExperimentConfig,
        report: EvaluationReport,
        tags: dict[str, str],
    ) -> str:
        mlflow = self._mlflow
        mlflow.set_experiment(config.experiment)
        with mlflow.start_run() as run:
            mlflow.log_params(run_params(config))
            mlflow.log_metrics(report.metrics)
            mlflow.set_tags(run_tags(report, tags))
            mlflow.log_dict(
                {"cases": [case.model_dump(mode="json") for case in report.cases]},
                "cases.json",
            )
            return str(run.info.run_id)


def compare(
    runs: list[RunRecord], metrics: tuple[str, ...]
) -> list[dict[str, str | float]]:
    """A side-by-side table of chosen params and metrics, best first."""
    if not metrics:
        raise ValueError("metrics_required")
    rows: list[dict[str, str | float]] = []
    for run in runs:
        row: dict[str, str | float] = {
            "run_id": run.run_id,
            "prompt_label": run.params.get("prompt_label", ""),
            "top_k": run.params.get("top_k", ""),
        }
        row.update(
            {metric: run.metrics.get(metric, float("nan")) for metric in metrics}
        )
        rows.append(row)
    rows.sort(key=lambda row: -float(row[metrics[0]]))
    return rows
