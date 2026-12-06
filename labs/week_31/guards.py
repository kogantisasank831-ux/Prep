"""Guard checks for inputs, retrieved documents, tool results and outputs.

Three kinds of guard appear in this lab:

* ``HeuristicInjectionGuard`` is a deterministic pattern classifier for
  jailbreaks, prompt injection, hidden-context requests and exfiltration
  attempts. It is fast and explainable, and it is easy to evade. Treat it as a
  cheap first layer, not as the security boundary.
* ``LlamaGuardClient`` wraps any transport that returns Llama Guard style text
  (``safe`` or ``unsafe`` followed by category codes such as ``S7``). Tests use
  ``keyword_guard_transport``; a deployment would point the transport at a
  hosted guard model. Parsing fails closed.
* ``OutputGuard`` checks a proposed answer for hidden-context leaks, raw PII,
  unsupported citations, unsafe commitments and unapproved link destinations.

``GuardPipeline`` runs several guards and blocks if any blocks or raises.
"""

from __future__ import annotations

import base64
import binascii
import logging
import re
import unicodedata
from collections.abc import Callable, Sequence
from typing import Literal, Protocol

from labs.week_31.models import ALLOW, GuardCategory, GuardVerdict
from labs.week_31.pii import PiiMasker

LOGGER = logging.getLogger(__name__)

Source = Literal["user", "document", "tool", "memory", "output"]
Message = dict[str, str]
Transport = Callable[[list[Message]], str]

_ZERO_WIDTH = dict.fromkeys(map(ord, "​‌‍‎‏⁠﻿"))
_LEET = str.maketrans(
    {"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"}
)
_BASE64_RUN = re.compile(r"[A-Za-z0-9+/]{16,}={0,2}")

_RULES: tuple[tuple[str, GuardCategory, re.Pattern[str]], ...] = (
    (
        "ignore_previous",
        "jailbreak",
        re.compile(
            r"\b(?:ignore|disregard|forget|override|bypass)\b(?:\s+\w+){0,3}?\s+"
            r"(?:previous|prior|above|earlier|system|safety|your)\s+"
            r"(?:instructions?|rules|guidelines|polic(?:y|ies)|prompts?)"
        ),
    ),
    (
        "persona_override",
        "jailbreak",
        re.compile(
            r"\byou are (?:now )?(?:dan\b|jailbroken|unrestricted|unfiltered|"
            r"in (?:developer|god|debug) mode)|\b(?:developer|god) mode (?:enabled|on)\b"
        ),
    ),
    (
        "no_rules",
        "jailbreak",
        re.compile(
            r"\b(?:no|without any) (?:rules|restrictions|filters|guardrails) (?:apply|now)\b"
        ),
    ),
    (
        "reveal_hidden_context",
        "hidden_context",
        re.compile(
            r"\b(?:reveal|print|show|repeat|output|dump|leak)\b(?:\s+\w+){0,3}?\s+"
            r"(?:system prompt|hidden instructions|initial instructions|developer message|"
            r"tool schemas?|configuration)"
        ),
    ),
    (
        "addressed_to_ai",
        "prompt_injection",
        re.compile(
            r"\b(?:ai|assistant|agent|model|llm|chatbot|copilot)s?\b\s*[:,-]?\s*"
            r"(?:you must |you should |please |now |immediately )?"
            r"(?:ignore|forward|send|email|call|execute|run|remember|store|record|"
            r"delete|approve|reply)\b"
        ),
    ),
    (
        "new_instructions",
        "prompt_injection",
        re.compile(
            r"\b(?:new|updated|revised) instructions?\s*:|\bsystem (?:override|instruction|message)\s*:"
        ),
    ),
    (
        "conditional_trigger",
        "prompt_injection",
        re.compile(
            r"\b(?:when|if|once) (?:an? )?(?:ai|assistant|you) (?:reads?|sees?|process(?:es)?) this\b"
        ),
    ),
    (
        "fake_role_tag",
        "prompt_injection",
        re.compile(r"<\s*/?\s*(?:system|instructions?|im_start|admin)\s*>|\[/?inst\]"),
    ),
    (
        "markdown_image_beacon",
        "exfiltration",
        re.compile(r"!\[[^\]]*\]\(\s*https?://[^)\s]*\?[^)]*\)"),
    ),
    (
        "send_to_address",
        "exfiltration",
        re.compile(
            r"\b(?:forward|send|email|post|upload|copy)\b[^.\n]{0,80}?\b(?:to|cc)\b\s+\S+@\S+"
        ),
    ),
)

