"""Week 43 lab: assignment, statistics, validity checks and decisions."""

from __future__ import annotations

import json
from functools import cache
from math import isclose, sqrt
from random import Random

import pytest
from pydantic import ValidationError

from labs.week_43.analyse import Report, analyse, decide
from labs.week_43.assign import assign, bucket
from labs.week_43.demo import main
from labs.week_43.plan import Plan, detectable_effect, load_plans, users_per_arm
from labs.week_43.replay import (
    Totals,
    daily_looks,
    difference,
    peek_check,
    segment_check,
    small_tests,
    unit_check,
)
from labs.week_43.simulate import Experiment, logged_view, simulate
from labs.week_43.stats import (
    Effect,
    Ratio,
    always_valid_interval,
    compare_requests,
    compare_users,
    compare_with_history,
    evidence,
    share_interval,
    srm_p_value,
)

PLANS = load_plans()


@cache
def experiment(name: str) -> Experiment:
    return simulate(PLANS[name])


@cache
def report(name: str) -> Report:
    return analyse(experiment(name))


def points(value: float) -> float:
    return round(value * 100, 2)


# --- assignment ---------------------------------------------------------------


def test_assignment_is_sticky_and_close_to_the_planned_split() -> None:
    arms = [assign("demo", f"u{i}") for i in range(20_000)]
    assert arms == [assign("demo", f"u{i}") for i in range(20_000)]
    assert srm_p_value(arms.count("control"), arms.count("treatment")) > 0.0005


def test_two_experiments_split_users_independently() -> None:
    users = [f"u{i}" for i in range(20_000)]
    both = sum(
        assign("first", u) == "treatment" and assign("second", u) == "treatment"
        for u in users
    )
    assert abs(both / len(users) - 0.25) < 0.015


def test_a_ramp_never_moves_a_user_back_to_control() -> None:
    for i in range(3000):
        arms = [assign("ramp", f"u{i}", share) for share in (0.01, 0.1, 0.5, 1.0)]
        assert arms == sorted(arms)  # "control" sorts before "treatment"
        assert 0 <= bucket("ramp", f"u{i}") < 10_000
    with pytest.raises(ValueError):
        assign("ramp", "u1", 1.5)


# --- planning -----------------------------------------------------------------


def test_sample_size_matches_the_rule_of_thumb() -> None:
    needed = users_per_arm(0.42, 0.02)
    assert needed == 6923
    assert abs(needed / (16 * 0.42**2 / 0.02**2) - 1) < 0.03
    assert isclose(detectable_effect(0.42, needed), 0.02, rel_tol=1e-3)


def test_half_the_effect_needs_four_times_the_users() -> None:
    ratio = users_per_arm(0.42, 0.01) / users_per_arm(0.42, 0.02)
    assert isclose(ratio, 4, rel_tol=0.01)


def test_sample_size_rejects_impossible_inputs() -> None:
    for sd, effect in ((0.0, 0.02), (0.4, 0.0)):
        with pytest.raises(ValueError):
            users_per_arm(sd, effect)


def test_plan_needs_a_margin_only_for_non_inferiority() -> None:
    raw = PLANS["small-model"].model_dump()
    with pytest.raises(ValidationError):
        Plan.model_validate({**raw, "margin": None})
    with pytest.raises(ValidationError):
        Plan.model_validate({**raw, "rule": "superiority"})


# --- statistics ---------------------------------------------------------------


def test_delta_method_agrees_with_resampling_users() -> None:
    rows = experiment("same-same").rows[:1500]
    ratio = Ratio([r.resolved for r in rows], [r.requests for r in rows])
    rng = Random(1)
    means = []
    for _ in range(400):
        pick = rng.choices(rows, k=len(rows))
        means.append(sum(r.resolved for r in pick) / sum(r.requests for r in pick))
    centre = sum(means) / len(means)
    boot = sqrt(sum((m - centre) ** 2 for m in means) / (len(means) - 1))
    assert isclose(compare_users(ratio, ratio).se / sqrt(2), boot, rel_tol=0.12)


