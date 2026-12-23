"""CLI for the Week 47 fraud lab (offline, deterministic apart from the timings).

python -m labs.week_47.demo data            # payments, fraud rate and the three patterns
python -m labs.week_47.demo split           # one tree split, worked out by hand
python -m labs.week_47.demo by-hand         # boosting in 30 lines against the library
python -m labs.week_47.demo compare         # five models on later days
python -m labs.week_47.demo averaging       # why a forest beats one tree
python -m labs.week_47.demo rounds          # boosting: too few rounds, too many, too fast
python -m labs.week_47.demo tune            # settings chosen on three earlier weeks
python -m labs.week_47.demo imbalance       # weights, copies, and copies made too early
python -m labs.week_47.demo importance      # a column of noise that looks important
python -m labs.week_47.demo beyond          # trees cannot continue a trend
python -m labs.week_47.demo weeks           # a new scam arrives
python -m labs.week_47.demo smoke           # the claims above, with assertions, for CI
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from dataclasses import asdict
from typing import Any

import numpy as np

from labs.week_46.metrics import average_precision
from labs.week_47.by_hand import TinyBoost, best_split, gini
from labs.week_47.models import (
    NAMES,
    TRAIN_END,
    VALIDATION,
    between,
    boosting,
    chance,
    gain_interval,
    leaderboard,
    trained,
    truth,
)
from labs.week_47.simulate import NUMERIC, payments
from labs.week_47.studies import (
    averaging,
    beyond_the_data,
    imbalance,
    importance,
    rounds,
    tune,
    weeks,
)


def tidy(value: Any) -> Any:
    """Round every number in a report."""
    if isinstance(value, dict):
        return {key: tidy(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [tidy(item) for item in value]
    return round(value, 4) if isinstance(value, float) else value


def data_payload() -> dict[str, Any]:
    table = payments()
    fraud = table[table["fraud"] == 1]
    return {
        "payments": len(table),
        "fraud": len(fraud),
        "fraud_rate": float(table["fraud"].mean()),
        "patterns": {
            str(k): int(v) for k, v in fraud["pattern"].value_counts().items()
        },
        "first_day_of_each_pattern": {
            str(k): int(v) for k, v in fraud.groupby("pattern")["day"].min().items()
        },
        "training": {"payments": len(between(0, TRAIN_END))}
        | {"fraud": int(truth(between(0, TRAIN_END)).sum())},
        "validation": {"payments": len(between(*VALIDATION))}
        | {"fraud": int(truth(between(*VALIDATION)).sum())},
    }


TEN_AMOUNTS = (8.0, 12.0, 15.0, 20.0, 24.0, 30.0, 55.0, 80.0, 95.0, 120.0)
TEN_LABELS = (0, 0, 0, 0, 1, 0, 1, 1, 0, 1)


def split_payload() -> dict[str, Any]:
    split = best_split(np.array(TEN_AMOUNTS), np.array(TEN_LABELS))
    assert split is not None
    rows = list(zip(TEN_AMOUNTS, TEN_LABELS))
    left = [label for amount, label in rows if amount <= split.threshold]
    right = [label for amount, label in rows if amount > split.threshold]
    return {
        "payments": [{"amount": a, "fraud": b} for a, b in rows],
        "gini_before": gini(sum(TEN_LABELS), len(TEN_LABELS)),
        "best_cut": split.threshold,
        "left": {"payments": len(left), "fraud": sum(left)},
        "right": {"payments": len(right), "fraud": sum(right)},
        "gini_left": gini(sum(left), len(left)),
        "gini_right": gini(sum(right), len(right)),
        "gain": split.gain,
    }


def by_hand_payload(sample: int = 12_000, trees: int = 40) -> dict[str, Any]:
    train, rows = between(0, TRAIN_END).tail(sample), between(*VALIDATION)
    x, later = (d[NUMERIC].fillna(-1).to_numpy() for d in (train, rows))
    mine = TinyBoost(rounds=trees).fit(x, truth(train)).predict_proba(later)
    library = boosting(max_iter=trees, max_depth=3).fit(x, truth(train))
    theirs = np.asarray(library.predict_proba(later)[:, 1])
    y = truth(rows)
    return {
        "training_payments": len(train),
        "rounds": trees,
        "written_by_hand": average_precision(y, mine),
        "scikit_learn": average_precision(y, theirs),
        "correlation_of_the_two_scores": float(np.corrcoef(mine, theirs)[0, 1]),
    }


def compare_payload() -> dict[str, Any]:
    rows = between(*VALIDATION)
    scores = {name: chance(trained(name), rows) for name in NAMES}
    pairs = (
        ("random forest", "logistic regression"),
        ("boosting, tuned", "random forest"),
        ("boosting", "random forest"),
    )
    gains = []
    for a, b in pairs:
        gain, low, high = gain_interval(rows, scores[a], scores[b])
        gains.append({"model": a, "minus": b, "gain": gain, "interval_95": [low, high]})
    return {
        "fraud_rate": float(truth(rows).mean()),
        "models": [asdict(s) for s in leaderboard()],
        "average_precision_gains": gains,
    }


def smoke() -> dict[str, Any]:
    def check(condition: bool, message: str) -> None:
        if not condition:
            raise SystemExit(f"smoke: {message}")

    rows = between(*VALIDATION)
    y = truth(rows)
    ap = {name: average_precision(y, chance(trained(name), rows)) for name in NAMES}
    check(ap["random forest"] > 2 * ap["one tree"], "a forest beats one tree")
    check(ap["boosting, tuned"] > ap["logistic regression"] + 0.2, "curves matter here")
    many, few = averaging()
    check(
        few["agreement_between_trees"] < many["agreement_between_trees"],
        "fewer features per split make trees differ",
    )
    noise = next(r for r in importance() if r["feature"] == "noise")
    online = next(r for r in importance() if r["feature"] == "online")
    check(noise["built_in"] > online["built_in"], "noise looks useful")
    check(noise["shuffled_on_new_data"] < 0.02, "shuffling is not fooled")
    copies = imbalance()
    check(copies[-1]["average_precision"] > 0.98, "copying before the split leaks")
    check(
        copies[1]["mean_predicted"] > 3 * copies[1]["happened"], "weights inflate risk"
    )
    first, *_, last = weeks()
    check(last["frozen"] < first["frozen"] - 0.2, "the new scam gets through")
    return {"average_precision": ap, "ok": True}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    commands: dict[str, Callable[[], Any]] = {
        "data": data_payload,
        "split": split_payload,
        "by-hand": by_hand_payload,
        "compare": compare_payload,
        "averaging": averaging,
        "rounds": rounds,
        "tune": tune,
        "imbalance": imbalance,
        "importance": importance,
        "beyond": beyond_the_data,
        "weeks": weeks,
        "smoke": smoke,
    }
    for name in commands:
        sub.add_parser(name)
    args = parser.parse_args(argv)
    payload = tidy(commands[args.command]())
    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
