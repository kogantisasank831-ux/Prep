"""Week 37 mock design kit contracts: formulas, rubric, calibration, follow-ups, CLI."""

from __future__ import annotations

import math
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from labs.week_37.cases import CASE_IDS, CASES, get_case
from labs.week_37.demo import ANSWERS, load_answer, parse_inputs
from labs.week_37.estimates import (
    FORMULAS,
    batch_hours,
    concurrency,
    cost_per_day,
    evaluate,
    kv_bytes_per_token,
    kv_cache_gib,
    peak_rps,
    replicas,
    storage_gib,
    sum_ms,
    tokens_per_day,
    within,
)
from labs.week_37.followups import PROBES, pick_followups
from labs.week_37.models import AREAS, DesignAnswer
from labs.week_37.plan import ROUNDS, checkpoints, round_plan
from labs.week_37.rubric import LEVEL_RANK, calibrate, check_claims, review

ROOT = Path(__file__).resolve().parents[1]
STRONG = ANSWERS / "outage-voice-strong.toml"
WEAK = ANSWERS / "outage-voice-weak.toml"


def strong_data() -> dict[str, Any]:
    with STRONG.open("rb") as handle:
        return tomllib.load(handle)


def variant(**changes: Any) -> DesignAnswer:
    data = strong_data()
    data.update(changes)
    return DesignAnswer.model_validate(data)


# Formulas -----------------------------------------------------------------


def test_peak_rps_spreads_over_active_hours() -> None:
    assert peak_rps(86_400, 24, 1) == pytest.approx(1.0)
    assert peak_rps(60_000, 6, 3) == pytest.approx(8.3333, rel=1e-4)
    with pytest.raises(ValueError):
        peak_rps(100, 0, 2)
    with pytest.raises(ValueError):
        peak_rps(100, 25, 2)
    with pytest.raises(ValueError):
        peak_rps(100, 8, 0.5)


def test_token_and_cost_arithmetic() -> None:
    assert tokens_per_day(1000, 1500, 500) == 2_000_000
    assert cost_per_day(1_000_000, 1000, 100, 1.0, 4.0) == pytest.approx(1400.0)
    cached = cost_per_day(
        1_000_000, 1000, 100, 1.0, 4.0, cached_fraction=0.5, cached_price_per_mtok=0.1
    )
    assert cached == pytest.approx(500 + 50 + 400)
    with pytest.raises(ValueError):
        cost_per_day(1, 1, 1, 1, 1, cached_fraction=1.5)


def test_kv_cache_matches_a_published_gqa_shape() -> None:
    # 32 layers, 8 KV heads of 128 dimensions in 16-bit: 128 KiB per token.
    assert kv_bytes_per_token(32, 8, 128, 2) == 131_072
    assert kv_cache_gib(32, 8, 128, 2, 8192, 16) == pytest.approx(16.0)


def test_littles_law_and_replicas_round_up() -> None:
    assert concurrency(50, 2) == 100
    assert replicas(50, 2, 32, 0.75) == math.ceil(100 / 24)
    assert replicas(10, 1, 10, 1.0) == 1
    with pytest.raises(ValueError):
        replicas(10, 1, 10, 0)
    with pytest.raises(ValueError):
        replicas(10, 1, 0, 0.5)


def test_batch_storage_and_latency_budgets() -> None:
    assert batch_hours(400_000, 1150, 5000, 4) == pytest.approx(
        400_000 * 1150 / 20_000 / 3600
    )
    with pytest.raises(ValueError):
        batch_hours(1, 1, 0, 1)
    assert storage_gib(2**20, 1024) == pytest.approx(1.0)
    assert sum_ms(a=200, b=80, c=280) == 560


def test_evaluate_requires_declared_inputs() -> None:
    assert evaluate("concurrency", {"rps": 3, "latency_s": 2}) == 6
    with pytest.raises(ValueError, match="latency_s"):
        evaluate("concurrency", {"rps": 3})
    with pytest.raises(KeyError):
        evaluate("nope", {})
    assert all(spec.unit for spec in FORMULAS.values())


def test_within_is_relative_with_an_absolute_floor() -> None:
    assert within(109, 100)
    assert not within(111, 100)
    assert within(0.05, 0)
    assert not within(0.5, 0)


# Cases and plans ------------------------------------------------------------