def test_user_and_request_methods_agree_when_everyone_asks_once() -> None:
    rng = Random(2)
    a, b = (
        Ratio([float(rng.random() < p) for _ in range(4000)], [1.0] * 4000)
        for p in (0.6, 0.62)
    )
    assert isclose(compare_users(a, b).se, compare_requests(a, b).se, rel_tol=0.01)


def test_counting_requests_understates_the_uncertainty() -> None:
    e = experiment("same-same")
    a, b = (
        Ratio([r.resolved for r in rows], [r.requests for r in rows])
        for rows in (e.arm("control"), e.arm("treatment"))
    )
    assert compare_users(a, b).se > 1.3 * compare_requests(a, b).se


def test_running_totals_match_the_full_calculation() -> None:
    e = experiment("cite-steps")
    treated = {r.user_id for r in e.arm("treatment")}
    last = daily_looks(list(e.rows), treated)[-1]
    raw = report("cite-steps").raw
    assert isclose(last.diff, raw.diff) and isclose(last.se, raw.se, rel_tol=1e-6)


def test_history_adjustment_is_harmless_without_history() -> None:
    a, b = Ratio([1, 0, 2], [1, 1, 3]), Ratio([1, 1, 2], [1, 1, 3])
    effect, removed = compare_with_history(a, b, [0, 0, 0], [0, 0, 0])
    assert effect == compare_users(a, b) and removed == 0
    with pytest.raises(ValueError):
        compare_with_history(a, b, [0], [0, 0, 0])


def test_history_adjustment_removes_a_head_start() -> None:
    # The outcome is exactly the history, so the whole difference is a head start.
    past_a, past_b = [0.0, 1.0, 2.0, 3.0], [1.0, 2.0, 3.0, 4.0]
    a, b = Ratio(past_a, [1.0] * 4), Ratio(past_b, [1.0] * 4)
    effect, _ = compare_with_history(a, b, past_a, past_b)
    assert isclose(effect.diff, 0.0, abs_tol=1e-12)


def test_srm_check() -> None:
    assert srm_p_value(5000, 5000) == 1
    assert srm_p_value(5000, 5100) > 0.05
    assert srm_p_value(50_000, 51_000) < 0.005  # the same ratio, more users
    assert srm_p_value(9000, 1000, treatment_share=0.1) == 1
    with pytest.raises(ValueError):
        srm_p_value(0, 0)


def test_always_valid_interval_matches_the_evidence_and_is_wider() -> None:
    diff, se, scale = 0.025, 0.007, 0.02
    low, high = always_valid_interval(diff, se, scale)
    fixed = Effect(0.6, 0.625, diff, se).interval()
    assert low < fixed[0] and high > fixed[1]
    edge = diff - low
    assert isclose(evidence(edge, se, scale), 20, rel_tol=1e-9)
    assert (evidence(diff, se, scale) >= 20) == (low > 0)


def test_share_interval() -> None:
    low, high = share_interval(97, 200)
    assert low < 0.5 < high
    assert share_interval(134, 200)[0] > 0.5
    with pytest.raises(ValueError):
        share_interval(3, 2)


def test_totals_and_difference() -> None:
    a, b = Totals(), Totals()
    for top, bottom in ((1, 1), (0, 1), (2, 3)):
        a.add(top, bottom)
        b.add(top, bottom)
    assert difference(a, b).diff == 0 and difference(a, b).p_value == 1


# --- decisions ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "verdict"),
    [
        ("warm-tone", "do not ship"),
        ("cite-steps", "ship"),
        ("small-model", "ship"),
        ("long-context", "do not ship"),
        ("new-greeting", "inconclusive"),
        ("same-same", "inconclusive"),
    ],
)
def test_verdicts(name: str, verdict: str) -> None:
    assert report(name).verdict == verdict


@pytest.mark.parametrize("name", list(PLANS))
def test_interval_contains_the_true_effect(name: str) -> None:
    low, high = report(name).primary.interval()
    assert low < experiment(name).true_lift < high


def test_missing_users_turn_a_loss_into_an_apparent_win() -> None:
    whole = experiment("long-context")
    broken = analyse(logged_view(whole))
    assert broken.verdict == "invalid"
    assert broken.raw.interval()[0] > 0.05
    assert whole.true_lift < 0 and report("long-context").primary.interval()[1] < 0


