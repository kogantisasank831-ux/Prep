"""Tool execution with a virtual clock, deadline-aware retries and safe write rules."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from labs.week_34.models import RETRYABLE, ErrorKind, ToolCall, ToolOutcome
from labs.week_34.tools import TOOLS, Backend, ToolFailure, validate_call


class VirtualClock:
    """Milliseconds that only move when the code says so. No sleeping in tests."""

    def __init__(self, start_ms: int = 0) -> None:
        self.now_ms = start_ms
        self.waits: list[int] = []

    def advance(self, ms: int) -> None:
        if ms < 0:
            raise ValueError("time cannot go backwards")
        self.now_ms += ms

    def sleep(self, ms: int) -> None:
        self.waits.append(ms)
        self.advance(ms)


@dataclass(frozen=True)
class RetryPolicy:
    """Capped exponential backoff with full jitter, bounded by attempts and deadline."""

    max_attempts: int = 4
    base_ms: int = 200
    cap_ms: int = 4_000
    timeout_ms: int = 2_000

    def backoff_ms(self, retry_no: int, rng: random.Random) -> int:
        """Full jitter: a uniform wait between 0 and the capped exponential."""
        ceiling = min(self.cap_ms, self.base_ms * 2**retry_no)
        return int(rng.uniform(0, ceiling))


@dataclass
class ToolExecutor:
    """Validate, then run a call with retries. Writes retry only with a key."""

    backend: Backend
    clock: VirtualClock
    policy: RetryPolicy = field(default_factory=RetryPolicy)
    seed: str = "0"
    rekey: bool = False
    """Bug switch: send a fresh key on every attempt, as a naive client would."""

    def execute(
        self,
        call: ToolCall,
        idempotency_key: str | None,
        deadline_ms: int,
        jitter_seed: str = "",
    ) -> ToolOutcome:
        errors = validate_call(call.tool, call.args)
        if errors:
            kind: ErrorKind = (
                "unknown_tool" if call.tool not in TOOLS else "invalid_arguments"
            )
            return ToolOutcome(ok=False, error=kind, detail="; ".join(errors))
        spec = TOOLS[call.tool]
        rng = random.Random(f"{self.seed}:{call.tool}:{jitter_seed}")
        started = self.clock.now_ms
        attempts = 0
        last: ToolFailure | None = None
        while attempts < self.policy.max_attempts:
            attempts += 1
            try:
                key = idempotency_key
                if self.rekey and key is not None:
                    key = f"{key}#a{attempts}"
                result, dedup = self.backend.call(call.tool, dict(call.args), key)
            except ToolFailure as failure:
                last = failure
                cost = self.policy.timeout_ms if failure.kind == "timeout" else 50
                self.clock.advance(cost)
                if failure.kind not in RETRYABLE:
                    break
                if spec.side_effect == "write" and idempotency_key is None:
                    return self._failed(
                        "retry_not_allowed",
                        f"{failure.kind} on a write without an idempotency key",
                        attempts,
                        started,
                    )
                if attempts >= self.policy.max_attempts:
                    break
                wait = max(
                    self.policy.backoff_ms(attempts - 1, rng), failure.retry_after_ms
                )
                if self.clock.now_ms + wait + spec.latency_ms > deadline_ms:
                    return self._failed(
                        "deadline_exceeded",
                        f"no time left to retry after {failure.kind}",
                        attempts,
                        started,
                    )
                self.clock.sleep(wait)
                continue
            self.clock.advance(spec.latency_ms)
            return ToolOutcome(
                ok=True,
                result=result,
                attempts=attempts,
                deduplicated=dedup,
                latency_ms=self.clock.now_ms - started,
            )
        assert last is not None
        return self._failed(last.kind, last.detail, attempts, started)

    def _failed(
        self, kind: str, detail: str, attempts: int, started: int
    ) -> ToolOutcome:
        return ToolOutcome.model_validate(
            {
                "ok": False,
                "error": kind,
                "detail": detail,
                "attempts": attempts,
                "latency_ms": self.clock.now_ms - started,
            }
        )
