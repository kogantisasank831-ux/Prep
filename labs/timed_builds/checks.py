"""The shape of a check, shared by every build."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from types import ModuleType

AUTOMATED_POINTS = 70


@dataclass(frozen=True)
class Check:
    """One behaviour, worth some of the 70 automated points.

    ``run`` receives the candidate's module and raises on failure. Visible checks
    are shown while the clock runs; the rest only run when you ask for a grade.
    """

    name: str
    points: int
    visible: bool
    run: Callable[[ModuleType], None]
    expects: str


def expect(condition: bool, message: str) -> None:
    """Fail the check with a message that says what was expected."""
    if not condition:
        raise AssertionError(message)
