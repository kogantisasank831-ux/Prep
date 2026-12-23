"""Week 48 customer-case and role-play kit contracts."""

from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from labs.week_48.cases import CASE_IDS, CASES, TOPICS, Case, get_case
from labs.week_48.demo import ANSWERS, interview_loop, load_answer, main
from labs.week_48.interviewer import PITCH, UNKNOWN, Interview, run_interview
from labs.week_48.models import CaseAnswer
from labs.week_48.replies import check_reply
from labs.week_48.roleplay import (
    SCENARIO_IDS,
    SCENARIOS,
    Scenario,
    best_choices,
    get_scenario,
    play,
)
from labs.week_48.rubric import review, widest_branch
from labs.week_48.visits import (
    count_by_code,
    count_by_note,
    load_visits,
    read_note,
    sample_notes,
    slices,
    wilson,
)

ROOT = Path(__file__).resolve().parents[1]
STRONG = ANSWERS / "lift-visits-strong.toml"
WEAK = ANSWERS / "lift-visits-weak.toml"
SIX_QUESTIONS = (
    "What would make this a success?",
    "Who does the work today?",
    "What does the problem cost?",
    "Can you walk me through the last time it happened?",
    "What data is recorded?",
    "What must never go wrong?",
)
GOOD_REPLY = (
    "We should not go live on Monday. A test today showed that engineers could see "
    "door codes for other buildings. Nobody outside the test saw them. We can start "
    "one depot on Tuesday without door codes, or we can start all six a week later. "
    "I'd choose the one depot. I will send you the test result by Saturday, 10 am. "
    "Which one fits your board meeting?"
)


def variant(**changes: Any) -> CaseAnswer:
    with STRONG.open("rb") as handle:
        data = tomllib.load(handle)
    data.update(changes)
    return CaseAnswer.model_validate(data)


# Cases and interviewer ----------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_each_case_has_one_fact_per_topic(case: Case) -> None:
    assert tuple(fact.topic for fact in case.facts) == TOPICS
    assert len(case.twists) == 2
    assert case.trap and case.first_slice


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_six_plain_questions_uncover_every_fact(case: Case) -> None:
    assert run_interview(case, SIX_QUESTIONS).missed() == ()


def test_unknown_question_gets_an_invitation_to_assume() -> None:
    interview = Interview(get_case("lift-visits"))
    assert interview.ask("Do you like tennis?") == UNKNOWN
    assert interview.heard == set()


def test_early_pitch_is_stopped_and_reported() -> None:
    interview = Interview(get_case("lift-visits"))
    assert interview.ask("I would build a chatbot") == PITCH
    assert interview.asked == 0
    assert any("before you knew" in line for line in interview.debrief())


def test_pitch_after_enough_questions_is_not_punished() -> None:
    interview = run_interview(get_case("lift-visits"), SIX_QUESTIONS)
    interview.ask("I would build a parts list")
    assert not interview.pitched_early


def test_a_question_may_contain_the_word_build() -> None:
    interview = Interview(get_case("night-ward"))
    assert interview.ask("Who would use what we build?") != PITCH


def test_interview_loop_stops_at_done_and_shows_what_was_missed(
    capsys: pytest.CaptureFixture[str],
) -> None:
    lines = iter(["What does it cost?", "", "done"])
    interview_loop(Interview(get_case("lift-visits")), lambda _: next(lines))
    shown = capsys.readouterr().out
    assert "180 pounds" in shown
    assert "covered 1 of 6 topics" in shown
    assert "Missed (data)" in shown


def test_unknown_ids_name_the_choices() -> None:
    with pytest.raises(KeyError, match="lift-visits"):
        get_case("nope")
    with pytest.raises(KeyError, match="late-launch"):
        get_scenario("nope")


# Lift data ----------------------------------------------------------------


def test_dropdown_and_notes_disagree_as_the_lesson_says() -> None:
    visits = load_visits()
    assert len(visits) == 1_500
    codes, notes = count_by_code(visits), count_by_note(visits)
    assert (codes["diagnosis"], codes["part"]) == (960, 360)
    assert notes == {
        "part": 840,
        "diagnosis": 270,
        "access": 195,
        "worn": 135,
        "duplicate": 60,
    }


def test_lesson_numbers_for_the_two_first_versions() -> None:
    asked, wanted = slices(load_visits())
    assert (asked.reachable, asked.visits_saved, asked.pounds_saved) == (
        270,
        135,
        24_300,
    )
    assert (wanted.reachable, wanted.visits_saved, wanted.pounds_saved) == (
        588,
        294,
        52_920,
    )


def test_fifty_notes_already_rule_out_the_dropdown() -> None:
    sample = sample_notes(load_visits(), 50)
    hits = sum(read_note(visit.note) == "part" for visit in sample)
    low, high = wilson(hits, 50)
    assert hits == 33
    assert low < 0.56 < high
    assert low > 0.24


def test_northgate_has_the_most_second_visits() -> None:
    depots = [visit.depot for visit in load_visits()]
    assert max(set(depots), key=depots.count) == "Northgate"
    assert depots.count("Northgate") == 436


@pytest.mark.parametrize(("hits", "total"), [(1, 0), (-1, 5), (6, 5)])
def test_wilson_rejects_impossible_counts(hits: int, total: int) -> None:
    with pytest.raises(ValueError):
        wilson(hits, total)


