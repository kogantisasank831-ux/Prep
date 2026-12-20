"""CLI for the Week 37 mock design interview kit.

python -m labs.week_37.demo cases                                  # list the six cases
python -m labs.week_37.demo case outage-voice --facts              # prompt, facts and weeks
python -m labs.week_37.demo plan --minutes 45                      # timeboxed round plan
python -m labs.week_37.demo estimate peak_rps daily_requests=60000 active_hours=6 peak_factor=3
python -m labs.week_37.demo mock outage-voice --seed 7             # prompt, plan and follow-ups
python -m labs.week_37.demo review labs/week_37/answers/outage-voice-strong.toml
python -m labs.week_37.demo smoke                                  # everything, offline, for CI
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

from labs.week_37.cases import CASE_IDS, CASES, get_case
from labs.week_37.estimates import FORMULAS, evaluate
from labs.week_37.followups import pick_followups
from labs.week_37.models import DesignAnswer, Review
from labs.week_37.plan import checkpoints, round_plan
from labs.week_37.rubric import review

ANSWERS = Path(__file__).resolve().parent / "answers"


def load_answer(path: Path) -> DesignAnswer:
    with path.open("rb") as handle:
        return DesignAnswer.model_validate(tomllib.load(handle))


def parse_inputs(pairs: list[str]) -> dict[str, float]:
    inputs: dict[str, float] = {}
    for pair in pairs:
        key, sep, value = pair.partition("=")
        if not sep or not key:
            raise ValueError(f"expected name=value, got {pair!r}")
        inputs[key] = float(value)
    return inputs


def print_review(result: Review) -> None:
    print(f"Case: {result.case}")
    print(
        f"Total: {result.total}/24   Level: {result.level}   Meets target: {result.meets_target}"
    )
    for area in result.areas:
        gaps = "; ".join(area.gaps) or "-"
        print(f"  {area.area:<13} {area.score}/3  {gaps}")
    for check in result.claim_checks:
        mark = "ok " if check.ok else "BAD"
        print(f"  [{mark}] {check.name}: claimed {check.claimed:,.4g} ({check.note})")
    print("Red flags: " + (", ".join(result.red_flags) or "none"))
    print("Weeks drawn on: " + ", ".join(str(w) for w in result.weeks_used))


def cmd_cases(_: argparse.Namespace) -> int:
    for case in CASES:
        print(f"{case.id:<16} {case.title}  (weeks {', '.join(map(str, case.weeks))})")
    return 0


def cmd_case(args: argparse.Namespace) -> int:
    case = get_case(args.case)
    print(case.title)
    print(case.prompt)
    if args.facts:
        for topic, fact in case.facts:
            print(f"  {topic}: {fact}")
        print(f"Hardest requirement: {case.hardest}")
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    for phase, (start, _) in zip(round_plan(args.minutes), checkpoints(args.minutes)):
        print(f"{start:>3} min  {phase.name:<20} {phase.minutes:>2} min  {phase.goal}")
    return 0


def cmd_estimate(args: argparse.Namespace) -> int:
    value = evaluate(args.formula, parse_inputs(args.inputs))
    print(f"{value:,.6g} {FORMULAS[args.formula].unit}")
    return 0


def cmd_mock(args: argparse.Namespace) -> int:
    case = get_case(args.case)
    print(case.prompt)
    print()
    cmd_plan(args)
    print()
    print("Interviewer follow-ups (reveal one at a time):")
    for number, followup in enumerate(pick_followups(case, None, seed=args.seed), 1):
        print(f"  {number}. [{followup.area}] {followup.text}")
    return 0


def cmd_review(args: argparse.Namespace) -> int:
    answer = load_answer(Path(args.path))
    result = review(answer, round_minutes=args.minutes)
    if args.json:
        print(json.dumps(result.model_dump(), indent=2))
    else:
        print_review(result)
        print("Next follow-ups:")
        for followup in pick_followups(get_case(answer.case), result, seed=args.seed):
            print(f"  [{followup.area}] {followup.text}")
    return 0 if result.meets_target else 1


def cmd_smoke(_: argparse.Namespace) -> int:
    assert len(CASES) == 6 and len(set(CASE_IDS)) == 6
    for minutes in (45, 60):
        assert sum(p.minutes for p in round_plan(minutes)) == minutes
    assert (
        round(
            evaluate(
                "peak_rps",
                {"daily_requests": 60000, "active_hours": 6, "peak_factor": 3},
            ),
            2,
        )
        == 8.33
    )
    strong = review(load_answer(ANSWERS / "outage-voice-strong.toml"))
    weak = review(load_answer(ANSWERS / "outage-voice-weak.toml"))
    assert strong.meets_target and not strong.red_flags, strong
    assert not weak.meets_target and "model_enforces_authorisation" in weak.red_flags, (
        weak
    )
    for case in CASES:
        assert len(pick_followups(case, None, seed=1)) == 5
    print(
        f"strong: {strong.total}/24 {strong.level}; weak: {weak.total}/24 {weak.level}"
    )
    print("Week 37 smoke passed")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m labs.week_37.demo")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("cases").set_defaults(run=cmd_cases)
    case = sub.add_parser("case")
    case.add_argument("case", choices=CASE_IDS)
    case.add_argument(
        "--facts", action="store_true", help="show what the interviewer reveals"
    )
    case.set_defaults(run=cmd_case)
    plan = sub.add_parser("plan")
    plan.add_argument("--minutes", type=int, default=45, choices=(45, 60))
    plan.set_defaults(run=cmd_plan)
    estimate = sub.add_parser("estimate")
    estimate.add_argument("formula", choices=sorted(FORMULAS))
    estimate.add_argument("inputs", nargs="*", help="name=value pairs")
    estimate.set_defaults(run=cmd_estimate)
    mock = sub.add_parser("mock")
    mock.add_argument("case", choices=CASE_IDS)
    mock.add_argument("--minutes", type=int, default=45, choices=(45, 60))
    mock.add_argument("--seed", type=int, default=37)
    mock.set_defaults(run=cmd_mock)
    rev = sub.add_parser("review")
    rev.add_argument("path")
    rev.add_argument("--minutes", type=int, default=45)
    rev.add_argument("--seed", type=int, default=37)
    rev.add_argument("--json", action="store_true")
    rev.set_defaults(run=cmd_review)
    sub.add_parser("smoke").set_defaults(run=cmd_smoke)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    code: int = args.run(args)
    return code


if __name__ == "__main__":
    sys.exit(main())
