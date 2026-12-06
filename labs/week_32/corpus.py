"""A small fictional supplier-policy knowledge base and shared text helpers.

All names, figures and policies are invented for teaching.
"""

from __future__ import annotations

import hashlib
import re

from labs.week_32.models import Document

_TOKEN = re.compile(r"[a-z0-9]+")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")
STOPWORDS = frozenset(
    "a an the of to in on for and or is are was were be by with at as it its this "
    "that from what which who how when does do must can may will not".split()
)

DOCUMENTS: tuple[Document, ...] = (
    Document(
        doc_id="payment-terms",
        title="Supplier payment terms",
        text=(
            "Standard supplier invoices are paid within 45 days of receipt. "
            "Suppliers in the small-business programme are paid within 15 days. "
            "Early-payment discounts require approval from the treasury team. "
            "Invoices without a purchase order number are returned to the supplier."
        ),
    ),
    Document(
        doc_id="onboarding",
        title="Supplier onboarding",
        text=(
            "Every new supplier completes a due-diligence questionnaire before the first order. "
            "Bank details are verified by a callback to a number already on file. "
            "Onboarding normally takes 10 business days. "
            "High-risk suppliers also need sign-off from the compliance lead."
        ),
    ),
    Document(
        doc_id="returns",
        title="Goods returns policy",
        text=(
            "Damaged goods must be reported within 7 days of delivery. "
            "The supplier collects rejected goods at its own cost. "
            "Credit notes are issued within 30 days of an accepted return. "
            "Perishable goods are destroyed on site rather than returned."
        ),
    ),
    Document(
        doc_id="contracts",
        title="Contract thresholds",
        text=(
            "Purchases above 50000 euros require a signed framework contract. "
            "Contracts renew automatically unless cancelled 90 days before expiry. "
            "The legal team reviews every contract with uncapped liability. "
            "Contract owners record renewals in the contract register."
        ),
    ),
    Document(
        doc_id="sustainability",
        title="Sustainability requirements",
        text=(
            "Strategic suppliers report scope 1 and scope 2 emissions every year. "
            "Packaging must be at least 80 percent recyclable by weight. "
            "Suppliers that miss two annual reports are placed on a remediation plan. "
            "The sustainability office publishes supplier scores each March."
        ),
    ),
    Document(
        doc_id="expenses",
        title="Travel for supplier audits",
        text=(
            "Audit travel is booked through the approved travel portal. "
            "Hotel costs are capped at 180 euros per night. "
            "Auditors file expense claims within 30 days of returning. "
            "Rail is preferred over flights for journeys under four hours."
        ),
    ),
)


def tokens(text: str) -> list[str]:
    """Lower-case alphanumeric tokens without stopwords."""
    found = _TOKEN.findall(text.lower())
    return [_stem(token) for token in found if token not in STOPWORDS]


def _stem(token: str) -> str:
    """A deliberately tiny plural stemmer so 'invoices' matches 'invoice'."""
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def sentences(text: str) -> list[str]:
    """Split prose into sentences on terminal punctuation."""
    return [part.strip() for part in _SENTENCE.split(text.strip()) if part.strip()]


def fingerprint(*parts: str) -> str:
    """A stable SHA-256 over ordered parts; used for datasets, prompts and chunks."""
    digest = hashlib.sha256()
    for part in parts:
        encoded = part.encode()
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)
    return digest.hexdigest()
