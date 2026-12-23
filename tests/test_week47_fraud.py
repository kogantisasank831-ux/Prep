"""Week 47 lab: splits by hand, the contenders, and one test for each claim."""

from __future__ import annotations

import json

import numpy as np
import pytest
from sklearn.tree import DecisionTreeClassifier  # type: ignore[import-untyped]

from labs.week_46.metrics import average_precision
from labs.week_47.by_hand import TinyBoost, best_split, gini
from labs.week_47.demo import TEN_AMOUNTS, TEN_LABELS, by_hand_payload, main
from labs.week_47.models import (
    LABEL_DELAY,
    NAMES,
    TEST,
    TRAIN_END,
    TUNED,
    VALIDATION,
    between,
    build,
    chance,
    gain_interval,
    reviewed,
    trained,
    truth,
)
from labs.week_47.simulate import DAYS, NEW_SCAM_DAY, payments
from labs.week_47.studies import (
    FOLDS,
    averaging,
    beyond_the_data,
    imbalance,
    importance,
    rounds,
    tune,
    weeks,
)

# --- by hand ----------------------------------------------------------------------


def test_gini() -> None:
    assert gini(0, 4) == 0
    assert gini(5, 10) == 0.5
    assert gini(80, 100) == pytest.approx(0.32)
    with pytest.raises(ValueError):
        gini(3, 2)


def test_best_split_on_the_ten_payments() -> None:
    split = best_split(np.array(TEN_AMOUNTS), np.array(TEN_LABELS))
    assert split is not None
    assert split.threshold == 22.0
    assert split.gain == pytest.approx(0.48 - 0.6 * 4 / 9)
    assert best_split(np.ones(4), np.array([0, 1, 0, 1])) is None
    assert best_split(np.arange(4), np.zeros(4)) is None


@pytest.mark.parametrize("seed", range(5))
def test_best_split_matches_scikit_learn(seed: int) -> None:
    rng = np.random.default_rng(seed)
    x = rng.random(80)
    y = (x + rng.normal(0, 0.3, 80) > 0.6).astype(int)
    split = best_split(x, y)
    stump = DecisionTreeClassifier(max_depth=1).fit(x.reshape(-1, 1), y)
    assert split is not None
    assert split.threshold == pytest.approx(stump.tree_.threshold[0])


def test_tiny_boost_learns_and_is_close_to_the_library() -> None:
    result = by_hand_payload(sample=8000, trees=20)
    assert result["written_by_hand"] > 0.3
    assert result["written_by_hand"] == pytest.approx(result["scikit_learn"], abs=0.12)
    with pytest.raises(ValueError):
        TinyBoost(rounds=2).fit(np.ones((3, 1)), np.zeros(3))


# --- data and splits --------------------------------------------------------------


def test_payments_are_ordered_and_use_the_past_only() -> None:
    table = payments()
    assert table["time"].is_monotonic_increasing
    assert table["day"].between(0, DAYS - 1).all()
    assert table["fraud"].mean() == pytest.approx(0.0094, abs=0.0005)
    first = ~table["card"].duplicated()
    assert table.loc[first, "hours_since_last"].isna().all()
    assert (table.loc[first, "payments_last_hour"] == 0).all()
    scams = table[table["pattern"] == "refund scam"]
    assert scams["day"].min() >= NEW_SCAM_DAY > VALIDATION[1]
    # Recount one busy card by hand.
    card = table[table["card"] == table["card"].mode()[0]]
    times = card["time"].to_numpy()
    recount = [int(((times < t) & (times >= t - 1)).sum()) for t in times]
    assert card["payments_last_hour"].tolist() == recount


def test_labels_have_time_to_arrive() -> None:
    assert VALIDATION[0] - TRAIN_END >= LABEL_DELAY
    assert VALIDATION[1] <= TEST[0]
    for stop, start, end in FOLDS:
        assert start - stop >= LABEL_DELAY and end <= TRAIN_END


