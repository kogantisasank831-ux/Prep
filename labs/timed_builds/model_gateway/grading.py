"""Checks for the model gateway build, run on an event loop with a fake clock."""

from __future__ import annotations

import asyncio
import selectors
from collections.abc import Coroutine
from types import ModuleType
from typing import Any

from labs.timed_builds.checks import Check, expect


class JumpingSelector(selectors.SelectSelector):
    """Instead of sleeping until the next timer, move the clock to it."""

    now = 0.0

    def select(
        self, timeout: float | None = None
    ) -> list[tuple[selectors.SelectorKey, int]]:
        ready = super().select(0)
        if ready:
            return ready
        if timeout is None:
            raise AssertionError(
                "every task is waiting for something that never happens"
            )
        self.now += max(0.0, timeout)
        return []


class FakeClockLoop(asyncio.SelectorEventLoop):
    def __init__(self) -> None:
        self._jumping = JumpingSelector()
        super().__init__(self._jumping)

    def time(self) -> float:
        return self._jumping.now


def play(scenario: Coroutine[Any, Any, None]) -> None:
    with asyncio.Runner(loop_factory=FakeClockLoop) as runner:
        runner.run(scenario)


def now() -> float:
    return asyncio.get_running_loop().time()


class FakeProvider:
    """Fails with the queued errors, then replies. Records when it was called."""

    def __init__(
        self, build: ModuleType, *errors: Exception, seconds: float = 1.0
    ) -> None:
        self.build = build
        self.errors = list(errors)
        self.seconds = seconds
        self.started: list[float] = []
        self.running = 0
        self.peak = 0

    async def __call__(self, prompt: str, max_tokens: int) -> Any:
        self.started.append(now())
        self.running += 1
        self.peak = max(self.peak, self.running)
        try:
            if self.errors:
                raise self.errors.pop(0)
            await asyncio.sleep(self.seconds)
            return self.build.Reply(f"echo {prompt}", 10)
        finally:
            self.running -= 1


async def raises(kind: type[BaseException], request: Coroutine[Any, Any, Any]) -> None:
    try:
        await request
    except kind:
        return
    raise AssertionError(f"expected {kind.__name__}")


def one_request(build: ModuleType) -> None:
    async def scenario() -> None:
        gateway = build.Gateway([FakeProvider(build)], {"maps": 100})
        reply = await gateway.complete("maps", "hello", 40)
        expect(reply.text == "echo hello", "return the provider's reply")
        expect(
            gateway.remaining("maps") == 90,
            "a success costs reply.tokens, not max_tokens",
        )

    play(scenario())


def concurrency_limit(build: ModuleType) -> None:
    async def scenario() -> None:
        provider = FakeProvider(build)
        gateway = build.Gateway([provider], {"maps": 1000}, max_concurrent=3)
        await asyncio.gather(*(gateway.complete("maps", str(n), 10) for n in range(9)))
        expect(provider.peak == 3, f"limit 3, but {provider.peak} calls ran together")
        expect(
            abs(now() - 3.0) < 0.01, "nine 1 s calls, three at a time, should take 3 s"
        )

    play(scenario())


def retries_back_off(build: ModuleType) -> None:
    async def scenario() -> None:
        errors = (
            build.ProviderError("busy", retryable=True),
            build.ProviderError("busy", retryable=True, retry_after=5.0),
        )
        provider = FakeProvider(build, *errors)
        gateway = build.Gateway([provider], {"maps": 100}, base_delay=0.5)
        await gateway.complete("maps", "hello", 10)
        expect(
            len(provider.started) == 3, "two failures then a success is three attempts"
        )
        first, second, third = provider.started
        expect(0.5 <= second - first <= 1.0, f"the first wait was {second - first:g} s")
        expect(
            5.0 <= third - second <= 10.0,
            "wait at least retry_after before trying again",
        )

    play(scenario())


def falls_back(build: ModuleType) -> None:
    def busy(count: int) -> list[Exception]:
        return [build.ProviderError("busy", retryable=True) for _ in range(count)]

    async def scenario() -> None:
        first, second = FakeProvider(build, *busy(9)), FakeProvider(build)
        gateway = build.Gateway([first, second], {"maps": 100}, max_attempts=2)
        await gateway.complete("maps", "hello", 10)
        expect(
            len(first.started) == 2 and len(second.started) == 1,
            "two attempts, then move on",
        )
        failing = [FakeProvider(build, *busy(9)), FakeProvider(build, *busy(9))]
        gateway = build.Gateway(failing, {"maps": 100}, max_attempts=2)
        await raises(build.AllProvidersFailed, gateway.complete("maps", "hello", 10))
        expect(gateway.remaining("maps") == 100, "a failed request costs nothing")

    play(scenario())


