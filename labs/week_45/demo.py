"""CLI for the Week 45 lab. No model is called.

python -m labs.week_45.demo graph                            # size of the index
python -m labs.week_45.demo callers shelfmark.fines.calculate_fine
python -m labs.week_45.demo impact shelfmark.dates.next_open_day
python -m labs.week_45.demo jobs                             # the twelve jobs
python -m labs.week_45.demo ask t03 --with graph             # one job, one strategy
python -m labs.week_45.demo ask t03 --with routed --show     # and the text it sends
python -m labs.week_45.demo compare                          # six strategies
python -m labs.week_45.demo session                          # what habits cost
python -m labs.week_45.demo how usage                        # one command, three tools
python -m labs.week_45.demo smoke                            # everything, for CI
"""

from __future__ import annotations

import argparse
import io
import sys

from labs.week_45.commands import find, load_commands
from labs.week_45.context import (
    HOPS,
    ROOT,
    STRATEGIES,
    compare,
    estimate_tokens,
    load_tasks,
    score,
)
from labs.week_45.graph import CodeGraph, build, read_repo
from labs.week_45.session import compare_habits, load_sizes, times_sent


def _graph() -> CodeGraph:
    return build(read_repo(ROOT))


def show_graph() -> None:
    files, graph = read_repo(ROOT), _graph()
    sure = sum(call.sure for call in graph.calls)
    print(f"files: {len(files)}, of which {len(graph.hashes)} are Python")
    print(f"whole repository: about {sum(map(estimate_tokens, files.values()))} tokens")
    print(f"symbols: {len(graph.symbols)}")
    print(f"calls: {sure} resolved, {len(graph.calls) - sure} unsure")


def show_calls(symbol: str, hops: int) -> None:
    graph = _graph()
    if symbol not in graph.symbols:
        close = [s for s in graph.symbols if s.endswith("." + symbol.split(".")[-1])]
        raise SystemExit(f"unknown symbol: {symbol}. Did you mean {close}?")
    for call in graph.walk(symbol, "callers", hops):
        print(f"{call.path}:{call.line}  {call.caller} calls {call.callee}")


def ask(task_id: str, strategy: str, show: bool) -> None:
    task = next((t for t in load_tasks() if t.id == task_id), None)
    if task is None:
        raise SystemExit(f"unknown job: {task_id}")
    result, context, repo = score(task, strategy)
    print(task.title)
    print(f"{strategy}: {result.tokens} tokens, {result.calls} tool calls")
    print(f"needed lines found: {result.found} of {result.needed}")
    for item in result.missing:
        print(f"  missing  {item}")
    if show:
        print("\n" + context.render(repo))


def show_compare() -> None:
    results = compare()
    print(f"{'strategy':10}{'complete':>10}{'tokens':>9}{'calls':>7}  incomplete jobs")
    for name in STRATEGIES:
        mine = [r for r in results if r.strategy == name]
        missed = " ".join(r.task for r in mine if not r.complete)
        tokens, calls = sum(r.tokens for r in mine), sum(r.calls for r in mine)
        done = f"{sum(r.complete for r in mine)} of {len(mine)}"
        print(f"{name:10}{done:>10}{tokens:>9}{calls:>7}  {missed}")


def show_session() -> None:
    sizes = load_sizes()
    print(f"{'habit':24}{'tokens sent':>13}{'cache-weighted':>16}{'largest':>10}")
    for usage in compare_habits(sizes):
        print(f"{usage.habit:24}{usage.sent:>13,}{usage.cost:>16,}{usage.largest:>10,}")
    again = times_sent(3, 40)
    print(
        f"\nA {sizes.whole_read:,}-token file read in request 3 of 40 is sent {again} times:"
    )
    print(f"{sizes.whole_read * again:,} tokens.")


def show_how(words: str) -> None:
    matches = find(words)
    if not matches:
        raise SystemExit(f"nothing matches: {words}")
    for item in matches:
        print(
            f"{item.want}\n  Claude Code  {item.claude_code}\n  Codex        {item.codex}"
        )
        print(f"  Antigravity  {item.antigravity}\n  {item.note}")
    print(
        f"\nChecked {load_commands().checked}. Type / in the tool for its current list."
    )


def smoke() -> None:
    results = compare()
    done = {s: sum(r.complete for r in results if r.strategy == s) for s in STRATEGIES}
    expected = {
        "files": 11,
        "windows": 10,
        "lines": 6,
        "map": 2,
        "graph": 6,
        "routed": 11,
    }
    if done != expected:
        raise SystemExit(f"unexpected results: {done}")
    habits = compare_habits(load_sizes())
    if [h.sent for h in habits] != sorted((h.sent for h in habits), reverse=True):
        raise SystemExit("each habit should reduce the tokens sent")
    show_compare()
    show_session()
    show_how("usage plan")
    print("smoke: ok")


def main(argv: list[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Week 45 code graph lab")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("graph", "jobs", "compare", "session", "smoke"):
        sub.add_parser(name)
    for name in ("callers", "impact"):
        sub.add_parser(name).add_argument("symbol")
    p = sub.add_parser("ask")
    p.add_argument("job")
    p.add_argument(
        "--with", dest="strategy", choices=list(STRATEGIES), default="routed"
    )
    p.add_argument("--show", action="store_true")
    sub.add_parser("how").add_argument("words", nargs="+")
    args = parser.parse_args(argv)
    if args.command == "graph":
        show_graph()
    elif args.command in ("callers", "impact"):
        show_calls(args.symbol, 1 if args.command == "callers" else HOPS)
    elif args.command == "jobs":
        for task in load_tasks():
            print(f"{task.id}  {task.kind:8}{task.title}")
    elif args.command == "ask":
        ask(args.job, args.strategy, args.show)
    elif args.command == "compare":
        show_compare()
    elif args.command == "session":
        show_session()
    elif args.command == "how":
        show_how(" ".join(args.words))
    else:
        smoke()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
