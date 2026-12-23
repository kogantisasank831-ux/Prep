"""Classic logic puzzles as functions, so that you can change the numbers."""

from __future__ import annotations

import random
from collections import deque
from fractions import Fraction
from functools import cache


def floors_covered(eggs: int, drops: int) -> int:
    """The most floors you can settle. The egg breaks, or it survives, plus this floor."""
    if eggs < 0 or drops < 0:
        raise ValueError("eggs")
    covered = [0] * (eggs + 1)
    for _ in range(drops):
        for e in range(eggs, 0, -1):
            covered[e] += covered[e - 1] + 1
    return covered[eggs]


def egg_drops(eggs: int, floors: int) -> int:
    """Fewest drops that always find the highest safe floor."""
    if eggs < 1 or floors < 0:
        raise ValueError("eggs")
    drops = 0
    while floors_covered(eggs, drops) < floors:
        drops += 1
    return drops


def weighings(balls: int) -> int:
    """Fewest weighings that always find one heavy ball: each has three outcomes."""
    if balls < 1:
        raise ValueError("balls")
    tries = 0
    while 3**tries < balls:
        tries += 1
    return tries


def pour(sizes: tuple[int, int], goal: int) -> list[tuple[int, int]] | None:
    """Shortest way to measure `goal` with two jugs and a tap, or None."""
    a, b = sizes
    if min(a, b) < 1 or goal < 0:
        raise ValueError("jugs")
    start = (0, 0)
    came: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    queue = deque([start])
    while queue:
        x, y = queue.popleft()
        if goal in (x, y):
            path = [(x, y)]
            while (step := came[path[-1]]) is not None:
                path.append(step)
            return path[::-1]
        to_y, to_x = min(x, b - y), min(y, a - x)
        for state in (
            (a, y),
            (x, b),
            (0, y),
            (x, 0),
            (x - to_y, y + to_y),
            (x + to_x, y - to_x),
        ):
            if state not in came:
                came[state] = (x, y)
                queue.append(state)
    return None


def bananas_delivered(bananas: int, distance: int, load: int) -> Fraction:
    """A camel carries `load` bananas and eats one per km. How many can arrive?

    With n loads left it makes 2n − 1 trips over each km, so it drops one load
    after load / (2n − 1) km.
    """
    if min(bananas, distance, load) < 1:
        raise ValueError("camel")
    left, to_go = Fraction(bananas), Fraction(distance)
    while to_go > 0:
        loads = -(-left // load)
        if loads <= 1:
            return max(left - to_go, Fraction(0))
        trips = 2 * loads - 1
        step = min((left - (loads - 1) * load) / trips, to_go)
        left -= step * trips
        to_go -= step
    return min(left, Fraction(load))


def horses_top_three(speeds: list[int]) -> tuple[list[int], int]:
    """Find the three fastest of 25 in seven races of five, without a clock."""
    if len(speeds) != 25 or len(set(speeds)) != 25:
        raise ValueError("25 different speeds")
    races = 0

    def race(horses: list[int]) -> list[int]:
        nonlocal races
        races += 1
        assert len(horses) <= 5
        return sorted(horses, key=lambda h: -speeds[h])

    heats = [race(list(range(i, i + 5))) for i in range(0, 25, 5)]
    winners = race([heat[0] for heat in heats])
    a, b, c = (next(h for h in heats if h[0] == w) for w in winners[:3])
    final = race([a[1], a[2], b[0], b[1], c[0]])
    return [a[0], *final[:2]], races


def horses_always_work(trials: int = 2_000) -> bool:
    rng = random.Random("week-49:horses")
    for _ in range(trials):
        speeds = rng.sample(range(1_000), 25)
        found, races = horses_top_three(speeds)
        best = sorted(range(25), key=lambda h: -speeds[h])[:3]
        if found != best or races != 7:
            return False
    return True


@cache
def first_player_wins(stones: int, most: int) -> bool:
    """Take 1 to `most` stones in turn. Whoever takes the last one wins."""
    return any(
        not first_player_wins(stones - k, most) for k in range(1, min(most, stones) + 1)
    )
