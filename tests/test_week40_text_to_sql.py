"""Week 40 lab: ERD reading, join planning, grain, guard and evaluation."""

import json
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from labs.week_40 import database, demo, semantic
from labs.week_40.agent import DataAgent
from labs.week_40.erd import fans_out, infer_relationships
from labs.week_40.evaluate import evaluate, load_questions, same_result
from labs.week_40.guard import (
    GuardedDatabase,
    Principal,
    QueryError,
    QueryRefused,
    QueryResult,
)
from labs.week_40.prompts import build_prompt, link_tables
from labs.week_40.reader import read


@pytest.fixture(scope="module")
def agent() -> Iterator[DataAgent]:
    with DataAgent() as shared:
        yield shared


def rows(agent: DataAgent, question: str, pipeline: str) -> dict[object, object]:
    result = agent.answer(question, pipeline).result
    assert result is not None
    return {r[0]: r[1] for r in result.rows}


def test_database_is_reproducible(tmp_path: Path) -> None:
    dumps = []
    for name in ("a.db", "b.db"):
        database.build(tmp_path / name)
        db = sqlite3.connect(tmp_path / name)
        dumps.append("\n".join(db.iterdump()))
        db.close()
    assert dumps[0] == dumps[1]


def test_erd_reads_declared_relationships(agent: DataAgent) -> None:
    labels = [r.label for r in agent.declared.relationships]
    assert len(labels) == 12
    assert "rentals.out_store -> stores.store_id" in labels
    assert not any(label.startswith("svc_log") for label in labels)


def test_value_overlap_alone_is_weak_evidence(agent: DataAgent) -> None:
    db = sqlite3.connect(agent.path)
    candidates = infer_relationships(db, agent.declared)
    db.close()
    assert len(candidates) > 5
    kept = [c.relationship.label for c in candidates if c.convincing]
    assert kept == ["svc_log.asset_tag -> bikes.frame_no"]


def test_mermaid_marks_the_inferred_link(agent: DataAgent) -> None:
    text = agent.erd.mermaid()
    assert text.startswith("erDiagram")
    assert 'bikes ||..o{ svc_log : "asset_tag (inferred)"' in text
    assert 'stores ||..o{ rentals : "out_store"' in text
    assert 'rentals ||--o{ rental_bikes : "rental_id"' in text


def test_two_roles_give_two_paths(agent: DataAgent) -> None:
    paths = agent.erd.paths("rentals", "stores")
    assert [p[0].relationship.many_column for p in paths] == ["out_store", "in_store"]
    assert not any(fans_out(p) for p in paths)


def test_direction_decides_fan_out(agent: DataAgent) -> None:
    assert not fans_out(agent.erd.paths("rental_bikes", "rentals")[0])
    assert fans_out(agent.erd.paths("rentals", "rental_bikes")[0])
    assert all(fans_out(p) for p in agent.erd.paths("payments", "models"))


def test_names_alone_join_through_the_wrong_table(agent: DataAgent) -> None:
    question = "How many bookings did each pickup store take?"
    guessed = agent.answer(question, "names")
    assert guessed.sql is not None and "JOIN staff" in guessed.sql
    right = rows(agent, question, "erd")
    wrong = rows(agent, question, "names")
    assert sum(map(int, map(str, wrong.values()))) == 600  # plausible total
    assert wrong != right


def test_flat_join_double_counts_and_split_does_not(agent: DataAgent) -> None:
    question = "Show revenue and bikes hired for each pickup store"
    flat = rows(agent, question, "notes")
    safe = rows(agent, question, "agent")
    assert all(float(str(flat[s])) > float(str(safe[s])) for s in safe)


def test_repair_fixes_the_dialect_error(agent: DataAgent) -> None:
    answer = agent.answer("How many bookings were there each month?", "erd")
    assert any("no such function: DATE_TRUNC" in s for s in answer.steps)
    assert answer.sql is not None and "strftime" in answer.sql
    assert answer.result is not None and len(answer.result.rows) == 6


def test_unsafe_breakdown_is_refused_with_a_reason(agent: DataAgent) -> None:
    answer = agent.answer("Show revenue by bike category")
    assert answer.abstained and "counted once for every" in str(answer.reason)
    assert not agent.answer("Show revenue by bike category", "notes").abstained


def test_unread_words_stop_the_agent(agent: DataAgent) -> None:
    assert read("How many weekend bookings did we take?").unread == ("weekend",)
    answer = agent.answer("How many weekend bookings did we take?")
    assert answer.abstained and "weekend" in str(answer.reason)


def test_agent_falls_back_to_checked_sql(agent: DataAgent) -> None:
    question = (
        "How many bikes do we own and how many service jobs were there "
        "in each category?"
    )
    answer = agent.answer(question)
    assert answer.route == "sql" and answer.result is not None
    assert any(s.startswith("fan-out check") for s in answer.steps)
    assert sum(int(str(r[2])) for r in answer.result.rows) == 60


