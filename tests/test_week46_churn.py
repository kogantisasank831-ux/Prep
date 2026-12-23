"""Week 46 lab: point-in-time features, metrics, leakage and decisions."""

from __future__ import annotations

import json

import numpy as np
import pytest
from pydantic import ValidationError
from sklearn.metrics import (  # type: ignore[import-untyped]
    average_precision_score,
    brier_score_loss,
    roc_auc_score,
)

from labs.week_46.decide import (
    Economics,
    interval_for_gain,
    outcome,
    top_each_month,
)
from labs.week_46.demo import main, policies
from labs.week_46.features import (
    HORIZON,
    Peek,
    build_table,
    labels,
    snapshot,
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
    TEST,
    TRAIN,
    VALIDATION,
    boosted,
    check_split,
    fitted,
    leak_results,
    predict,
    rule_score,
    split,
    split_comparison,
)
from labs.week_46.simulate import PRICE_RISE_DAY, Warehouse, build_warehouse

# --- features and labels --------------------------------------------------------


def test_features_do_not_change_when_the_future_is_deleted() -> None:
    """The strongest leakage test there is: hide everything after the snapshot."""
    full, day = build_warehouse(), 210

    past = Warehouse(
        customers=full.customers,
        boxes=full.boxes[full.boxes["day"] <= day],
        visits=full.visits[full.visits["day"] <= day],
        payments=full.payments[full.payments["day"] <= day],
        tickets=full.tickets[full.tickets["day"] <= day],
        cancellations=full.cancellations[full.cancellations["day"] <= day],
    )
    seen = snapshot(full, day).drop(columns="churned")
    assert seen.equals(snapshot(past, day).drop(columns="churned"))
    peek = Peek(future_tickets=True)
    leaky = snapshot(full, day, peek).drop(columns="churned")
    assert not leaky.equals(snapshot(past, day, peek).drop(columns="churned"))


def test_rows_are_active_customers_and_labels_cover_the_next_30_days() -> None:
    warehouse, day = build_warehouse(), 210
    rows = snapshot(warehouse, day).set_index("customer_id")
    closed = warehouse.cancellations.set_index("customer_id")["day"]
    assert rows.index.is_unique
    assert not rows.index.isin(closed[closed <= day].index).any()
    inside = set(closed[(closed > day) & (closed <= day + HORIZON)].index)
    assert set(rows.index[rows["churned"] == 1]) == inside & set(rows.index)


def test_sql_and_pandas_agree() -> None:
    table = build_table()
    assert table["tickets_28d"].tolist() == tickets_by_sql(table)


def test_the_overwritten_column_is_only_wrong_for_people_who_left() -> None:
    people = build_warehouse().customers
    changed = people["email_opt_in"] != people["email_opt_in_at_signup"]
    left = people["customer_id"].isin(build_warehouse().cancellations["customer_id"])
    assert changed.any() and left[changed].all()
    assert not people.loc[left, "email_opt_in"].any()


# --- metrics ----------------------------------------------------------------------


@pytest.mark.parametrize("seed", range(4))
def test_metrics_match_scikit_learn_with_and_without_ties(seed: int) -> None:
    rng = np.random.default_rng(seed)
    y = (rng.random(400) < 0.1).astype(int)
    scores = rng.random(400) * 0.5 + y * 0.2
    for s in (scores, np.round(scores, 1)):
        assert average_precision(y, s) == pytest.approx(average_precision_score(y, s))
        assert roc_auc(y, s) == pytest.approx(roc_auc_score(y, s))
        assert brier(y, s) == pytest.approx(brier_score_loss(y, s))


def test_metric_edges() -> None:
    y = np.array([1, 0, 1, 0])
    assert at_k(y, np.array([0.9, 0.8, 0.7, 0.1]), 2) == (0.5, 0.5)
    assert average_precision(y, np.ones(4)) == 0.5  # no ranking: the base rate
    assert roc_auc(y, np.ones(4)) == 0.5
    groups = calibration_table(y, np.array([0.9, 0.1, 0.8, 0.2]), groups=2)
    assert [g["happened"] for g in groups] == [0.0, 1.0]
    with pytest.raises(ValueError):
        at_k(y, np.ones(4), 5)
    with pytest.raises(ValueError):
        roc_auc(np.zeros(3), np.ones(3))
    with pytest.raises(ValueError):
        brier(y, np.ones(3))


# --- splits and leaks -------------------------------------------------------------


