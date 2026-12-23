"""The five contenders, the split by time, and the scores."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from time import perf_counter
from typing import Any

import numpy as np
import pandas as pd  # type: ignore[import-untyped]
from sklearn.compose import make_column_transformer  # type: ignore[import-untyped]
from sklearn.ensemble import (  # type: ignore[import-untyped]
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.impute import SimpleImputer  # type: ignore[import-untyped]
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import (  # type: ignore[import-untyped]
    OneHotEncoder,
    StandardScaler,
)
from sklearn.tree import DecisionTreeClassifier  # type: ignore[import-untyped]

from labs.week_46.metrics import average_precision, brier
from labs.week_47.simulate import CATEGORICAL, DAYS, FEATURES, NUMERIC, payments

# A fraud is confirmed about a week later, so the newest week has no labels to learn from.
LABEL_DELAY = 7
TRAIN_END = 70
VALIDATION = (77, 98)
TEST = (98, DAYS)
REVIEWS_PER_DAY = 40
NAMES = (
    "logistic regression",
    "one tree",
    "random forest",
    "boosting",
    "boosting, tuned",
)

# Chosen with `demo tune`, on days before the validation period.
TUNED = {"learning_rate": 0.05, "max_leaf_nodes": 4, "max_iter": 200}


def between(start: int, stop: int) -> pd.DataFrame:
    table = payments()
    return table[(table["day"] >= start) & (table["day"] < stop)].reset_index(drop=True)


def truth(rows: pd.DataFrame) -> np.ndarray:
    return np.asarray(rows["fraud"], dtype=int)


def _columns(*, scale: bool) -> Any:
    numeric = [SimpleImputer(strategy="median"), *([StandardScaler()] if scale else [])]
    return make_column_transformer(
        (make_pipeline(*numeric), NUMERIC),
        (OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    )


def boosting(**settings: Any) -> Any:
    """Takes missing values and categories as they are, so it needs no preparation."""
    options = {"early_stopping": False, "random_state": 0, **settings}
    return HistGradientBoostingClassifier(**options)


def forest(trees: int = 300, **settings: Any) -> Any:
    model = RandomForestClassifier(trees, n_jobs=-1, random_state=0, **settings)
    return make_pipeline(_columns(scale=False), model)


def build(name: str) -> Any:
    if name == "logistic regression":
        return make_pipeline(_columns(scale=True), LogisticRegression(max_iter=2000))
    if name == "one tree":
        tree = DecisionTreeClassifier(random_state=0)
        return make_pipeline(_columns(scale=False), tree)
    if name == "random forest":
        return forest()
    if name == "boosting":
        return boosting()
    if name == "boosting, tuned":
        return boosting(**TUNED)
    raise ValueError(f"unknown model: {name}")


def chance(model: Any, rows: pd.DataFrame) -> np.ndarray:
    return np.asarray(model.predict_proba(rows[FEATURES])[:, 1], dtype=float)


def fit(model: Any, rows: pd.DataFrame) -> Any:
    return model.fit(rows[FEATURES], truth(rows))


@cache
def trained(name: str, train_end: int = TRAIN_END) -> Any:
    return fit(build(name), between(0, train_end))


def reviewed(rows: pd.DataFrame, scores: np.ndarray, per_day: int) -> np.ndarray:
    """The payments the review team would open: the highest scores of each day."""
    if per_day < 1:
        raise ValueError("per_day must be at least 1")
    days, picked = np.asarray(rows["day"]), np.zeros(len(rows), dtype=bool)
    for day in np.unique(days):
        where = np.flatnonzero(days == day)
        picked[where[np.argsort(-scores[where], kind="stable")[:per_day]]] = True
    return picked


@dataclass(frozen=True)
class Score:
    name: str
    average_precision: float
    caught: float  # share of fraudulent payments inside the review budget
    brier: float
    fit_seconds: float
    predict_ms_per_1000: float


def score(name: str, model: Any, rows: pd.DataFrame, fit_seconds: float) -> Score:
    start = perf_counter()
    scores = chance(model, rows)
    predict_ms = (perf_counter() - start) * 1e6 / len(rows)
    y = truth(rows)
    picked = reviewed(rows, scores, REVIEWS_PER_DAY)
    return Score(
        name,
        average_precision(y, scores),
        float(y[picked].sum() / y.sum()),
        brier(y, scores),
        fit_seconds,
        predict_ms,
    )


def leaderboard() -> list[Score]:
    train, rows = between(0, TRAIN_END), between(*VALIDATION)
    out = []
    for name in NAMES:
        start = perf_counter()
        model = fit(build(name), train)
        out.append(score(name, model, rows, perf_counter() - start))
    return out


def gain_interval(
    rows: pd.DataFrame, a: np.ndarray, b: np.ndarray, *, runs: int = 300, seed: int = 0
) -> tuple[float, float, float]:
    """Average precision of a minus b, redrawing whole cards for the interval."""
    rng = np.random.default_rng(seed)
    y = truth(rows)
    groups = list(rows.groupby("card").indices.values())
    gains = []
    for _ in range(runs):
        drawn = rng.integers(0, len(groups), len(groups))
        pick = np.concatenate([groups[i] for i in drawn])
        gains.append(
            average_precision(y[pick], a[pick]) - average_precision(y[pick], b[pick])
        )
    low, high = np.quantile(gains, [0.025, 0.975])
    return average_precision(y, a) - average_precision(y, b), float(low), float(high)
