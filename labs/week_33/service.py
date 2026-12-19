"""A small OpenAI-compatible gateway service with streaming.

It wires the same exact cache, semantic cache, router and token budget used
by the simulator into a real HTTP path, so you can watch time to first
token, cache headers, 429s and ``finish_reason`` with any OpenAI-style
client or the lab's load tester. The "models" are scripted so the service
runs without a GPU or API key; ``TOKEN_DELAY_S`` sets how fast they type.

    uvicorn labs.week_33.service:app --port 8033

Point a real backend at the same contract by replacing ``ScriptedBackend``
with a client for vLLM or a provider; the gateway logic does not change.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from labs.week_33.cache import (
    CachedAnswer,
    ExactCache,
    HashingEmbedder,
    Scope,
    SemanticCache,
)
from labs.week_33.models import RouterConfig
from labs.week_33.router import route
from labs.week_33.simulate import KB_VERSION, PROMPT_VERSION, TokenBucket

LOGGER = logging.getLogger(__name__)


class Message(BaseModel):
    model_config = ConfigDict(extra="ignore")

    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=8_000)


class ChatRequest(BaseModel):
    """The subset of the OpenAI chat-completions body this gateway accepts."""

    model_config = ConfigDict(extra="ignore")

    model: str = "auto"
    messages: list[Message] = Field(min_length=1, max_length=50)
    max_tokens: int = Field(default=256, ge=1, le=8_192)
    stream: bool = False
    user: str = Field(default="anonymous", min_length=1, max_length=64)


@dataclass
class ScriptedBackend:
    """Deterministic stand-in for a model server: yields word tokens with a delay."""

    token_delay_s: float = 0.0

    def tokens(self, model: str, question: str, budget: int) -> list[str]:
        length = self.natural_length(model)
        words = f"[{model}] Policy answer for: {question}".split()
        filler = [f"detail{index}" for index in range(max(0, length - len(words)))]
        return (words + filler)[:budget]

    def natural_length(self, model: str) -> int:
        return 60 if model == "cheap" else 120


@dataclass
class GatewayState:
    backend: ScriptedBackend
    router: RouterConfig = field(
        default_factory=lambda: RouterConfig(enabled=True, strong_above=0.5)
    )
    max_output_tokens: int = 900
    tenant_tokens_per_minute: int = 20_000
    exact: ExactCache = field(default_factory=lambda: ExactCache(600_000, 1_000))
    semantic: SemanticCache = field(
        default_factory=lambda: SemanticCache(HashingEmbedder(), 0.12, 600_000, 1_000)
    )
    buckets: dict[str, TokenBucket] = field(default_factory=dict)
    counters: dict[str, int] = field(default_factory=dict)

    def count(self, name: str) -> None:
        self.counters[name] = self.counters.get(name, 0) + 1

    def bucket(self, tenant: str, now_ms: float) -> TokenBucket:
        if tenant not in self.buckets:
            per_minute = float(self.tenant_tokens_per_minute)
            self.buckets[tenant] = TokenBucket(
                per_minute, per_minute / 60_000, per_minute, now_ms
            )
        return self.buckets[tenant]


def _now_ms() -> float:
    return time.monotonic() * 1_000


def _chunk(request_id: str, model: str, delta: str, finish: str | None) -> str:
    body = {
        "id": request_id,
        "object": "chat.completion.chunk",
        "model": model,
        "choices": [{"index": 0, "delta": {"content": delta}, "finish_reason": finish}],
    }
    return f"data: {json.dumps(body)}\n\n"


def create_app(token_delay_s: float | None = None) -> FastAPI:
    delay = (
        token_delay_s
        if token_delay_s is not None
        else float(os.environ.get("TOKEN_DELAY_S", "0.02"))
    )
    state = GatewayState(backend=ScriptedBackend(delay))
    app = FastAPI(title="Week 33 serving gateway")
    app.state.gateway = state

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/stats")
    def stats() -> dict[str, int]:
        return dict(sorted(state.counters.items()))

    @app.post("/v1/chat/completions", response_model=None)
    async def chat(
        body: ChatRequest, request: Request
    ) -> JSONResponse | StreamingResponse:
        question = body.messages[-1].content
        scope = Scope(body.user, KB_VERSION, PROMPT_VERSION)
        now = _now_ms()
        request_id = f"w33-{int(now * 1000)}"
        cap = min(body.max_tokens, state.max_output_tokens)
        layer = "miss"
        cached = state.exact.get(scope, question, now)
        if cached is not None:
            layer = "exact"
        else:
            hit = state.semantic.lookup(scope, question, now)
            if hit is not None:
                cached, layer = hit.answer, "semantic"
        state.count(f"cache_{layer}")
        if cached is not None:
            model = "cache"
            # Replay the stored answer: same model and question that produced it.
            tokens = state.backend.tokens(
                cached.intent, cached.prompt, cached.output_tokens
            )
        else:
            if body.model in ("cheap", "strong"):
                model = body.model
            else:
                model = route(question, state.router).model
            estimate = len(question.split()) + cap
            if not state.bucket(body.user, now).take(estimate, now):
                state.count("rejected_tenant_budget")
                return JSONResponse(
                    {
                        "error": {
                            "type": "rate_limit",
                            "message": "tenant token budget exceeded",
                        }
                    },
                    status_code=429,
                    headers={"retry-after": "10"},
                )
            tokens = state.backend.tokens(model, question, cap)
        natural = state.backend.natural_length(model) if cached is None else len(tokens)
        finish = "length" if cached is None and natural > cap else "stop"
        headers = {"x-cache": layer, "x-routed-model": model}
        state.count(f"model_{model}")

        def remember() -> None:
            # Fill both caches only once a complete answer exists.
            # Truncated or cancelled answers are never cached.
            if cached is None and finish == "stop":
                answer = CachedAnswer(question, model, True, len(tokens), _now_ms())
                state.exact.put(scope, question, answer)
                state.semantic.put(scope, question, answer)

        if not body.stream:
            if cached is None:
                await asyncio.sleep(delay * len(tokens))
            remember()
            return JSONResponse(
                {
                    "id": request_id,
                    "object": "chat.completion",
                    "model": model,
                    "choices": [
                        {
                            "index": 0,
                            "message": {
                                "role": "assistant",
                                "content": " ".join(tokens),
                            },
                            "finish_reason": finish,
                        }
                    ],
                    "usage": {"completion_tokens": len(tokens)},
                },
                headers=headers,
            )

        async def events() -> AsyncIterator[str]:
            sent = 0
            for token in tokens:
                if await request.is_disconnected():
                    # Stop generating for a client that left: those tokens cost money.
                    state.count("cancelled")
                    LOGGER.info("client disconnected after %d tokens", sent)
                    return
                if cached is None and delay:
                    await asyncio.sleep(delay)
                yield _chunk(request_id, model, token + " ", None)
                sent += 1
            yield _chunk(request_id, model, "", finish)
            remember()
            usage = {"usage": {"completion_tokens": sent}, "choices": []}
            yield f"data: {json.dumps(usage)}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(
            events(), media_type="text/event-stream", headers=headers
        )

    return app


app = create_app()
