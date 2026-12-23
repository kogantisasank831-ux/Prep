"""Six ways to gather context for the same job, and what each one costs.

The stand-in for the model never mistypes a name and always follows up a
search, so the differences come from the tools and not from luck.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import tomllib
from pydantic import BaseModel, ConfigDict

from labs.week_45.graph import CodeGraph, Symbol, build, read_repo

HERE = Path(__file__).resolve().parent
ROOT = HERE / "fixture"
HOPS = 5
AROUND = 8  # lines read above and below a search match


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    title: str
    kind: str
    symbol: str
    text: str
    need: list[tuple[str, str]]
    edit: list[tuple[str, str, str]] = []


@dataclass
class Repo:
    """The files as they are now, and an index that may be older."""

    files: dict[str, str]
    graph: CodeGraph


@dataclass
class Context:
    """Everything sent to the model for one job."""

    lines: dict[str, set[int]] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    calls: int = 0

    def show(self, repo: Repo, path: str, start: int, end: int) -> None:
        last = len(repo.files[path].splitlines())
        shown = self.lines.setdefault(path, set())
        shown.update(range(max(1, start), min(last, end) + 1))

    def has(self, path: str, line: int) -> bool:
        return line in self.lines.get(path, set())

    def render(self, repo: Repo) -> str:
        parts = list(self.notes)
        for path, numbers in sorted(self.lines.items()):
            text = repo.files[path].splitlines()
            parts.append(f"## {path}")
            parts += [f"{n}\t{text[n - 1]}" for n in sorted(numbers)]
        return "\n".join(parts)


@dataclass(frozen=True)
class Result:
    task: str
    strategy: str
    tokens: int
    calls: int
    found: int
    needed: int
    missing: tuple[str, ...]

    @property
    def complete(self) -> bool:
        return self.found == self.needed


def load_tasks() -> list[Task]:
    raw = tomllib.loads((HERE / "data/tasks.toml").read_text(encoding="utf-8"))
    return [Task.model_validate(item) for item in raw["task"]]


def estimate_tokens(text: str) -> int:
    """Rough rule: four characters to a token. Real tokenizers differ."""
    return (len(text) + 3) // 4


def grep(files: dict[str, str], word: str) -> list[tuple[str, int]]:
    """Return every line that holds the whole word, in any kind of file."""
    pattern = re.compile(rf"(?<!\w){re.escape(word)}(?!\w)")
    return [
        (path, number)
        for path, text in sorted(files.items())
        for number, line in enumerate(text.splitlines(), start=1)
        if pattern.search(line)
    ]


def _enclosing(graph: CodeGraph, path: str, line: int) -> Symbol | None:
    inside = [
        s
        for s in graph.symbols.values()
        if s.path == path and s.kind != "class" and s.start <= line <= s.end
    ]
    return max(inside, key=lambda s: s.start, default=None)


Reader = Callable[[Context, str, int], None]


def _search(task: Task, repo: Repo, read: Reader) -> Context:
    """Search, read, then search again for the names that turned up."""
    context, current = Context(), build(repo.files)
    seen, frontier = {task.text}, [task.text]
    rounds = HOPS if task.kind in ("impact", "flow") else 1
    for _ in range(rounds):
        following: list[str] = []
        for word in frontier:
            context.calls += 1
            for path, line in grep(repo.files, word):
                if not context.has(path, line):
                    context.calls += 1
                    read(context, path, line)
                here = _enclosing(current, path, line)
                if here is None:
                    continue
                if task.kind == "impact":
                    names = [here.name]
                else:
                    names = [
                        c.callee.rsplit(".", 1)[-1] for c in current.callees(here.id)
                    ]
                    names = names if here.name == word else []
                for name in names:
                    if name not in seen and not name.startswith("test_"):
                        seen.add(name)
                        following.append(name)
        frontier = following
    return context


def by_files(task: Task, repo: Repo) -> Context:
    """Search for the word and read every file that has it, whole."""
    return _search(task, repo, lambda c, path, _: c.show(repo, path, 1, 10**6))


def by_windows(task: Task, repo: Repo) -> Context:
    """Search for the word and read a few lines around each match."""
    return _search(
        task, repo, lambda c, path, n: c.show(repo, path, n - AROUND, n + AROUND)
    )


def by_lines(task: Task, repo: Repo) -> Context:
    """Search for the word once and send only the matching lines."""
    context = Context(calls=1)
    for path, line in grep(repo.files, task.text):
        context.show(repo, path, line, line)
    return context


def by_map(task: Task, repo: Repo) -> Context:
    """Send every signature in the repository, then the named symbol's body."""
    context = Context(calls=1)
    for symbol in repo.graph.symbols.values():
        context.notes.append(f"{symbol.path}:{symbol.start} {symbol.signature}")
    if task.symbol:
        context.calls += 1
        _body(context, repo, repo.graph.symbols[task.symbol])
    return context