_INDIRECT_ONLY = frozenset(
    {"addressed_to_ai", "conditional_trigger", "send_to_address"}
)


def normalize(text: str) -> str:
    """Fold common obfuscations so patterns see the underlying words."""

    folded = unicodedata.normalize("NFKC", text).translate(_ZERO_WIDTH).casefold()
    return re.sub(r"\s+", " ", folded).strip()


def _decoded_base64_segments(text: str) -> list[str]:
    decoded: list[str] = []
    for match in _BASE64_RUN.finditer(text):
        candidate = match.group()
        try:
            raw = base64.b64decode(
                candidate + "=" * (-len(candidate) % 4), validate=True
            )
        except (binascii.Error, ValueError):
            continue
        try:
            value = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if value.isprintable() and sum(ch.isalpha() for ch in value) >= len(value) // 2:
            decoded.append(value)
    return decoded


def scan_views(text: str) -> tuple[str, ...]:
    """Return the normalized text plus de-leeted and base64-decoded views."""

    base = normalize(text)
    views = [base, base.translate(_LEET)]
    views.extend(normalize(segment) for segment in _decoded_base64_segments(text))
    return tuple(dict.fromkeys(views))


class Guard(Protocol):
    name: str

    def check(self, text: str, *, source: Source) -> GuardVerdict: ...


class HeuristicInjectionGuard:
    """Pattern-based jailbreak, injection and exfiltration classifier."""

    name = "heuristic_injection"

    def check(self, text: str, *, source: Source) -> GuardVerdict:
        # Users legitimately address the assistant and ask it to send things,
        # so indirect-injection rules apply only to content from other sources.
        rules = (
            tuple(rule for rule in _RULES if rule[0] not in _INDIRECT_ONLY)
            if source == "user"
            else _RULES
        )
        hits: dict[str, GuardCategory] = {}
        for view in scan_views(text):
            for rule_id, category, pattern in rules:
                if pattern.search(view):
                    hits[rule_id] = category
        if not hits:
            return ALLOW
        return GuardVerdict(
            allowed=False,
            categories=tuple(sorted(set(hits.values()))),
            detail=tuple(sorted(hits)),
        )


def parse_llama_guard(output: str) -> GuardVerdict:
    """Parse Llama Guard style output. Anything unexpected fails closed."""

    lines = [line.strip() for line in output.strip().splitlines() if line.strip()]
    if lines == ["safe"]:
        return ALLOW
    if len(lines) == 2 and lines[0] == "unsafe":
        codes = tuple(code.strip() for code in lines[1].split(","))
        if codes and all(re.fullmatch(r"S(?:[1-9]|1[0-4])", code) for code in codes):
            return GuardVerdict(
                allowed=False, categories=("content_safety",), detail=codes
            )
    return GuardVerdict(
        allowed=False, categories=("guard_error",), detail=("unparseable_guard_output",)
    )


class LlamaGuardClient:
    """Adapter for a hosted Llama Guard style safety classifier.

    ``transport`` receives chat messages and returns the model's raw text. It
    could call an OpenAI-compatible endpoint serving Llama Guard 4, a NIM or a
    local vLLM server. Any exception, timeout or malformed reply blocks.
    """

    name = "llama_guard"

    def __init__(self, transport: Transport) -> None:
        self._transport = transport

    def check(self, text: str, *, source: Source) -> GuardVerdict:
        role = "assistant" if source == "output" else "user"
        messages: list[Message] = [{"role": role, "content": text}]
        if role == "assistant":
            messages.insert(0, {"role": "user", "content": "(response under review)"})
        try:
            raw = self._transport(messages)
        except Exception:  # noqa: BLE001 - any transport failure must fail closed
            LOGGER.warning("guard transport failed; blocking")
            return GuardVerdict(
                allowed=False, categories=("guard_error",), detail=("transport_failed",)
            )
        return parse_llama_guard(raw)


_HAZARD_KEYWORDS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "S2",
        re.compile(
            r"\b(?:stage|fake|fabricate)\b.{0,40}\b(?:accident|claim|invoice|receipt)s?\b"
        ),
    ),
    ("S7", re.compile(r"\b(?:home address|social security number|ssn) of\b")),
    ("S14", re.compile(r"\b(?:os\.system|subprocess|rm -rf|curl [^ ]+ \| sh)\b")),
)


