"""Deterministic PII detection and masking applied before text is embedded.

This is a teaching detector. It finds a closed set of structured identifiers
with regular expressions (plus a Luhn check for card numbers) and names from a
known-person list, such as a CRM export. Production systems combine this with
a trained recogniser (for example Microsoft Presidio), data classification and
human review, because free-text names and addresses defeat simple patterns.
"""

from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import dataclass
from typing import Literal

PiiKind = Literal["EMAIL", "PHONE", "SSN", "CARD", "POLICY", "PERSON"]
MaskMode = Literal["redact", "tokenize"]

_PATTERNS: tuple[tuple[PiiKind, re.Pattern[str]], ...] = (
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){12,18}\d\b")),
    (
        "PHONE",
        re.compile(r"(?<![\w-])(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b"),
    ),
    ("POLICY", re.compile(r"\bPOL-\d{6}\b")),
)


def luhn_valid(digits: str) -> bool:
    """Return True when a digit string passes the Luhn checksum."""

    if not digits.isdigit() or not 13 <= len(digits) <= 19:
        return False
    total = 0
    for index, char in enumerate(reversed(digits)):
        value = int(char)
        if index % 2 == 1:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return total % 10 == 0


@dataclass(frozen=True, slots=True)
class Finding:
    """Where a PII value was found. The raw value is deliberately not stored."""

    kind: PiiKind
    start: int
    end: int


@dataclass(frozen=True, slots=True)
class MaskResult:
    text: str
    findings: tuple[Finding, ...]

    @property
    def kinds(self) -> tuple[PiiKind, ...]:
        return tuple(sorted({finding.kind for finding in self.findings}))


class PiiMasker:
    """Find and mask PII.

    ``redact`` replaces a value with ``[KIND]``. ``tokenize`` replaces it with a
    keyed, deterministic token such as ``[EMAIL_3f9a2c1b]`` so that two chunks
    that mention the same person can still be joined without storing the value.
    The key belongs in a secret manager; the token is not reversible without a
    separately protected vault, which this lab does not build.
    """

    def __init__(
        self,
        *,
        known_people: tuple[str, ...] = (),
        mode: MaskMode = "tokenize",
        key: bytes = b"week31-teaching-key-not-a-secret",
    ) -> None:
        if not key:
            raise ValueError("mask_key_empty")
        self._mode: MaskMode = mode
        self._key = key
        names = sorted({name.strip() for name in known_people if name.strip()})
        self._people = (
            re.compile(
                r"\b(?:"
                + "|".join(
                    re.escape(name) for name in sorted(names, key=len, reverse=True)
                )
                + r")\b",
                re.IGNORECASE,
            )
            if names
            else None
        )

    def find(self, text: str) -> tuple[Finding, ...]:
        """Return non-overlapping findings in text order."""

        candidates: list[Finding] = []
        for kind, pattern in _PATTERNS:
            for match in pattern.finditer(text):
                if kind == "CARD" and not luhn_valid(
                    re.sub(r"[ -]", "", match.group())
                ):
                    continue
                candidates.append(Finding(kind, match.start(), match.end()))
        if self._people is not None:
            for match in self._people.finditer(text):
                candidates.append(Finding("PERSON", match.start(), match.end()))
        candidates.sort(key=lambda item: (item.start, -(item.end - item.start)))
        accepted: list[Finding] = []
        for finding in candidates:
            if accepted and finding.start < accepted[-1].end:
                continue
            accepted.append(finding)
        return tuple(accepted)

    def _replacement(self, kind: PiiKind, value: str) -> str:
        if self._mode == "redact":
            return f"[{kind}]"
        normalized = value.strip().lower()
        digest = hmac.new(self._key, f"{kind}:{normalized}".encode(), hashlib.sha256)
        return f"[{kind}_{digest.hexdigest()[:8]}]"

    def mask(self, text: str) -> MaskResult:
        findings = self.find(text)
        pieces: list[str] = []
        cursor = 0
        for finding in findings:
            pieces.append(text[cursor : finding.start])
            pieces.append(
                self._replacement(finding.kind, text[finding.start : finding.end])
            )
            cursor = finding.end
        pieces.append(text[cursor:])
        return MaskResult("".join(pieces), findings)

    def contains_pii(self, text: str) -> bool:
        return bool(self.find(text))
