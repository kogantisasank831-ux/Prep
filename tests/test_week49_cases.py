"""Week 49: the claims made in the lessons, checked against the lab."""

import re
import tomllib
from fractions import Fraction
from pathlib import Path

import pytest

from labs.week_49 import chance, estimate, logic, money
from labs.week_49.breakdown import mix_and_rate, product_parts, share_of_change
from labs.week_49.cases import CASES, select
from labs.week_49.demo import (
    evidence_payload,
    funnel_payload,
    look_payload,
    parser,
    parts_payload,
    run,
)
from labs.week_49.drill import guides, mock_round, prompts

ROOT = Path(__file__).resolve().parents[1]
LESSON = (ROOT / "content/weeks/week-49.md").read_text(encoding="utf-8")


def orders_change(case: str, base: str = "before") -> float:
    return select(case, "after").orders / select(case, base).orders - 1


def test_two_part_split_leaves_nothing_over() -> None:
    parts = product_parts(100, 0.2, 130, 0.15)
    assert parts.first == pytest.approx(5.25)
    assert parts.second == pytest.approx(-5.75)
    assert parts.change == pytest.approx(130 * 0.15 - 100 * 0.2)


def test_mix_can_lower_a_rate_that_no_group_lowered() -> None:
    before = {"old": (80.0, 24.0), "new": (20.0, 2.0)}
    after = {"old": (80.0, 24.0), "new": (80.0, 8.0)}
    parts = mix_and_rate(before, after)
    assert parts.second == pytest.approx(0)
    assert parts.first == pytest.approx(32 / 160 - 26 / 100)


def test_breakdown_rejects_bad_input() -> None:
    with pytest.raises(ValueError):
        mix_and_rate({"a": (1.0, 1.0)}, {"b": (1.0, 1.0)})
    with pytest.raises(ValueError):
        mix_and_rate({"a": (0.0, 0.0)}, {"a": (1.0, 1.0)})
    with pytest.raises(ValueError):
        share_of_change({"a": 1.0}, {"a": 1.0})


def test_case_1_is_payment_on_android_everywhere() -> None:
    assert orders_change("case-1") == pytest.approx(-0.153, abs=0.002)
    platforms = look_payload("case-1", "platform")
    assert platforms["android"]["change_on_last_week"] == pytest.approx(-24.8, abs=0.1)
    assert abs(platforms["ios"]["change_on_last_week"]) < 2
    assert abs(platforms["web"]["change_on_last_week"]) < 2
    cities = look_payload("case-1", "city")
    assert all(-17 < c["change_on_last_week"] < -13 for c in cities.values())
    funnel = funnel_payload("case-1", {"platform": "android"})
    assert funnel["checkouts to orders"] == {"last_week": 87.6, "this_week": 66.4}
    for step in ("sessions to carts", "carts to checkouts"):
        assert abs(funnel[step]["last_week"] - funnel[step]["this_week"]) < 0.5


def test_case_2_is_who_came_and_not_how_they_behaved() -> None:
    assert orders_change("case-2") > 0.09
    points = parts_payload("case-2")["conversion_change_in_points"]
    assert points["customer"] == {
        "from_who_came": -3.81,
        "from_how_they_behaved": -0.06,
    }
    assert points["platform"]["from_how_they_behaved"] == pytest.approx(-3.87)
    customers = look_payload("case-2", "customer")
    for group in customers.values():
        assert abs(group["conversion"][1] - group["conversion"][2]) < 0.25


def test_case_3_looks_like_case_1_until_you_open_the_ledger() -> None:
    assert abs(orders_change("case-1") - orders_change("case-3")) < 0.01
    ios = look_payload("case-3", "platform")["ios"]
    assert ios["change_on_last_week"] == pytest.approx(-55.5, abs=0.1)
    assert ios["payment_ledger"][2] == pytest.approx(ios["payment_ledger"][1], rel=0.02)
    funnel = funnel_payload("case-3", {"platform": "ios"})
    assert funnel["checkouts to orders"]["this_week"] < 45
    for case in ("case-1", "case-2", "case-4"):
        week = select(case, "after")
        assert week.orders == week.ledger_orders


def test_case_4_is_the_wrong_comparison() -> None:
    assert orders_change("case-4") == pytest.approx(-0.226, abs=0.002)
    assert abs(orders_change("case-4", "usual")) < 0.01
    for city in look_payload("case-4", "city").values():
        assert abs(city["change_on_usual"]) < 2


def test_unknown_case_is_rejected() -> None:
    with pytest.raises(ValueError):
        select("case-9", "after")
    assert all(case.answer and len(case.calendar) >= 2 for case in CASES.values())


