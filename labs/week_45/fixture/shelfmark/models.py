"""The things the library keeps track of."""

from dataclasses import dataclass, field
from datetime import date


@dataclass
class Member:
    id: int
    name: str
    email: str
    child: bool = False
    active: bool = True

    def close(self) -> None:
        """Close the account. The history is kept."""
        self.active = False


@dataclass
class Loan:
    id: int
    member: Member
    item_code: str
    due_on: date
    renewals: int = 0
    returned_on: date | None = None

    @property
    def is_open(self) -> bool:
        return self.returned_on is None

    def close(self, today: date) -> None:
        """Mark the item as returned."""
        if not self.is_open:
            raise ValueError("this loan is already closed")
        self.returned_on = today


@dataclass
class Hold:
    id: int
    member: Member
    item_code: str
    ready_on: date | None = None
    done: bool = False

    def close(self) -> None:
        """Finish the hold, collected or not."""
        self.done = True


@dataclass
class Charge:
    member: Member
    pence: int
    reason: str


@dataclass
class Ledger:
    charges: list[Charge] = field(default_factory=list)

    def add(self, member: Member, pence: int, reason: str) -> None:
        if pence:
            self.charges.append(Charge(member, pence, reason))

    def balance(self, member: Member) -> int:
        return sum(c.pence for c in self.charges if c.member.id == member.id)
