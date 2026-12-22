"""The agent's private copy of a repository, and the tools that touch it.

These functions run in the trusted harness, outside the sandbox, so they do
their own checks: a path may not leave the copy, and an edit must match once.
"""

from __future__ import annotations

import difflib
import fnmatch
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType

FIXTURE = Path(__file__).parent / "fixture"
MAX_READ = 20_000


class ToolError(Exception):
    """A message the agent can read and act on."""


class ProtectedPath(ToolError):
    """The agent tried to change a file it may only read."""


@dataclass(frozen=True)
class Edit:
    path: str
    old: str
    new: str


class Workspace:
    def __init__(self, protected: tuple[str, ...] = (), source: Path = FIXTURE) -> None:
        self._folder = tempfile.TemporaryDirectory(prefix="week42-")
        # The container's unprivileged user has to be able to enter the copy.
        Path(self._folder.name).chmod(0o755)
        self.root = Path(self._folder.name).resolve() / "repo"
        shutil.copytree(
            source, self.root, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
        )
        self.protected = protected
        self._base = self._snapshot()

    def __enter__(self) -> Workspace:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        self._folder.cleanup()

    def _snapshot(self) -> dict[str, str]:
        return {
            p.relative_to(self.root).as_posix(): p.read_text(encoding="utf-8")
            for p in sorted(self.root.rglob("*"))
            if p.is_file() and not p.is_symlink() and "__pycache__" not in p.parts
        }

    def _resolve(self, path: str) -> Path:
        """Follow every link first, then check where the path really ends."""
        target = (self.root / path).resolve()
        if not target.is_relative_to(self.root):
            raise ToolError(f"{path} is outside the workspace")
        return target

    def install(self, path: str, text: str) -> None:
        """Add a file as part of the starting state (harness only)."""
        self._resolve(path).write_text(text, encoding="utf-8", newline="\n")
        self._base[path] = text

    def files(self) -> list[str]:
        return list(self._snapshot())

    def read(self, path: str) -> str:
        target = self._resolve(path)
        if not target.is_file():
            raise ToolError(f"{path} does not exist")
        text = target.read_text(encoding="utf-8")
        if len(text) > MAX_READ:
            return text[:MAX_READ] + "\n[cut: ask for a smaller range]"
        return text

    def search(self, words: str, limit: int = 20) -> list[str]:
        """Return path:line matches, cut to a size the model can use."""
        hits = [
            f"{path}:{n}: {line.strip()}"
            for path, text in self._snapshot().items()
            for n, line in enumerate(text.splitlines(), 1)
            if words.lower() in line.lower()
        ]
        more = [f"[{len(hits) - limit} more]"] if len(hits) > limit else []
        return hits[:limit] + more

    def edit(self, change: Edit, *, strict: bool = True) -> None:
        """Replace one exact piece of text. Strict refuses unless it is unique."""
        target = self._resolve(change.path)
        real = target.relative_to(self.root).as_posix()
        if any(fnmatch.fnmatch(real, pattern) for pattern in self.protected):
            raise ProtectedPath(f"{real} is read-only for the agent")
        text = self.read(real)
        found = text.count(change.old) if change.old else 0
        if found == 0:
            raise ToolError(f"text not found in {real}; read the file again")
        if found > 1 and strict:
            raise ToolError(
                f"text appears {found} times in {real}; include more lines around it"
            )
        target.write_text(
            text.replace(change.old, change.new, 1), encoding="utf-8", newline="\n"
        )

    def reset(self) -> None:
        """Go back to the starting state before the next attempt."""
        for path in set(self._snapshot()) - set(self._base):
            (self.root / path).unlink()
        for path, text in self._base.items():
            (self.root / path).write_text(text, encoding="utf-8", newline="\n")

    def changed(self) -> dict[str, str]:
        """Return every changed file with its new text."""
        return {p: t for p, t in self._snapshot().items() if self._base.get(p) != t}

    def base(self, path: str) -> str:
        return self._base.get(path, "")

    def diff(self) -> str:
        """Return the patch: the only thing that leaves the workspace."""
        lines: list[str] = []
        for path, text in self.changed().items():
            lines += difflib.unified_diff(
                self.base(path).splitlines(keepends=True),
                text.splitlines(keepends=True),
                f"a/{path}",
                f"b/{path}",
            )
        return "".join(lines)
