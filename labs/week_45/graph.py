"""A small code graph for Python: symbols, calls, and how sure we are of each.

Names are resolved from imports, annotations and constructors. A call that
cannot be resolved is kept as a guess with its candidates, never as a fact.
"""

from __future__ import annotations

import ast
import hashlib
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

Function = ast.FunctionDef | ast.AsyncFunctionDef


@dataclass(frozen=True)
class Symbol:
    id: str
    name: str
    kind: str
    path: str
    start: int
    end: int
    signature: str


@dataclass(frozen=True, order=True)
class Call:
    caller: str
    callee: str
    path: str
    line: int
    sure: bool


@dataclass
class Module:
    """What one file defines and which outside names it uses."""

    name: str
    path: str
    tree: ast.Module
    names: dict[str, str] = field(default_factory=dict)


@dataclass
class CodeGraph:
    symbols: dict[str, Symbol] = field(default_factory=dict)
    calls: list[Call] = field(default_factory=list)
    hashes: dict[str, str] = field(default_factory=dict)

    def callers(self, symbol: str) -> list[Call]:
        return sorted(c for c in self.calls if c.callee == symbol and c.sure)

    def callees(self, symbol: str) -> list[Call]:
        return sorted(c for c in self.calls if c.caller == symbol and c.sure)

    def guesses(self, name: str) -> list[Call]:
        """Return unresolved calls to anything with this short name."""
        return sorted(c for c in self.calls if c.callee == name and not c.sure)

    def walk(self, start: str, direction: str, hops: int) -> list[Call]:
        """Follow calls outwards, nearest first, each symbol once."""
        if direction not in ("callers", "callees"):
            raise ValueError("direction must be callers or callees")
        found: list[Call] = []
        seen, frontier = {start}, [start]
        for _ in range(hops):
            following: list[str] = []
            for symbol in frontier:
                step = getattr(self, direction)(symbol)
                for call in step:
                    found.append(call)
                    other = call.caller if direction == "callers" else call.callee
                    if other not in seen:
                        seen.add(other)
                        following.append(other)
            frontier = following
        return found

    def stale(self, files: dict[str, str]) -> list[str]:
        """Return code files that changed, appeared or vanished since indexing."""
        now = {p: digest(t) for p, t in files.items() if p.endswith(".py")}
        return sorted(
            p
            for p in now.keys() | self.hashes.keys()
            if now.get(p) != self.hashes.get(p)
        )


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def read_repo(root: Path) -> dict[str, str]:
    """Return every text file in the repository by relative path."""
    wanted = {".py", ".toml", ".sql", ".html", ".md"}
    return {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.suffix in wanted
    }


def _module_name(path: str) -> str:
    return path.removesuffix(".py").removesuffix("/__init__").replace("/", ".")


def _symbols(module: Module, lines: list[str]) -> Iterator[Symbol]:
    def visit(body: list[ast.stmt], prefix: str, inside: str) -> Iterator[Symbol]:
        for node in body:
            if not isinstance(
                node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
            ):
                continue
            is_class = isinstance(node, ast.ClassDef)
            kind = "class" if is_class else ("method" if inside else "function")
            first = node.body[0].lineno - 1
            text = " ".join(
                x.strip() for x in lines[node.lineno - 1 : max(first, node.lineno)]
            )
            start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
            yield Symbol(
                f"{prefix}.{node.name}",
                node.name,
                kind,
                module.path,
                start,
                node.end_lineno or node.lineno,
                text,
            )
            if isinstance(node, ast.ClassDef):
                yield from visit(node.body, f"{prefix}.{node.name}", node.name)

    yield from visit(module.tree.body, module.name, "")


def _imports(module: Module) -> None:
    for node in ast.walk(module.tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                module.names[alias.asname or alias.name] = f"{node.module}.{alias.name}"
        elif isinstance(node, ast.Import):
            for alias in node.names:
                module.names[alias.asname or alias.name] = alias.name


class _Resolver:
    """Resolve the calls made inside one function."""

    def __init__(self, graph: CodeGraph, module: Module, owner: str) -> None:
        self.graph, self.module, self.owner = graph, module, owner
        self.types: dict[str, str] = {}

    def lookup(self, name: str) -> str | None:
        if name in self.module.names:
            return self.module.names[name]
        local = f"{self.module.name}.{name}"
        return local if local in self.graph.symbols else None

    def class_of(self, node: ast.expr | None) -> str | None:
        """Return the class named by an annotation or built by a constructor."""
        if isinstance(node, ast.Call):
            node = node.func
        if isinstance(node, (ast.Name, ast.Attribute)):
            target = self.target(node)
            if (
                target in self.graph.symbols
                and self.graph.symbols[target].kind == "class"
            ):
                return target
        return None

    def learn(self, function: Function) -> None:
        for arg in [*function.args.args, *function.args.kwonlyargs]:
            self._remember(arg.arg, self.class_of(arg.annotation))
        for node in ast.walk(function):
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                self._remember(node.targets[0].id, self.class_of(node.value))
            elif isinstance(node, (ast.For, ast.comprehension)) and isinstance(
                node.target, ast.Name
            ):
                self._remember(node.target.id, self._item_of(function, node.iter))

    def _remember(self, name: str, found: str | None) -> None:
        if found:
            self.types[name] = found

    def _item_of(self, function: Function, source: ast.expr) -> str | None:
        """Return T when looping over an argument annotated list[T]."""
        for arg in function.args.args:
            named = isinstance(source, ast.Name) and arg.arg == source.id
            if named and isinstance(arg.annotation, ast.Subscript):
                return self.class_of(arg.annotation.slice)
        return None

    def target(self, node: ast.expr) -> str | None:
        if isinstance(node, ast.Name):
            return self.lookup(node.id)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            base = node.value.id
            if base == "self" and self.owner:
                return self._member(self.owner, node.attr)
            if base in self.types:
                return self._member(self.types[base], node.attr)
            if base in self.module.names:
                return f"{self.module.names[base]}.{node.attr}"
        return None

    def _member(self, owner: str, name: str) -> str | None:
        found = f"{owner}.{name}"
        return found if found in self.graph.symbols else None


def build(files: dict[str, str]) -> CodeGraph:
    """Index every Python file. Other files are not in the graph at all."""
    graph = CodeGraph()
    modules: list[Module] = []
    for path, text in sorted(files.items()):
        if not path.endswith(".py"):
            continue
        module = Module(_module_name(path), path, ast.parse(text, path))
        _imports(module)
        modules.append(module)
        graph.hashes[path] = digest(text)
        for symbol in _symbols(module, text.splitlines()):
            graph.symbols[symbol.id] = symbol
    short = {s.name for s in graph.symbols.values()}
    for module in modules:
        for caller, owner, function in _functions(module):
            resolver = _Resolver(graph, module, owner)
            resolver.learn(function)
            for node in ast.walk(function):
                if not isinstance(node, ast.Call):
                    continue
                target = resolver.target(node.func)
                if target in graph.symbols:
                    graph.calls.append(
                        Call(caller, target, module.path, node.lineno, True)
                    )
                elif isinstance(node.func, ast.Attribute) and node.func.attr in short:
                    name = node.func.attr
                    graph.calls.append(
                        Call(caller, name, module.path, node.lineno, False)
                    )
    return graph


def _functions(module: Module) -> Iterator[tuple[str, str, Function]]:
    for node in module.tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield f"{module.name}.{node.name}", "", node
        elif isinstance(node, ast.ClassDef):
            owner = f"{module.name}.{node.name}"
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield f"{owner}.{item.name}", owner, item
