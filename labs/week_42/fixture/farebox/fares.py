"""Ticket prices in whole pence."""

SINGLE = {1: 185, 2: 250, 3: 310}
DAY_CAP = 520


def zones_between(start: int, end: int) -> int:
    """Return how many zones a journey touches."""
    return end - start + 1


def single_fare(zones: int) -> int:
    if zones not in SINGLE:
        raise ValueError(f"no fare for {zones} zones")
    return SINGLE[zones]


def child_fare(zones: int) -> int:
    return single_fare(zones) // 2


def day_total(fares: list[int]) -> int:
    """Return what one rider pays for a day of single journeys."""
    return sum(fares)


def group_fare(fare: int, riders: int) -> int:
    """Return the price for a group travelling on one ticket."""
    total = fare * riders
    return total * 9 // 10 if riders > 5 else total
