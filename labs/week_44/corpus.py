"""Load and validate the lab's documents, training pairs and questions."""

from __future__ import annotations

import tomllib
from functools import cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

HERE = Path(__file__).parent
DATA = HERE / "data"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Document(Strict):
    id: str
    kind: Literal[
        "site", "contract", "supplier", "parts", "procedure", "incident", "commercial"
    ]
    title: str
    text: str
    topic: str | None
    access: Literal["staff", "commercial"]

    @property
    def words(self) -> int:
        return len(self.text.split())


class Pair(Strict):
    query: str
    positive: str
    topic: str | None


class RetrievalCase(Strict):
    id: str
    group: Literal["taught", "untaught", "plain"]
    query: str
    relevant: str


class Question(Strict):
    id: str
    category: Literal["lookup", "multi-hop", "field-hop", "global"]
    question: str
    evidence: tuple[str, ...]
    answer: dict[str, int] | None
    why: str = ""


class VectorSettings(Strict):
    top_k: int = Field(gt=0)


class LocalSettings(Strict):
    max_hops: int = Field(gt=0)
    extra_hops: int = Field(ge=0)
    text_units: int = Field(ge=0)
    link_threshold: float = Field(ge=-1, le=1)


class GlobalSettings(Strict):
    lines_per_field: int = Field(gt=0)


class TrainingSettings(Strict):
    epochs: int = Field(ge=0)
    batch_size: int = Field(gt=1)
    learning_rate: float = Field(gt=0)
    scale: float = Field(gt=0)
    hard_negatives: int = Field(ge=0)
    seed: int


class Settings(Strict):
    vector: VectorSettings
    local: LocalSettings
    global_: GlobalSettings = Field(alias="global")
    training: TrainingSettings
    aliases: dict[str, str]


@cache
def load_settings() -> Settings:
    with (HERE / "graphrag.toml").open("rb") as handle:
        return Settings.model_validate(tomllib.load(handle))


def _lines(name: str) -> list[str]:
    return (DATA / name).read_text(encoding="utf-8").splitlines()


def load_documents(groups: frozenset[str] = frozenset({"staff"})) -> list[Document]:
    """Documents the given access groups may read. Filter here, before indexing."""
    documents = [
        Document.model_validate_json(line) for line in _lines("documents.jsonl")
    ]
    return [d for d in documents if d.access in groups]


def load_pairs() -> list[Pair]:
    return [Pair.model_validate_json(line) for line in _lines("train_pairs.jsonl")]


def load_retrieval_cases() -> list[RetrievalCase]:
    return [
        RetrievalCase.model_validate_json(line)
        for line in _lines("retrieval_test.jsonl")
    ]


def load_questions(which: str = "tuning") -> list[Question]:
    name = "questions.json" if which == "tuning" else "heldout.json"
    raw = (DATA / name).read_text(encoding="utf-8")
    return TypeAdapter(list[Question]).validate_json(raw)
