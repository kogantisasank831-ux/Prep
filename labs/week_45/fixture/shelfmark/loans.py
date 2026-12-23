"""Lend, renew and return."""

from datetime import date

from shelfmark.dates import due_date
from shelfmark.fines import can_borrow, charge_fine
from shelfmark.holds import first_waiting, mark_ready
from shelfmark.models import Hold, Ledger, Loan, Member
from shelfmark.notices import notify
from shelfmark.settings import number
from shelfmark.store import Store


class LendingError(ValueError):
    """The rules do not allow this."""


def lend(
    store: Store, ledger: Ledger, member: Member, item_code: str, today: date
) -> Loan:
    """Start a loan."""
    if not can_borrow(ledger, member):
        raise LendingError("this member must pay or reopen the account first")
    loan = Loan(
        id=int(today.strftime("%y%m%d")) * 1000 + len(item_code),
        member=member,
        item_code=item_code,
        due_on=due_date(today, number("loan_days")),
    )
    store.save_loan(loan)
    return loan


def renew(store: Store, loan: Loan, holds: list[Hold], today: date) -> Loan:
    """Extend a loan unless the limit is reached or someone is waiting."""
    if loan.renewals >= number("max_renewals"):
        raise LendingError("no renewals left")
    if first_waiting(holds, loan.item_code):
        raise LendingError("another member is waiting for this item")
    loan.due_on = due_date(today, number("loan_days"))
    loan.renewals += 1
    store.save_loan(loan)
    return loan


def return_item(
    store: Store, ledger: Ledger, loan: Loan, holds: list[Hold], today: date
) -> int:
    """Take an item back, charge any fine and tell the next member."""
    loan.close(today)
    pence = charge_fine(ledger, loan, today)
    store.save_loan(loan)
    if pence:
        store.save_charge(loan.member, pence, "late")
    notify("receipt", loan.member, loan.item_code)
    waiting = first_waiting(holds, loan.item_code)
    if waiting:
        mark_ready(waiting, today)
    return pence
