"""CLI for the Week 46 churn lab (offline, deterministic).

python -m labs.week_46.demo tables             # the raw tables and the churn rate by month
python -m labs.week_46.demo compare            # a constant, today's rule and the model
python -m labs.week_46.demo leaks              # four mistakes: claimed score, live score
python -m labs.week_46.demo audit              # how well each feature does alone
python -m labs.week_46.demo splits             # a random split against a split by time
python -m labs.week_46.demo calibration        # do the probabilities mean anything?
python -m labs.week_46.demo policies           # who to call, and what each policy earns
python -m labs.week_46.demo explain            # what each feature does to the odds
python -m labs.week_46.demo segments           # where the model is wrong
python -m labs.week_46.demo final              # the test months, opened once
python -m labs.week_46.demo smoke              # everything, with assertions, for CI
"""

from __future__ import annotations

import argparse
import json
import sys

import numpy as np
import pandas as pd  # type: ignore[import-untyped]

from labs.week_46.decide import (
    Economics,
    Outcome,
    interval_for_gain,
    outcome,
    top_each_month,
)
from labs.week_46.features import (
    NUMERIC,
    Peek,
    build_table,
    labels,
    months,
    tickets_by_sql,
)
from labs.week_46.metrics import (
    at_k,
    average_precision,
    brier,
    calibration_table,
    roc_auc,
)
from labs.week_46.model import (
    TRAIN,
    boosted,
    fitted,
    leak_results,
    predict,
    rule_score,
    split,
    split_comparison,
)
from labs.week_46.simulate import build_warehouse

SLOTS = 200  # calls the retention team can make in a month


def tables_payload() -> dict[str, object]:
    warehouse, table = build_warehouse(), build_table()
    monthly = table.groupby("snapshot")["churned"].agg(["size", "sum", "mean"])
    return {
        "rows_in_each_log": {
            name: len(getattr(warehouse, name))
            for name in ("customers", "boxes", "visits", "payments", "tickets")
        },
        "snapshots": [
            {
                "day": int(day),
                "customers": int(row["size"]),
                "left_within_30_days": int(row["sum"]),
                "rate": round(float(row["mean"]), 4),
            }
            for day, row in monthly.iterrows()
        ],
    }


def scores_for(rows: pd.DataFrame, scores: np.ndarray) -> dict[str, object]:
    y = labels(rows)
    k = SLOTS * rows["snapshot"].nunique()
    precision, recall = at_k(y, scores, k)
    return {
        "average_precision": round(average_precision(y, scores), 3),
        "roc_auc": round(roc_auc(y, scores), 3),
        f"precision_at_{k}": round(precision, 3),
        f"recall_at_{k}": round(recall, 3),
    }


def compare_payload() -> dict[str, object]:
    _, rows, _ = split()
    y = labels(rows)
    chance, rule = predict(fitted(), rows), rule_score(rows)
    gain, low, high = interval_for_gain(rows, chance, rule)
    return {
        "customers": len(rows),
        "leavers": int(y.sum()),
        "say_nobody_leaves": {"accuracy": round(1 - float(y.mean()), 3), "recall": 0.0},
        "random_order": {"average_precision": round(float(y.mean()), 3)},
        "longest_quiet_first": scores_for(rows, rule),
        "logistic_regression": scores_for(rows, chance),
        "boosted_trees": scores_for(rows, predict(boosted(), rows)),
        "gain_in_average_precision": {
            "gain": round(gain, 3),
            "interval_95": [round(low, 3), round(high, 3)],
        },
    }


def leaks_payload() -> list[dict[str, object]]:
    return [
        {
            "mistake": r.name,
            "score_you_would_report": round(r.claimed, 3),
            "score_after_launch": round(r.live, 3),
            "score_of_the_honest_model": round(r.honest, 3),
        }
        for r in leak_results()
    ]


def audit_payload() -> list[dict[str, object]]:
    """ROC AUC of each feature alone, flipped if low values are the risky ones."""
    peek = Peek(future_tickets=True, todays_customer_table=True)
    honest, leaky = (months(build_table(p), TRAIN) for p in (Peek(), peek))

    def alone(rows: pd.DataFrame, name: str) -> float:
        values = np.asarray(rows[name].fillna(rows[name].median()), dtype=float)
        score = roc_auc(labels(rows), values)
        return round(max(score, 1 - score), 3)

    return [
        {
            "feature": name,
            "as_known_that_day": alone(honest, name),
            "as_first_built": alone(leaky, name),
        }
        for name in [*NUMERIC, "email_opt_in"]
    ]


def splits_payload() -> dict[str, float]:
    return {name: round(value, 3) for name, value in split_comparison().items()}


def calibration_payload() -> dict[str, object]:
    _, rows, _ = split()
    y = labels(rows)
    plain, balanced = predict(fitted(), rows), predict(fitted(balanced=True), rows)
    return {
        "plain": calibration_table(y, plain),
        "class_weight_balanced": calibration_table(y, balanced),
        "average_precision": {
            "plain": round(average_precision(y, plain), 3),
            "class_weight_balanced": round(average_precision(y, balanced), 3),
        },
        "brier": {
            "plain": round(brier(y, plain), 4),
            "class_weight_balanced": round(brier(y, balanced), 4),
            "always_the_base_rate": round(float(y.mean() * (1 - y.mean())), 4),
        },
    }