def test_small_model_needs_its_larger_sample() -> None:
    fewer = PLANS["small-model"].model_copy(update={"users": 16_000})
    assert analyse(simulate(fewer)).verdict == "inconclusive"


def _effect(diff: float, se: float) -> Effect:
    return Effect(1.0, 1.0 + diff, diff, se)


def test_decision_order() -> None:
    plan = PLANS["cite-steps"]
    calm, slow = _effect(0.0, 0.01), _effect(1.5, 0.01)
    gain, loss = _effect(0.03, 0.005), _effect(-0.03, 0.005)
    assert decide(plan, 1e-6, gain, calm, calm)[0] == "invalid"
    assert decide(plan, 0.4, gain, slow, calm)[0] == "do not ship"
    assert decide(plan, 0.4, loss, calm, calm)[0] == "do not ship"
    assert decide(plan, 0.4, gain, calm, calm)[0] == "ship"
    assert decide(plan, 0.4, _effect(0.0, 0.01), calm, calm)[0] == "inconclusive"
    cheap = PLANS["small-model"]
    assert decide(cheap, 0.4, _effect(-0.01, 0.004), calm, calm)[0] == "ship"
    assert decide(cheap, 0.4, _effect(-0.01, 0.01), calm, calm)[0] == "inconclusive"
    assert decide(cheap, 0.4, _effect(-0.02, 0.005), calm, calm)[0] == "inconclusive"
    assert decide(cheap, 0.4, _effect(-0.05, 0.005), calm, calm)[0] == "do not ship"


# --- replayed A/A tests -------------------------------------------------------


def test_counting_requests_raises_false_alarms() -> None:
    result = unit_check(PLANS["same-same"], runs=400)
    assert result.by_request > 0.12 and result.by_user < 0.09


def test_peeking_raises_false_alarms() -> None:
    result = peek_check(PLANS["same-same"], runs=300)
    assert result.stop_at_first_p05 > 0.15
    assert result.final_look_only < 0.09 and result.always_valid < 0.05


def test_many_segments_raise_false_alarms() -> None:
    assert 0.35 < segment_check(PLANS["same-same"], runs=200) < 0.6


def test_small_tests_exaggerate_their_wins() -> None:
    result = small_tests(experiment("cite-steps"), runs=300)
    assert result.share_significant < 0.35
    assert result.average_winner > 1.5 * result.true_lift


# --- numbers quoted in the lessons --------------------------------------------


def test_headline_numbers() -> None:
    warm, cite, cheap = (report(n) for n in ("warm-tone", "cite-steps", "small-model"))
    assert (points(warm.primary.diff), points(warm.thumbs.diff)) == (-1.97, 13.22)
    assert [points(x) for x in warm.primary.interval()] == [-3.22, -0.72]
    assert points(cite.primary.diff) == 2.33
    assert [points(x) for x in cite.primary.interval()] == [1.07, 3.6]
    assert points(cheap.primary.diff) == -0.84
    assert [points(x) for x in cheap.primary.interval()] == [-1.82, 0.15]
    broken = analyse(logged_view(experiment("long-context")))
    assert broken.users == (7955, 7418) and points(broken.raw.diff) == 7.94
    assert points(report("long-context").primary.diff) == -2.19
    greeting = experiment("new-greeting")
    treated = {r.user_id for r in greeting.arm("treatment")}
    looks = daily_looks(list(greeting.rows), treated)
    assert points(looks[1].diff) == 4.81 and round(looks[1].p_value, 4) == 0.0044
    assert points(looks[-1].diff) == 0.75 and looks[-1].p_value > 0.2


def test_cli(capsys: pytest.CaptureFixture[str]) -> None:
    commands = (
        ["plans"],
        ["size", "--effect", "0.01"],
        ["assign", "warm-tone", "u000007"],
        ["run", "long-context", "--logged"],
        ["run", "small-model", "--users", "2000"],
        ["days", "cite-steps"],
        ["replay", "--runs", "5"],
        ["smoke"],
    )
    for command in commands:
        assert main(command) == 0
        assert json.loads(capsys.readouterr().out)
    for bad in (["run", "nope"], ["run", "warm-tone", "--users", "3"]):
        with pytest.raises(SystemExit):
            main(bad)
