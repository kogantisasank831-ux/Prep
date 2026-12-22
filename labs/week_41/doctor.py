"""Find out why a request missed the prompt cache.

Give it two consecutive requests. In a healthy conversation the earlier
prompt reappears, unchanged, at the start of the later one.
"""

from __future__ import annotations

from dataclasses import dataclass

from labs.week_41.config import Provider
from labs.week_41.prompt import Block, Request, positions


@dataclass(frozen=True)
class Finding:
    cause: str
    where: str
    detail: str
    reusable_tokens: int  # identical prefix before the first difference


def _same(a: Block, b: Block) -> bool:
    return a.kind == b.kind and a.text == b.text


def diagnose(previous: Request, current: Request, provider: Provider) -> Finding:
    if previous.scope != current.scope:
        return Finding("scope", current.scope, "another workspace or organisation", 0)
    if previous.model != current.model:
        return Finding("model", current.model, "caches belong to one model", 0)

    same = 0
    for a, b in zip(previous.blocks, current.blocks, strict=False):
        if not _same(a, b):
            break
        same += 1
    reusable = sum(b.tokens for b in current.blocks[:same])

    marks = [i for i, b in enumerate(previous.blocks) if b.ttl is not None]
    if not marks:
        return Finding(
            "no breakpoint", "-", "the earlier request wrote nothing", reusable
        )
    usable = [i for i in marks if i < same]
    if usable:
        written = sum(b.tokens for b in previous.blocks[: usable[-1] + 1])
        if written < provider.min_cacheable_tokens:
            return Finding(
                "too short",
                previous.blocks[usable[-1]].label,
                f"{written} tokens, minimum {provider.min_cacheable_tokens}",
                reusable,
            )
    if same < len(previous.blocks):
        old = previous.blocks[same]
        new = current.blocks[same] if same < len(current.blocks) else None
        if any(_same(old, b) for b in current.blocks[same + 1 :]):
            cause = "inserted or reordered"
        elif new is not None and new.label == old.label:
            cause = "edited in place"
        else:
            cause = "removed"
        now = new.label if new else "end of prompt"
        return Finding(cause, old.label, f"position now holds: {now}", reusable)

    places = positions(current.blocks)
    marked = [i for i, b in enumerate(current.blocks) if b.ttl is not None]
    if not marked:
        return Finding("no breakpoint", "-", "this request never looked", reusable)
    entry = places[usable[-1]]
    if not any(0 <= places[m] - entry < provider.lookback_positions for m in marked):
        gap = places[marked[-1]] - entry
        return Finding(
            "past the lookback",
            current.blocks[marked[-1]].label,
            f"{gap} positions since the last entry, window {provider.lookback_positions}",
            reusable,
        )
    return Finding("none", "-", "prefix intact: check timing and expiry", reusable)
