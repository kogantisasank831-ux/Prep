"""Departures from one stop, listed in the order the buses run."""


def next_departure(times: list[str], now: str) -> str | None:
    """Return the next departure at or after now, or None after the last bus."""
    for time in times:
        if time >= now:
            return time
    return None
