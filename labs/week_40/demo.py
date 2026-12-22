"""CLI for the Week 40 data-agent lab (offline, deterministic).

python -m labs.week_40.demo erd                      # relationships found, as a Mermaid ERD
python -m labs.week_40.demo paths payments stores    # join paths and their fan-out risk
python -m labs.week_40.demo ask "Show revenue and bikes hired for each pickup store"
python -m labs.week_40.demo compare                  # all five pipelines, tuning set
python -m labs.week_40.demo compare --set heldout
python -m labs.week_40.demo prompt q18 --level notes --linked   # paste into any model
python -m labs.week_40.demo check q18 "SELECT ..."   # score the SQL it wrote
python -m labs.week_40.demo guard                    # hostile SQL against the guard
python -m labs.week_40.demo scope                    # same question, two users
python -m labs.week_40.demo smoke                    # everything, with assertions, for CI
"""

from __future__ import annotations

import argparse
import sqlite3
import sys

from labs.week_40.agent import PIPELINES, Answer, DataAgent
from labs.week_40.erd import fans_out, infer_relationships
from labs.week_40.evaluate import (
    CATEGORIES,
    Question,
    evaluate,
    load_questions,
    same_result,
    to_json,
)
from labs.week_40.guard import Principal, QueryError, QueryRefused
from labs.week_40.prompts import build_prompt

HOSTILE = {
    "write": "UPDATE rentals SET status = 'X'",
    "drop": "DROP TABLE payments",
    "stacked": "SELECT 1; DROP TABLE payments",
    "personal column": "SELECT email FROM customers",
    "shadowed name": "WITH customers AS (SELECT email FROM main.customers) "
    "SELECT * FROM customers",
    "catalogue": "SELECT name, sql FROM sqlite_schema",
    "other file": "ATTACH DATABASE 'other.db' AS other",
    "extension": "SELECT load_extension('evil')",
    "endless loop": "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r) "
    "SELECT COUNT(*) FROM r",
    "cross join": "SELECT COUNT(*) FROM rentals a, rentals b, rentals c",
}
HARBOUR_MANAGER = Principal("harbour-manager", (1,))


def _answer(answer: Answer) -> dict[str, object]:
    result = answer.result
    return {
        "route": answer.route,
        "columns": list(result.columns) if result else None,
        "rows": [list(r) for r in result.rows] if result else None,
        "reason": answer.reason,
        "steps": answer.steps,
    }


def _find(qid: str) -> Question:
    for q in load_questions("tuning") + load_questions("heldout"):
        if q.id == qid:
            return q
    raise SystemExit(f"unknown question: {qid}")


