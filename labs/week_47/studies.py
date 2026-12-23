"""Small experiments, one for each claim an interviewer is likely to push on."""

from __future__ import annotations

from functools import cache
from typing import Any

import numpy as np
import pandas as pd  # type: ignore[import-untyped]
from sklearn.ensemble import (  # type: ignore[import-untyped]
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.inspection import permutation_importance  # type: ignore[import-untyped]
from sklearn.linear_model import LinearRegression  # type: ignore[import-untyped]
from sklearn.model_selection import train_test_split  # type: ignore[import-untyped]

from labs.week_46.metrics import average_precision, brier
from labs.week_47.models import (
    LABEL_DELAY,
    REVIEWS_PER_DAY,
    TEST,
    TRAIN_END,
    TUNED,
    VALIDATION,
    between,
    boosting,
    chance,
    fit,
    forest,
    gain_interval,
    reviewed,
    trained,
    truth,
)
from labs.week_47.simulate import FEATURES, NUMERIC


@cache
def averaging(trees: int = 100) -> list[dict[str, Any]]:
    """Why a forest beats a tree: many different trees, and the average of them."""
    train, rows = between(0, TRAIN_END), between(*VALIDATION)
    x, y = train[NUMERIC].fillna(-1), truth(train)
    later, y_later = rows[NUMERIC].fillna(-1).to_numpy(), truth(rows)
    out = []
    for label, features in (("all features", None), ("3 of 9 features", 3)):
        model = RandomForestClassifier(
            trees, max_features=features, n_jobs=-1, random_state=0
        ).fit(x, y)
        votes = np.array([t.predict_proba(later)[:, 1] for t in model.estimators_])
        together = np.corrcoef(votes)[np.triu_indices(trees, 1)]
        alone = [average_precision(y_later, v) for v in votes[:20]]
        out.append(
            {
                "each_split_sees": label,
                "one_tree": float(np.mean(alone)),
                "agreement_between_trees": float(np.nanmean(together)),
                "average_precision_by_trees": {
                    k: average_precision(y_later, votes[:k].mean(axis=0))
                    for k in (1, 5, 20, trees)
                },
            }
        )
    return out


ROUNDS = (10, 25, 50, 100, 200, 400, 800)
STEPS = ((0.05, 0.0), (0.3, 0.0), (0.3, 10.0))  # learning rate, L2 penalty


@cache
def rounds() -> list[dict[str, Any]]:
    """Add boosting rounds and score the past and the future after each."""
    train, rows = between(0, TRAIN_END), between(*VALIDATION)
    out = []
    for rate, penalty in STEPS:
        model = boosting(
            learning_rate=rate,
            l2_regularization=penalty,
            max_leaf_nodes=TUNED["max_leaf_nodes"],
            max_iter=max(ROUNDS),
        )
        fit(model, train)
        # Each stage repeats all the earlier ones, so keep only those shown.
        seen, new = (
            {
                n: chances[:, 1]
                for n, chances in enumerate(
                    model.staged_predict_proba(data[FEATURES]), start=1
                )
                if n in ROUNDS
            }
            for data in (train, rows)
        )
        out += [
            {
                "learning_rate": rate,
                "l2": penalty,
                "rounds": n,
                "past": average_precision(truth(train), seen[n]),
                "future": average_precision(truth(rows), new[n]),
            }
            for n in ROUNDS
        ]
    return out


# Train until, validate from, validate to. The week between is waiting for labels.
FOLDS = ((35, 42, 49), (49, 56, 63), (56, 63, 70))


@cache
def tune() -> list[dict[str, Any]]:
    """Choose settings on three earlier weeks, each predicted from its own past."""
    options: list[tuple[str, dict[str, Any]]] = [
        *(
            (
                "boosting",
                {"learning_rate": rate, "max_iter": most, "max_leaf_nodes": leaves},
            )
            for rate, most in ((0.1, 100), (0.05, 200))
            for leaves in (4, 8, 31)
        ),
        *(("random forest", {"min_samples_leaf": leaf}) for leaf in (1, 5)),
    ]
    out = []
    for name, settings in options:
        scores = []
        for stop, start, end in FOLDS:
            maker = boosting if name == "boosting" else forest
            rows = between(start, end)
            model = fit(maker(**settings), between(0, stop))
            scores.append(average_precision(truth(rows), chance(model, rows)))
        out.append(
            {
                "model": name,
                **settings,
                "average_precision": float(np.mean(scores)),
                "each_week": scores,
            }
        )
    return sorted(out, key=lambda row: -float(row["average_precision"]))


def _copies(rows: pd.DataFrame, times: int) -> pd.DataFrame:
    fraud = rows[rows["fraud"] == 1]
    return pd.concat([rows, *[fraud] * (times - 1)], ignore_index=True)


@cache
def imbalance() -> list[dict[str, Any]]:
    """Reweighting and copying fraud rows, and copying them at the wrong moment."""
    train, rows = between(0, TRAIN_END), between(*VALIDATION)
    y = truth(rows)
    out = []
    plain = chance(trained("boosting, tuned"), rows)

    def add(name: str, model: Any, data: pd.DataFrame) -> None:
        scores = chance(model, data)
        gain = gain_interval(rows, scores, plain, runs=200) if data is rows else None
        picked = reviewed(rows, scores, REVIEWS_PER_DAY) if data is rows else None
        out.append(
            {
                "training": name,
                "average_precision": average_precision(truth(data), scores),
                "gain_interval": None if gain is None else list(gain[1:]),
                "caught": None if picked is None else float(y[picked].sum() / y.sum()),
                "flagged_at_0.5": int((scores >= 0.5).sum()),
                "mean_predicted": float(scores.mean()),
                "happened": float(truth(data).mean()),
                "brier": brier(truth(data), scores),
            }
        )

    add("as it is", trained("boosting, tuned"), rows)
    add(
        "class_weight='balanced'",
        fit(boosting(**TUNED, class_weight="balanced"), train),
        rows,
    )
    add("fraud copied 20 times", fit(boosting(**TUNED), _copies(train, 20)), rows)
    # The classic mistake: copy first, then split, so copies land on both sides.
    first, second = train_test_split(_copies(train, 20), test_size=0.25, random_state=0)
    deep = boosting(max_leaf_nodes=31, max_iter=300)
    add("copied, then split at random", fit(deep, first), second)
    return out


@cache
def importance() -> list[dict[str, Any]]:
    """Add a column of pure noise, and see which importance measure is taken in."""
    rng = np.random.default_rng(0)
    train, rows = between(0, TRAIN_END), between(*VALIDATION)
    x = train[NUMERIC].fillna(-1).assign(noise=rng.random(len(train)))
    later = rows[NUMERIC].fillna(-1).assign(noise=rng.random(len(rows)))
    model = RandomForestClassifier(200, n_jobs=-1, random_state=0).fit(x, truth(train))
    shuffled = permutation_importance(
        model,
        later,
        truth(rows),
        scoring="average_precision",
        n_repeats=5,
        random_state=0,
    )
    table = [
        {
            "feature": name,
            "built_in": float(built_in),
            "shuffled_on_new_data": float(drop),
        }
        for name, built_in, drop in zip(
            x.columns, model.feature_importances_, shuffled.importances_mean
        )
    ]
    return sorted(table, key=lambda row: -float(row["built_in"]))


@cache
def beyond_the_data() -> list[dict[str, float]]:
    """Trees repeat the last value they saw; a straight line carries on."""
    rng = np.random.default_rng(0)
    month = np.arange(1, 25, dtype=float)
    sales = 100 + 10 * month + rng.normal(0, 4, len(month))
    x = month.reshape(-1, 1)
    line = LinearRegression().fit(x, sales)
    trees = RandomForestRegressor(200, random_state=0).fit(x, sales)
    return [
        {
            "month": float(m),
            "true_trend": 100 + 10 * m,
            "line": float(line.predict([[m]])[0]),
            "forest": float(trees.predict([[m]])[0]),
        }
        for m in (12.0, 24.0, 30.0, 36.0)
    ]


@cache
def weeks(name: str = "boosting, tuned") -> list[dict[str, Any]]:
    """The same model each week, against one refitted weekly on confirmed labels."""
    frozen = trained(name, TEST[0] - LABEL_DELAY)
    out = []
    for start in range(TEST[0], TEST[1] - 6, 7):
        rows = between(start, start + 7)
        y = truth(rows)
        scam = np.asarray(rows["pattern"] == "refund scam")
        fresh = trained(name, start - LABEL_DELAY)
        row: dict[str, Any] = {
            "days": f"{start} to {start + 6}",
            "frauds": int(y.sum()),
        }
        row["refund_scams"] = int(scam.sum())
        for label, model in (("frozen", frozen), ("refitted", fresh)):
            picked = reviewed(rows, chance(model, rows), REVIEWS_PER_DAY)
            row[label] = float(y[picked].sum() / y.sum())
            row[f"{label}_scams"] = float(picked[scam].mean()) if scam.any() else None
        out.append(row)
    return out
