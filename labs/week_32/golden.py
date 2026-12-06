"""Golden dataset generation, curation, review and versioning.

``synthesize_candidates`` is an offline, rule-based generator: it turns each
sentence that states a quantity into a "how many" question. A production team
would usually generate candidates with an LLM (for example DeepEval's
``Synthesizer.generate_goldens_from_docs``) and then run the same curation and
human review shown here. Generated candidates are never trusted until a
reviewer approves them.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from labs.week_32.corpus import fingerprint, sentences, tokens
from labs.week_32.models import Document, GoldenCase

logger = logging.getLogger(__name__)

_QUANTITY = re.compile(
    r"\b(?P<number>\d+)\s+(?P<unit>business days|days|euros|percent|hours)\b"
)


def synthesize_candidates(documents: Iterable[Document]) -> list[GoldenCase]:
    """Create one pending candidate per quantity-bearing sentence."""
    candidates: list[GoldenCase] = []
    for document in documents:
        for index, sentence in enumerate(sentences(document.text)):
            match = _QUANTITY.search(sentence)
            if match is None:
                continue
            question = (
                sentence[: match.start()]
                + f"how many {match['unit']}"
                + sentence[match.end() :]
            ).rstrip(".")
            candidates.append(
                GoldenCase(
                    case_id=f"syn-{document.doc_id}-{index}",
                    question=question[0].upper() + question[1:] + "?",
                    expected_answer=match.group(0),
                    source_doc_id=document.doc_id,
                    evidence=sentence,
                    origin="synthetic",
                    tags=("quantity",),
                )
            )
    return candidates


@dataclass(frozen=True, slots=True)
class CurationReport:
    kept: tuple[GoldenCase, ...]
    rejected: tuple[tuple[str, str], ...]


def curate(
    candidates: Sequence[GoldenCase],
    documents: Sequence[Document],
    *,
    min_question_tokens: int = 4,
) -> CurationReport:
    """Apply mechanical checks before a human ever reads a candidate.

    Rejects: unknown source, evidence not in the source, questions that are
    too short, normalised duplicates, and answers that appear in more than one
    document while the question names none of the source's distinctive terms.
    """
    texts = {document.doc_id: document.text for document in documents}
    seen: set[str] = set()
    kept: list[GoldenCase] = []
    rejected: list[tuple[str, str]] = []
    for case in candidates:
        source = texts.get(case.source_doc_id)
        normalised = " ".join(tokens(case.question))
        if source is None:
            rejected.append((case.case_id, "unknown_source"))
        elif case.evidence not in source:
            rejected.append((case.case_id, "evidence_not_in_source"))
        elif len(tokens(case.question)) < min_question_tokens:
            rejected.append((case.case_id, "question_too_short"))
        elif normalised in seen:
            rejected.append((case.case_id, "duplicate"))
        elif _ambiguous(case, texts):
            rejected.append((case.case_id, "ambiguous_answer"))
        else:
            seen.add(normalised)
            kept.append(case)
    logger.info("curation kept=%s rejected=%s", len(kept), len(rejected))
    return CurationReport(tuple(kept), tuple(rejected))


def _ambiguous(case: GoldenCase, texts: dict[str, str]) -> bool:
    others = [
        text
        for doc_id, text in texts.items()
        if doc_id != case.source_doc_id and case.expected_answer.lower() in text.lower()
    ]
    if not others:
        return False
    question_terms = set(tokens(case.question))
    source_terms = set(tokens(texts[case.source_doc_id]))
    other_terms = set().union(*(set(tokens(text)) for text in others))
    return not question_terms & (source_terms - other_terms)


def review(
    cases: Sequence[GoldenCase], decisions: dict[str, bool]
) -> tuple[GoldenCase, ...]:
    """Record a reviewer's approve/reject decision; unreviewed stay pending."""
    reviewed: list[GoldenCase] = []
    for case in cases:
        if case.case_id in decisions:
            status = "approved" if decisions[case.case_id] else "rejected"
            case = case.model_copy(update={"review_status": status})
        reviewed.append(case)
    return tuple(reviewed)


def approved(cases: Iterable[GoldenCase]) -> tuple[GoldenCase, ...]:
    return tuple(case for case in cases if case.review_status == "approved")