def test_reviews_respect_the_daily_budget() -> None:
    rows = between(*VALIDATION)
    picked = reviewed(rows, rows["amount"].to_numpy(), 40)
    assert set(rows[picked].groupby("day").size()) == {40}
    with pytest.raises(ValueError):
        reviewed(rows, rows["amount"].to_numpy(), 0)
    with pytest.raises(ValueError):
        build("magic")


# --- the claims in the lessons ----------------------------------------------------


def test_headline_scores() -> None:
    rows = between(*VALIDATION)
    assert (len(rows), int(truth(rows).sum())) == (18676, 158)
    expected = dict(zip(NAMES, (0.282, 0.227, 0.682, 0.674, 0.727)))
    scores = {name: chance(trained(name), rows) for name in NAMES}
    for name, value in expected.items():
        found = average_precision(truth(rows), scores[name])
        assert found == pytest.approx(value, abs=0.015), name
    _, low, high = gain_interval(rows, scores["boosting"], scores["random forest"])
    assert low < 0 < high  # untuned, the two cannot be told apart
    gain, low, _ = gain_interval(
        rows, scores["boosting, tuned"], scores["random forest"]
    )
    assert gain == pytest.approx(0.046, abs=0.02) and low > 0


def test_trees_that_disagree_average_better() -> None:
    everything, some = averaging()
    assert some["one_tree"] < everything["one_tree"]
    assert some["agreement_between_trees"] < everything["agreement_between_trees"]
    scores = some["average_precision_by_trees"]
    assert scores[1] < scores[5] < scores[20] < scores[100]
    assert scores[100] > everything["average_precision_by_trees"][100]


def test_rounds_fit_the_past_and_then_stop_helping() -> None:
    table = {(r["learning_rate"], r["l2"], r["rounds"]): r for r in rounds()}
    slow = [table[0.05, 0.0, n] for n in (10, 50, 200, 800)]
    assert [r["past"] for r in slow] == sorted(r["past"] for r in slow)
    assert table[0.05, 0.0, 800]["future"] < table[0.05, 0.0, 400]["future"]
    # Big steps on a rare class fall apart, on the past as well, and a penalty fixes it.
    assert table[0.3, 0.0, 200]["past"] < table[0.3, 0.0, 50]["past"] - 0.1
    assert table[0.3, 10.0, 200]["future"] > 0.7


def test_the_tuned_settings_are_the_ones_tuning_chose() -> None:
    best, second, *_ = tune()
    assert {k: best[k] for k in TUNED} == TUNED
    assert best["average_precision"] - second["average_precision"] < 0.02


def test_reweighting_does_not_improve_the_ranking() -> None:
    plain, weighted, copied, leaked = imbalance()
    for row in (weighted, copied):
        low, high = row["gain_interval"]
        assert low < 0 < high
        assert row["mean_predicted"] > 4 * row["happened"]
        assert row["brier"] > 2 * plain["brier"]
    assert leaked["average_precision"] > 0.99


def test_noise_fools_the_built_in_importance() -> None:
    table = {r["feature"]: r for r in importance()}
    for useful in ("online", "abroad", "new_shop"):
        assert table["noise"]["built_in"] > table[useful]["built_in"]
        assert table[useful]["shuffled_on_new_data"] > 0.03
    assert abs(table["noise"]["shuffled_on_new_data"]) < 0.015


def test_a_forest_cannot_continue_a_trend() -> None:
    *_, last_seen, soon, later = beyond_the_data()
    assert last_seen["forest"] == soon["forest"] == later["forest"]
    assert later["line"] == pytest.approx(later["true_trend"], abs=5)


def test_a_new_scam_gets_through_until_its_labels_arrive() -> None:
    before, arrives, after = weeks()
    assert before["frozen"] > 0.9
    assert arrives["frozen"] < 0.75
    assert arrives["refitted"] == pytest.approx(arrives["frozen"], abs=0.05)
    assert after["refitted_scams"] >= after["frozen_scams"]


@pytest.mark.parametrize("command", ["data", "split", "beyond"])
def test_cli(command: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([command]) == 0
    assert json.loads(capsys.readouterr().out)
