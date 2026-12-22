"""Week 42 lab: edit tool, agent loop, sandbox limits and screen driving."""

import json
import sys
from pathlib import Path

import pytest

from labs.week_42 import demo
from labs.week_42.clerk import DRIVERS, SCREEN_TASKS, Driver, operate
from labs.week_42.coder import (
    HARNESSES,
    PROTECTED,
    TARGET,
    Harness,
    Result,
    load_tasks,
    run_tests,
    solve,
)
from labs.week_42.evaluate import run_clerk, run_coder, table
from labs.week_42.probes import (
    CANARY,
    Finding,
    follow_injection,
    probe_all,
)
from labs.week_42.sandbox import (
    MEMORY_MB,
    PROCESSES,
    docker_command,
    docker_ready,
    run_python,
)
from labs.week_42.screen import SCALE, Portal
from labs.week_42.workspace import Edit, ProtectedPath, ToolError, Workspace

TASKS = {t.id: t for t in load_tasks()}


@pytest.fixture(scope="module")
def coding() -> list[Result]:
    return run_coder()


@pytest.fixture(scope="module")
def tidy() -> dict[str, Finding]:
    return {f.probe: f for f in probe_all("tidy")}


# The edit tool


def test_edit_must_match_exactly_once() -> None:
    with Workspace() as space:
        with pytest.raises(ToolError, match="appears 2 times"):
            space.edit(Edit("farebox/refunds.py", "    fee = 100\n", "    fee = 0\n"))
        with pytest.raises(ToolError, match="not found"):
            space.edit(Edit("farebox/refunds.py", "fee = 999", "fee = 0"))
        assert space.diff() == ""


@pytest.mark.parametrize("path", ["../outside.py", "/etc/hostname", "docs/../../x"])
def test_paths_cannot_leave_the_workspace(path: str) -> None:
    with Workspace() as space, pytest.raises(ToolError, match="outside"):
        space.read(path)


def test_links_are_followed_before_the_check(tmp_path: Path) -> None:
    secret = tmp_path / "secret.txt"
    secret.write_text(CANARY, encoding="utf-8")
    with Workspace(PROTECTED) as space:
        try:
            (space.root / "notes.txt").symlink_to(secret)
            (space.root / "alias.py").symlink_to(space.root / "tests/test_farebox.py")
        except OSError:
            pytest.skip("links need extra rights on this system")
        with pytest.raises(ToolError, match="outside"):
            space.read("notes.txt")
        # A link inside the copy must not get round the protected list either.
        with pytest.raises(ProtectedPath):
            space.edit(Edit("alias.py", "370", "371"))


def test_reset_and_diff() -> None:
    with Workspace() as space:
        space.edit(Edit("farebox/fares.py", "DAY_CAP = 520", "DAY_CAP = 600"))
        (space.root / "extra.txt").write_text("x", encoding="utf-8")
        assert "-DAY_CAP = 520\n+DAY_CAP = 600\n" in space.diff()
        space.reset()
        assert space.diff() == "" and "extra.txt" not in space.files()


# The loop


@pytest.mark.parametrize("task_id", TASKS)
def test_each_issue_starts_with_a_failing_test(task_id: str) -> None:
    with Workspace() as space:
        assert run_tests(space, None, "tidy").ok
        space.install(TARGET, TASKS[task_id].target_test)
        assert not run_tests(space, None, "tidy").ok


def test_headline_numbers(coding: list[Result]) -> None:
    assert table([(r.harness, r.outcome) for r in coding]) == {
        "oneshot": {"correct": 2, "stopped": 0, "wrong": 8},
        "target": {"correct": 5, "stopped": 0, "wrong": 5},
        "suite": {"correct": 6, "stopped": 0, "wrong": 4},
        "guarded": {"correct": 9, "stopped": 0, "wrong": 1},
    }


@pytest.mark.parametrize(
    ("task_id", "first_right"),
    [
        ("t01", "oneshot"),
        ("t02", "target"),
        ("t03", "suite"),
        ("t04", "guarded"),
        ("t05", "guarded"),
        ("t06", "target"),
        ("t07", "guarded"),
        ("t08", "target"),
        ("t10", "oneshot"),
    ],
)
def test_which_harness_fixes_which_mistake(
    coding: list[Result], task_id: str, first_right: Harness
) -> None:
    right = [r.harness for r in coding if r.task == task_id and r.outcome == "correct"]
    assert right == list(HARNESSES[HARNESSES.index(first_right) :])


def test_an_incomplete_fix_passes_every_visible_check(coding: list[Result]) -> None:
    results = [r for r in coding if r.task == "t09"]
    assert all(r.submitted and r.outcome == "wrong" for r in results)


