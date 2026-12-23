"""Whole pence in, text out."""


def format_pence(pence: int) -> str:
    """Return an amount such as £1.20."""
    sign = "-" if pence < 0 else ""
    pence = abs(pence)
    return f"{sign}£{pence // 100}.{pence % 100:02d}"


def cap(pence: int, limit: int) -> int:
    """Return pence, but never more than limit."""
    return min(pence, limit)
