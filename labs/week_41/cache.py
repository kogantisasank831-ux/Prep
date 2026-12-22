"""A provider-side prompt cache, simulated from the documented rules.

Modelled: exact-prefix matching, writes only at breakpoints, a minimum
length, a limited lookback, lifetimes that a read refreshes, entries that
become readable only once the writer's first token arrives, and scopes.
Not modelled: routing to machines, eviction under load, model quality.
"""

from __future__ import annotations

from dataclasses import dataclass

from labs.week_41.config import Provider
from labs.week_41.prompt import Request, positions, prefix_keys
from labs.week_41.usage import Usage


@dataclass
class _Entry:
    ready_at: float  # seconds
    expires_at: float
    ttl: str


class PromptCache:
    def __init__(self, provider: Provider, first_token_seconds: float = 1.5) -> None:
        self.provider = provider
        self.first_token_seconds = first_token_seconds
        self._entries: dict[str, _Entry] = {}

    def _seconds(self, ttl: str) -> float:
        return self.provider.lifetime_minutes[ttl] * 60.0

    def _live(self, key: str, now: float) -> _Entry | None:
        entry = self._entries.get(key)
        if entry is None or not entry.ready_at <= now < entry.expires_at:
            return None
        return entry

    def _validate(self, request: Request, marks: list[int]) -> None:
        if len(marks) > self.provider.max_breakpoints:
            raise ValueError(f"at most {self.provider.max_breakpoints} breakpoints")
        lifetimes = []
        for i in marks:
            ttl = request.blocks[i].ttl
            if ttl not in self.provider.lifetime_minutes:
                raise ValueError(f"unknown lifetime {ttl!r}")
            lifetimes.append(self.provider.lifetime_minutes[ttl])
        if lifetimes != sorted(lifetimes, reverse=True):
            raise ValueError("longer lifetimes must come before shorter ones")

    def _longest_hit(
        self, keys: list[str], places: list[int], marks: list[int], now: float
    ) -> int | None:
        for i in reversed(marks):
            for j in range(i, -1, -1):
                if places[i] - places[j] >= self.provider.lookback_positions:
                    break
                if self._live(keys[j], now):
                    return j
        return None

    def send(self, request: Request, now: float, output: int = 0) -> Usage:
        """Account for one request that starts at ``now`` (seconds)."""
        blocks = request.blocks
        marks = [i for i, b in enumerate(blocks) if b.ttl is not None]
        self._validate(request, marks)
        keys, places = prefix_keys(request), positions(blocks)
        through, total = [], 0
        for block in blocks:
            total += block.tokens
            through.append(total)

        hit = self._longest_hit(keys, places, marks, now)
        for i in {*marks, *([hit] if hit is not None else [])}:
            entry = self._live(keys[i], now)
            if entry:  # free of charge
                full = entry.ttl in self.provider.refreshed_by_reads
                kept = entry.ttl if full else self.provider.short_ttl
                entry.expires_at = max(entry.expires_at, now + self._seconds(kept))

        read = done = through[hit] if hit is not None else 0
        written: dict[str, int] = {}
        for i in marks:
            ttl = blocks[i].ttl
            assert ttl is not None
            if through[i] <= done or through[i] < self.provider.min_cacheable_tokens:
                continue  # already cached, or too short: no error, no entry
            written[ttl] = written.get(ttl, 0) + through[i] - done
            done = through[i]
            ready = now + self.first_token_seconds
            pending = self._entries.get(keys[i])
            if pending and now < pending.expires_at:
                ready = min(ready, pending.ready_at)
            self._entries[keys[i]] = _Entry(ready, now + self._seconds(ttl), ttl)
        return Usage(total - done, read, written, output)
