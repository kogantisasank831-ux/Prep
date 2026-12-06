"""A thin FastAPI service around the Week 32 RAG pipeline.

Routes stay thin: validation at the boundary, domain work in ``RAGPipeline``.
``/metrics`` exposes application metrics for Prometheus to scrape; Node
Exporter (in ``deploy/compose.yml``) adds the host metrics alongside them.

Run locally:  uvicorn labs.week_32.service:app --port 8032
"""

from __future__ import annotations

import logging
import os
import uuid

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field

from labs.week_32.config import load_experiments
from labs.week_32.lifecycle import build_pipeline
from labs.week_32.metrics import MetricsRegistry
from labs.week_32.prompts import seeded_registry
from labs.week_32.rag import RAGPipeline

logger = logging.getLogger(__name__)


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    question: str = Field(min_length=1, max_length=500)


class AskResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: str
    answer: str
    sources: list[str]
    guarded: bool
    prompt_version: int


def default_pipeline() -> RAGPipeline:
    experiment = os.environ.get("W32_EXPERIMENT", "champion")
    config = load_experiments()[experiment]
    return build_pipeline(config, seeded_registry())


def create_app(
    pipeline: RAGPipeline | None = None, registry: MetricsRegistry | None = None
) -> FastAPI:
    rag = pipeline or default_pipeline()
    metrics = registry or MetricsRegistry()
    app = FastAPI(title="Week 32 LLMOps RAG service", version="1.0.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "prompt_fingerprint": rag.prompt.fingerprint[:12]}

    @app.post("/v1/ask", response_model=AskResponse)
    def ask(request: AskRequest) -> AskResponse:
        result = rag.answer(request.question)
        outcome = result.guard_reason or "answered"
        metrics.inc("rag_requests_total", {"outcome": outcome})
        metrics.observe("rag_request_latency_ms", result.latency_ms)
        return AskResponse(
            request_id=uuid.uuid4().hex,
            answer=result.text,
            sources=sorted({item.chunk.doc_id for item in result.contexts}),
            guarded=result.guarded,
            prompt_version=rag.prompt.version,
        )

    @app.get("/metrics", response_class=PlainTextResponse)
    def prometheus_metrics() -> str:
        return metrics.render()

    return app


app = create_app()
