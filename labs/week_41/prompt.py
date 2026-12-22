"""Prompts as ordered blocks, because a prompt cache matches an exact prefix."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace
from typing import Literal

Kind = Literal["tools", "system", "user", "assistant", "tool_use", "tool_result"]


@dataclass(frozen=True)
class Block:
    kind: Kind
    label: str  # for humans and for the miss finder; never part of the key
    text: str
    tokens: int  # stated, not counted: the lab has no tokenizer
    ttl: str | None = None  # a cache breakpoint after this block


@dataclass(frozen=True)
class Request:
    model: str
    blocks: tuple[Block, ...]
    scope: str = "workspace-a"  # caches are never shared across scopes

    @property
    def tokens(self) -> int:
        return sum(b.tokens for b in self.blocks)


def mark(block: Block, ttl: str) -> Block:
    return replace(block, ttl=ttl)


def prefix_keys(request: Request) -> list[str]:
    """keys[i] identifies everything up to and including block i.

    Breakpoints are left out of the hash: moving a marker does not change the
    prompt.
    """
    digest = hashlib.sha256(f"{request.scope}\x1f{request.model}".encode())
    keys = []
    for block in request.blocks:
        digest.update(f"\x1e{block.kind}\x1f{block.text}".encode())
        keys.append(digest.hexdigest())
    return keys


def positions(blocks: tuple[Block, ...]) -> list[int]:
    """Lookback position of each block. A run of tool calls, or of tool
    results, counts once, as Anthropic documents."""
    out: list[int] = []
    for i, block in enumerate(blocks):
        joins_run = (
            i > 0
            and block.kind in ("tool_use", "tool_result")
            and blocks[i - 1].kind == block.kind
        )
        out.append(out[-1] if joins_run else (out[-1] + 1 if out else 0))
    return out
