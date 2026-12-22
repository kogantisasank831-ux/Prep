"""A made-up population using AskPennyfield, with a known effect for each change.

One row per user, because the user is what gets randomised.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from random import Random

from labs.week_43.assign import Arm, assign
from labs.week_43.plan import Plan, World

SEED = 43
DAYS = 14
SEGMENTS = 12
BASE_RESOLVED = 0.62
VOTE_RATE = 0.06


@dataclass(frozen=True)
class UserRow:
    """One user's first seven days in the experiment, added up."""

    user_id: str
    arm: Arm
    day: int
    segment: int
    requests: int
    resolved: int
    votes: int
    ups: int
    seconds: float
    pence: float
    before_requests: int
    before_resolved: int
    lost: int = 0


@dataclass(frozen=True)
class Experiment:
    plan: Plan
    rows: tuple[UserRow, ...]
    true_lift: float

    def arm(self, arm: Arm) -> list[UserRow]:
        return [r for r in self.rows if r.arm == arm]


def _requests(rng: Random) -> int:
    """Most users ask once or twice, and a few ask dozens of times."""
    return min(40, 1 + int(rng.expovariate(1.0) * rng.lognormvariate(0.4, 0.9)))


def _clip(p: float) -> float:
    return min(0.98, max(0.02, p))


def _user(rng: Random, uid: str, arm: Arm, world: World) -> tuple[UserRow, float]:
    skill = _clip(BASE_RESOLVED + rng.gauss(0, 0.19))
    treated = arm == "treatment"
    chance = _clip(skill + world.lift) if treated else skill
    count = _requests(rng)
    resolved = votes = ups = lost = 0
    seconds = pence = 0.0
    for _ in range(count):
        solved = rng.random() < chance
        timeout = world.timeout_if_solvable if solved else world.timeout_if_hard
        if treated and rng.random() < timeout:
            # The answer never arrives, so the user's problem is not solved.
            lost += 1
            seconds += 30.0
            continue
        resolved += solved
        if rng.random() < VOTE_RATE:
            votes += 1
            like = (0.78 if solved else 0.42) + treated * world.vote_up_shift
            ups += rng.random() < like
        seconds += rng.lognormvariate(1.0, 0.45) + treated * world.seconds_shift
        pence += max(0.05, rng.gauss(0.9, 0.25) + treated * world.cost_pence_shift)
    before = 0
    if rng.random() < 0.75:  # a quarter of users are new, with no history
        before = sum(_requests(rng) for _ in range(4))
    before_resolved = sum(rng.random() < skill for _ in range(before))
    row = UserRow(
        uid, arm, rng.randrange(DAYS), rng.randrange(SEGMENTS), count, resolved,
        votes, ups, seconds, pence, before, before_resolved, lost,
    )  # fmt: skip
    survive = 1 - world.timeout_if_solvable
    with_change = _clip(skill + world.lift) * survive
    return row, count * (with_change - skill)


def simulate(plan: Plan, *, seed: int = SEED) -> Experiment:
    """Every assigned user, including any whose answers never arrived."""
    rng = Random(f"{seed}:{plan.name}")
    rows = []
    gain = 0.0
    for i in range(plan.users):
        uid = f"u{i:06d}"
        row, change = _user(rng, uid, assign(plan.name, uid), plan.world)
        rows.append(row)
        gain += change
    return Experiment(plan, tuple(rows), gain / sum(r.requests for r in rows))


def logged_view(experiment: Experiment) -> Experiment:
    """What the first version of the logging kept: answers that arrived.

    Requests that timed out left no record, and users with only timeouts vanish.
    """
    rows = [
        replace(
            r,
            requests=r.requests - r.lost,
            seconds=r.seconds - 30.0 * r.lost,
            lost=0,
        )
        for r in experiment.rows
        if r.requests > r.lost
    ]
    return Experiment(experiment.plan, tuple(rows), experiment.true_lift)