def by_graph(task: Task, repo: Repo) -> Context:
    """Ask the index. It answers from the last time it was built."""
    context, graph = Context(calls=1), repo.graph
    if not task.symbol:
        context.notes.append(f"no symbol named {task.text}")
        return context
    _body(context, repo, graph.symbols[task.symbol])
    if task.kind in ("callers", "impact"):
        hops = 1 if task.kind == "callers" else HOPS
        found = graph.walk(task.symbol, "callers", hops)
        for call in found:
            context.show(repo, call.path, call.line, call.line)
            context.notes.append(f"{call.caller} calls {call.callee}")
        unsure = graph.guesses(graph.symbols[task.symbol].name)
        context.notes += [f"unsure: {c.caller} line {c.line}" for c in unsure]
        if not found:
            context.notes.append("no callers found")
    elif task.kind == "flow":
        for call in graph.walk(task.symbol, "callees", HOPS):
            context.notes.append(f"{call.caller} calls {call.callee}")
            _body(context, repo, graph.symbols[call.callee])
    return context


def by_route(task: Task, repo: Repo) -> Context:
    """Refresh the index, ask it about structure, and search for the word too."""
    fresh = (
        Repo(repo.files, build(repo.files)) if repo.graph.stale(repo.files) else repo
    )
    context = by_graph(task, fresh) if task.symbol else Context()
    context.calls += 1
    if task.kind != "define":
        for path, line in grep(repo.files, task.text):
            context.show(repo, path, line, line)
    return context


def _body(context: Context, repo: Repo, symbol: Symbol) -> None:
    context.show(repo, symbol.path, symbol.start, symbol.end)


STRATEGIES: dict[str, Callable[[Task, Repo], Context]] = {
    "files": by_files,
    "windows": by_windows,
    "lines": by_lines,
    "map": by_map,
    "graph": by_graph,
    "routed": by_route,
}


def prepare(task: Task) -> Repo:
    """Index the repository, then apply the edit that came later, if any."""
    files = read_repo(ROOT)
    graph = build(files)
    for path, old, new in task.edit:
        if files[path].count(old) != 1:
            raise ValueError(f"{task.id}: edit must match once in {path}")
        files[path] = files[path].replace(old, new)
    return Repo(files, graph)


def score(task: Task, strategy: str) -> tuple[Result, Context, Repo]:
    repo = prepare(task)
    context = STRATEGIES[strategy](task, repo)
    missing = []
    for path, snippet in task.need:
        places = [
            n for n, x in enumerate(repo.files[path].splitlines(), 1) if snippet in x
        ]
        if len(places) != 1:
            raise ValueError(f"{task.id}: {snippet!r} must match one line of {path}")
        if not context.has(path, places[0]):
            missing.append(f"{path}: {snippet}")
    result = Result(
        task.id,
        strategy,
        estimate_tokens(context.render(repo)),
        context.calls,
        len(task.need) - len(missing),
        len(task.need),
        tuple(missing),
    )
    return result, context, repo


def compare() -> list[Result]:
    return [score(task, name)[0] for name in STRATEGIES for task in load_tasks()]
