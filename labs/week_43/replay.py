"""Replay A/A tests on logged users to see how often a method cries wolf.

Real teams can do this on their own logs: split past users at random, many
times, where nothing changed. A sound 5% test should be "significant" about 5%
of the time.
"""

from __future__ import annotations

from dataclasses import dataclass
from random import Random

from labs.week_43.plan import Plan
from labs.week_43.simulate import (
    DAYS,
    SEED,
    SEGMENTS,
    Experiment,
    UserRow,
    simulate,
)
from labs.week_43.stats import (
    Effect,
    Ratio,
    always_valid_interval,
    compare_requests,
    compare_users,
)

LEVEL = 0.05


@dataclass
class Totals:
    """Running sums for one arm, so that each daily look is cheap."""

    n: int = 0
    top: float = 0.0
    bottom: float = 0.0
    top2: float = 0.0
    bottom2: float = 0.0
    cross: float = 0.0

    def add(self, top: float, bottom: float) -> None:
        self.n += 1
        self.top += top
        self.bottom += bottom
        self.top2 += top * top
        self.bottom2 += bottom * bottom
        self.cross += top * bottom

    @property
    def rate(self) -> float:
        return self.top / self.bottom

    @property
    def variance(self) -> float:
        """Variance of the rate, by the delta method."""
        r = self.rate
        squares = self.top2 - 2 * r * self.cross + r * r * self.bottom2
        return squares / (self.n - 1) * self.n / self.bottom**2


def difference(control: Totals, treatment: Totals) -> Effect:
    diff = treatment.rate - control.rate
    se = (control.variance + treatment.variance) ** 0.5
    return Effect(control.rate, treatment.rate, diff, se)


@dataclass(frozen=True)
class UnitCheck:
    runs: int
    by_request: float
    by_user: float


@dataclass(frozen=True)
class PeekCheck:
    runs: int
    final_look_only: float
    stop_at_first_p05: float
    always_valid: float


@dataclass(frozen=True)
class SmallTests:
    runs: int
    true_lift: float
    share_significant: float
    average_winner: float


def _split(rows: list[UserRow], rng: Random) -> tuple[list[UserRow], list[UserRow]]:
    rng.shuffle(rows)
    half = len(rows) // 2
    return rows[:half], rows[half:]


def unit_check(plan: Plan, *, runs: int = 600, users: int = 3000) -> UnitCheck:
    """False alarms when the test counts requests instead of users."""
    pool = list(simulate(plan).rows)
    rng = Random(f"{SEED}:unit")
    by_request = by_user = 0
    for _ in range(runs):
        a, b = _split(rng.sample(pool, users), rng)
        arms = [Ratio([r.resolved for r in x], [r.requests for r in x]) for x in (a, b)]
        by_request += compare_requests(*arms).p_value < LEVEL
        by_user += compare_users(*arms).p_value < LEVEL
    return UnitCheck(runs, by_request / runs, by_user / runs)


def daily_looks(rows: list[UserRow], treated: set[str]) -> list[Effect]:
    """The cumulative comparison at the end of each enrolment day."""
    control, treatment = Totals(), Totals()
    looks = []
    for day in range(DAYS):
        for r in rows:
            if r.day == day:
                arm = treatment if r.user_id in treated else control
                arm.add(r.resolved, r.requests)
        looks.append(difference(control, treatment))
    return looks


def peek_check(
    plan: Plan, *, runs: int = 600, users: int = 3000, scale: float = 0.02
) -> PeekCheck:
    """False alarms from looking every day and stopping at the first p < 0.05."""
    pool = list(simulate(plan).rows)
    rng = Random(f"{SEED}:peek")
    final = peeked = valid = 0
    for _ in range(runs):
        a, b = _split(rng.sample(pool, users), rng)
        looks = daily_looks(a + b, {r.user_id for r in b})
        final += looks[-1].p_value < LEVEL
        peeked += any(e.p_value < LEVEL for e in looks)
        intervals = [always_valid_interval(e.diff, e.se, scale) for e in looks]
        valid += any(low > 0 or high < 0 for low, high in intervals)
    return PeekCheck(runs, final / runs, peeked / runs, valid / runs)


def segment_check(plan: Plan, *, runs: int = 600, users: int = 6000) -> float:
    """How often an A/A test shows at least one "significant" segment."""
    pool = list(simulate(plan).rows)
    rng = Random(f"{SEED}:segments")
    hits = 0
    for _ in range(runs):
        a, b = _split(rng.sample(pool, users), rng)
        arms = [[Totals() for _ in range(SEGMENTS)] for _ in range(2)]
        for side, rows in zip(arms, (a, b), strict=True):
            for r in rows:
                side[r.segment].add(r.resolved, r.requests)
        hits += any(
            difference(c, t).p_value < LEVEL for c, t in zip(*arms, strict=True)
        )
    return hits / runs


def small_tests(
    experiment: Experiment, *, runs: int = 600, per_arm: int = 1000
) -> SmallTests:
    """Repeat a real test with too few users, and average only the wins."""
    control, treatment = experiment.arm("control"), experiment.arm("treatment")
    rng = Random(f"{SEED}:small")
    wins = []
    for _ in range(runs):
        arms = (Totals(), Totals())
        for side, rows in zip(arms, (control, treatment), strict=True):
            for r in rng.sample(rows, per_arm):
                side.add(r.resolved, r.requests)
        effect = difference(*arms)
        if effect.p_value < LEVEL and effect.diff > 0:
            wins.append(effect.diff)
    average = sum(wins) / len(wins) if wins else 0.0
    return SmallTests(runs, experiment.true_lift, len(wins) / runs, average)
