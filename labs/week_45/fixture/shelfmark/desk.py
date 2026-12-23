"""Commands for staff at the desk."""

from datetime import date

from shelfmark.accounts import account_page, close_account
from shelfmark.loans import lend, renew, return_item
from shelfmark.models import Hold, Ledger, Loan, Member
from shelfmark.money import format_pence
from shelfmark.store import Store


class Desk:
    """One open till, with its own ledger and store."""

    def __init__(self, today: date) -> None:
        self.today = today
        self.store = Store()
        self.ledger = Ledger()
        self.loans: list[Loan] = []
        self.holds: list[Hold] = []

    def lend(self, member: Member, item_code: str) -> str:
        loan = lend(self.store, self.ledger, member, item_code, self.today)
        self.loans.append(loan)
        return f"Due back {loan.due_on:%d %B}"

    def renew(self, loan: Loan) -> str:
        renew(self.store, loan, self.holds, self.today)
        return f"Now due back {loan.due_on:%d %B}"

    def take_back(self, loan: Loan) -> str:
        pence = return_item(self.store, self.ledger, loan, self.holds, self.today)
        return f"Fine: {format_pence(pence)}" if pence else "Thank you"

    def show_account(self, member: Member) -> dict[str, object]:
        return account_page(self.ledger, member, self.loans, self.today)

    def end_membership(self, member: Member) -> str:
        close_account(self.ledger, member, self.loans, self.holds)
        return f"{member.name}'s account is closed"

    def shut(self) -> None:
        self.store.close()