def test_sample_size_must_fit() -> None:
    with pytest.raises(ValueError):
        sample_notes(load_visits(), 0)


# Rubric -------------------------------------------------------------------


def test_strong_and_weak_answers() -> None:
    strong, weak = review(load_answer(STRONG)), review(load_answer(WEAK))
    assert (strong.total, strong.verdict, strong.warnings) == (21, "ready", ())
    assert (weak.total, weak.verdict) == (2, "practise again")
    assert weak.warnings == (
        "solution before questions",
        "first version misses the biggest fixable part",
        "over time",
    )


def test_widest_branch_uses_the_fixable_share() -> None:
    branches = load_answer(WEAK).branches
    widest = widest_branch(branches)
    assert widest is not None and widest.name == "part not on the van"
    assert widest_branch(()) is None


def test_a_reason_excuses_a_smaller_target() -> None:
    version = load_answer(STRONG).first_version
    assert version is not None
    changed = version.model_dump() | {"branch": "wrong diagnosis"}
    assert review(variant(first_version=changed)).verdict == "nearly"
    changed["why_not_largest"] = "The parts data arrives only in May."
    assert review(variant(first_version=changed)).verdict == "ready"


def test_first_version_must_belong_to_the_breakdown() -> None:
    version = load_answer(STRONG).first_version
    assert version is not None
    changed = version.model_dump() | {"branch": "something else"}
    assert review(variant(first_version=changed)).warnings == (
        "first version fits no part of the breakdown",
    )


def test_time_and_empty_answers() -> None:
    assert review(variant(minutes_used=61)).warnings == ("over time",)
    empty = review(CaseAnswer(case="lift-visits", minutes_used=0))
    assert empty.total == 0


def test_unknown_fields_are_rejected() -> None:
    with pytest.raises(ValidationError):
        variant(extra="x")


# Role-plays ---------------------------------------------------------------


@pytest.mark.parametrize("scenario", SCENARIOS, ids=SCENARIO_IDS)
def test_each_turn_has_one_best_and_one_harmful_reply(scenario: Scenario) -> None:
    for turn in scenario.turns:
        points = sorted(choice.points for choice in turn.choices)
        assert points.count(2) == 1
        assert points[0] == 0
    outcome = play(scenario, best_choices(scenario))
    assert outcome.points == outcome.best_possible == 6
    assert "trusts" in outcome.ending


def test_best_letters_are_not_predictable() -> None:
    letters = "".join(best_choices(scenario) for scenario in SCENARIOS)
    assert all(5 <= letters.count(letter) <= 7 for letter in "abc")


def test_poor_replies_end_badly() -> None:
    assert "someone else" in play(get_scenario("late-launch"), "aab").ending


@pytest.mark.parametrize("choices", ["", "ab", "abd", "abca"])
def test_choices_must_be_three_letters(choices: str) -> None:
    with pytest.raises(ValueError):
        play(get_scenario("late-launch"), choices)


# Reply checker ------------------------------------------------------------


def failed(text: str, scenario_id: str = "late-launch") -> set[str]:
    scenario = get_scenario(scenario_id)
    findings = check_reply(text, scenario.headline, scenario.technical_listener)
    return {finding.check for finding in findings if not finding.ok}


def test_good_reply_passes_every_check() -> None:
    assert failed(GOOD_REPLY) == set()


@pytest.mark.parametrize(
    ("added", "check"),
    [
        (" It will definitely work.", "no empty promise"),
        (" Your team sent the list late, you should have told us.", "no blame"),
        (" The retrieval recall was low.", "short and plain"),
        (" word" * 170, "short and plain"),
    ],
)
def test_one_bad_habit_is_named(added: str, check: str) -> None:
    assert failed(GOOD_REPLY + added) == {check}


def test_late_news_and_missing_parts() -> None:
    text = "Thank you for your time. " * 9 + "The launch moves."
    assert failed(text) == {
        "headline first",
        "names a next step",
        "offers a choice",
        "asks something",
    }


def test_jargon_is_fine_with_a_technical_listener() -> None:
    text = "I need 200 letters to test the pipeline."
    assert "short and plain" not in failed(text, "no-data-access")
    assert "short and plain" in failed(text, "late-launch")


def test_empty_reply_is_an_error() -> None:
    with pytest.raises(ValueError):
        check_reply("  ", ("monday",))


# Command line -------------------------------------------------------------


def test_cli_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    good = tmp_path / "good.txt"
    good.write_text(GOOD_REPLY, encoding="utf-8")
    assert main(["reply", "late-launch", str(good)]) == 0
    assert main(["review", str(STRONG)]) == 0
    assert main(["review", str(WEAK)]) == 1
    assert main(["roleplay", "late-launch", "--choices", "bca"]) == 0
    assert main(["roleplay", "late-launch", "--choices", "bcz"]) == 2
    assert main(["card", "late-launch"]) == 0
    assert main(["cases"]) == 0
    assert main(["diagnose"]) == 0
    assert "52,920 pounds" in capsys.readouterr().out


def test_smoke_runs_as_a_module() -> None:
    done = subprocess.run(
        [sys.executable, "-m", "labs.week_48.demo", "smoke"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "strong answer 21/21, weak answer 2/21" in done.stdout
