"""Model solution: a gateway with limits, retries, fallback and budgets."""

from __future__ import annotations

import asyncio
import random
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
        self._providers = tuple(providers)
        self._available = dict(budgets)
        self._slots = asyncio.Semaphore(max_concurrent)
        self._max_attempts = max_attempts
        self._base_delay = base_delay
        self._deadline = deadline

    def remaining(self, tenant: str) -> int:
        """Tokens this tenant can still commit. An unknown tenant has 0."""
        return self._available.get(tenant, 0)

    async def complete(self, tenant: str, prompt: str, max_tokens: int) -> Reply:
        # No await between the check and the reservation, so requests that arrive
        # together cannot both spend the same tokens.
        if max_tokens > self.remaining(tenant):
            raise BudgetExceeded(tenant)
        self._available[tenant] -= max_tokens
        spent = 0
        try:
            reply = await self._within_deadline(prompt, max_tokens)
            spent = reply.tokens
            return reply
        finally:
            # Runs for success, failure and cancellation alike.
            self._available[tenant] += max_tokens - spent

    async def _within_deadline(self, prompt: str, max_tokens: int) -> Reply:
        deadline = asyncio.get_running_loop().time() + self._deadline
        scope = asyncio.timeout_at(deadline)
        try:
            async with scope:
                return await self._try_providers(prompt, max_tokens, deadline)
        except TimeoutError as error:
            # A provider can raise TimeoutError too. Only ours means the deadline.
            if scope.expired():
                raise DeadlineExceeded(
                    f"no reply within {self._deadline:g} s"
                ) from error
            raise

    async def _try_providers(
        self, prompt: str, max_tokens: int, deadline: float
    ) -> Reply:
        last_error: ProviderError | None = None
        for provider in self._providers:
            for attempt in range(self._max_attempts):
                try:
                    async with self._slots:
                        return await provider(prompt, max_tokens)
                except ProviderError as error:
                    if not error.retryable:
                        raise
                    last_error = error
                if attempt + 1 < self._max_attempts:
                    # The slot is free again here, so waiting blocks nobody.
                    await self._back_off(attempt, last_error.retry_after, deadline)
        raise AllProvidersFailed("every provider ran out of attempts") from last_error

    async def _back_off(
        self, attempt: int, retry_after: float, deadline: float
    ) -> None:
        shortest = max(self._base_delay * 2**attempt, retry_after)
        now = asyncio.get_running_loop().time()
        if now + shortest >= deadline:
            raise DeadlineExceeded("the next retry would start after the deadline")
        # Spread retries out so that clients do not all come back together.
        await asyncio.sleep(shortest * random.uniform(1.0, 1.5))
