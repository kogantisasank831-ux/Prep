"""Score what each pipeline puts in front of the generator."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass, replace
from functools import cache

from labs.week_44.corpus import (
    Question,
    RetrievalCase,
    load_documents,
    load_pairs,
    load_questions,
    load_retrieval_cases,
    load_settings,
)
from labs.week_44.embedding import (
    DIMENSIONS,
    NESTED,
    EmbeddingModel,
    Example,
    Ranker,
    Retrieval,
    VectorIndex,
    base_model,
    bm25_ranker,
    evaluate_ranker,
    mine_hard_negatives,
    model_ranker,
    train,
)
from labs.week_44.search import PIPELINES, Context, KnowledgeBase, Pipeline

SEEDS = (44, 45, 46, 47, 48)
GROUPS = ("taught", "untaught", "plain")
CATEGORIES = ("lookup", "multi-hop", "field-hop", "global")

# What a team could write instead of training: slang to plain words.
GLOSSARY = {
    "weep": "hydraulic oil leak",
    "howl": "gearbox noise",
    "grumbl": "main shaft vibration",
    "flatlin": "blades stuck in feather",
    "dither": "yaw oscillation",
    "snowcone": "blade icing",
    "stung": "lightning damage",
    "sleeper": "lost communications",
}


@cache
def tuned_model(
    *, hard: bool = True, nested: bool = False, seed: int = SEEDS[0]
) -> EmbeddingModel:
    """Train once per setting; later calls reuse the result."""
    documents, pairs = load_documents(), load_pairs()
    settings = load_settings().training.model_copy(update={"seed": seed})
    base = base_model(documents)
    count = settings.hard_negatives if hard else 0
    examples = (
        mine_hard_negatives(base, pairs, documents, count)
        if count
        else [Example(p.query, p.positive) for p in pairs]
    )
    model, _ = train(base, examples, documents, settings, nested=nested)
    return model


def score(question: Question, context: Context) -> bool:
    """Is everything the answer needs in the context?

    This judges retrieval, not writing: a generator can still get it wrong.
    """
    if question.answer is not None:
        got = context.totals or {}
        wanted = question.answer
        return dict(list(got.items())[: len(wanted)]) == wanted
    return all(fact in context.text for fact in question.evidence)


@dataclass(frozen=True)
class Result:
    complete: dict[str, bool]
    by_category: dict[str, tuple[int, int]]
    mean_words: int

    @property
    def total(self) -> int:
        return sum(self.complete.values())


def evaluate(kb: KnowledgeBase, pipeline: Pipeline, which: str = "tuning") -> Result:
    complete, words = {}, []
    right: Counter[str] = Counter()
    asked: Counter[str] = Counter()
    for question in load_questions(which):
        context = kb.answer(question.question, pipeline)
        good = score(question, context)
        complete[question.id] = good
        right[question.category] += good
        asked[question.category] += 1
        words.append(context.words)
    by_category = {c: (right[c], asked[c]) for c in CATEGORIES}
    return Result(complete, by_category, round(sum(words) / len(words)))


def compare(kb: KnowledgeBase, which: str = "tuning") -> dict[str, Result]:
    return {p: evaluate(kb, p, which) for p in PIPELINES}


# --- embedding comparison -----------------------------------------------------


def _by_group(rank: Ranker) -> dict[str, Retrieval]:
    cases = load_retrieval_cases()
    return {
        g: evaluate_ranker(rank, [c for c in cases if c.group == g]) for g in GROUPS
    }


def _mean(runs: list[dict[str, Retrieval]]) -> dict[str, Retrieval]:
    def average(name: str, group: str) -> float:
        values: list[float] = [asdict(r[group])[name] for r in runs]
        return round(sum(values) / len(values), 3)

    return {
        g: Retrieval(average("hit_1", g), average("hit_3", g), average("mrr", g))
        for g in GROUPS
    }


def compare_embeddings() -> dict[str, dict[str, Retrieval]]:
    """Retrieval by query group. Trained rows are the mean of five seeds."""
    documents = load_documents()
    base = base_model(documents)
    base_rank = model_ranker(base, documents)

    def expanded(query: str) -> list[str]:
        extra = [plain for slang, plain in GLOSSARY.items() if slang in query.lower()]
        return base_rank(" ".join([query, *extra]))

    def trained(hard: bool) -> dict[str, Retrieval]:
        models = [tuned_model(hard=hard, seed=s) for s in SEEDS]
        return _mean([_by_group(model_ranker(m, documents)) for m in models])

    return {
        "bm25": _by_group(bm25_ranker(documents)),
        "base": _by_group(base_rank),
        "base + glossary": _by_group(expanded),
        "tuned": trained(hard=False),
        "tuned + hard negatives": trained(hard=True),
    }


def compare_dimensions() -> dict[str, dict[int, float]]:
    """MRR on taught slang when vectors are cut short, over five seeds."""
    documents = load_documents()
    out: dict[str, dict[int, float]] = {}
    for name, nested in (("tuned at full size", False), ("tuned at every size", True)):
        out[name] = {}
        for size in NESTED:
            runs = [
                _by_group(
                    model_ranker(tuned_model(nested=nested, seed=s), documents, size)
                )
                for s in SEEDS
            ]
            out[name][size] = _mean(runs)["taught"].mrr
    return out


def mixed_index() -> dict[str, float]:
    """Query with the tuned model against vectors made by the old one."""
    documents = load_documents()
    tuned = tuned_model()
    old = VectorIndex.build(base_model(documents), documents)
    relabelled = replace(old, version=tuned.version)  # skips the safety check
    cases = [c for c in load_retrieval_cases() if c.group == "taught"]

    def rank(query: str) -> list[str]:
        return [d for d, _ in relabelled.search(tuned, query, len(documents))]

    return {
        "old index, new query model": evaluate_ranker(rank, cases).mrr,
        "rebuilt index": evaluate_ranker(model_ranker(tuned, documents), cases).mrr,
    }


def sweep(
    rates: tuple[float, ...] = (0.02, 0.1, 0.4, 1.0, 2.0),
) -> dict[float, Retrieval]:
    """Choose the learning rate on training pairs held back for the purpose."""
    documents, pairs = load_documents(), load_pairs()
    held = pairs[::5]
    kept = [p for i, p in enumerate(pairs) if i % 5]
    cases = [
        RetrievalCase(id=f"d{i}", group="plain", query=p.query, relevant=p.positive)
        for i, p in enumerate(held)
    ]
    base = base_model(documents)
    out = {}
    for rate in rates:
        settings = load_settings().training.model_copy(update={"learning_rate": rate})
        examples = mine_hard_negatives(base, kept, documents, settings.hard_negatives)
        model, _ = train(base, examples, documents, settings)
        out[rate] = evaluate_ranker(model_ranker(model, documents, DIMENSIONS), cases)
    return out


def to_json(value: object) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False)
