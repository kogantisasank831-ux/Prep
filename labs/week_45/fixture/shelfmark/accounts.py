"""Member accounts."""

from datetime import date

from shelfmark.fines import calculate_fine as fine_for
from shelfmark.models import Hold, Ledger, Loan, Member
from shelfmark.money import format_pence


def open_loans(member: Member, loans: list[Loan]) -> list[Loan]:
    """Return what a member still has at home."""
    return [loan for loan in loans if loan.is_open and loan.member.id == member.id]


def amount_owed(ledger: Ledger, member: Member, loans: list[Loan], today: date) -> int:
    """Return charges so far plus fines still building up."""
    building = sum(fine_for(loan, today) for loan in open_loans(member, loans))
    return ledger.balance(member) + building


def account_page(
    ledger: Ledger, member: Member, loans: list[Loan], today: date
) -> dict[str, object]:
    """Return the values for templates/account.html."""
    owed = amount_owed(ledger, member, loans, today)
    return {
        "loans": open_loans(member, loans),
        "balance": format_pence(owed),
    }


def close_account(
    ledger: Ledger, member: Member, loans: list[Loan], holds: list[Hold]
) -> None:
    """Close an account that has no loans and owes nothing."""
    if open_loans(member, loans):
        raise ValueError("return all items first")
    if ledger.balance(member):
        raise ValueError("pay the balance first")
    for hold in holds:
        if hold.member.id == member.id:
            hold.close()
    member.close()