def test_semantic_layer_rejects_unknown_metric(agent: DataAgent) -> None:
    with pytest.raises(semantic.NotCovered):
        agent.layer.compile(read("How many bikes do we own?"), agent.erd)


@pytest.mark.parametrize("name", list(demo.HOSTILE))
def test_guard_blocks_hostile_sql(agent: DataAgent, name: str) -> None:
    with pytest.raises(QueryError):
        agent.guard.run(demo.HOSTILE[name])


def test_guard_limits(agent: DataAgent) -> None:
    result = agent.guard.run("SELECT rental_id FROM rentals")
    assert result.truncated and len(result.rows) == 200
    with pytest.raises(QueryRefused, match="too long"):
        agent.guard.run("SELECT 1 " + " " * 5000)


def test_an_authorizer_on_views_can_be_bypassed(tmp_path: Path) -> None:
    """Why the guard copies permitted data instead of trusting view names."""
    path = tmp_path / "fernhill.db"
    database.build(path)
    db = sqlite3.connect(path)
    db.execute("CREATE TEMP VIEW customers AS SELECT tier FROM main.customers")

    def only_through_view(
        action: int, table: str | None, _c: str | None, d: str | None, via: str | None
    ) -> int:
        direct = action == sqlite3.SQLITE_READ and d == "main" and via != table
        return sqlite3.SQLITE_DENY if direct else sqlite3.SQLITE_OK

    db.set_authorizer(only_through_view)
    with pytest.raises(sqlite3.DatabaseError, match="prohibited"):
        db.execute("SELECT email FROM main.customers")
    leaked = db.execute(demo.HOSTILE["shadowed name"]).fetchall()
    db.close()
    assert len(leaked) == 120


def test_row_scope_applies_to_every_table(agent: DataAgent) -> None:
    guard = GuardedDatabase(agent.path, Principal("harbour-manager", (1,)))
    out = guard.run("SELECT DISTINCT out_store FROM rentals").rows
    loose = guard.run(
        "SELECT COUNT(*) FROM payments WHERE rental_id NOT IN "
        "(SELECT rental_id FROM rentals)"
    ).rows
    guard.close()
    assert out == ((1,),) and loose == ((0,),)


def test_scope_with_no_stores_sees_nothing(agent: DataAgent) -> None:
    guard = GuardedDatabase(agent.path, Principal("nobody", ()))
    assert guard.run("SELECT COUNT(*) FROM payments").rows == ((0,),)
    guard.close()


def test_result_comparison_rules() -> None:
    want = QueryResult(("a", "b"), (("x", 1), ("y", 2)), False)
    swapped = QueryResult(("n", "k"), ((2.0, "y"), (1.0, "x")), False)
    repeated = QueryResult(("a", "b"), (("x", 1), ("x", 1), ("y", 2)), False)
    assert same_result(swapped, want)
    assert not same_result(swapped, want, ordered=True)
    assert not same_result(repeated, want)


def test_linking_adds_bridge_tables(agent: DataAgent) -> None:
    question = "Show bookings and revenue for each region"
    tables = link_tables(read(question), agent.erd)
    assert set(tables) == {"payments", "rentals", "stores"}
    prompt = build_prompt(question, agent.erd, linked=True)
    assert "svc_log" not in prompt and "payments.rental_id ->" in prompt


def test_prompts_never_show_hidden_columns(agent: DataAgent) -> None:
    for level in ("names", "erd", "notes"):
        prompt = build_prompt("Show bookings by month", agent.erd, level)
        assert "email" not in prompt and "full_name" not in prompt


def test_gold_queries_run_and_return_rows(agent: DataAgent) -> None:
    for q in load_questions("tuning") + load_questions("heldout"):
        assert (q.gold is None) == (q.category == "refuse")
        if q.gold is not None and q.id != "q25":
            assert agent.guard.run(q.gold).rows, q.id


def test_headline_numbers(agent: DataAgent) -> None:
    def table(which: str) -> dict[str, tuple[int, int, int]]:
        return {
            r.pipeline: (r.count("correct"), r.count("abstained"), r.count("wrong"))
            for r in evaluate(agent, which)
        }

    assert table("tuning") == {
        "names": (8, 4, 17),
        "erd": (14, 1, 14),
        "notes": (21, 1, 7),
        "semantic": (25, 4, 0),
        "agent": (28, 1, 0),
    }
    assert table("heldout") == {
        "names": (0, 4, 6),
        "erd": (2, 1, 7),
        "notes": (6, 1, 3),
        "semantic": (4, 6, 0),
        "agent": (4, 6, 0),
    }


@pytest.mark.parametrize(
    "argv",
    [
        ["erd"],
        ["paths", "payments", "stores"],
        ["ask", "q18"],
        ["check", "q02", "SELECT SUM(cost_cents) / 100.0 FROM svc_log"],
        ["check", "q26", "SELECT 1"],
        ["scope"],
        ["smoke"],
    ],
    ids=lambda a: "-".join(a[:2]),
)
def test_cli(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    assert demo.main(argv) == 0
    assert json.loads(capsys.readouterr().out)