def policies(money: Economics) -> list[Outcome]:
    _, rows, _ = split()
    y = labels(rows)
    chance, balanced = predict(fitted(), rows), predict(fitted(balanced=True), rows)
    worth_it = chance >= money.threshold
    return [
        outcome("call nobody", y, np.zeros(len(y), dtype=bool), money),
        outcome("call everybody", y, np.ones(len(y), dtype=bool), money),
        outcome(
            f"longest quiet, {SLOTS} a month",
            y,
            top_each_month(rows, rule_score(rows), SLOTS),
            money,
        ),
        outcome("model at 0.5", y, chance >= 0.5, money),
        outcome(
            f"model, top {SLOTS} a month",
            y,
            top_each_month(rows, chance, SLOTS),
            money,
        ),
        outcome("model at the break-even point", y, worth_it, money),
        outcome("balanced model at 0.5", y, balanced >= 0.5, money),
        outcome("balanced model at break-even", y, balanced >= money.threshold, money),
    ]


def policies_payload(money: Economics) -> dict[str, object]:
    return {
        "economics": money.model_dump(),
        "break_even_probability": round(money.threshold, 4),
        "policies": [
            {
                "policy": o.policy,
                "calls": o.calls,
                "leavers_reached": o.leavers_reached,
                "precision": round(o.precision, 3),
                "profit_pounds": round(o.profit),
            }
            for o in policies(money)
        ],
    }


def explain_payload() -> list[dict[str, object]]:
    """How the odds of leaving multiply when a feature rises by one usual step."""
    model = fitted()
    names = model.named_steps["columns"].get_feature_names_out()
    weights = model.named_steps["model"].coef_[0]
    pairs = [
        (str(name).removeprefix("numeric__"), float(weight))
        for name, weight in zip(names, weights)
        if str(name).startswith("numeric__") and "indicator" not in str(name)
    ]
    return [
        {"feature": name, "odds_multiply_by": round(float(np.exp(weight)), 2)}
        for name, weight in sorted(pairs, key=lambda pair: -abs(pair[1]))
    ]


def segments_payload() -> list[dict[str, object]]:
    _, rows, _ = split()
    scored = rows.assign(predicted=predict(fitted(), rows))
    out = []
    for column in ("plan", "channel"):
        for value, part in scored.groupby(column):
            out.append(
                {
                    "segment": f"{column}={value}",
                    "customers": len(part),
                    "predicted": round(float(part["predicted"].mean()), 4),
                    "happened": round(float(part["churned"].mean()), 4),
                    "roc_auc": round(
                        roc_auc(labels(part), np.asarray(part["predicted"])), 3
                    ),
                }
            )
    return out


def final_payload(money: Economics) -> dict[str, object]:
    """Refit on all earlier months, then score the test months once."""
    _, _, rows = split()
    y, chance = labels(rows), predict(fitted(final=True), rows)
    result = outcome("break-even", y, chance >= money.threshold, money)
    return {
        "customers": len(rows),
        "leavers": int(y.sum()),
        "base_rate": round(float(y.mean()), 3),
        "longest_quiet_first": scores_for(rows, rule_score(rows)),
        "logistic_regression": scores_for(rows, chance),
        "calibration": calibration_table(y, chance),
        "at_break_even": {
            "calls": result.calls,
            "precision": round(result.precision, 3),
            "profit_pounds": round(result.profit),
        },
    }


def smoke() -> dict[str, object]:
    def check(condition: bool, message: str) -> None:
        if not condition:
            raise SystemExit(f"smoke: {message}")

    table = build_table()
    check(table["tickets_28d"].tolist() == tickets_by_sql(table), "SQL matches pandas")
    leaks = {r.name: r for r in leak_results()}
    for name in ("future tickets", "overwritten column", "encoding before the split"):
        check(leaks[name].claimed > leaks[name].honest + 0.01, f"{name} looks better")
        check(leaks[name].live < leaks[name].honest - 0.01, f"{name} is worse live")
    small = leaks["scaling before the split"]
    check(abs(small.inflation) < 0.005, "scaling early changes little here")
    _, rows, _ = split()
    gain, low, _ = interval_for_gain(
        rows, predict(fitted(), rows), rule_score(rows), runs=100
    )
    check(gain > 0 and low > 0, "the model beats today's rule")
    by_name = {o.policy: o for o in policies(Economics())}
    check(by_name["model at 0.5"].calls < 10, "0.5 calls almost nobody")
    best = max(by_name.values(), key=lambda o: o.profit)
    check(best.policy.startswith("model"), "the plain model earns the most")
    check(by_name["balanced model at break-even"].profit < 0, "false probabilities")
    return {"best_policy": best.policy, "leaks_found": len(leaks) - 1, "ok": True}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("tables", "compare", "leaks", "audit", "splits", "calibration"):
        sub.add_parser(name)
    for name in ("policies", "final"):
        money = sub.add_parser(name)
        money.add_argument("--call-cost", type=float, default=6.0)
        money.add_argument("--save-rate", type=float, default=0.2)
        money.add_argument("--value-saved", type=float, default=300.0)
    sub.add_parser("explain")
    sub.add_parser("segments")
    sub.add_parser("smoke", help="run everything with assertions")
    args = parser.parse_args(argv)

    payload: object
    if args.command in ("policies", "final"):
        try:
            economics = Economics(
                call_cost=args.call_cost,
                save_rate=args.save_rate,
                value_saved=args.value_saved,
            )
        except ValueError as error:
            raise SystemExit(f"invalid economics: {error}") from error
        payload = (
            policies_payload(economics)
            if args.command == "policies"
            else final_payload(economics)
        )
    else:
        payload = {
            "tables": tables_payload,
            "compare": compare_payload,
            "leaks": leaks_payload,
            "audit": audit_payload,
            "splits": splits_payload,
            "calibration": calibration_payload,
            "explain": explain_payload,
            "segments": segments_payload,
            "smoke": smoke,
        }[args.command]()
    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