def test_coupon_and_mixed_result() -> None:
    offer = money.WIN_BACK
    assert money.naive_profit(offer) == pytest.approx(108_000)
    assert money.true_profit(offer) == pytest.approx(-84_000)
    needed = money.later_value_needed(offer)
    assert needed == pytest.approx(210)
    assert money.true_profit(offer, needed) == pytest.approx(0)
    assert money.combined(0.03, -0.05) == pytest.approx(-0.0215)
    # The lesson's profit version: basket 500, margin 20%, delivery 40 an order.
    old, new = 500 * 0.2 - 40, 1.03 * (475 * 0.2 - 40)
    assert new / old - 1 == pytest.approx(-0.056, abs=0.001)
    with pytest.raises(ValueError):
        money.Offer(10, 0.5, 0.4, 1, 1)


def test_estimates_reach_the_published_figure() -> None:
    a = estimate.combine(estimate.FLIGHTS_BY_PASSENGERS)
    b = estimate.combine(estimate.FLIGHTS_BY_RUNWAY)
    assert (round(a.middle), round(b.middle)) == (347, 379)
    assert round(estimate.FLIGHTS_PUBLISHED) == 385
    assert a.low < estimate.FLIGHTS_PUBLISHED < a.high
    assert b.low < estimate.FLIGHTS_PUBLISHED < b.high
    assert estimate.agree(a, b)
    worst = estimate.worst_case(estimate.FLIGHTS_BY_PASSENGERS)
    assert worst.low < a.low and worst.high > a.high
    assert round(estimate.combine(estimate.RIDERS).middle, -1) == 990
    with pytest.raises(ValueError):
        estimate.Guess("zero", 0, 1)


@pytest.mark.parametrize("name", sorted(chance.PUZZLES))
def test_played_games_match_exact_answers(name: str) -> None:
    found = chance.play(name)
    assert abs(found.played - found.exact) < 4 * found.error


def test_exact_probability_answers() -> None:
    assert chance.switch_wins() == Fraction(2, 3)
    assert chance.switch_wins(100, 98) == Fraction(99, 100)
    assert chance.odd_coin(10, 3) == Fraction(8, 17)
    assert (chance.flips_until("HH"), chance.flips_until("HT")) == (6, 4)
    assert chance.first_to_appear("HHT", "HTT") == Fraction(2, 3)
    assert chance.reroll_value(2) == Fraction(17, 4)
    assert chance.collect_all(6) == Fraction(147, 10)
    assert chance.shared_birthday(22) < Fraction(1, 2) < chance.shared_birthday(23)
    assert float(chance.as_extreme(8, 10)) == pytest.approx(0.109, abs=0.001)
    assert chance.as_extreme(5, 10) == 1
    assert chance.meet(Fraction(1, 4)) == Fraction(7, 16)


def test_logic_answers_and_twists() -> None:
    assert logic.egg_drops(2, 100) == 14
    assert logic.egg_drops(3, 100) == 9
    assert logic.egg_drops(1, 100) == 100
    assert logic.floors_covered(2, 13) == 91
    assert [logic.weighings(n) for n in (1, 3, 9, 10, 27)] == [0, 1, 2, 3, 3]
    path = logic.pour((3, 5), 4)
    assert path is not None and len(path) == 7
    assert logic.pour((4, 6), 5) is None
    assert logic.bananas_delivered(3000, 1000, 1000) == Fraction(1600, 3)
    assert logic.bananas_delivered(1000, 1000, 1000) == 0
    assert logic.horses_always_work()
    assert [n for n in range(1, 13) if not logic.first_player_wins(n, 3)] == [4, 8, 12]


def test_evidence_matches_the_lesson_table() -> None:
    assert evidence_payload()["listed_by"] == {
        "case": 6,
        "probability": 5,
        "estimation": 2,
        "brainteasers": 2,
    }
    for guide in guides():
        cells = [
            f"{value}%" if value else "–"
            for value in (
                guide.case,
                guide.probability,
                guide.estimation,
                guide.brainteasers,
            )
        ]
        row = f"| [{guide.company}]({guide.url}) | " + " | ".join(cells) + " |"
        assert row in LESSON, row
    raw = tomllib.loads((ROOT / "labs/week_49/data/evidence.toml").read_text())
    reviewed = re.search(r"^last_reviewed: (\S+)$", LESSON, re.MULTILINE)
    assert reviewed and str(raw["checked"]) == reviewed.group(1)


def test_drill_prompts() -> None:
    everything = prompts()
    assert len(everything) == 22
    assert len({p.text for p in everything}) == 22
    assert [p.kind for p in mock_round(1)] == ["case", "estimate", "chance"]
    assert mock_round(3) == mock_round(3)
    with pytest.raises(ValueError):
        prompts("riddle")


def test_every_command_in_the_lesson_runs() -> None:
    commands = re.findall(r"^python -m labs\.week_49\.demo (.+)$", LESSON, re.M)
    assert len(commands) >= 15
    for command in commands:
        assert run(parser().parse_args(command.split("#")[0].split()))
