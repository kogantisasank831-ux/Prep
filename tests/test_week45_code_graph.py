"""Week 45 lab: the graph, what each strategy finds, and what habits cost."""

import subprocess
import sys
from pathlib import Path

import pytest

from labs.week_45.commands import TOOLS, find, load_commands
from labs.week_45.context import (
    ROOT,
    STRATEGIES,
    compare,
    grep,
    load_tasks,
    prepare,
    score,
)
from labs.week_45.demo import main
from labs.week_45.graph import build, read_repo
from labs.week_45.session import compare_habits, load_sizes, times_sent

LESSONS = Path(__file__).resolve().parents[1] / "content/weeks"
FILES = read_repo(ROOT)
GRAPH = build(FILES)


def missed(strategy: str) -> set[str]:
    return {t.id for t in load_tasks() if not score(t, strategy)[0].complete}


def test_the_example_repository_passes_its_own_tests() -> None:
    done = subprocess.run(
        [sys.executable, "-m", "unittest"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr


def test_an_import_alias_is_followed() -> None:
    callers = {c.caller for c in GRAPH.callers("shelfmark.fines.calculate_fine")}
    assert "shelfmark.accounts.amount_owed" in callers
    assert "shelfmark.reports.fines_building" in callers


def test_methods_with_one_name_are_kept_apart() -> None:
    loan = [c.caller for c in GRAPH.callers("shelfmark.models.Loan.close")]
    hold = [c.caller for c in GRAPH.callers("shelfmark.models.Hold.close")]
    assert loan == ["shelfmark.loans.return_item"]
    assert hold == ["shelfmark.accounts.close_account", "shelfmark.holds.expire_holds"]


def test_an_unresolved_call_is_a_guess_and_not_a_fact() -> None:
    unsure = {c.caller for c in GRAPH.guesses("close")}
    assert unsure == {"shelfmark.desk.Desk.shut", "shelfmark.store.Store.close"}
    assert all(
        c.caller not in unsure for c in GRAPH.callers("shelfmark.store.Store.close")
    )


def test_impact_reaches_tests_through_several_calls() -> None:
    reached = {
        c.caller for c in GRAPH.walk("shelfmark.dates.next_open_day", "callers", 5)
    }
    assert "tests.test_desk.DeskTests.test_a_late_return_is_charged" in reached
    near = {c.caller for c in GRAPH.walk("shelfmark.dates.next_open_day", "callers", 1)}
    assert near == {"shelfmark.dates.due_date"}


def test_walk_stops_on_cycles() -> None:
    graph = build({"m.py": "def a():\n    b()\n\ndef b():\n    a()\n"})
    assert len(graph.walk("m.a", "callees", 10)) == 2
    with pytest.raises(ValueError, match="direction"):
        graph.walk("m.a", "sideways", 1)


def test_stale_files_are_reported() -> None:
    assert GRAPH.stale(FILES) == []
    changed = {**FILES, "shelfmark/money.py": "", "shelfmark/new.py": ""}
    del changed["shelfmark/dates.py"]
    assert GRAPH.stale(changed) == [
        "shelfmark/dates.py",
        "shelfmark/money.py",
        "shelfmark/new.py",
    ]


def test_search_matches_whole_words_in_every_kind_of_file() -> None:
    files = {"a.md": "cap\ncapital\n", "b.py": "x = cap(1)\n"}
    assert grep(files, "cap") == [("a.md", 1), ("b.py", 1)]


def test_locked_results() -> None:
    results = compare()
    table = {
        name: (
            sum(r.complete for r in results if r.strategy == name),
            sum(r.tokens for r in results if r.strategy == name),
            sum(r.calls for r in results if r.strategy == name),
        )
        for name in STRATEGIES
    }
    assert table == {
        "files": (11, 16567, 93),
        "windows": (10, 10930, 128),
        "lines": (6, 1080, 12),
        "map": (2, 14832, 21),
        "graph": (6, 3308, 12),
        "routed": (11, 3915, 21),
    }


def test_the_graph_and_a_search_miss_different_jobs() -> None:
    assert missed("graph") == {"t03", "t04", "t05", "t09", "t10", "t11"}
    assert missed("lines") == {"t01", "t06", "t07", "t08", "t11", "t12"}
    assert missed("graph") & missed("lines") == {"t11"} == missed("routed")


def test_an_old_index_misses_a_new_caller() -> None:
    task = next(t for t in load_tasks() if t.id == "t09")
    repo = prepare(task)
    assert repo.graph.stale(repo.files) == ["shelfmark/reports.py"]
    assert score(task, "graph")[0].missing
    assert not score(task, "routed")[0].missing


def test_each_habit_lowers_what_is_sent() -> None:
    usage = compare_habits(load_sizes())
    assert [u.sent for u in usage] == [4026400, 1463200, 1417600, 779200]
    assert [u.cost for u in usage] == [575255, 304100, 264580, 123460]
    assert [u.largest for u in usage] == [150100, 43300, 35700, 18900]


def test_times_sent() -> None:
    assert times_sent(3, 40) == 37
    assert times_sent(40, 40) == 0
    with pytest.raises(ValueError, match="between"):
        times_sent(0, 40)


def test_commands_are_complete_and_shown_in_the_lesson() -> None:
    data = load_commands()
    assert set(data.sources) == set(TOOLS)
    lesson = (LESSONS / "week-45.md").read_text(encoding="utf-8")
    assert f"last_reviewed: {data.checked}" in lesson
    for item in data.command:
        row = [getattr(item, tool) for tool in TOOLS]
        shown = " | ".join("—" if c == "-" else f"`{c}`" for c in row)
        assert f"| {shown} |" in lesson, item.want


def test_find_needs_every_word() -> None:
    assert [c.claude_code for c in find("plan used")] == ["/usage"]
    assert find("no such command") == []


def test_cli(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["smoke"]) == 0
    assert "smoke: ok" in capsys.readouterr().out
    assert main(["ask", "t03", "--with", "graph", "--show"]) == 0
    assert "no callers found" in capsys.readouterr().out
    assert main(["callers", "shelfmark.models.Loan.close"]) == 0
    assert "return_item" in capsys.readouterr().out
    for command in (["graph"], ["jobs"], ["session"], ["how", "context"]):
        assert main(command) == 0
    with pytest.raises(SystemExit, match="Did you mean"):
        main(["callers", "close"])