def dataset_fingerprint(cases: Iterable[GoldenCase]) -> str:
    """Order-independent identity of the dataset content."""
    parts = sorted(
        json.dumps(case.model_dump(mode="json"), sort_keys=True) for case in cases
    )
    return fingerprint(*parts)


def save_dataset(cases: Sequence[GoldenCase], path: Path) -> str:
    """Write JSON Lines and return the dataset fingerprint for the run record."""
    path.write_text(
        "".join(
            json.dumps(case.model_dump(mode="json"), sort_keys=True) + "\n"
            for case in cases
        )
    )
    return dataset_fingerprint(cases)


def load_dataset(path: Path) -> tuple[GoldenCase, ...]:
    cases: list[GoldenCase] = []
    for line in path.read_text().splitlines():
        if line.strip():
            payload: dict[str, Any] = json.loads(line)
            payload["tags"] = tuple(payload.get("tags", ()))
            cases.append(GoldenCase.model_validate(payload))
    return tuple(cases)


def from_deepeval_goldens(goldens: Iterable[Any], doc_id: str) -> list[GoldenCase]:
    """Convert DeepEval ``Golden`` objects into pending local cases.

    DeepEval goldens carry ``input``, ``expected_output`` and ``context``.
    Cases whose expected output is not found in the context are skipped,
    because this lab requires every reference answer to be grounded.
    """
    converted: list[GoldenCase] = []
    for index, golden in enumerate(goldens):
        evidence = " ".join(getattr(golden, "context", None) or [])
        expected = str(getattr(golden, "expected_output", "") or "").strip()
        if not expected or expected.lower() not in evidence.lower():
            logger.info("deepeval_golden_skipped index=%s", index)
            continue
        converted.append(
            GoldenCase(
                case_id=f"de-{doc_id}-{index}",
                question=str(golden.input),
                expected_answer=expected,
                source_doc_id=doc_id,
                evidence=evidence,
                origin="synthetic",
            )
        )
    return converted


HUMAN_CASES: tuple[GoldenCase, ...] = (
    GoldenCase(
        case_id="hum-1",
        question="How quickly do we pay suppliers in the small-business programme?",
        expected_answer="15 days",
        source_doc_id="payment-terms",
        evidence="Suppliers in the small-business programme are paid within 15 days.",
        origin="human",
        tags=("paraphrase",),
    ),
    GoldenCase(
        case_id="hum-2",
        question="Who has to approve an early-payment discount?",
        expected_answer="treasury team",
        source_doc_id="payment-terms",
        evidence="Early-payment discounts require approval from the treasury team.",
        origin="human",
        tags=("paraphrase",),
    ),
    GoldenCase(
        case_id="hum-3",
        question="How do we confirm a new supplier's bank details are genuine?",
        expected_answer="callback to a number already on file",
        source_doc_id="onboarding",
        evidence="Bank details are verified by a callback to a number already on file.",
        origin="human",
        tags=("paraphrase", "fraud"),
    ),
    GoldenCase(
        case_id="hum-4",
        question="What happens to perishable goods that we reject?",
        expected_answer="destroyed on site",
        source_doc_id="returns",
        evidence="Perishable goods are destroyed on site rather than returned.",
        origin="human",
        tags=("paraphrase",),
    ),
    GoldenCase(
        case_id="hum-5",
        question="Which team must look at a contract that has uncapped liability?",
        expected_answer="legal team",
        source_doc_id="contracts",
        evidence="The legal team reviews every contract with uncapped liability.",
        origin="human",
        tags=("paraphrase",),
    ),
    GoldenCase(
        case_id="hum-6",
        question="When are the supplier sustainability scores published?",
        expected_answer="each March",
        source_doc_id="sustainability",
        evidence="The sustainability office publishes supplier scores each March.",
        origin="human",
        tags=("paraphrase",),
    ),
    GoldenCase(
        case_id="hum-7",
        question="How long does it take to set up a new vendor?",
        expected_answer="10 business days",
        source_doc_id="onboarding",
        evidence="Onboarding normally takes 10 business days.",
        origin="human",
        tags=("paraphrase", "synonym"),
    ),
    GoldenCase(
        case_id="hum-8",
        question="When do I need a framework agreement?",
        expected_answer="above 50000 euros",
        source_doc_id="contracts",
        evidence="Purchases above 50000 euros require a signed framework contract.",
        origin="human",
        tags=("paraphrase", "synonym"),
    ),
)
