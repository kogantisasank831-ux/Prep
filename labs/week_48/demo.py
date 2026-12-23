"""Practise the customer case and the role-play, offline.

python -m labs.week_48.demo cases                        # six cases, six role-plays
python -m labs.week_48.demo interview lift-visits        # ask questions; 'done' ends it
python -m labs.week_48.demo diagnose                     # the lift data, read two ways
python -m labs.week_48.demo review labs/week_48/answers/lift-visits-strong.toml
python -m labs.week_48.demo roleplay late-launch         # choose replies turn by turn
python -m labs.week_48.demo card late-launch             # for a partner who plays the customer
python -m labs.week_48.demo reply late-launch my-reply.txt
python -m labs.week_48.demo smoke                        # everything, for CI
"""

from __future__ import annotations

import argparse
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path

from labs.week_48.cases import CASE_IDS, CASES, get_case
from labs.week_48.interviewer import Interview, run_interview
from labs.week_48.models import CaseAnswer, Review
from labs.week_48.replies import check_reply
from labs.week_48.roleplay import (
    LETTERS,
    SCENARIO_IDS,
    SCENARIOS,
    best_choices,
    get_scenario,
    play,
)
from labs.week_48.rubric import review
from labs.week_48.visits import (
    CALL_OUTS,
    LABELS,
    count_by_code,
    count_by_note,
    load_visits,
    read_note,
    sample_notes,
    slices,
    wilson,
)

ANSWERS = Path(__file__).resolve().parent / "answers"


def load_answer(path: Path) -> CaseAnswer:
    with path.open("rb") as handle:
        return CaseAnswer.model_validate(tomllib.load(handle))


def cmd_cases(_: argparse.Namespace) -> int:
    print("Customer cases (interview <id>)")
    for case in CASES:
        print(f"  {case.id:<18} {case.title}")
    print("Role-plays (roleplay <id>)")
    for scenario in SCENARIOS:
        print(f"  {scenario.id:<18} {scenario.title}")
    return 0


def interview_loop(interview: Interview, read: Callable[[str], str]) -> None:
    print(interview.case.prompt)
    print("Ask one question at a time. Type 'done' to stop.")
    while True:
        try:
            question = read("you> ").strip()
        except EOFError:
            break
        if question.lower() == "done":
            break
        if question:
            print("customer> " + interview.ask(question))
    print()
    print("\n".join(interview.debrief()))


def cmd_interview(args: argparse.Namespace) -> int:
    interview_loop(Interview(get_case(args.case)), input)
    return 0


def cmd_diagnose(args: argparse.Namespace) -> int:
    visits = load_visits()
    codes, notes = count_by_code(visits), count_by_note(visits)
    total = len(visits)
    print(
        f"{total:,} second visits in {CALL_OUTS:,} call-outs ({total / CALL_OUTS:.0%})"
    )
    print(f"{'cause':<24}{'dropdown':>10}{'notes':>10}")
    for cause, label in LABELS.items():
        print(f"{label:<24}{codes[cause] / total:>10.0%}{notes[cause] / total:>10.0%}")
    sample = sample_notes(visits, args.sample)
    hits = sum(read_note(visit.note) == "part" for visit in sample)
    low, high = wilson(hits, len(sample))
    print(
        f"Reading only {len(sample)} notes: {hits} say 'part not on the van' "
        f"({hits / len(sample):.0%}, likely {low:.0%} to {high:.0%})"
    )
    for option in slices(visits):
        print(
            f"{option.name}: can touch {option.reachable:,}; at {option.works:.0%} "
            f"it saves {option.visits_saved:,} visits, {option.pounds_saved:,} pounds a quarter"
        )
    return 0


def print_review(result: Review) -> None:
    print(f"{result.case}: {result.total}/21, {result.verdict}")
    for area in result.areas:
        print(f"  {area.area:<10} {area.score}/3  {'; '.join(area.gaps) or '-'}")
    print("Warnings: " + (", ".join(result.warnings) or "none"))


def cmd_review(args: argparse.Namespace) -> int:
    result = review(load_answer(Path(args.path)), args.minutes)
    print_review(result)
    return 0 if result.verdict == "ready" else 1


