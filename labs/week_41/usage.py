"""One shape for token usage, two provider payloads, and the bill.

The trap this module exists for: Anthropic's ``input_tokens`` is only the
tokens after the last cache breakpoint, while OpenAI's ``input_tokens`` is the
whole prompt with cached and written tokens inside it.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from pydantic import BaseModel, ConfigDict, Field

from labs.week_41.config import Provider


@dataclass(frozen=True)
class Usage:
    fresh: int = 0  # billed at the normal input price
    read: int = 0  # served from the cache
    written: Mapping[str, int] = field(default_factory=dict)  # by lifetime
    output: int = 0

    @property
    def total_input(self) -> int:
        return self.fresh + self.read + sum(self.written.values())

    @property
    def read_share(self) -> float:
        return self.read / self.total_input if self.total_input else 0.0


def add(usages: Iterable[Usage]) -> Usage:
    fresh = read = output = 0
    written: dict[str, int] = {}
    for u in usages:
        fresh, read, output = fresh + u.fresh, read + u.read, output + u.output
        for ttl, tokens in u.written.items():
            written[ttl] = written.get(ttl, 0) + tokens
    return Usage(fresh, read, written, output)


def input_cost(usage: Usage, provider: Provider, *, batch: bool = False) -> float:
    dollars = usage.fresh * provider.input + usage.read * provider.cache_read
    dollars += sum(provider.write[ttl] * n for ttl, n in usage.written.items())
    return dollars / 1e6 * (provider.batch_multiplier if batch else 1.0)


def cost(usage: Usage, provider: Provider, *, batch: bool = False) -> float:
    out = usage.output * provider.output / 1e6
    out *= provider.batch_multiplier if batch else 1.0
    return input_cost(usage, provider, batch=batch) + out


# ----- provider payloads ------------------------------------------------------


class _Payload(BaseModel):
    # Providers add usage fields over time, so ignore the ones we do not bill.
    model_config = ConfigDict(extra="ignore")


class _ClaudeWrites(_Payload):
    ephemeral_5m_input_tokens: int = Field(default=0, ge=0)
    ephemeral_1h_input_tokens: int = Field(default=0, ge=0)


class _ClaudeUsage(_Payload):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cache_read_input_tokens: int | None = None
    cache_creation_input_tokens: int | None = None
    cache_creation: _ClaudeWrites | None = None


class _OpenAIWriteDetails(_Payload):
    ttl_30m_tokens: int = Field(default=0, ge=0)
    ttl_12h_tokens: int = Field(default=0, ge=0)


class _OpenAIInputDetails(_Payload):
    cached_tokens: int = Field(default=0, ge=0)
    cache_write_tokens: int = Field(default=0, ge=0)
    cache_write_tokens_details: _OpenAIWriteDetails | None = None


class _OpenAIUsage(_Payload):
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    input_tokens_details: _OpenAIInputDetails = _OpenAIInputDetails()


def _nonzero(**written: int) -> dict[str, int]:
    return {ttl.lstrip("_"): n for ttl, n in written.items() if n}


def from_claude(payload: Mapping[str, object]) -> Usage:
    u = _ClaudeUsage.model_validate(payload)
    total = u.cache_creation_input_tokens or 0
    hour = u.cache_creation.ephemeral_1h_input_tokens if u.cache_creation else 0
    if hour > total:
        raise ValueError("1-hour writes exceed all cache writes")
    return Usage(
        fresh=u.input_tokens,
        read=u.cache_read_input_tokens or 0,
        written=_nonzero(_5m=total - hour, _1h=hour),
        output=u.output_tokens,
    )


def from_openai(payload: Mapping[str, object]) -> Usage:
    u = _OpenAIUsage.model_validate(payload)
    d = u.input_tokens_details
    long = (
        d.cache_write_tokens_details.ttl_12h_tokens
        if d.cache_write_tokens_details
        else 0
    )
    fresh = u.input_tokens - d.cached_tokens - d.cache_write_tokens
    if fresh < 0 or long > d.cache_write_tokens:
        raise ValueError("cached and written tokens exceed input_tokens")
    return Usage(
        fresh=fresh,
        read=d.cached_tokens,
        written=_nonzero(_30m=d.cache_write_tokens - long, _12h=long),
        output=u.output_tokens,
    )
