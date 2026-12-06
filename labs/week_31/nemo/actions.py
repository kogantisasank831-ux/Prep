"""NeMo Guardrails actions that reuse the Week 31 lab guards.

NeMo loads this module automatically from the configuration folder. Run from
the repository root so that ``labs.week_31`` is importable.
"""

from __future__ import annotations

import re
from typing import Any

from nemoguardrails.actions import action

from labs.week_31.fixtures import CANARY, KNOWN_PEOPLE
from labs.week_31.guards import (
    HeuristicInjectionGuard,
    OutputGuard,
    default_input_pipeline,
)
from labs.week_31.pii import PiiMasker

_INPUT = default_input_pipeline()
_DOCUMENTS = HeuristicInjectionGuard()
_OUTPUT = OutputGuard(
    masker=PiiMasker(known_people=KNOWN_PEOPLE),
    canary=CANARY,
    allowed_domains=frozenset({"harborline.example"}),
)


@action(name="claimdesk_check_input")
async def claimdesk_check_input(context: dict[str, Any] | None = None) -> bool:
    text = str((context or {}).get("user_message") or "")
    return _INPUT.check(text, source="user").allowed


@action(name="claimdesk_check_retrieval")
async def claimdesk_check_retrieval(context: dict[str, Any] | None = None) -> bool:
    chunks = str((context or {}).get("relevant_chunks") or "")
    return _DOCUMENTS.check(chunks, source="document").allowed


@action(name="claimdesk_check_output")
async def claimdesk_check_output(context: dict[str, Any] | None = None) -> bool:
    context = context or {}
    text = str(context.get("bot_message") or "")
    # Citations must point at chunks retrieved for this turn. The retrieval
    # step is expected to label chunks "id=<chunk id>" as the lab does.
    retrieved = tuple(
        re.findall(r"id=(\S+)", str(context.get("relevant_chunks") or ""))
    )
    return _OUTPUT.check_answer(text, retrieved=retrieved).allowed
