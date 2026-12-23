"""What late items cost."""

from datetime import date

from shelfmark.dates import days_late
from shelfmark.models import Ledger, Loan, Member
from shelfmark.money import cap
from shelfmark.settings import number


def calculate_fine(loan: Loan, today: date) -> int:
    """Return the fine in pence. Children are never charged."""
    if loan.member.child:
        return 0
    late = days_late(loan.due_on, today)
    return cap(late * number("fine_per_day"), number("fine_cap"))


def charge_fine(ledger: Ledger, loan: Loan, today: date) -> int:
    """Add the fine to the member's ledger and return it."""
    pence = calculate_fine(loan, today)
    ledger.add(loan.member, pence, f"late: {loan.item_code}")
    return pence


def can_borrow(ledger: Ledger, member: Member) -> bool:
    """Members who owe £5 or more must pay first."""
    return member.active and ledger.balance(member) < 500