def test_six_distinct_cases_each_with_facts_and_twists() -> None:
    assert len(CASES) == 6 and len(set(CASE_IDS)) == 6
    for case in CASES:
        assert len(case.facts) >= 5 and len(case.twists) >= 3
        assert any(topic == "harm" for topic, _ in case.facts)
        assert len(case.weeks) >= 5 and all(1 <= w <= 37 for w in case.weeks)
    assert any(36 in case.weeks for case in CASES)
    assert any(35 in case.weeks for case in CASES)
    with pytest.raises(KeyError):
        get_case("missing")


@pytest.mark.parametrize("minutes", sorted(ROUNDS))
def test_round_plans_fill_the_time_exactly(minutes: int) -> None:
    phases = round_plan(minutes)
    assert sum(p.minutes for p in phases) == minutes
    assert phases[0].name == "Clarify" and phases[-1].name == "Wrap-up"
    marks = checkpoints(minutes)
    assert marks[0] == (0, "Clarify")
    assert marks[-1][0] == minutes - phases[-1].minutes
    deep = sum(p.minutes for p in phases if p.name.startswith("Deep dive"))
    assert deep >= minutes * 0.3


def test_unknown_round_length_is_rejected() -> None:
    with pytest.raises(ValueError):
        round_plan(30)


# Rubric ---------------------------------------------------------------------


def test_strong_answer_reaches_staff_without_red_flags() -> None:
    result = review(load_answer(STRONG))
    assert result.total == 24
    assert result.red_flags == ()
    assert result.level == "staff" and result.meets_target
    assert all(check.ok for check in result.claim_checks)
    assert {33, 34, 36} <= set(result.weeks_used)


def test_weak_answer_shows_every_expected_red_flag() -> None:
    result = review(load_answer(WEAK))
    assert set(result.red_flags) == {
        "no_clarifying_questions",
        "wrong_arithmetic",
        "model_enforces_authorisation",
        "no_rollback",
        "single_metric",
        "over_time",
    }
    assert result.level == "not_yet" and not result.meets_target
    (check,) = result.claim_checks
    assert not check.ok and check.expected == pytest.approx(8.3333, rel=1e-4)


def test_area_order_and_score_bounds() -> None:
    for path in (STRONG, WEAK):
        result = review(load_answer(path))
        assert tuple(a.area for a in result.areas) == AREAS
        assert all(0 <= a.score <= 3 for a in result.areas)
        assert result.total == sum(a.score for a in result.areas)


def test_one_wrong_number_caps_estimation_and_blocks_senior() -> None:
    data = strong_data()
    data["claims"][0]["value"] = 25.0  # forgot to divide by active hours correctly
    result = review(DesignAnswer.model_validate(data))
    estimation = next(a for a in result.areas if a.area == "estimation")
    assert estimation.score == 1
    assert "wrong_arithmetic" in result.red_flags
    assert result.level == "mid"


def test_wrong_unit_is_a_wrong_claim() -> None:
    data = strong_data()
    data["claims"][0]["unit"] = "req/min"
    checks = check_claims(DesignAnswer.model_validate(data))
    assert not checks[0].ok and "unit should be req/s" in checks[0].note


def test_unknown_formula_and_missing_inputs_are_reported() -> None:
    data = strong_data()
    data["claims"][0]["formula"] = "vibes"
    data["claims"][1]["inputs"] = {"rps": 8.33}
    checks = check_claims(DesignAnswer.model_validate(data))
    assert checks[0].note == "unknown formula" and checks[0].expected is None
    assert "missing inputs: latency_s" in checks[1].note


def test_authorisation_in_the_prompt_caps_security() -> None:
    data = strong_data()
    data["threats"][0]["enforced_by"] = "prompt"
    result = review(DesignAnswer.model_validate(data))
    security = next(a for a in result.areas if a.area == "security")
    assert security.score == 1
    assert "model_enforces_authorisation" in result.red_flags


def test_non_authorisation_threat_may_rely_on_a_model() -> None:
    data = strong_data()
    data["threats"][1]["enforced_by"] = "model"
    assert review(DesignAnswer.model_validate(data)).red_flags == ()


def test_uncovered_external_dependency_is_named() -> None:
    data = strong_data()
    data["failures"] = [f for f in data["failures"] if f["dependency"] != "telephony"]
    result = review(DesignAnswer.model_validate(data))
    reliability = next(a for a in result.areas if a.area == "reliability")
    assert reliability.score == 2
    assert any("telephony" in gap for gap in reliability.gaps)


