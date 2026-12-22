"""Week 44: fine-tune a real embedding model on the lab's training pairs.

    python -m labs.week_44.real.finetune --out runs/w44
    python -m labs.week_44.real.finetune --out runs/w44 --epochs 0   # baseline only

Uses the same pairs, hard-negative rule and test questions as the offline lab.
A small model such as all-MiniLM-L6-v2 trains on a CPU. See ``requirements.txt``
in this folder for the versions this was checked with.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch
from datasets import Dataset
from sentence_transformers import (
    SentenceTransformer,
    SentenceTransformerTrainer,
    SentenceTransformerTrainingArguments,
)
from sentence_transformers.sentence_transformer.evaluation import (
    InformationRetrievalEvaluator,
)
from sentence_transformers.sentence_transformer.losses import (
    MatryoshkaLoss,
    MultipleNegativesRankingLoss,
)
from sentence_transformers.sentence_transformer.training_args import BatchSamplers

from labs.week_44.corpus import load_documents, load_pairs, load_retrieval_cases

GROUPS = ("taught", "untaught", "plain")


def passages() -> dict[str, str]:
    return {d.id: f"{d.title}. {d.text}" for d in load_documents()}


def evaluate(
    model: SentenceTransformer, size: int | None = None
) -> dict[str, dict[str, float]]:
    out = {}
    for group in GROUPS:
        cases = [c for c in load_retrieval_cases() if c.group == group]
        evaluator = InformationRetrievalEvaluator(
            queries={c.id: c.query for c in cases},
            corpus=passages(),
            relevant_docs={c.id: {c.relevant} for c in cases},
            accuracy_at_k=[1, 3],
            mrr_at_k=[10],
            truncate_dim=size,
            name=group,
        )
        scores = evaluator(model)
        out[group] = {
            "hit_1": round(scores[f"{group}_cosine_accuracy@1"], 3),
            "hit_3": round(scores[f"{group}_cosine_accuracy@3"], 3),
            "mrr": round(scores[f"{group}_cosine_mrr@10"], 3),
        }
    return out


def triplets(model: SentenceTransformer) -> Dataset:
    """Each pair plus its closest wrong document, skipping the same topic."""
    documents = load_documents()
    texts = passages()
    pairs = load_pairs()
    queries = model.encode([p.query for p in pairs], convert_to_tensor=True)
    corpus = model.encode([texts[d.id] for d in documents], convert_to_tensor=True)
    order = model.similarity(queries, corpus).argsort(descending=True)
    rows: dict[str, list[str]] = {"anchor": [], "positive": [], "negative": []}
    for pair, ranked in zip(pairs, order.tolist(), strict=True):
        negative = next(
            documents[i]
            for i in ranked
            if documents[i].id != pair.positive
            and (pair.topic is None or documents[i].topic != pair.topic)
        )
        rows["anchor"].append(pair.query)
        rows["positive"].append(texts[pair.positive])
        rows["negative"].append(texts[negative.id])
    return Dataset.from_dict(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="sentence-transformers/all-MiniLM-L6-v2")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=3e-5)
    parser.add_argument("--nested", type=int, nargs="*", help="e.g. 384 128 64")
    parser.add_argument("--seed", type=int, default=44)
    args = parser.parse_args()

    model = SentenceTransformer(args.model)
    results = {"base": evaluate(model)}
    if args.epochs:
        data = triplets(model)
        loss = MultipleNegativesRankingLoss(model)  # cosine similarity x 20
        if args.nested:
            loss = MatryoshkaLoss(model, loss, matryoshka_dims=args.nested)
        started = time.perf_counter()
        SentenceTransformerTrainer(
            model=model,
            args=SentenceTransformerTrainingArguments(
                output_dir=str(args.out / "checkpoints"),
                num_train_epochs=args.epochs,
                per_device_train_batch_size=args.batch_size,
                learning_rate=args.learning_rate,
                warmup_steps=0.1,
                batch_sampler=BatchSamplers.NO_DUPLICATES,
                fp16=torch.cuda.is_available(),
                save_strategy="no",
                report_to="none",
                seed=args.seed,
            ),
            train_dataset=data,
            loss=loss,
        ).train()
        results["seconds"] = round(time.perf_counter() - started, 1)
        results["tuned"] = evaluate(model)
        for size in args.nested or []:
            results[f"tuned, first {size} values"] = evaluate(model, size)
        model.save_pretrained(str(args.out / "model"))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
