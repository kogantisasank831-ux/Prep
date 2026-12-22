"""Timed build: a model gateway. 60 minutes, no AI.

Six product teams at Quillmark call model providers directly. They all retry at
once during an incident, one team can spend everyone's budget, and slow calls
hang. Build the gateway they will call instead.

Write ``Gateway``. Use asyncio only. For the current time, use
``asyncio.get_running_loop().time()``: the checks run on a loop with a fake
clock, so an hour of waiting takes no real time.

Rules
    1. At most ``max_concurrent`` provider calls run at once. A request that is
       waiting to retry must not hold a slot.
    2. A ProviderError with retryable=True is tried again on the same provider,
       up to ``max_attempts`` attempts. Before retry n (from 0) wait at least
       ``base_delay * 2**n`` and at least the error's retry_after. Jitter is
       welcome, but never wait more than twice that.
    3. When a provider runs out of attempts, move to the next one. When all of
       them do, raise AllProvidersFailed. An error with retryable=False is
       raised at once, because every provider would reject the same request.
    4. ``deadline`` covers the whole request, including waiting for a slot. At
       the deadline raise DeadlineExceeded, even if a call is still running. If
       the next wait would reach the deadline, raise it now instead.
    5. Each tenant has a token budget. A request may cost up to ``max_tokens``.
       If that could take the tenant over budget, raise BudgetExceeded without
       calling a provider, even when many requests arrive together. A success
       costs reply.tokens. A failure or a cancelled request costs nothing.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Reply:
    text: str
    tokens: int


class ProviderError(Exception):
    def __init__(
        self, message: str, *, retryable: bool, retry_after: float = 0.0
    ) -> None:
        super().__init__(message)
        self.retryable = retryable
        self.retry_after = retry_after


class AllProvidersFailed(Exception):
    pass


class DeadlineExceeded(Exception):
    pass


class BudgetExceeded(Exception):
    pass


Provider = Callable[[str, int], Awaitable[Reply]]


class Gateway:
    def __init__(
        self,
        providers: Sequence[Provider],
        budgets: Mapping[str, int],
        *,
        max_concurrent: int = 4,
        max_attempts: int = 3,
        base_delay: float = 0.5,
        deadline: float = 30.0,
    ) -> None:
        raise NotImplementedError

    def remaining(self, tenant: str) -> int:
        """Tokens this tenant can still commit. An unknown tenant has 0."""
        raise NotImplementedError

    async def complete(self, tenant: str, prompt: str, max_tokens: int) -> Reply:
        raise NotImplementedError
