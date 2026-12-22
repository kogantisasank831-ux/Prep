"""The statistics, in plain Python so that each step can be read."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from math import erfc, exp, inf, log, sqrt
from statistics import NormalDist, fmean

Z = NormalDist()
SRM_ALPHA = 0.0005


@dataclass(frozen=True)
class Effect:
    """Treatment minus control, with its standard error."""

    control: float
    treatment: float
    diff: float
    se: float

    def interval(self, confidence: float = 0.95) -> tuple[float, float]:
        z = Z.inv_cdf(0.5 + confidence / 2)
        return self.diff - z * self.se, self.diff + z * self.se

    @property
    def p_value(self) -> float:
        return two_sided_p(self.diff, self.se)


@dataclass(frozen=True)
class Ratio:
    """One arm: a total over a total, with one entry per user."""

    top: Sequence[float]
    bottom: Sequence[float]

    def __post_init__(self) -> None:
        if len(self.top) != len(self.bottom) or len(self.top) < 2:
            raise ValueError("need matching totals for at least two users")
        if sum(self.bottom) <= 0:
            raise ValueError("the denominator must be positive")

    @property
    def value(self) -> float:
        return sum(self.top) / sum(self.bottom)

    def influence(self) -> list[float]:
        """How far each user pulls the ratio (the delta method, linearised)."""
        rate, size = self.value, fmean(self.bottom)
        return [
            (t - rate * b) / size for t, b in zip(self.top, self.bottom, strict=True)
        ]


def two_sided_p(diff: float, se: float) -> float:
    if se <= 0:
        return 1.0 if diff == 0 else 0.0
    return erfc(abs(diff) / se / sqrt(2))


def variance(values: Sequence[float]) -> float:
    mean = fmean(values)
    return sum((v - mean) ** 2 for v in values) / (len(values) - 1)


def compare_users(control: Ratio, treatment: Ratio) -> Effect:
    """Correct when users were randomised: users are the independent units."""
    c, t = control.influence(), treatment.influence()
    se = sqrt(variance(c) / len(c) + variance(t) / len(t))
    return Effect(control.value, treatment.value, treatment.value - control.value, se)


def compare_requests(control: Ratio, treatment: Ratio) -> Effect:
    """The common mistake: treats every request as an independent unit.

    Only meaningful for a yes/no metric, where the variance is p(1 - p).
    """
    c, t = control.value, treatment.value
    se = sqrt(c * (1 - c) / sum(control.bottom) + t * (1 - t) / sum(treatment.bottom))
    return Effect(c, t, t - c, se)


def compare_with_history(
    control: Ratio,
    treatment: Ratio,
    before_control: Sequence[float],
    before_treatment: Sequence[float],
) -> tuple[Effect, float]:
    """CUPED: remove the part of the difference that history already explains.

    Returns the adjusted effect and the share of variance removed.
    """
    c, t = control.influence(), treatment.influence()
    if len(c) != len(before_control) or len(t) != len(before_treatment):
        raise ValueError("one history value per user")
    mean_c, mean_t = fmean(before_control), fmean(before_treatment)
    centred_c = [x - mean_c for x in before_control]
    centred_t = [x - mean_t for x in before_treatment]
    spread = sum(x * x for x in centred_c) + sum(x * x for x in centred_t)
    if spread == 0:
        return compare_users(control, treatment), 0.0
    shared = sum(a * x for a, x in zip(c, centred_c, strict=True))
    shared += sum(a * x for a, x in zip(t, centred_t, strict=True))
    theta = shared / spread
    left_c = [a - theta * x for a, x in zip(c, centred_c, strict=True)]
    left_t = [a - theta * x for a, x in zip(t, centred_t, strict=True)]
    raw = compare_users(control, treatment)
    se = sqrt(variance(left_c) / len(c) + variance(left_t) / len(t))
    diff = raw.diff - theta * (mean_t - mean_c)
    return Effect(raw.control, raw.control + diff, diff, se), 1 - (se / raw.se) ** 2


def srm_p_value(control: int, treatment: int, treatment_share: float = 0.5) -> float:
    """Chi-square test that the arm sizes match the planned split."""
    total = control + treatment
    if total == 0 or not 0 < treatment_share < 1:
        raise ValueError("need users and a share strictly between 0 and 1")
    want_t = total * treatment_share
    want_c = total - want_t
    chi2 = (treatment - want_t) ** 2 / want_t + (control - want_c) ** 2 / want_c
    return erfc(sqrt(chi2 / 2))  # one degree of freedom


def evidence(diff: float, se: float, scale: float) -> float:
    """Mixture likelihood ratio (mSPRT) against "no difference".

    `scale` is the size of effect you expect. Reject at any time once this
    reaches 1 / alpha.
    """
    if se <= 0 or scale <= 0:
        raise ValueError("se and scale must be positive")
    v, s = se * se, scale * scale
    exponent = s * diff * diff / (2 * v * (v + s))
    return inf if exponent > 700 else sqrt(v / (v + s)) * exp(exponent)


def always_valid_interval(
    diff: float, se: float, scale: float, alpha: float = 0.05
) -> tuple[float, float]:
    """An interval you may look at as often as you like."""
    if se <= 0 or scale <= 0 or not 0 < alpha < 1:
        raise ValueError("se, scale and alpha must be in range")
    v, s = se * se, scale * scale
    half = sqrt(2 * v * (v + s) / s * (log(1 / alpha) + 0.5 * log((v + s) / v)))
    return diff - half, diff + half


def share_interval(wins: int, total: int) -> tuple[float, float]:
    """95% Wilson interval for a share such as a judge's win rate."""
    if total <= 0 or not 0 <= wins <= total:
        raise ValueError("wins must be between 0 and total")
    z = Z.inv_cdf(0.975)
    p, d = wins / total, 1 + z * z / total
    mid = (p + z * z / (2 * total)) / d
    half = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / d
    return mid - half, mid + half
