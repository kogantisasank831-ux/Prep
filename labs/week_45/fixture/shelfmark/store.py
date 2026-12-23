"""Storage. SQL stays in this file."""

import sqlite3
from datetime import date
from pathlib import Path

from shelfmark.models import Loan, Member

SCHEMA = Path(__file__).resolve().parents[1] / "schema.sql"

OVERDUE = """
SELECT id, member_id, item_code, due_on, renewals
FROM loans
WHERE returned_on IS NULL AND due_on < ?
ORDER BY due_on, id
"""


class Store:
    def __init__(self, path: str = ":memory:") -> None:
        self.link = sqlite3.connect(path)
        self.link.executescript(SCHEMA.read_text(encoding="utf-8"))

    def close(self) -> None:
        """Close the database connection."""
        self.link.close()

    def save_loan(self, loan: Loan) -> None:
        self.link.execute(
            "INSERT OR REPLACE INTO loans VALUES (?, ?, ?, ?, ?, ?)",
            (
                loan.id,
                loan.member.id,
                loan.item_code,
                loan.due_on.isoformat(),
                loan.renewals,
                loan.returned_on.isoformat() if loan.returned_on else None,
            ),
        )
        self.link.commit()

    def save_charge(self, member: Member, pence: int, reason: str) -> None:
        self.link.execute(
            "INSERT INTO charges (member_id, pence, reason) VALUES (?, ?, ?)",
            (member.id, pence, reason),
        )
        self.link.commit()

    def overdue_loans(self, today: date) -> list[tuple[int, int, str, str, int]]:
        return list(self.link.execute(OVERDUE, (today.isoformat(),)))
