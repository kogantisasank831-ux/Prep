"""Run checks against a candidate file, each in its own process.

A practice solution may loop forever or call ``sys.exit``. One process per check,
with a timeout, means a hang costs one check and not the whole grade.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

from labs.timed_builds.catalog import Build, find
from labs.timed_builds.checks import Check

REPO = Path(__file__).resolve().parents[2]
TIMEOUT_SECONDS = 10.0
WORKERS = 4


@dataclass(frozen=True)
class Outcome:
    check: Check
    passed: bool
    detail: str


def load_candidate(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("candidate_build", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    # Dataclasses look their module up by name while the file is executing.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run_one(build: Build, path: Path, check: Check, timeout: float) -> Outcome:
    command = [
        sys.executable,
        "-m",
        "labs.timed_builds.runner",
        build.slug,
        str(path.resolve()),
        check.name,
    ]
    try:
        done = subprocess.run(
            command,
            cwd=REPO,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return Outcome(
            check, False, f"still running after {timeout:g} s, so it was stopped"
        )
    if done.returncode == 0 and done.stdout.endswith("check passed\n"):
        return Outcome(check, True, "")
    lines = done.stderr.strip().splitlines()
    return Outcome(check, False, lines[-1] if lines else "the process ended early")


def run_checks(
    build: Build, path: Path, checks: Iterable[Check], timeout: float = TIMEOUT_SECONDS
) -> list[Outcome]:
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(
            pool.map(lambda check: run_one(build, path, check, timeout), checks)
        )


def _child(slug: str, path: str, name: str) -> None:
    check = next(item for item in find(slug).checks() if item.name == name)
    check.run(load_candidate(Path(path)))
    sys.stdout.write("check passed\n")


if __name__ == "__main__":
    _child(*sys.argv[1:4])