def test_rollout_without_rollback_triggers_flag() -> None:
    data = strong_data()
    for stage in data["rollout"]:
        stage["rollback_when"] = ""
    result = review(DesignAnswer.model_validate(data))
    assert "no_rollback" in result.red_flags


def test_trade_off_without_rejected_option_does_not_count() -> None:
    data = strong_data()
    for trade in data["trade_offs"]:
        trade["rejected"] = ""
    result = review(DesignAnswer.model_validate(data))
    trade_offs = next(a for a in result.areas if a.area == "trade_offs")
    assert trade_offs.score == 0


def test_evolution_separates_staff_from_senior() -> None:
    result = review(variant(evolution=[]))
    assert result.total == 24 and result.level == "senior"


def test_over_time_is_judged_against_the_round_length() -> None:
    answer = variant(minutes_used=55)
    assert "over_time" in review(answer, round_minutes=45).red_flags
    assert "over_time" not in review(answer, round_minutes=60).red_flags


def test_target_level_drives_meets_target() -> None:
    result = review(variant(evolution=[], target_level="staff"))
    assert result.level == "senior" and not result.meets_target


def test_calibration_thresholds() -> None:
    full = dict.fromkeys(AREAS, 3)
    assert calibrate(full, (), 2) == "staff"
    assert calibrate(full, ("single_metric",), 2) == "mid"
    low = dict.fromkeys(AREAS, 1)
    low["estimation"] = 2
    low["trade_offs"] = 2
    assert calibrate(low, (), 0) == "mid"
    assert calibrate(dict.fromkeys(AREAS, 0), (), 5) is None
    assert (
        LEVEL_RANK["staff"]
        > LEVEL_RANK["senior"]
        > LEVEL_RANK["mid"]
        > LEVEL_RANK["not_yet"]
    )


def test_unknown_case_and_extra_fields_are_rejected() -> None:
    with pytest.raises(KeyError):
        review(variant(case="missing"))
    data = strong_data()
    data["surprise"] = 1
    with pytest.raises(ValidationError):
        DesignAnswer.model_validate(data)


# Follow-ups -----------------------------------------------------------------


def test_followups_start_with_a_twist_and_target_weak_areas() -> None:
    case = get_case("outage-voice")
    result = review(load_answer(WEAK))
    picked = pick_followups(case, result, seed=1)
    assert picked[0].kind == "twist" and picked[0].text in case.twists
    zero = {a.area for a in result.areas if a.score == 0}
    assert picked[1].area in zero
    assert picked[1].text == PROBES[picked[1].area][0]  # weakest area starts shallow
    assert len({f.text for f in picked}) == len(picked) == 5


def test_complete_answer_gets_the_deepest_probes() -> None:
    picked = pick_followups(
        get_case("outage-voice"), review(load_answer(STRONG)), seed=2
    )
    for followup in picked[1:]:
        assert followup.text == PROBES[followup.area][2]  # type: ignore[index]


def test_followups_are_deterministic_by_seed() -> None:
    case = get_case("soc-triage")
    assert pick_followups(case, seed=5) == pick_followups(case, seed=5)
    seeds = {pick_followups(case, seed=s) for s in range(6)}
    assert len(seeds) > 1
    with pytest.raises(ValueError):
        pick_followups(case, count=0)


def test_every_area_has_three_probes_of_increasing_depth() -> None:
    assert set(PROBES) == set(AREAS)
    for probes in PROBES.values():
        assert len(probes) == 3 and len(set(probes)) == 3


# CLI ------------------------------------------------------------------------


def test_parse_inputs() -> None:
    assert parse_inputs(["rps=3", "latency_s=0.5"]) == {"rps": 3.0, "latency_s": 0.5}
    with pytest.raises(ValueError):
        parse_inputs(["rps"])


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "labs.week_37.demo", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_smoke_and_review_exit_codes() -> None:
    smoke = run("smoke")
    assert smoke.returncode == 0 and "Week 37 smoke passed" in smoke.stdout
    assert run("review", str(STRONG)).returncode == 0
    weak = run("review", str(WEAK))
    assert weak.returncode == 1 and "model_enforces_authorisation" in weak.stdout


def test_cli_estimate_and_mock() -> None:
    estimate = run(
        "estimate",
        "peak_rps",
        "daily_requests=60000",
        "active_hours=6",
        "peak_factor=3",
    )
    assert estimate.stdout.strip() == "8.33333 req/s"
    mock = run("mock", "pr-review-agent", "--minutes", "60")
    assert mock.returncode == 0 and "Deep dive 2" in mock.stdout
