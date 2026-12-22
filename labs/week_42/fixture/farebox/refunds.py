"""Refund rules in whole pence."""


def refund_unused(ticket_pence: int) -> int:
    """Refund a ticket that was never used."""
    fee = 100
    return max(0, ticket_pence - fee)


def refund_delay(ticket_pence: int, minutes_late: int) -> int:
    """Refund a ticket when the bus was at least 30 minutes late."""
    fee = 100
    if minutes_late < 30:
        return 0
    return max(0, ticket_pence - fee)
