"""A replayable traffic trace for the supplier-policy assistant.

Requests come from a small set of intents. Each intent has several
paraphrases, a hidden difficulty and typical token sizes. Popularity follows
a Zipf-like curve, so a few questions dominate, as they do in real support
traffic. Some intents are deliberate near-misses of each other ("standard"
versus "small-business" payment terms; receipts under versus over a limit).
They look alike to an embedding model and need different answers, which is
what makes semantic caching risky.

The same seed always produces the same trace.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from labs.week_33.models import Difficulty, Request

SYSTEM_PREFIX_TOKENS = 2_000


@dataclass(frozen=True)
class Intent:
    intent: str
    difficulty: Difficulty
    suffix_tokens: int
    output_tokens: int
    paraphrases: tuple[str, ...]


INTENTS: tuple[Intent, ...] = (
    Intent(
        "payment-standard",
        "easy",
        600,
        140,
        (
            "How many days until a standard supplier invoice is paid?",
            "When do suppliers get paid after sending an invoice?",
            "What are the standard payment terms for supplier invoices?",
        ),
    ),
    Intent(
        "payment-small-business",
        "easy",
        600,
        150,
        (
            "How fast are small-business suppliers paid?",
            "When do small-business suppliers get paid after sending an invoice?",
            "What are the payment terms for small-business supplier invoices?",
        ),
    ),
    Intent(
        "bank-change",
        "easy",
        550,
        170,
        (
            "How do I change the bank account you pay us into?",
            "How can a supplier update its bank details?",
            "What is the process to change our bank account on file?",
        ),
    ),
    Intent(
        "po-required",
        "easy",
        500,
        120,
        (
            "Do I need a purchase order number before I invoice?",
            "Is a purchase order required on every invoice?",
        ),
    ),
    Intent(
        "invoice-format",
        "easy",
        500,
        160,
        (
            "Which invoice formats do you accept?",
            "Can I send invoices as PDF or do you need e-invoicing?",
        ),
    ),
    Intent(
        "receipts-under-limit",
        "easy",
        450,
        110,
        (
            "Do expense claims under 25 euros need a receipt?",
            "Is a receipt needed for expenses under 25 euros?",
        ),
    ),
    Intent(
        "receipts-over-limit",
        "easy",
        450,
        130,
        (
            "Do expense claims over 25 euros need a receipt?",
            "Is a receipt needed for expenses over 25 euros?",
        ),
    ),
    Intent(
        "currency",
        "easy",
        450,
        100,
        (
            "Which currencies can suppliers invoice in?",
            "Can we invoice in US dollars instead of euros?",
        ),
    ),
    Intent(
        "onboarding",
        "easy",
        650,
        220,
        (
            "What documents does a new supplier need to register?",
            "What do we need to send to become an approved supplier?",
        ),
    ),
    Intent(
        "dispute-missing-po",
        "hard",
        1_500,
        520,
        (
            "Our invoice was rejected for a missing purchase order, but the order was"
            " placed by phone and we already delivered. What are our options and the"
            " deadlines for each?",
            "Explain how to dispute a rejected invoice when the goods were delivered"
            " but nobody raised a purchase order, and which deadlines apply.",
            "Rejected invoice, no PO, goods delivered. What now?",
        ),
    ),
    Intent(
        "early-payment-tradeoff",
        "hard",
        1_400,
        480,
        (
            "Compare the early-payment discount programme with standard terms for a"
            " supplier with thin margins, and explain when each makes sense.",
            "Should a small supplier join early payment or keep standard terms? Explain"
            " the trade-off with an example.",
        ),
    ),
    Intent(
        "renewal-exception",
        "hard",
        1_600,
        560,
        (
            "Our contract renews next month but the price index rose above the cap."
            " Explain which clause applies, what exceptions exist and what we must send"
            " before the renewal deadline.",
            "Explain the renewal exception process when indexation exceeds the price"
            " cap, including the documents and deadlines.",
        ),
    ),
    Intent(
        "data-sharing-subprocessor",
        "hard",
        1_300,
        450,
        (
            "We want to use a new subprocessor for your data. Explain what approvals,"
            " agreements and notice periods apply, and why.",
            "Can we share your data with a subcontractor? Compare the options and"
            " explain the notice periods.",
        ),
    ),
)

TENANTS: tuple[tuple[str, float], ...] = (("acme", 0.7), ("globex", 0.3))

# How a user actually types a known question. Verbatim and case or
# punctuation changes are exact-cache material once normalised; greetings,
# politeness and hyphen changes are semantic-cache material; an added
# supplier or invoice number makes every request unique.
STYLE_WEIGHTS: tuple[tuple[str, float], ...] = (
    ("verbatim", 0.35),
    ("surface", 0.25),
    ("unique", 0.40),
)


def restyle(text: str, style: str, rng: random.Random) -> str:
    """Return the text a user would send for one trace style."""
    if style == "verbatim":
        return text
    if style == "surface":
        variant = rng.randrange(4)
        if variant == 0:
            return text.lower().rstrip("?")
        if variant == 1:
            return f"Hello! {text}"
        if variant == 2:
            return f"{text.rstrip('?')} please?"
        return text.replace("-", " ")
    if style == "unique":
        number = rng.randrange(1_000, 100_000)
        if rng.random() < 0.5:
            return f"{text} We are supplier {number}."
        return f"{text} This is about invoice INV-{number}."
    raise ValueError(f"unknown_style:{style}")


def intent_weights(alpha: float = 1.1) -> list[float]:
    """Zipf-like popularity: the i-th intent gets weight 1 / (i + 1) ** alpha."""
    return [1.0 / (index + 1) ** alpha for index in range(len(INTENTS))]


def build_trace(
    seed: int, requests: int = 600, rate_rps: float = 6.0, alpha: float = 1.1
) -> tuple[Request, ...]:
    """Return a materialised trace with Poisson arrivals at ``rate_rps``.

    Materialising matters: every configuration must replay exactly the same
    requests, so the trace is a tuple, never a generator.
    """
    if requests < 1 or rate_rps <= 0:
        raise ValueError("trace_needs_requests_and_positive_rate")
    rng = random.Random(seed)
    weights = intent_weights(alpha)
    tenant_names = [name for name, _ in TENANTS]
    tenant_weights = [share for _, share in TENANTS]
    clock_ms = 0.0
    trace: list[Request] = []
    for index in range(requests):
        clock_ms += rng.expovariate(rate_rps) * 1_000
        intent = rng.choices(INTENTS, weights=weights)[0]
        style = rng.choices(
            [name for name, _ in STYLE_WEIGHTS], weights=[w for _, w in STYLE_WEIGHTS]
        )[0]
        text = restyle(rng.choice(intent.paraphrases), style, rng)
        output = max(16, round(intent.output_tokens * rng.uniform(0.8, 1.25)))
        trace.append(
            Request(
                request_id=f"s{seed}-r{index:04d}",
                tenant=rng.choices(tenant_names, weights=tenant_weights)[0],
                arrival_ms=round(clock_ms, 3),
                text=text,
                intent=intent.intent,
                difficulty=intent.difficulty,
                prefix_tokens=SYSTEM_PREFIX_TOKENS,
                suffix_tokens=round(intent.suffix_tokens * rng.uniform(0.9, 1.1)),
                output_tokens=output,
            )
        )
    return tuple(trace)
