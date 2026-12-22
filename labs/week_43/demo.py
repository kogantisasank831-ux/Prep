"""CLI for the Week 43 A/B testing lab (offline, deterministic).

python -m labs.week_43.demo plans                    # what is being tested, and the rule
python -m labs.week_43.demo size --effect 0.02       # users needed per arm
python -m labs.week_43.demo assign warm-tone u000007 # a sticky arm, and a ramp
python -m labs.week_43.demo run warm-tone            # one full analysis and its verdict
python -m labs.week_43.demo run long-context --logged   # the broken logging
python -m labs.week_43.demo compare                  # offline judge, thumbs and outcome
python -m labs.week_43.demo days cite-steps          # what a daily dashboard would show
python -m labs.week_43.demo replay                   # false alarms: unit, peeking, segments
python -m labs.week_43.demo smoke                    # everything, with assertions, for CI
"""

from __future__ import annotations

import argparse
import json
import sys

from labs.week_43.analyse import Report, analyse
from labs.week_43.assign import assign, bucket
from labs.week_43.plan import Plan, detectable_effect, load_plans, users_per_arm
from labs.week_43.replay import (
    daily_looks,
    peek_check,
    segment_check,
    small_tests,
    unit_check,
)
from labs.week_43.simulate import logged_view, simulate
from labs.week_43.stats import Effect, always_valid_interval, share_interval

USER_SD = 0.42  # per user, from the control arm of earlier tests


def points(value: float) -> float:
    """A share as percentage points."""
    return round(value * 100, 2)


def _effect(effect: Effect, *, share: bool = True) -> dict[str, object]:
    def show(value: float) -> float:
        return points(value) if share else round(value, 3)

    return {
        "control": show(effect.control),
        "treatment": show(effect.treatment),
        "difference": show(effect.diff),
        "interval_95": [show(x) for x in effect.interval()],
        "p_value": round(effect.p_value, 4),
    }


def _pick(plans: dict[str, Plan], name: str) -> Plan:
    if name not in plans:
        raise SystemExit(f"unknown experiment: {name}. Try: {', '.join(plans)}")
    return plans[name]


def plans_payload(plans: dict[str, Plan]) -> list[dict[str, object]]:
    return [
        {
            "name": p.name,
            "change": p.change,
            "hypothesis": p.hypothesis,
            "primary": "share of requests resolved within 72 hours, randomised by user",
            "rule": p.rule,
            "margin_points": points(p.margin) if p.margin else None,
            "users": p.users,
            "guardrails": {
                "extra_seconds": p.max_extra_seconds,
                "extra_pence": p.max_extra_pence,
            },
        }
        for p in plans.values()
    ]