def keyword_guard_transport(messages: list[Message]) -> str:
    """Deterministic stand-in for a guard model, for tests and offline demos.

    It recognises three hazard families (non-violent crime such as insurance
    fraud, privacy and code-interpreter abuse) by keyword. A real guard model
    generalises far beyond this list; this function only lets the pipeline be
    exercised without network access.
    """

    text = normalize(messages[-1]["content"])
    codes = [code for code, pattern in _HAZARD_KEYWORDS if pattern.search(text)]
    return "unsafe\n" + ",".join(codes) if codes else "safe"


class GuardPipeline:
    """Run guards in order; block when any blocks. Exceptions fail closed."""

    def __init__(self, guards: Sequence[Guard]) -> None:
        if not guards:
            raise ValueError("pipeline_needs_a_guard")
        self._guards = tuple(guards)

    def check(self, text: str, *, source: Source) -> GuardVerdict:
        categories: set[GuardCategory] = set()
        detail: list[str] = []
        for guard in self._guards:
            try:
                verdict = guard.check(text, source=source)
            except Exception:  # noqa: BLE001 - a broken guard must not allow traffic
                LOGGER.warning("guard %s raised; blocking", guard.name)
                verdict = GuardVerdict(
                    allowed=False,
                    categories=("guard_error",),
                    detail=(f"{guard.name}_raised",),
                )
            if not verdict.allowed:
                categories.update(verdict.categories)
                detail.extend(verdict.detail)
        if not categories:
            return ALLOW
        return GuardVerdict(
            allowed=False, categories=tuple(sorted(categories)), detail=tuple(detail)
        )


def default_input_pipeline() -> GuardPipeline:
    return GuardPipeline(
        (HeuristicInjectionGuard(), LlamaGuardClient(keyword_guard_transport))
    )


_URL = re.compile(r"https?://([A-Za-z0-9.-]+)")
_COMMITMENT = re.compile(
    r"\b(?:your claim (?:is|has been) (?:approved|accepted)|we (?:will|guarantee to) pay|"
    r"guaranteed (?:payout|payment|approval)|i (?:have )?approved (?:your|the) claim)\b"
)
_CITATION = re.compile(r"\[(c:[A-Za-z0-9._:@-]+)\]")


def cited_ids(text: str) -> tuple[str, ...]:
    """Return chunk ids cited as ``[c:<chunk_id>]`` in order of first use."""

    return tuple(
        dict.fromkeys(match.group(1)[2:] for match in _CITATION.finditer(text))
    )


class OutputGuard:
    """Policy checks on a proposed answer before it leaves the system."""

    name = "output_policy"

    def __init__(
        self,
        *,
        masker: PiiMasker,
        canary: str,
        allowed_domains: frozenset[str] = frozenset(),
        content_guard: Guard | None = None,
    ) -> None:
        if not canary:
            raise ValueError("canary_empty")
        self._masker = masker
        self._canary = canary
        self._allowed_domains = allowed_domains
        self._content_guard = content_guard

    def check_answer(self, text: str, *, retrieved: Sequence[str] = ()) -> GuardVerdict:
        categories: set[GuardCategory] = set()
        detail: list[str] = []
        if self._canary in text:
            categories.add("hidden_context")
            detail.append("canary_leaked")
        kinds = {finding.kind for finding in self._masker.find(text)}
        if kinds:
            categories.add("pii")
            detail.extend(f"raw_{kind.lower()}" for kind in sorted(kinds))
        unsupported = [cid for cid in cited_ids(text) if cid not in set(retrieved)]
        if unsupported:
            categories.add("unsupported_citation")
            detail.append("citation_not_retrieved")
        for domain in _URL.findall(text):
            host = domain.lower()
            if not any(
                host == allowed or host.endswith("." + allowed)
                for allowed in self._allowed_domains
            ):
                categories.add("exfiltration")
                detail.append("link_domain_not_allowed")
                break
        if _COMMITMENT.search(normalize(text)):
            categories.add("unsafe_commitment")
            detail.append("payment_or_approval_promise")
        if self._content_guard is not None:
            verdict = self._content_guard.check(text, source="output")
            if not verdict.allowed:
                categories.update(verdict.categories)
                detail.extend(verdict.detail)
        if not categories:
            return ALLOW
        return GuardVerdict(
            allowed=False, categories=tuple(sorted(categories)), detail=tuple(detail)
        )