def bad_request_stops(build: ModuleType) -> None:
    async def scenario() -> None:
        first = FakeProvider(
            build, build.ProviderError("prompt too long", retryable=False)
        )
        second = FakeProvider(build)
        gateway = build.Gateway([first, second], {"maps": 100})
        await raises(build.ProviderError, gateway.complete("maps", "hello", 10))
        expect(len(first.started) == 1, "a bad request must not be retried")
        expect(not second.started, "a bad request must not go to the next provider")

    play(scenario())


def waiting_frees_the_slot(build: ModuleType) -> None:
    async def scenario() -> None:
        provider = FakeProvider(
            build, build.ProviderError("busy", retryable=True, retry_after=10.0)
        )
        gateway = build.Gateway([provider], {"maps": 100}, max_concurrent=1)
        slow = asyncio.create_task(gateway.complete("maps", "slow", 10))
        await asyncio.sleep(0.1)
        await gateway.complete("maps", "quick", 10)
        expect(now() < 2.0, f"a retry held the only slot until {now():g} s")
        await slow

    play(scenario())


def deadline_holds(build: ModuleType) -> None:
    async def scenario() -> None:
        hanging = FakeProvider(build, seconds=3600.0)
        gateway = build.Gateway(
            [hanging], {"maps": 100}, deadline=5.0, max_concurrent=1
        )
        requests = [gateway.complete("maps", str(n), 10) for n in range(2)]
        await asyncio.gather(
            *(raises(build.DeadlineExceeded, item) for item in requests)
        )
        expect(
            abs(now() - 5.0) < 0.01, f"the deadline was 5 s, but this took {now():g} s"
        )
        expect(hanging.running == 0, "a call was left running after the deadline")
        expect(
            gateway.remaining("maps") == 100,
            "a request past its deadline costs nothing",
        )

    play(scenario())

    async def early() -> None:
        busy = FakeProvider(
            build, build.ProviderError("busy", retryable=True, retry_after=60.0)
        )
        gateway = build.Gateway([busy], {"maps": 100}, deadline=5.0)
        await raises(build.DeadlineExceeded, gateway.complete("maps", "hello", 10))
        expect(now() < 0.01, "a 60 s wait cannot fit in 5 s, so fail at once")

    play(early())


def budget_holds_together(build: ModuleType) -> None:
    async def scenario() -> None:
        provider = FakeProvider(build)
        gateway = build.Gateway([provider], {"maps": 100, "ads": 50})
        requests = [gateway.complete("maps", str(n), 40) for n in range(5)]
        results = await asyncio.gather(*requests, return_exceptions=True)
        refused = [item for item in results if isinstance(item, build.BudgetExceeded)]
        expect(
            len(refused) == 3,
            f"only two 40-token requests fit in 100, {5 - len(refused)} ran",
        )
        expect(
            len(provider.started) == 2, "a refused request must not reach a provider"
        )
        expect(gateway.remaining("maps") == 80, "settle each success to its real cost")
        expect(
            gateway.remaining("ads") == 50, "one tenant spent another tenant's budget"
        )
        await raises(build.BudgetExceeded, gateway.complete("unknown", "hello", 1))

    play(scenario())


def cancelling_cleans_up(build: ModuleType) -> None:
    async def scenario() -> None:
        provider = FakeProvider(build, seconds=20.0)
        gateway = build.Gateway([provider], {"maps": 100}, max_concurrent=1)
        task = asyncio.create_task(gateway.complete("maps", "hello", 60))
        await asyncio.sleep(1.0)
        task.cancel()
        await raises(asyncio.CancelledError, asyncio.wait_for(task, None))
        expect(gateway.remaining("maps") == 100, "a cancelled request kept its tokens")
        await gateway.complete("maps", "again", 60)
        expect(now() < 21.5, "a cancelled request kept its slot")

    play(scenario())


CHECKS = (
    Check(
        "one_request",
        6,
        True,
        one_request,
        "one request works and costs its real tokens",
    ),
    Check(
        "concurrency_limit",
        10,
        True,
        concurrency_limit,
        "the limit is reached, never passed",
    ),
    Check(
        "retries_back_off",
        9,
        True,
        retries_back_off,
        "retries wait for backoff or retry_after",
    ),
    Check(
        "falls_back",
        7,
        False,
        falls_back,
        "the next provider takes over, then a clear error",
    ),
    Check("bad_request", 6, False, bad_request_stops, "a bad request fails at once"),
    Check(
        "free_slot",
        8,
        False,
        waiting_frees_the_slot,
        "waiting to retry does not hold a slot",
    ),
    Check(
        "deadline",
        9,
        False,
        deadline_holds,
        "the deadline covers queueing, calls and waits",
    ),
    Check(
        "budget",
        9,
        False,
        budget_holds_together,
        "requests together cannot pass the budget",
    ),
    Check(
        "cancelling",
        6,
        False,
        cancelling_cleans_up,
        "cancelling gives back slot and tokens",
    ),
)
