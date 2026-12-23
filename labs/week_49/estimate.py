"""Estimates with honest ranges: guess low and high, multiply, and compare two routes."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from math import exp, log, sqrt


@dataclass(frozen=True)
class Guess:
    """A low and a high value that you would be surprised to see beaten."""

    name: str
    low: float
    high: float
    divide: bool = False

    def __post_init__(self) -> None:
        if not 0 < self.low <= self.high:
            raise ValueError(f"{self.name}: need 0 < low <= high")

    @property
    def middle(self) -> float:
        """The geometric mean: as many times above the low as below the high."""
        return sqrt(self.low * self.high)


@dataclass(frozen=True)
class Answer:
    low: float
    middle: float
    high: float


def combine(guesses: Sequence[Guess]) -> Answer:
    """Multiply the middles. Independent errors partly cancel, so widths add in squares."""
    if not guesses:
        raise ValueError("no guesses")
    middle = exp(sum((-1 if g.divide else 1) * log(g.middle) for g in guesses))
    half = sqrt(sum((log(g.high / g.low) / 2) ** 2 for g in guesses))
    return Answer(middle / exp(half), middle, middle * exp(half))


def worst_case(guesses: Sequence[Guess]) -> Answer:
    """Every guess wrong in the same direction at once."""
    half = sum(log(g.high / g.low) / 2 for g in guesses)
    middle = combine(guesses).middle
    return Answer(middle / exp(half), middle, middle * exp(half))


def widest(guesses: Sequence[Guess]) -> str:
    """The guess worth improving first."""
    return max(guesses, key=lambda g: g.high / g.low).name


def agree(a: Answer, b: Answer, factor: float = 2.0) -> bool:
    """Two routes agree when their middles are within `factor` of each other."""
    return max(a.middle, b.middle) / min(a.middle, b.middle) <= factor


# "How many flights take off from Bengaluru airport in a day?"
FLIGHTS_BY_PASSENGERS = (
    Guess("passengers a year", 30e6, 50e6),
    Guess("days a year", 365, 365, divide=True),
    Guess("passengers on a flight", 130, 180, divide=True),
    Guess("flights that are take-offs", 0.5, 0.5),
)
FLIGHTS_BY_RUNWAY = (
    Guess("runways", 2, 2),
    Guess("take-offs and landings per runway per hour", 15, 30),
    Guess("busy hours a day", 16, 20),
    Guess("flights that are take-offs", 0.5, 0.5),
)
# Published for 2025-26: 280,800 take-offs and landings in the year.
FLIGHTS_PUBLISHED = 280_800 / 365 / 2

# "How many riders does Tokrigo need in Pune at 7 pm?"
RIDERS = (
    Guess("stores in the city", 40, 40),
    Guess("orders per store per hour at the peak", 35, 60),
    Guess("hours for one delivery and return", 0.35, 0.5),
    Guess("share of the time a rider is busy", 0.7, 0.85, divide=True),
)
