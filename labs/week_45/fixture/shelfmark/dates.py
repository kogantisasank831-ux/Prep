"""Date rules. The libraries close on Sundays."""

from datetime import date, timedelta

SUNDAY = 6


def next_open_day(day: date) -> date:
    """Return day, or Monday if day is a Sunday."""
    return day + timedelta(days=1) if day.weekday() == SUNDAY else day


def due_date(start: date, days: int) -> date:
    """Return when a loan is due. It is never a Sunday."""
    return next_open_day(start + timedelta(days=days))


def days_late(due: date, today: date) -> int:
    """Count open days after the due date."""
    late = 0
    day = due
    while day < today:
        day += timedelta(days=1)
        if day.weekday() != SUNDAY:
            late += 1
    return late