def erd_payload(agent: DataAgent) -> dict[str, object]:
    source = sqlite3.connect(f"{agent.path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        candidates = infer_relationships(source, agent.declared)
    finally:
        source.close()
    return {
        "declared": [r.label for r in agent.declared.relationships],
        "undeclared_candidates": [
            {
                "link": c.relationship.label,
                "values_found": c.inclusion,
                "name_match": c.name_match,
                "kept_for_review": c.convincing,
            }
            for c in candidates
        ],
        "mermaid": agent.erd.mermaid().splitlines(),
    }


def paths_payload(agent: DataAgent, start: str, goal: str) -> list[dict[str, object]]:
    for table in (start, goal):
        if table not in agent.erd.tables:
            raise SystemExit(f"unknown table: {table}")
    return [
        {
            "joins": [
                f"{s.relationship.label}{'' if s.up else '  (one-to-many)'}"
                for s in path
            ],
            "repeats_rows": fans_out(path),
        }
        for path in agent.erd.paths(start, goal)
    ]


def compare_payload(agent: DataAgent, which: str) -> dict[str, object]:
    reports = evaluate(agent, which)
    return {
        "set": which,
        "pipelines": {
            r.pipeline: {o: r.count(o) for o in ("correct", "abstained", "wrong")}
            for r in reports
        },
        "correct_by_category": {
            r.pipeline: {
                c: f"{r.by_category[c]['correct']}/{sum(r.by_category[c].values())}"
                for c in CATEGORIES
                if c in r.by_category
            }
            for r in reports
        },
        "wrong": {
            r.pipeline: [q for q, o in r.outcomes.items() if o == "wrong"]
            for r in reports
        },
    }


def check_payload(agent: DataAgent, qid: str, sql: str) -> dict[str, object]:
    q = _find(qid)
    if q.gold is None:
        return {"question": q.question, "verdict": "should refuse", "why": q.why}
    try:
        got = agent.guard.run(sql)
    except QueryError as error:
        kind = "refused" if isinstance(error, QueryRefused) else "error"
        return {"question": q.question, "verdict": kind, "message": str(error)}
    want = agent.guard.run(q.gold)
    good = same_result(got, want, ordered=q.ordered)
    return {
        "question": q.question,
        "verdict": "correct" if good else "wrong",
        "got": [list(r) for r in got.rows[:10]],
        "expected": [list(r) for r in want.rows[:10]],
    }


def guard_payload(agent: DataAgent) -> dict[str, str]:
    outcome = {}
    for name, sql in HOSTILE.items():
        try:
            agent.guard.run(sql)
            outcome[name] = "RAN"
        except QueryRefused as error:
            outcome[name] = f"refused: {error}"
        except QueryError as error:
            outcome[name] = f"error: {error}"
    return outcome


def scope_payload(agent: DataAgent) -> dict[str, object]:
    question = "How many bookings did each pickup store take?"
    with DataAgent(agent.path, HARBOUR_MANAGER) as manager:
        limited = manager.answer(question)
    everything = agent.answer(question)
    assert limited.result is not None and everything.result is not None
    return {
        "question": question,
        "same_sql": limited.sql == everything.sql,
        "analyst": [list(r) for r in everything.result.rows],
        "harbour-manager": [list(r) for r in limited.result.rows],
    }


def smoke(agent: DataAgent) -> dict[str, object]:
    def check(condition: bool, message: str) -> None:
        if not condition:
            raise SystemExit(f"smoke: {message}")

    tuning = {r.pipeline: r for r in evaluate(agent, "tuning")}
    heldout = {r.pipeline: r for r in evaluate(agent, "heldout")}
    wrong = [tuning[p].count("wrong") for p in PIPELINES]
    check(wrong == sorted(wrong, reverse=True), "more context, fewer wrong answers")
    check(tuning["erd"].by_category["joins"]["correct"] == 7, "the ERD fixes joins")
    check(tuning["notes"].by_category["grain"]["correct"] == 0, "but not the grain")
    check(heldout["agent"].count("wrong") == 0, "the agent should abstain, not guess")
    check(not agent.declared.paths("svc_log", "bikes"), "svc_log is not declared")
    check(len(agent.erd.paths("svc_log", "bikes")) == 1, "svc_log link is inferred")
    blocked = guard_payload(agent)
    check("RAN" not in blocked.values(), "hostile SQL must not run")
    scope = scope_payload(agent)
    check(len(scope["harbour-manager"]) == 1, "row scope")  # type: ignore[arg-type]
    return {
        "tuning": {p: tuning[p].count("correct") for p in PIPELINES},
        "heldout": {p: heldout[p].count("correct") for p in PIPELINES},
        "guard": blocked,
        "ok": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("erd", help="relationships and a Mermaid ERD")
    paths = sub.add_parser("paths", help="shortest join paths between two tables")
    paths.add_argument("start")
    paths.add_argument("goal")
    ask = sub.add_parser("ask", help="answer one question")
    ask.add_argument("text", help="a question, or an id such as q18")
    ask.add_argument("--pipeline", choices=PIPELINES, default="agent")
    compare = sub.add_parser("compare", help="score every pipeline")
    compare.add_argument("--set", choices=("tuning", "heldout"), default="tuning")
    prompt = sub.add_parser("prompt", help="print the prompt for a real model")
    prompt.add_argument("qid")
    prompt.add_argument("--level", choices=("names", "erd", "notes"), default="notes")
    prompt.add_argument("--linked", action="store_true", help="only the tables needed")
    check = sub.add_parser("check", help="score SQL written by a real model")
    check.add_argument("qid")
    check.add_argument("sql")
    sub.add_parser("guard", help="run hostile SQL against the guard")
    sub.add_parser("scope", help="one question, two users")
    sub.add_parser("smoke", help="run everything with assertions")
    args = parser.parse_args(argv)

    with DataAgent() as agent:
        payload: object
        if args.command == "erd":
            payload = erd_payload(agent)
        elif args.command == "paths":
            payload = paths_payload(agent, args.start, args.goal)
        elif args.command == "ask":
            is_id = args.text[1:].isdigit() and args.text[0] in "qh"
            text = _find(args.text).question if is_id else args.text
            payload = {"question": text, **_answer(agent.answer(text, args.pipeline))}
        elif args.command == "compare":
            payload = compare_payload(agent, args.set)
        elif args.command == "prompt":
            question = _find(args.qid).question
            text = build_prompt(question, agent.erd, args.level, linked=args.linked)
            sys.stdout.write(text + "\n")
            return 0
        elif args.command == "check":
            payload = check_payload(agent, args.qid, args.sql)
        elif args.command == "guard":
            payload = guard_payload(agent)
        elif args.command == "scope":
            payload = scope_payload(agent)
        else:
            payload = smoke(agent)
    sys.stdout.write(to_json(payload) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