def test_training_labels_are_known_before_the_next_period() -> None:
    for earlier, later in ((TRAIN, VALIDATION), (VALIDATION, TEST)):
        check_split(earlier, later)
    with pytest.raises(ValueError):
        check_split((60, 90), (110,))


def test_leaks_look_better_and_work_worse() -> None:
    results = {r.name: r for r in leak_results()}
    expected = {
        "none": (0.106, 0.106),
        "future tickets": (0.210, 0.091),
        "overwritten column": (0.238, 0.064),
        "encoding before the split": (0.124, 0.086),
        "scaling before the split": (0.106, 0.106),
    }
    assert set(results) == set(expected)
    for name, (claimed, live) in expected.items():
        assert results[name].claimed == pytest.approx(claimed, abs=0.006), name
        assert results[name].live == pytest.approx(live, abs=0.006), name


def test_most_customers_sit_on_both_sides_of_a_random_split() -> None:
    result = split_comparison()
    assert result["customers_in_both_halves"] > 0.9
    # Here the damage is small. The lesson says so rather than claiming a disaster.
    assert 0 < result["random_split_auc"] - result["time_split_auc"] < 0.03


# --- the model and the decision ---------------------------------------------------


def test_headline_scores() -> None:
    _, rows, last = split()
    y, chance, rule = labels(rows), predict(fitted(), rows), rule_score(rows)
    assert (len(rows), int(y.sum())) == (18430, 580)
    assert average_precision(y, chance) == pytest.approx(0.106, abs=0.004)
    assert average_precision(y, rule) == pytest.approx(0.069, abs=0.002)
    assert roc_auc(y, chance) == pytest.approx(0.756, abs=0.004)
    final = predict(fitted(final=True), last)
    assert average_precision(labels(last), final) == pytest.approx(0.100, abs=0.004)
    trees = average_precision(y, predict(boosted(), rows))
    assert trees < average_precision(y, chance)  # nothing here needs trees
    gain, low, high = interval_for_gain(rows, chance, rule, runs=150)
    assert 0 < low < gain < high


def test_balanced_weights_keep_the_order_and_ruin_the_probabilities() -> None:
    _, rows, _ = split()
    y = labels(rows)
    plain, balanced = predict(fitted(), rows), predict(fitted(balanced=True), rows)
    assert abs(roc_auc(y, plain) - roc_auc(y, balanced)) < 0.01
    assert balanced.mean() > 10 * y.mean()
    assert brier(y, balanced) > 4 * brier(y, plain)


def test_the_price_rise_makes_the_model_too_calm_about_classic() -> None:
    _, rows, _ = split()
    assert min(VALIDATION) >= PRICE_RISE_DAY > max(TRAIN)
    scored = rows.assign(p=predict(fitted(), rows)).groupby("plan")
    gap = scored["churned"].mean() - scored["p"].mean()
    assert gap["Classic"] > 0.01
    assert abs(gap["Family"]) < 0.005 and abs(gap["Taster"]) < 0.005


def test_policies_and_their_profit() -> None:
    money = Economics()
    assert money.threshold == pytest.approx(0.1)
    found = {o.policy: o for o in policies(money)}
    assert found["model at 0.5"].calls == 0
    assert found["call everybody"].profit == -75780
    assert found["longest quiet, 200 a month"].calls == 600
    top = found["model, top 200 a month"]
    assert top.profit == max(o.profit for o in found.values())
    assert top.profit == pytest.approx(2100, abs=300)
    assert found["balanced model at break-even"].profit < -50_000


def test_decision_helpers() -> None:
    _, rows, _ = split()
    picked = top_each_month(rows, rule_score(rows), 50)
    assert rows[picked].groupby("snapshot").size().tolist() == [50, 50, 50]
    result = outcome(
        "all", np.array([1, 0, 0]), np.ones(3, dtype=bool), Economics(call_cost=10)
    )
    assert (result.calls, result.leavers_reached, result.profit) == (3, 1, 30)
    with pytest.raises(ValueError):
        top_each_month(rows, rule_score(rows), 0)
    with pytest.raises(ValidationError):
        Economics(save_rate=1.5)


@pytest.mark.parametrize(
    "command", ["tables", "audit", "explain", "segments", "policies"]
)
def test_cli(command: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([command]) == 0
    assert json.loads(capsys.readouterr().out)


def test_cli_refuses_bad_economics() -> None:
    with pytest.raises(SystemExit):
        main(["policies", "--save-rate", "2"])
