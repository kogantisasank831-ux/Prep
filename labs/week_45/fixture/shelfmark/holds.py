"""Members waiting for an item."""

from datetime import date, timedelta

from shelfmark.models import Hold
from shelfmark.notices import notify
from shelfmark.settings import number


def first_waiting(holds: list[Hold], item_code: str) -> Hold | None:
    """Return the oldest open hold for an item."""
    waiting = [h for h in holds if h.item_code == item_code and not h.done]
    return min(waiting, key=lambda h: h.id, default=None)


def mark_ready(hold: Hold, today: date) -> None:
    """Put the item on the collection shelf and tell the member."""
    hold.ready_on = today
    notify("ready", hold.member, hold.item_code)


def expire_holds(holds: list[Hold], today: date) -> int:
    """Close holds that nobody collected. Return how many."""
    limit = timedelta(days=number("hold_days"))
    count = 0
    for hold in holds:
        if hold.ready_on and not hold.done and today - hold.ready_on > limit:
            hold.close()
            count += 1
    return count
