"""The job that runs at 02:00."""

from datetime import date

from shelfmark.holds import expire_holds
from shelfmark.models import Hold, Loan
from shelfmark.notices import notify
from shelfmark.reports import fines_building
from shelfmark.store import Store


def run_nightly(
    store: Store, loans: list[Loan], holds: list[Hold], today: date
) -> dict[str, object]:
    """Send overdue notices, expire holds and report."""
    by_id = {loan.id: loan for loan in loans}
    sent = 0
    for row in store.overdue_loans(today):
        loan = by_id.get(row[0])
        if loan:
            notify("overdue", loan.member, loan.item_code)
            sent += 1
    summary: dict[str, object] = {
        "overdue_notices": sent,
        "expired_holds": expire_holds(holds, today),
        "fines_building": fines_building(loans, today),
    }
    store.close()
    return summary
