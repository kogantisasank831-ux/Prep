"""The sums behind two common business cases: a discount, and a mixed test result."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Offer:
    """A coupon sent to some customers. Money is in rupees."""

    people: int
    order_anyway: float  # share who would order without it
    order_with: float  # share who order with it
    margin: float  # earned on one order before the coupon
    coupon: float  # cost of one coupon that is used

    def __post_init__(self) -> None:
        if self.people <= 0 or not 0 <= self.order_anyway <= self.order_with <= 1:
            raise ValueError("offer")


def naive_profit(offer: Offer) -> float:
    """Credits the coupon with every order. This is the usual mistake."""
    return offer.people * offer.order_with * offer.margin


def true_profit(offer: Offer, later: float = 0.0) -> float:
    """Compared with sending nothing. `later` is future margin per extra customer."""
    with_offer = offer.people * offer.order_with * (offer.margin - offer.coupon)
    without = offer.people * offer.order_anyway * offer.margin
    extra = offer.people * (offer.order_with - offer.order_anyway)
    return with_offer - without + extra * later


def later_value_needed(offer: Offer) -> float:
    """Future margin per extra customer at which the offer breaks even."""
    extra = offer.people * (offer.order_with - offer.order_anyway)
    if extra <= 0:
        raise ValueError("the offer brings no extra customers")
    return -true_profit(offer) / extra


def combined(*changes: float) -> float:
    """Changes in factors that multiply. +3% and −5% give −2.15%, not −2%."""
    answer = 1.0
    for change in changes:
        answer *= 1 + change
    return answer - 1


WIN_BACK = Offer(
    people=10_000, order_anyway=0.08, order_with=0.12, margin=90.0, coupon=100.0
)
