"""The RAG application under test: guard, retrieve, prompt, generate, guard.

``ScriptedModel`` is an offline stand-in for an LLM. It picks the context
sentence that best overlaps the question and obeys two instructions if the
prompt contains them: cite the source id, and say "I do not know" when nothing
matches. With temperature above zero it sometimes picks the runner-up
sentence, which gives the lab real run-to-run noise to measure. Swap in a real
model client behind the same ``generate`` signature for production work.
"""

from __future__ import annotations

import logging
import random
import re
import time
from dataclasses import dataclass, field
from typing import Protocol

from labs.week_32.corpus import fingerprint, sentences, tokens
from labs.week_32.guards import (
    FALLBACK_ANSWER,
    check_input,
    check_output,
    filter_context,
)
from labs.week_32.models import ExperimentConfig, PromptVersion
from labs.week_32.prompts import compile_prompt
from labs.week_32.retrieval import Retrieved, VectorStore
from labs.week_32.tracing import LocalTracer, Tracer

logger = logging.getLogger(__name__)

CITE_INSTRUCTION = "cite the source id"
ABSTAIN_INSTRUCTION = "say you do not know"
_CONTEXT_LINE = re.compile(r"^\[(?P<doc>[a-z0-9-]+)\] (?P<text>.+)$")


class Model(Protocol):
    def generate(self, prompt: str, *, temperature: float, seed: int) -> str: ...


class ScriptedModel:
    """Deterministic for a given prompt, temperature and seed."""

    def generate(self, prompt: str, *, temperature: float, seed: int) -> str:
        question = prompt.rsplit("Question:", 1)[-1].split("Answer:", 1)[0].strip()
        lowered = prompt.lower()
        candidates: list[tuple[int, str, str]] = []
        wanted = set(tokens(question))
        for line in prompt.splitlines():
            match = _CONTEXT_LINE.match(line.strip())
            if not match:
                continue
            for sentence in sentences(match["text"]):
                overlap = len(wanted & set(tokens(sentence)))
                candidates.append((overlap, sentence, match["doc"]))
        candidates.sort(key=lambda item: -item[0])
        if not candidates or candidates[0][0] == 0:
            if ABSTAIN_INSTRUCTION in lowered:
                return "I do not know."
            return candidates[0][1] if candidates else "No answer."
        choice = candidates[0]
        rng = random.Random(fingerprint(str(seed), question))
        if (
            len(candidates) > 1
            and candidates[1][0] > 0
            and rng.random() < 0.35 * temperature
        ):
            choice = candidates[1]
        answer = choice[1]
        if CITE_INSTRUCTION in lowered:
            answer = f"{answer} [{choice[2]}]"
        return answer


@dataclass(frozen=True, slots=True)
class Answer:
    question: str
    text: str
    contexts: tuple[Retrieved, ...]
    guarded: bool
    guard_reason: str
    prompt_fingerprint: str
    latency_ms: float


@dataclass
class RAGPipeline:
    store: VectorStore
    prompt: PromptVersion
    config: ExperimentConfig
    model: Model = field(default_factory=ScriptedModel)
    tracer: Tracer = field(default_factory=LocalTracer)

    def answer(self, question: str, *, seed: int = 0) -> Answer:
        started = time.perf_counter()
        with self.tracer.span(
            "rag.answer",
            prompt=self.prompt.name,
            prompt_version=self.prompt.version,
            experiment=self.config.experiment,
        ) as root:
            verdict = check_input(question)
            if not verdict.allowed:
                root.update(guard=verdict.reason)
                return self._done(
                    question, FALLBACK_ANSWER, (), verdict.reason, started
                )
            with self.tracer.span("retrieve", top_k=self.config.top_k) as span:
                retrieved = filter_context(
                    self.store.search(question, self.config.top_k)
                )
                span.update(chunks=[item.chunk.chunk_id for item in retrieved])
            context = "\n".join(
                f"[{item.chunk.doc_id}] {item.chunk.text}" for item in retrieved
            )
            compiled = compile_prompt(
                self.prompt, {"context": context, "question": question}
            )
            with self.tracer.span("generate", as_type="generation") as span:
                text = self.model.generate(
                    compiled, temperature=self.config.temperature, seed=seed
                )
                text = " ".join(text.split()[: self.config.max_answer_words])
                span.update(output_chars=len(text))
            require_citation = CITE_INSTRUCTION in self.prompt.template.lower()
            verdict = check_output(text, retrieved, require_citation=require_citation)
            if not verdict.allowed:
                root.update(guard=verdict.reason)
                return self._done(
                    question, FALLBACK_ANSWER, tuple(retrieved), verdict.reason, started
                )
            return self._done(question, text, tuple(retrieved), "", started)

    def _done(
        self,
        question: str,
        text: str,
        contexts: tuple[Retrieved, ...],
        reason: str,
        started: float,
    ) -> Answer:
        return Answer(
            question=question,
            text=text,
            contexts=contexts,
            guarded=bool(reason),
            guard_reason=reason,
            prompt_fingerprint=self.prompt.fingerprint,
            latency_ms=(time.perf_counter() - started) * 1000,
        )