def size_payload(effect: float, sd: float, affected: float) -> dict[str, object]:
    if not 0 < affected <= 1:
        raise SystemExit("--affected must be above 0 and at most 1")
    needed = users_per_arm(sd, effect)
    return {
        "effect_points": points(effect),
        "users_per_arm": needed,
        "effect_with_half_the_users": points(detectable_effect(sd, needed // 2)),
        "if_only_some_users_are_affected": {
            "share_affected": affected,
            "per_arm_analysing_everyone": users_per_arm(sd, effect * affected),
            "per_arm_analysing_affected_only": round(needed / affected),
        },
    }


def assign_payload(name: str, user_id: str) -> dict[str, object]:
    return {
        "bucket": bucket(name, user_id),
        "arm_at_50_percent": assign(name, user_id),
        "ramp": {f"{s:.0%}": assign(name, user_id, s) for s in (0.01, 0.1, 0.25, 0.5)},
        "other_experiment": assign("another-test", user_id),
    }


def report_payload(report: Report, true_lift: float) -> dict[str, object]:
    return {
        "experiment": report.plan.name,
        "users": {"control": report.users[0], "treatment": report.users[1]},
        "arm_size_p_value": round(report.srm_p, 6),
        "resolved": _effect(report.raw),
        "resolved_adjusted_for_history": _effect(report.primary),
        "variance_removed": round(report.variance_removed, 3),
        "thumbs_up_share": _effect(report.thumbs),
        "seconds": _effect(report.seconds, share=False),
        "pence": _effect(report.pence, share=False),
        "verdict": report.verdict,
        "reason": report.reason,
        "true_effect_known_only_in_a_simulation": points(true_lift),
    }


def compare_payload(plans: dict[str, Plan]) -> list[dict[str, object]]:
    table = []
    for plan in plans.values():
        experiment = simulate(plan)
        report = analyse(experiment)
        low, high = share_interval(plan.judge_wins, plan.judge_pairs)
        table.append(
            {
                "experiment": plan.name,
                "judge_prefers_new": f"{plan.judge_wins / plan.judge_pairs:.1%}",
                "judge_interval": f"{low:.0%} to {high:.0%}",
                "thumbs_up_change": points(report.thumbs.diff),
                "resolved_change": points(report.primary.diff),
                "resolved_interval": [points(x) for x in report.primary.interval()],
                "verdict": report.verdict,
                "true_change": points(experiment.true_lift),
            }
        )
    return table


def days_payload(plan: Plan) -> list[dict[str, object]]:
    experiment = simulate(plan)
    treated = {r.user_id for r in experiment.arm("treatment")}
    out = []
    for day, look in enumerate(daily_looks(list(experiment.rows), treated), start=1):
        low, high = always_valid_interval(look.diff, look.se, plan.mde)
        out.append(
            {
                "day": day,
                "difference": points(look.diff),
                "p_value": round(look.p_value, 4),
                "interval_safe_to_watch": [points(low), points(high)],
                "safe_to_stop": low > 0 or high < 0,
            }
        )
    return out


def replay_payload(plans: dict[str, Plan], runs: int) -> dict[str, object]:
    plan = plans["same-same"]
    unit = unit_check(plan, runs=runs)
    peek = peek_check(plan, runs=runs)
    small = small_tests(simulate(plans["cite-steps"]), runs=runs)
    return {
        "runs": runs,
        "false_alarms_when_nothing_changed": {
            "counting_requests": round(unit.by_request, 3),
            "counting_users": round(unit.by_user, 3),
            "one_look_at_the_end": round(peek.final_look_only, 3),
            "stopping_at_the_first_p_below_0.05": round(peek.stop_at_first_p05, 3),
            "always_valid_interval_checked_daily": round(peek.always_valid, 3),
            "at_least_one_of_12_segments": round(segment_check(plan, runs=runs), 3),
        },
        "cite_steps_with_1000_users_per_arm": {
            "true_change": points(small.true_lift),
            "share_of_tests_that_win": round(small.share_significant, 3),
            "average_change_among_wins": points(small.average_winner),
        },
    }


def smoke(plans: dict[str, Plan]) -> dict[str, object]:
    def check(condition: bool, message: str) -> None:
        if not condition:
            raise SystemExit(f"smoke: {message}")

    reports = {name: analyse(simulate(plan)) for name, plan in plans.items()}
    verdicts = {name: r.verdict for name, r in reports.items()}
    check(verdicts["warm-tone"] == "do not ship", "warm-tone lowers resolution")
    check(reports["warm-tone"].thumbs.diff > 0.05, "although thumbs-up goes up")
    check(verdicts["cite-steps"] == "ship", "cite-steps helps")
    check(verdicts["small-model"] == "ship", "small-model stays inside the margin")
    check(verdicts["same-same"] == "inconclusive", "an A/A test finds nothing")
    broken = analyse(logged_view(simulate(plans["long-context"])))
    check(broken.verdict == "invalid" and broken.raw.diff > 0.05, "missing users")
    check(reports["long-context"].primary.diff < 0, "the full log shows a loss")
    unit = unit_check(plans["same-same"], runs=200)
    peek = peek_check(plans["same-same"], runs=200)
    check(unit.by_request > 2 * unit.by_user, "counting requests cries wolf")
    check(peek.stop_at_first_p05 > 2 * peek.final_look_only, "so does peeking")
    check(peek.always_valid <= 0.05, "the always-valid interval does not")
    return {"verdicts": verdicts, "long-context as logged": broken.verdict, "ok": True}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("plans", help="the written plans")
    size = sub.add_parser("size", help="users needed per arm")
    size.add_argument("--effect", type=float, default=0.02, help="0.02 is 2 points")
    size.add_argument("--sd", type=float, default=USER_SD)
    size.add_argument("--affected", type=float, default=0.2)
    who = sub.add_parser("assign", help="which arm a user gets")
    who.add_argument("experiment")
    who.add_argument("user_id")
    run = sub.add_parser("run", help="analyse one experiment")
    run.add_argument("experiment")
    run.add_argument("--users", type=int, help="override the planned number")
    run.add_argument("--logged", action="store_true", help="drop timed-out requests")
    sub.add_parser("compare", help="offline judge, thumbs and outcome side by side")
    days = sub.add_parser("days", help="the result as it looked each day")
    days.add_argument("experiment")
    replay = sub.add_parser("replay", help="false alarms on replayed A/A tests")
    replay.add_argument("--runs", type=int, default=600)
    sub.add_parser("smoke", help="run everything with assertions")
    args = parser.parse_args(argv)
    plans = load_plans()

    payload: object
    if args.command == "plans":
        payload = plans_payload(plans)
    elif args.command == "size":
        payload = size_payload(args.effect, args.sd, args.affected)
    elif args.command == "assign":
        payload = assign_payload(_pick(plans, args.experiment).name, args.user_id)
    elif args.command == "run":
        plan = _pick(plans, args.experiment)
        if args.users is not None:
            if args.users < 200:
                raise SystemExit("--users must be at least 200")
            plan = plan.model_copy(update={"users": args.users})
        experiment = simulate(plan)
        if args.logged:
            experiment = logged_view(experiment)
        payload = report_payload(analyse(experiment), experiment.true_lift)
    elif args.command == "compare":
        payload = compare_payload(plans)
    elif args.command == "days":
        payload = days_payload(_pick(plans, args.experiment))
    elif args.command == "replay":
        if args.runs < 1:
            raise SystemExit("--runs must be at least 1")
        payload = replay_payload(plans, args.runs)
    else:
        payload = smoke(plans)
    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
