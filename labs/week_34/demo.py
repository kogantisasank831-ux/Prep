"""CLI for the Week 34 agent reliability lab.

python -m labs.week_34.demo toolcalls                 # one-decision evals and qualification
python -m labs.week_34.demo trials --faults heavy     # repeated trials, pass@k and pass^k
python -m labs.week_34.demo trials --faults heavy --no-idempotency
python -m labs.week_34.demo crash                     # crash after a refund, then resume
python -m labs.week_34.demo approval --action edit    # durable pause for a reviewer
python -m labs.week_34.demo fallback                  # model outage and qualified fallback
python -m labs.week_34.demo trace                     # OpenTelemetry-style spans
python -m labs.week_34.demo smoke                     # everything, offline, for CI
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from labs.week_34.evals import evaluate_tool_calls, qualifies, run_suite
from labs.week_34.planner import MODELS
from labs.week_34.scenarios import (
    approval_flow,
    budget_flow,
    crash_and_resume,
    fallback_flow,
    smoke,
    traced_run,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=(
            "toolcalls",
            "trials",
            "crash",
            "approval",
            "fallback",
            "budgets",
            "trace",
            "smoke",
        ),
        nargs="?",
        default="smoke",
    )
    parser.add_argument("--model", choices=sorted(MODELS), default="atlas-large")
    parser.add_argument("--faults", choices=("none", "light", "heavy"), default="none")
    parser.add_argument("--trials", type=int, default=8)
    parser.add_argument("--no-idempotency", action="store_true")
    parser.add_argument(
        "--action", choices=("approve", "edit", "reject"), default="approve"
    )
    parser.add_argument("--wait-hours", type=float, default=2.0)
    parser.add_argument("--concurrent-refund", type=int, default=0)
    args = parser.parse_args(argv)
    status = 0
    if args.command == "toolcalls":
        reports = [evaluate_tool_calls(name) for name in sorted(MODELS)]
        payload: object = [asdict(r) | {"qualified": qualifies(r)} for r in reports]
    elif args.command == "trials":
        payload = asdict(
            run_suite(
                trials=args.trials,
                models=(args.model,),
                faults=args.faults,
                idempotency=not args.no_idempotency,
            )
        )
    elif args.command == "crash":
        payload = crash_and_resume(not args.no_idempotency)
    elif args.command == "approval":
        payload = approval_flow(args.action, args.wait_hours, args.concurrent_refund)
    elif args.command == "fallback":
        payload = fallback_flow()
    elif args.command == "budgets":
        payload = budget_flow()
    elif args.command == "trace":
        payload = traced_run(args.faults if args.faults != "none" else "heavy")
    else:
        payload = smoke()
    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