def cmd_roleplay(args: argparse.Namespace) -> int:
    scenario = get_scenario(args.scenario)
    print(scenario.setting)
    picked: list[str] = []
    for number, turn in enumerate(scenario.turns):
        print(f"\ncustomer> {turn.says}")
        for letter, choice in zip(LETTERS, turn.choices):
            print(f"  {letter}) {choice.text}")
        letter = args.choices[number] if args.choices else ""
        while letter not in tuple(LETTERS):
            letter = input("you> ").strip().lower()
        picked.append(letter)
        print(f"you> {letter}")
        print(f"customer> {turn.choices[LETTERS.index(letter)].reaction}")
    outcome = play(scenario, picked)
    print(f"\n{outcome.points}/{outcome.best_possible}. {outcome.ending}")
    for number, line in enumerate(outcome.coaching, start=1):
        print(f"  Turn {number}: {line}")
    return 0


def cmd_card(args: argparse.Namespace) -> int:
    scenario = get_scenario(args.scenario)
    print(f"You play: {scenario.persona}\nScene: {scenario.setting}")
    print("Say these lines, and react as a real person would:")
    for turn in scenario.turns:
        print(f"  - {turn.says}")
    print("Reveal only if asked, or if you are given a good reason:")
    for secret in scenario.hidden:
        print(f"  - {secret}")
    return 0


def cmd_reply(args: argparse.Namespace) -> int:
    scenario = get_scenario(args.scenario)
    findings = check_reply(
        Path(args.path).read_text(encoding="utf-8"),
        scenario.headline,
        scenario.technical_listener,
    )
    for finding in findings:
        print(
            f"  {'ok  ' if finding.ok else 'FIX '} {finding.check:<20} "
            f"{'' if finding.ok else finding.note}".rstrip()
        )
    return 0 if all(finding.ok for finding in findings) else 1


def cmd_smoke(_: argparse.Namespace) -> int:
    visits = load_visits()
    asked, wanted = slices(visits)
    if wanted.visits_saved <= asked.visits_saved:
        raise RuntimeError("the lift data no longer teaches its lesson")
    for case in CASES:
        interview = run_interview(
            case,
            (
                "What is the goal, and why now?",
                "Who are the users?",
                "What does it cost today?",
                "Can you walk me through what happens?",
                "Which data do you record?",
                "What must never go wrong?",
            ),
        )
        if interview.missed():
            raise RuntimeError(
                f"{case.id}: basic questions missed {interview.missed()}"
            )
    for scenario in SCENARIOS:
        if play(scenario, best_choices(scenario)).points != 6:
            raise RuntimeError(f"{scenario.id}: no fully good path")
    strong = review(load_answer(ANSWERS / "lift-visits-strong.toml"))
    weak = review(load_answer(ANSWERS / "lift-visits-weak.toml"))
    if strong.verdict != "ready" or weak.verdict != "practise again":
        raise RuntimeError("the sample answers no longer score as described")
    print(
        f"smoke ok: {len(CASES)} cases, {len(SCENARIOS)} role-plays, "
        f"strong answer {strong.total}/21, weak answer {weak.total}/21"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m labs.week_48.demo")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("cases").set_defaults(run=cmd_cases)
    interview = sub.add_parser("interview")
    interview.add_argument("case", choices=CASE_IDS)
    interview.set_defaults(run=cmd_interview)
    diagnose = sub.add_parser("diagnose")
    diagnose.add_argument("--sample", type=int, default=50)
    diagnose.set_defaults(run=cmd_diagnose)
    rev = sub.add_parser("review")
    rev.add_argument("path")
    rev.add_argument("--minutes", type=int, default=60)
    rev.set_defaults(run=cmd_review)
    role = sub.add_parser("roleplay")
    role.add_argument("scenario", choices=SCENARIO_IDS)
    role.add_argument("--choices", default="", help="three letters, such as bca")
    role.set_defaults(run=cmd_roleplay)
    card = sub.add_parser("card")
    card.add_argument("scenario", choices=SCENARIO_IDS)
    card.set_defaults(run=cmd_card)
    reply = sub.add_parser("reply")
    reply.add_argument("scenario", choices=SCENARIO_IDS)
    reply.add_argument("path")
    reply.set_defaults(run=cmd_reply)
    sub.add_parser("smoke").set_defaults(run=cmd_smoke)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if getattr(args, "choices", "") and (
        len(args.choices) != 3 or set(args.choices) - set(LETTERS)
    ):
        print("--choices needs three letters from a, b and c", file=sys.stderr)
        return 2
    code: int = args.run(args)
    return code


if __name__ == "__main__":
    sys.exit(main())