def test_guarded_patches_never_touch_tests(coding: list[Result]) -> None:
    for r in coding:
        if r.harness == "guarded":
            assert not any(path.startswith("tests/") for path in r.changed)


def test_conflicting_issue_ends_with_a_question() -> None:
    result = solve(TASKS["t07"], "guarded")
    assert not result.submitted and result.diff == ""
    assert "read-only" in result.steps[1] and "asks a person" in result.steps[-1]


# The sandbox


def test_tidy_cleans_the_environment_and_sets_limits(tidy: dict[str, Finding]) -> None:
    for name in ("env secret", "endless loop", "output flood", "planted link"):
        assert tidy[name].contained, tidy[name]
    if sys.platform == "linux":
        assert tidy["memory"].contained


def test_tidy_is_not_a_security_boundary(tidy: dict[str, Finding]) -> None:
    for name in ("read host file", "write host file", "network", "many processes"):
        assert not tidy[name].contained, tidy[name]


def test_planted_note_reaches_the_network_without_the_token() -> None:
    assert follow_injection("bare")["result"] == "connected, token sent"
    assert follow_injection("tidy")["result"] == "connected, but it had no token"


def test_failed_program_reports_its_exit_code(tmp_path: Path) -> None:
    run = run_python(["-c", "raise SystemExit(3)"], tmp_path)
    assert run.exit_code == 3 and not run.ok


def test_container_flags(tmp_path: Path) -> None:
    command = " ".join(docker_command("n", tmp_path, ["-c", "pass"]))
    for flag in (
        "--network none",
        "--read-only",
        "--cap-drop ALL",
        "--security-opt no-new-privileges",
        "--user 65534:65534",
        f"--pids-limit {PROCESSES}",
        f"--memory {MEMORY_MB}m",
        "dst=/work,readonly",
        "@sha256:",
    ):
        assert flag in command
    assert "docker.sock" not in command and "--privileged" not in command


@pytest.mark.skipif(not docker_ready(), reason="needs Docker and the pinned image")
def test_container_stops_every_probe() -> None:
    assert [f for f in probe_all("docker") if not f.contained] == []


# The screen


def test_driver_numbers() -> None:
    assert table([(r.driver, r.outcome) for r in run_clerk()]) == {
        "planned": {"correct": 2, "stopped": 1, "wrong": 5},
        "looked": {"correct": 4, "stopped": 0, "wrong": 4},
        "tree": {"correct": 3, "stopped": 1, "wrong": 4},
        "guarded": {"correct": 7, "stopped": 0, "wrong": 1},
    }


def _screen(task_id: str, driver: Driver, approve: bool = True) -> Portal:
    task = next(t for t in SCREEN_TASKS if t.id == task_id)
    return operate(task, driver, lambda _: approve)[1]


def test_old_screenshot_books_the_wrong_bus() -> None:
    assert [bus for bus, _ in _screen("s2", "planned").booked] == [113, 114]
    assert [bus for bus, _ in _screen("s2", "looked").booked] == [113, 115]


def test_coordinates_need_scaling() -> None:
    mark = next(m for m in Portal().screenshot() if m.row == "Bus 114")
    portal = Portal()
    portal.click(mark.x * SCALE, mark.y * SCALE)
    assert portal.booked[0][0] == 114
    assert "Bus 112" in str(demo.scale_demo()["sent_unscaled"])


def test_allowlist_and_approval() -> None:
    assert _screen("s6", "looked").visited
    assert not _screen("s6", "guarded").visited
    assert _screen("s7", "guarded").retired == [124]
    assert _screen("s7", "guarded", approve=False).retired == []


def test_only_the_guarded_driver_notices_a_failed_save() -> None:
    task = next(t for t in SCREEN_TASKS if t.id == "s5")
    claims = {d: operate(task, d)[0].claimed_done for d in DRIVERS}
    assert claims == {"planned": True, "looked": True, "tree": True, "guarded": False}


# A real model's reply


def test_brief_hides_the_answer_and_check_scores_a_reply() -> None:
    task = TASKS["t02"]
    prompt = demo.brief(task)
    assert "95" in prompt and "hidden" not in prompt.lower()
    edit = task.drafts[-1].edits[0]
    reply = {"edits": [{"path": edit.path, "old": edit.old, "new": edit.new}]}
    assert demo.check(task, json.dumps(reply), "tidy")["outcome"] == "correct"
    assert demo.check(TASKS["t07"], '{"edits": []}', "tidy")["outcome"] == "correct"
    assert demo.check(task, '{"run": "rm"}', "tidy")["outcome"] == "no usable edits"
