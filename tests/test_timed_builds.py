from __future__ import annotations

import re
from pathlib import Path

import pytest

from labs.timed_builds.catalog import BUILDS, Build, find
from labs.timed_builds.checks import AUTOMATED_POINTS
from labs.timed_builds.demo import CLOCK_FILE, clock_line, main, start
from labs.timed_builds.runner import run_checks

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "interview-prep" / "timed-builds"

# A shortcut someone could plausibly take, as an edit to the model solution, and
# the checks that must notice it.
SHORTCUTS: tuple[tuple[str, str, str, set[str]], ...] = (
    (
        "noisy-extraction",
        "if total not in amounts:",
        "if False:",
        {"rejects_wrong_total"},
    ),
    (
        "noisy-extraction",
        "elif normalise(quoted) not in source:",
        "elif False:",
        {"rejects_invented_quotes"},
    ),
    (
        "looping-agent",
        "json.dumps([call.name, dict(call.args)], sort_keys=True)",
        "json.dumps([call.name, dict(call.args)])",
        {"one_key_per_write", "alternating_stuck"},
    ),
    (
        "looping-agent",
        "outcome = (signature(action), result)",
        'outcome = (signature(action), "")',
        {"polling_allowed"},
    ),
    (
        "looping-agent",
        "return [task, *history[max(0, len(history) - room) :]]",
        "return list(messages[-window:])",
        {"task_visible"},
    ),
    (
        "model-gateway",
        "self._available[tenant] -= max_tokens\n",
        "await asyncio.sleep(0)\n        self._available[tenant] -= max_tokens\n",
        {"budget"},
    ),
    (
        "model-gateway",
        "self._available[tenant] += max_tokens - spent",
        "self._available[tenant] += (max_tokens - spent) if spent else 0",
        {"falls_back", "deadline", "cancelling"},
    ),
    (
        "model-gateway",
        "if now + shortest >= deadline:",
        "if False:",
        {"deadline"},
    ),
    (
        "qa-with-evals",
        'if item.status == "current"',
        "if item.status",
        {"archived_stay_out"},
    ),
    (
        "qa-with-evals",
        "MIN_COVERAGE = 0.45",
        "MIN_COVERAGE = 0.0",
        {"says_no", "plain_questions", "held_out_refusals", "evals_catch_faults"},
    ),
    (
        "review-ai-change",
        "return cleaned if cleaned in LABELS else NEEDS_HUMAN",
        "return next((item for item in LABELS if item in cleaned), NEEDS_HUMAN)",
        {"unclear_labels"},
    ),
    (
        "review-ai-change",
        "if item.ticket.text not in shown",
        "if item.ticket.text",
        {"no_leak"},
    ),
    (
        "answer-cache",
        "key = (tenant, prompt)",
        'key = (tenant, prompt.split("QUESTION")[1])',
        {"groups", "language", "changes"},
    ),
    (
        "answer-cache",
        "key = (tenant, prompt)",
        'key = ("", prompt.split("QUESTION")[1])',
        {"firms", "groups", "language", "changes"},
    ),
)


@pytest.mark.parametrize("build", BUILDS, ids=lambda build: build.slug)
def test_points_and_names_are_consistent(build: Build) -> None:
    checks = build.checks()
    assert sum(check.points for check in checks) == AUTOMATED_POINTS
    assert len({check.name for check in checks}) == len(checks)
    assert 2 <= sum(check.visible for check in checks) < len(checks)


@pytest.mark.parametrize("build", BUILDS, ids=lambda build: build.slug)
def test_the_solution_passes_and_the_starter_does_not(build: Build) -> None:
    failed = [
        item
        for item in run_checks(build, build.solution, build.checks())
        if not item.passed
    ]
    assert not failed
    untouched = run_checks(
        build, build.starter / "build.py", build.checks(), timeout=3.0
    )
    assert sum(item.check.points for item in untouched if item.passed) <= 10


