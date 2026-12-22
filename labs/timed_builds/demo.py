"""CLI for the timed interview builds (offline, standard library only).

python -m labs.timed_builds.demo list
python -m labs.timed_builds.demo start looping-agent    # copy the starter, start the clock
python -m labs.timed_builds.demo check looping-agent    # visible checks and time left
python -m labs.timed_builds.demo grade looping-agent    # every check, out of 70
python -m labs.timed_builds.demo smoke                  # starters fail, solutions pass (CI)
"""

from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

from labs.timed_builds.catalog import BUILDS, Build, find
from labs.timed_builds.checks import AUTOMATED_POINTS
from labs.timed_builds.runner import REPO, Outcome, run_checks

WORKSPACE = REPO / "my-builds"
CLOCK_FILE = ".started"


def clock_line(started: float, now: float, minutes: int) -> str:
    used = max(0, int((now - started) // 60))
    left = minutes - used
    if left >= 0:
        return f"{used} min used, {left} min left of {minutes}."
    return f"{used} min used. You are {-left} min over the {minutes} min limit."


def start(build: Build, workspace: Path, now: float) -> Path:
    """Copy the starter into the workspace. Never overwrites earlier work."""
    target = workspace / build.slug
    if target.exists():
        raise FileExistsError(target)
    shutil.copytree(
        build.starter,
        target,
        ignore=shutil.ignore_patterns("__pycache__", "__init__.py"),
    )
    (target / CLOCK_FILE).write_text(str(now), encoding="utf-8")
    return target


def report(outcomes: list[Outcome]) -> str:
    lines = []
    for outcome in outcomes:
        mark = "PASS" if outcome.passed else "FAIL"
        lines.append(f"{mark}  {outcome.check.points:>2}  {outcome.check.expects}")
        if not outcome.passed:
            lines.append(f"          {outcome.detail}")
    earned = sum(item.check.points for item in outcomes if item.passed)
    total = sum(item.check.points for item in outcomes)
    lines.append(f"{earned} of {total} points")
    return "\n".join(lines)


def smoke() -> None:
    for build in BUILDS:
        checks = build.checks()
        if sum(check.points for check in checks) != AUTOMATED_POINTS:
            raise SystemExit(
                f"{build.slug}: points do not add up to {AUTOMATED_POINTS}"
            )
        failed = [
            item
            for item in run_checks(build, build.solution, checks)
            if not item.passed
        ]
        if failed:
            raise SystemExit(f"{build.slug}: solution failed\n{report(failed)}")
        # Two seconds is enough here: only the looping starter ever reaches it.
        untouched = run_checks(build, build.starter / "build.py", checks, timeout=2.0)
        earned = sum(item.check.points for item in untouched if item.passed)
        if earned > AUTOMATED_POINTS // 2:
            raise SystemExit(
                f"{build.slug}: the untouched starter already scores {earned}"
            )
        sys.stdout.write(
            f"{build.slug}: solution {AUTOMATED_POINTS}/{AUTOMATED_POINTS}, "
            f"untouched starter {earned}/{AUTOMATED_POINTS}\n"
        )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Timed interview builds")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    commands.add_parser("smoke")
    for name in ("start", "check", "grade"):
        command = commands.add_parser(name)
        command.add_argument("build", choices=[build.slug for build in BUILDS])
        command.add_argument("--workspace", type=Path, default=WORKSPACE)
    args = parser.parse_args(argv)

    if args.command == "smoke":
        smoke()
        return
    if args.command == "list":
        for build in BUILDS:
            tools = "AI allowed" if build.ai_allowed else "no AI"
            sys.stdout.write(
                f"{build.slug:<18}{build.minutes:>3} min  {tools:<11} {build.title}\n"
            )
        return

    build = find(args.build)
    if args.command == "start":
        try:
            target = start(build, args.workspace, time.time())
        except FileExistsError as error:
            raise SystemExit(
                f"{error} already exists. Rename or delete it to start again."
            ) from None
        sys.stdout.write(
            f"Clock started: {build.minutes} min. Edit {target / 'build.py'}\n"
        )
        return

    target = args.workspace / build.slug
    if not (target / "build.py").exists():
        raise SystemExit(f"No attempt in {target}. Run start {build.slug} first.")
    checks = [
        item for item in build.checks() if item.visible or args.command == "grade"
    ]
    sys.stdout.write(report(run_checks(build, target / "build.py", checks)) + "\n")
    clock = target / CLOCK_FILE
    if clock.exists():
        started = float(clock.read_text(encoding="utf-8"))
        sys.stdout.write(clock_line(started, time.time(), build.minutes) + "\n")


if __name__ == "__main__":
    main()
