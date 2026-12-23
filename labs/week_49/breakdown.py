"""Take a change apart, so that the parts add up to the whole."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Parts:
    """A change split into two causes. The two always add up to the change."""

    first: float
    second: float

    @property
    def change(self) -> float:
        return self.first + self.second


def product_parts(old_a: float, old_b: float, new_a: float, new_b: float) -> Parts:
    """Split the change in a × b into the part due to a and the part due to b.

    Each change is multiplied by the average of the other factor, so nothing is left over.
    """
    return Parts(
        (new_a - old_a) * (old_b + new_b) / 2,
        (new_b - old_b) * (old_a + new_a) / 2,
    )


# A group is (visits, successes).
Groups = Mapping[str, tuple[float, float]]


def mix_and_rate(before: Groups, after: Groups) -> Parts:
    """Split a change in an overall rate into who came (mix) and how they behaved."""
    if set(before) != set(after) or not before:
        raise ValueError("both periods need the same groups")
    old_visits = sum(v for v, _ in before.values())
    new_visits = sum(v for v, _ in after.values())
    if old_visits <= 0 or new_visits <= 0:
        raise ValueError("no visits")
    mix = behaviour = 0.0
    for name in before:
        (v0, s0), (v1, s1) = before[name], after[name]
        rate0 = s0 / v0 if v0 else 0.0
        rate1 = s1 / v1 if v1 else 0.0
        parts = product_parts(v0 / old_visits, rate0, v1 / new_visits, rate1)
        mix += parts.first
        behaviour += parts.second
    return Parts(mix, behaviour)


def share_of_change(
    before: Mapping[str, float], after: Mapping[str, float]
) -> dict[str, float]:
    """How much of the total change each group accounts for. The shares add up to 1."""
    change = sum(after.values()) - sum(before.values())
    if change == 0:
        raise ValueError("nothing changed")
    return {name: (after[name] - before[name]) / change for name in before}
