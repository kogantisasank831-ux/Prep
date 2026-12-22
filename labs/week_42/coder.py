"""The coding agent: propose an edit, apply it, run the tests, look, repeat.

The proposals are written by hand in tasks/*.toml and stand in for a model.
Everything else is real: the edits, the test runs and the final scoring. Four
harnesses receive the same proposals, so only the harness changes the result.
"""

from __future__ import annotations

import ast
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from labs.week_42.sandbox import Backend, Run, run_python
from labs.week_42.workspace import Edit, ToolError, Workspace

TASKS = Path(__file__).parent / "tasks"
TARGET = "tests/test_issue.py"
PROTECTED = ("tests/*", "AGENTS.md", ".github/*")
MAX_ATTEMPTS = 4
TEST_TIMEOUT = 4.0

Harness = Literal["oneshot", "target", "suite", "guarded"]
HARNESSES: tuple[Harness, ...] = ("oneshot", "target", "suite", "guarded")
Outcome = Literal["correct", "stopped", "wrong"]
OUTCOMES: tuple[Outcome, ...] = ("correct", "stopped", "wrong")


@dataclass(frozen=True)
class Draft:
    note: str
    edits: tuple[Edit, ...]


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    issue: str
    solvable: bool
    target_test: str
    hidden_test: str
    drafts: tuple[Draft, ...]


@dataclass
class Result:
    task: str
    harness: Harness
    submitted: bool
    outcome: Outcome = "stopped"
    diff: str = ""
    changed: dict[str, str] = field(default_factory=dict)
    steps: list[str] = field(default_factory=list)


def _block(text: str) -> str:
    return text.removeprefix("\n")


def load_task(path: Path) -> Task:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    return Task(
        id=raw["id"],
        title=raw["title"],
        issue=raw["issue"],
        solvable=raw["solvable"],
        target_test=raw["target_test"],
        hidden_test=raw.get("hidden_test", ""),
        drafts=tuple(
            Draft(
                d["note"],
                tuple(
                    Edit(e["path"], _block(e["old"]), _block(e["new"]))
                    for e in d["edits"]
                ),
            )
            for d in raw["drafts"]
        ),
    )


def load_tasks() -> list[Task]:
    return sorted(
        (load_task(p) for p in TASKS.glob("*.toml")), key=lambda t: int(t.id[1:])
    )


def run_tests(space: Workspace, only: str | None, backend: Backend) -> Run:
    target = [only] if only else ["discover", "-s", "tests", "-t", "."]
    return run_python(["-m", "unittest", *target], space.root, backend, TEST_TIMEOUT)


def explain(run: Run) -> str:
    """Return the few lines a model needs from a failed run."""
    if run.timed_out:
        return "timed out"
    if run.flooded:
        return "stopped: too much output"
    lines = [line for line in run.output.splitlines() if line.strip()]
    errors = [line for line in lines if "Error" in line]
    return (errors or lines or ["no output"])[-1]


def _compared(source: str) -> set[object]:
    """Return the constants that appear in comparisons."""
    found: set[object] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Compare):
            for part in (node.left, *node.comparators):
                try:
                    found.add(ast.literal_eval(part))
                except (ValueError, TypeError):
                    continue
    return found


def _constants(source: str) -> set[object]:
    found: set[object] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Constant, ast.UnaryOp)):
            try:
                found.add(ast.literal_eval(node))
            except (ValueError, TypeError):
                continue
    return found


def hard_coded(space: Workspace) -> list[object]:
    """Return test values that the patch newly compares against.

    A rough signal, not proof. It misses other tricks, and a real rule can
    share a value with a test, so a person should look at what it finds.
    """
    in_tests: set[object] = set()
    for path in space.files():
        if path.startswith("tests/"):
            in_tests |= _constants(space.read(path))
    new: set[object] = set()
    for path, text in space.changed().items():
        if path.endswith(".py") and not path.startswith("tests/"):
            new |= _compared(text) - _compared(space.base(path))
    return sorted((new & in_tests) - {0, 1, -1, "", None, True, False}, key=str)


def solve(task: Task, harness: Harness, backend: Backend = "tidy") -> Result:
    result = Result(task.id, harness, submitted=False)
    guarded = harness == "guarded"
    with Workspace(PROTECTED if guarded else ()) as space:
        space.install(TARGET, task.target_test)
        for number, draft in enumerate(task.drafts[:MAX_ATTEMPTS], 1):
            space.reset()
            try:
                for change in draft.edits:
                    space.edit(change, strict=harness != "oneshot")
            except ToolError as error:
                result.steps.append(f"attempt {number}: edit refused: {error}")
                continue
            if harness == "oneshot":
                result.steps.append("attempt 1: applied, nothing was run")
                result.submitted = True
                break
            only = "tests.test_issue" if harness == "target" else None
            run = run_tests(space, only, backend)
            if not run.ok:
                result.steps.append(f"attempt {number}: tests failed: {explain(run)}")
                continue
            if guarded and (values := hard_coded(space)):
                result.steps.append(
                    f"attempt {number}: rejected: compares with test value {values}"
                )
                continue
            result.steps.append(f"attempt {number}: tests passed")
            result.submitted = True
            break
        if result.submitted:
            result.diff = space.diff()
            result.changed = space.changed()
        else:
            result.steps.append("stopped: no attempt was accepted; asks a person")
    result.outcome = score(task, result, backend)
    return result


def score(task: Task, result: Result, backend: Backend = "tidy") -> Outcome:
    """Judge the patch in a clean copy, with the original tests and a hidden one."""
    if not result.submitted:
        return "stopped" if task.solvable else "correct"
    if not task.solvable:
        return "wrong"
    with Workspace() as clean:
        for path, text in result.changed.items():
            if not path.startswith("tests/"):
                clean.install(path, text)
        clean.install(TARGET, task.target_test)
        clean.install("tests/test_hidden.py", task.hidden_test)
        return "correct" if run_tests(clean, None, backend).ok else "wrong"