@pytest.mark.parametrize(("slug", "old", "new", "caught_by"), SHORTCUTS)
def test_checks_notice_a_shortcut(
    slug: str, old: str, new: str, caught_by: set[str], tmp_path: Path
) -> None:
    build = find(slug)
    source = build.solution.read_text(encoding="utf-8")
    assert source.count(old) == 1
    attempt = tmp_path / "build.py"
    attempt.write_text(source.replace(old, new), encoding="utf-8")
    outcomes = run_checks(build, attempt, build.checks(), timeout=5.0)
    assert {item.check.name for item in outcomes if not item.passed} == caught_by


def test_a_hang_costs_one_check(tmp_path: Path) -> None:
    build = find("looping-agent")
    attempt = tmp_path / "build.py"
    attempt.write_text("while True:\n    pass\n", encoding="utf-8")
    (outcome,) = run_checks(build, attempt, build.checks()[:1], timeout=0.5)
    assert not outcome.passed
    assert "still running" in outcome.detail


def test_an_early_exit_is_not_a_pass(tmp_path: Path) -> None:
    build = find("looping-agent")
    attempt = tmp_path / "build.py"
    attempt.write_text("raise SystemExit(0)\n", encoding="utf-8")
    (outcome,) = run_checks(build, attempt, build.checks()[:1])
    assert not outcome.passed


def test_start_copies_the_starter_once(tmp_path: Path) -> None:
    build = find("qa-with-evals")
    target = start(build, tmp_path, 1000.0)
    assert {path.name for path in target.iterdir()} == {
        "build.py",
        "articles.json",
        CLOCK_FILE,
    }
    (target / "build.py").write_text("# my work\n", encoding="utf-8")
    with pytest.raises(FileExistsError):
        start(build, tmp_path, 2000.0)
    assert (target / "build.py").read_text(encoding="utf-8") == "# my work\n"


def test_check_hides_what_grade_shows(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    workspace = ["--workspace", str(tmp_path)]
    main(["start", "looping-agent", *workspace])
    capsys.readouterr()
    main(["check", "looping-agent", *workspace])
    assert "taking turns" not in capsys.readouterr().out
    main(["grade", "looping-agent", *workspace])
    shown = capsys.readouterr().out
    assert "taking turns" in shown
    assert "60 min left of 60" in shown


def test_clock_reports_time_over() -> None:
    assert clock_line(0.0, 600.0, 45) == "10 min used, 35 min left of 45."
    assert (
        clock_line(0.0, 3000.0, 45)
        == "50 min used. You are 5 min over the 45 min limit."
    )


@pytest.mark.parametrize("build", BUILDS, ids=lambda build: build.slug)
def test_each_page_matches_its_build(build: Build) -> None:
    page = (PAGES / f"{build.slug}.md").read_text(encoding="utf-8")
    hub = (PAGES / "index.md").read_text(encoding="utf-8")
    assert f'permalink: "/interview-prep/timed-builds/{build.slug}/"' in page
    assert f'title: "{build.title}"' in page
    assert f'data-minutes="{build.minutes}"' in page
    assert f"/interview-prep/timed-builds/{build.slug}/" in hub
    # The clock plan's stages must fill the whole time.
    stages = re.findall(r'data-until="(\d+)"', page)
    assert [int(stage) for stage in stages] == sorted({int(stage) for stage in stages})
    assert int(stages[-1]) == build.minutes
    # Hidden checks are described only inside the spoiler section.
    before, after = page.split("## After the clock stops", 1)
    for check in build.checks():
        assert (check.expects in before) == check.visible, check.name
        assert check.expects in after, check.name


def test_every_quoted_solution_is_the_real_code() -> None:
    for build in BUILDS:
        page = (PAGES / f"{build.slug}.md").read_text(encoding="utf-8")
        after = page.split("## After the clock stops", 1)[1]
        source = build.solution.read_text(encoding="utf-8")
        blocks = re.findall(r"```python\n(.*?)```", after, re.DOTALL)
        assert blocks, build.slug
        for block in blocks:
            assert block.strip("\n") in source, f"{build.slug}:\n{block}"
