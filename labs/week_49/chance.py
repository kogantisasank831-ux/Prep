"""Probability puzzles, solved exactly and then checked by playing them many times."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from math import comb


def switch_wins(doors: int = 3, opened: int = 1) -> Fraction:
    """The host knows where the prize is and opens `opened` empty doors. You switch."""
    if doors < 3 or not 0 <= opened <= doors - 2:
        raise ValueError("doors")
    return Fraction(doors - 1, doors) * Fraction(1, doors - 1 - opened)


def odd_coin(coins: int, heads_seen: int) -> Fraction:
    """One coin of `coins` has two heads. You draw one and see only heads."""
    if coins < 1 or heads_seen < 0:
        raise ValueError("coins")
    trick = Fraction(1, coins)
    fair = Fraction(coins - 1, coins) * Fraction(1, 2**heads_seen)
    return trick / (trick + fair)


def flips_until(pattern: str) -> int:
    """Expected flips of a fair coin until `pattern` appears.

    Add 2^k for every k at which the first k flips equal the last k.
    """
    if not pattern or set(pattern) - {"H", "T"}:
        raise ValueError("pattern")
    return sum(2**k for k in range(1, len(pattern) + 1) if pattern[:k] == pattern[-k:])


def first_to_appear(a: str, b: str) -> Fraction:
    """Chance that pattern a appears before pattern b (Conway's rule)."""
    if a == b or len(a) != len(b):
        raise ValueError("two different patterns of the same length")

    def lead(x: str, y: str) -> int:
        return sum(2 ** (k - 1) for k in range(1, len(x) + 1) if x[-k:] == y[:k])

    for_a, for_b = lead(b, b) - lead(b, a), lead(a, a) - lead(a, b)
    return Fraction(for_a, for_a + for_b)


def reroll_value(rolls: int, sides: int = 6) -> Fraction:
    """Best expected score when you may stop at any roll and keep it."""
    if rolls < 1 or sides < 1:
        raise ValueError("rolls")
    value = Fraction(0)
    for _ in range(rolls):
        value = sum((max(Fraction(f), value) for f in range(1, sides + 1)), Fraction(0))
        value /= sides
    return value


def collect_all(kinds: int) -> Fraction:
    """Expected number of draws until every kind has been seen."""
    if kinds < 1:
        raise ValueError("kinds")
    return sum((Fraction(kinds, left) for left in range(1, kinds + 1)), Fraction(0))


def shared_birthday(people: int, days: int = 365) -> Fraction:
    """Chance that at least two people share a day: one minus all different."""
    if people < 1 or days < 1:
        raise ValueError("people")
    different = Fraction(1)
    for i in range(people):
        different *= Fraction(max(days - i, 0), days)
    return 1 - different


def as_extreme(heads: int, flips: int) -> Fraction:
    """How often a fair coin is at least this lopsided, in either direction."""
    if not 0 <= heads <= flips or flips < 1:
        raise ValueError("flips")
    far = max(heads, flips - heads)
    if 2 * far == flips:
        return Fraction(1)
    tail = sum(comb(flips, k) for k in range(far, flips + 1))
    return Fraction(2 * tail, 2**flips)


def meet(wait: Fraction) -> Fraction:
    """Two people arrive at random in one hour and wait `wait` of it. Do they meet?"""
    if not 0 <= wait <= 1:
        raise ValueError("wait")
    return 1 - (1 - wait) ** 2


# --- the same games, played ---


def play_switch(rng: random.Random) -> float:
    prize, pick = rng.randrange(3), rng.randrange(3)
    opened = rng.choice([d for d in range(3) if d not in (prize, pick)])
    return float(({0, 1, 2} - {pick, opened}).pop() == prize)


def play_switch_careless(rng: random.Random) -> float | None:
    """The host opens a door without knowing. Games that reveal the prize don't count."""
    prize, pick = rng.randrange(3), rng.randrange(3)
    opened = rng.choice([d for d in range(3) if d != pick])
    if opened == prize:
        return None
    return float(({0, 1, 2} - {pick, opened}).pop() == prize)


def play_until(pattern: str) -> Callable[[random.Random], float]:
    def game(rng: random.Random) -> float:
        seen = ""
        flips = 0
        while seen != pattern:
            seen = (seen + rng.choice("HT"))[-len(pattern) :]
            flips += 1
        return float(flips)

    return game


def play_race(a: str, b: str) -> Callable[[random.Random], float]:
    def game(rng: random.Random) -> float:
        seen = ""
        while seen not in (a, b):
            seen = (seen + rng.choice("HT"))[-len(a) :]
        return float(seen == a)

    return game


def play_odd_coin(coins: int, heads: int) -> Callable[[random.Random], float | None]:
    def game(rng: random.Random) -> float | None:
        trick = rng.randrange(coins) == 0
        if not trick and any(rng.random() < 0.5 for _ in range(heads)):
            return None
        return float(trick)

    return game


def play_reroll(rng: random.Random) -> float:
    first = rng.randint(1, 6)
    return float(first if first >= 4 else rng.randint(1, 6))


def play_collect(rng: random.Random) -> float:
    seen: set[int] = set()
    draws = 0
    while len(seen) < 6:
        seen.add(rng.randrange(6))
        draws += 1
    return float(draws)


def play_birthday(rng: random.Random) -> float:
    return float(len({rng.randrange(365) for _ in range(23)}) < 23)


def play_meet(rng: random.Random) -> float:
    return float(abs(rng.random() - rng.random()) <= 0.25)


@dataclass(frozen=True)
class Puzzle:
    question: str
    exact: Fraction
    game: Callable[[random.Random], float | None]


PUZZLES: dict[str, Puzzle] = {
    "doors": Puzzle(
        "three doors, a host who knows, you switch", switch_wins(), play_switch
    ),
    "careless-host": Puzzle(
        "the same, but the host opened a door by luck",
        Fraction(1, 2),
        play_switch_careless,
    ),
    "odd-coin": Puzzle(
        "1 of 10 coins has two heads; you see 3 heads",
        odd_coin(10, 3),
        play_odd_coin(10, 3),
    ),
    "wait-HH": Puzzle("flips until HH", Fraction(flips_until("HH")), play_until("HH")),
    "wait-HT": Puzzle("flips until HT", Fraction(flips_until("HT")), play_until("HT")),
    "race": Puzzle(
        "HHT appears before HTT", first_to_appear("HHT", "HTT"), play_race("HHT", "HTT")
    ),
    "reroll": Puzzle("one die, one optional second roll", reroll_value(2), play_reroll),
    "all-six": Puzzle("rolls until every face appears", collect_all(6), play_collect),
    "birthday": Puzzle(
        "23 people, a shared birthday", shared_birthday(23), play_birthday
    ),
    "meet": Puzzle(
        "two people wait 15 minutes each in one hour", meet(Fraction(1, 4)), play_meet
    ),
}


@dataclass(frozen=True)
class Played:
    exact: float
    played: float
    error: float  # standard error of `played`
    games: int


@cache
def play(name: str, games: int = 20_000) -> Played:
    puzzle = PUZZLES[name]
    rng = random.Random(f"week-49:{name}")
    results = [r for _ in range(games) if (r := puzzle.game(rng)) is not None]
    mean = sum(results) / len(results)
    spread = sum((r - mean) ** 2 for r in results) / (len(results) - 1)
    return Played(
        float(puzzle.exact), mean, (spread / len(results)) ** 0.5, len(results)
    )
