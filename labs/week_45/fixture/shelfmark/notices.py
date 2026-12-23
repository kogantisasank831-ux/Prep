"""Messages to members. Handlers are found by name at run time."""

from importlib import import_module

from shelfmark.models import Member

OUTBOX: list[tuple[str, str]] = []

HANDLERS = {
    "overdue": "shelfmark.notices:send_overdue",
    "ready": "shelfmark.notices:send_ready",
    "receipt": "shelfmark.notices:send_receipt",
}


def notify(kind: str, member: Member, item_code: str) -> None:
    """Look the handler up by name and call it."""
    module, name = HANDLERS[kind].split(":")
    getattr(import_module(module), name)(member, item_code)


def post(member: Member, text: str) -> None:
    OUTBOX.append((member.email, text))


def send_overdue(member: Member, item_code: str) -> None:
    post(member, f"{item_code} is overdue. Please return or renew it.")


def send_ready(member: Member, item_code: str) -> None:
    post(member, f"{item_code} is ready to collect.")


def send_receipt(member: Member, item_code: str) -> None:
    post(member, f"Thank you for returning {item_code}.")
