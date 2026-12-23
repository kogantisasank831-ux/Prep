"""Figures for branch managers."""

from collections import Counter
from datetime import date

from shelfmark import fines
from shelfmark.models import Ledger, Loan
from shelfmark.money import format_pence


def fines_building(loans: list[Loan], today: date) -> str:
    """Return the total of fines on items still out."""
    total = sum(fines.calculate_fine(x, today) for x in loans if x.is_open)
    return format_pence(total)


def charges_by_reason(ledger: Ledger) -> dict[str, str]:
    """Return the total charged for each kind of reason."""
    totals: Counter[str] = Counter()
    for charge in ledger.charges:
        totals[charge.reason.split(":")[0]] += charge.pence
    return {reason: format_pence(p) for reason, p in sorted(totals.items())}


def busiest_items(loans: list[Loan], limit: int = 5) -> list[tuple[str, int]]:
    """Return the most borrowed items."""
    counts = Counter(loan.item_code for loan in loans)
    return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:limit]
