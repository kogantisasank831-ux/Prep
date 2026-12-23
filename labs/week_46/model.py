"""Splits, baselines, the pipeline and the leakage experiments."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from typing import Any

import numpy as np
import pandas as pd  # type: ignore[import-untyped]
from sklearn.compose import ColumnTransformer  # type: ignore[import-untyped]
from sklearn.ensemble import (  # type: ignore[import-untyped]
    HistGradientBoostingClassifier,
)
from sklearn.impute import SimpleImputer  # type: ignore[import-untyped]
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.model_selection import (  # type: ignore[import-untyped]
    StratifiedKFold,
    train_test_split,
)
from sklearn.pipeline import Pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import (  # type: ignore[import-untyped]
    OneHotEncoder,
    StandardScaler,
    TargetEncoder,
)

from labs.week_46.features import (
    CATEGORICAL,
    HORIZON,
    NUMERIC,
    SNAPSHOTS,
    Peek,
    build_table,
    labels,
    months,
)
from labs.week_46.metrics import average_precision, roc_auc

TRAIN = tuple(d for d in SNAPSHOTS if d <= 240)
VALIDATION = (270, 300, 330)
TEST = (360, 390)  # opened once, after every choice is made


def check_split(earlier: tuple[int, ...], later: tuple[int, ...]) -> None:
    """The last training label must be known before the first later snapshot."""
    if max(earlier) + HORIZON > min(later):
        raise ValueError("training labels overlap the period being predicted")


def make_pipeline(
    extra: tuple[str, ...] = (), *, area: bool = False, **settings: Any
) -> Any:
    """Every learned step sits inside the pipeline, so it only ever sees training rows."""
    numeric = Pipeline(
        [
            ("fill", SimpleImputer(strategy="median", add_indicator=True)),
            ("scale", StandardScaler()),
        ]
    )
    steps: list[tuple[str, Any, list[str]]] = [
        ("numeric", numeric, [*NUMERIC, *extra]),
        ("category", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ]
    if area:
        # scikit-learn's encoder uses other folds' labels when it fits the training rows.
        folds = StratifiedKFold(5, shuffle=True, random_state=0)
        encoder = TargetEncoder(cv=folds)
        steps.append(("area", encoder, ["area"]))
    return Pipeline(
        [
            ("columns", ColumnTransformer(steps)),
            ("model", LogisticRegression(max_iter=1000, **settings)),
        ]
    )


def predict(pipeline: Any, rows: pd.DataFrame) -> np.ndarray:
    return np.asarray(pipeline.predict_proba(rows)[:, 1], dtype=float)


def rule_score(rows: pd.DataFrame) -> np.ndarray:
    """What the team does today: call people who have gone quiet, longest first."""
    return np.asarray(rows["days_since_visit"].fillna(rows["tenure_days"]), dtype=float)


@cache
def split() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    check_split(TRAIN, VALIDATION)
    check_split(VALIDATION, TEST)
    table = build_table()
    return months(table, TRAIN), months(table, VALIDATION), months(table, TEST)


@cache
def fitted(balanced: bool = False, final: bool = False) -> Any:
    train, validation, _ = split()
    if final:  # after choosing, learn from everything known before the test period
        train = pd.concat([train, validation], ignore_index=True)
    weights = "balanced" if balanced else None
    return make_pipeline(class_weight=weights).fit(train, labels(train))


@cache
def boosted() -> Any:
    """A stronger kind of model, to see if this problem needs one. Week 47 explains it."""
    train, _, _ = split()
    trees = HistGradientBoostingClassifier(
        learning_rate=0.05,
        max_iter=80,
        max_leaf_nodes=8,
        early_stopping=False,
        random_state=0,
    )
    encode = ColumnTransformer(
        [
            ("numeric", "passthrough", NUMERIC),
            ("category", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ],
        sparse_threshold=0,
    )
    return Pipeline([("columns", encode), ("model", trees)]).fit(train, labels(train))


@dataclass(frozen=True)
class LeakResult:
    name: str
    claimed: float  # average precision in the mistaken evaluation
    live: float  # the same fitted model, scoring the later months honestly
    honest: float  # a model built properly, on the same later months

    @property
    def inflation(self) -> float:
        return self.claimed - self.live


def _area_rates(rows: pd.DataFrame, source: pd.DataFrame) -> np.ndarray:
    rates = source.groupby("area")["churned"].mean()
    return np.asarray(rows["area"].map(rates).fillna(source["churned"].mean()))


@cache
def leak_results() -> tuple[LeakResult, ...]:
    """Make each mistake, note the score it reports, then run that model for real."""
    train, validation, _ = split()
    y_later = labels(validation)
    honest = average_precision(y_later, predict(fitted(), validation))
    results = [LeakResult("none", honest, honest, honest)]

    # 1 and 2: a feature that knows the future.
    for name, peek, extra in (
        ("future tickets", Peek(future_tickets=True), ()),
        (
            "overwritten column",
            Peek(todays_customer_table=True),
            ("email_opt_in",),
        ),
    ):
        table = build_table(peek)
        seen, later = months(table, TRAIN), months(table, VALIDATION)
        model = make_pipeline(extra).fit(seen, labels(seen))
        claimed = average_precision(labels(later), predict(model, later))
        # On the day itself, the future is not in the table. Score the honest rows.
        live = average_precision(y_later, predict(model, validation))
        results.append(LeakResult(name, claimed, live, honest))

    # 3: the churn rate of each postcode area, worked out with the validation labels in.
    everything = pd.concat([train, validation], ignore_index=True)
    first, second = train.copy(), validation.copy()
    first["area_rate"] = _area_rates(train, everything)
    second["area_rate"] = _area_rates(validation, everything)
    model = make_pipeline(("area_rate",)).fit(first, labels(first))
    claimed = average_precision(y_later, predict(model, second))
    second["area_rate"] = _area_rates(validation, train)
    live = average_precision(y_later, predict(model, second))
    results.append(LeakResult("encoding before the split", claimed, live, honest))

    # 4: scaling and filling on all rows. Wrong, and usually worth almost nothing.
    model = make_pipeline()
    model.named_steps["columns"].fit(everything)
    ready = model.named_steps["columns"]
    logistic = LogisticRegression(max_iter=1000)
    logistic.fit(ready.transform(train), labels(train))
    chance = logistic.predict_proba(ready.transform(validation))[:, 1]
    claimed = average_precision(y_later, np.asarray(chance))
    results.append(LeakResult("scaling before the split", claimed, honest, honest))
    return tuple(results)


@cache
def split_comparison() -> dict[str, float]:
    """The same honest features under a random split and a split by time."""
    train, validation, _ = split()
    table = pd.concat([train, validation], ignore_index=True)
    share = len(validation) / len(table)
    random_ap, random_auc = [], []
    for seed in range(5):
        a, b = train_test_split(
            table, test_size=share, random_state=seed, stratify=table["churned"]
        )
        chance = predict(make_pipeline().fit(a, labels(a)), b)
        random_ap.append(average_precision(labels(b), chance) / labels(b).mean())
        random_auc.append(roc_auc(labels(b), chance))
    chance = predict(fitted(), validation)
    y = labels(validation)
    shared = set(a["customer_id"]) & set(b["customer_id"])
    return {
        "random_split_lift": float(np.mean(random_ap)),
        "time_split_lift": average_precision(y, chance) / float(y.mean()),
        "random_split_auc": float(np.mean(random_auc)),
        "time_split_auc": roc_auc(y, chance),
        "customers_in_both_halves": len(shared) / b["customer_id"].nunique(),
    }
