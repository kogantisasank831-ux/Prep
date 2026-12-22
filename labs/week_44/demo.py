"""CLI for the Week 44 lab (offline, deterministic).

python -m labs.week_44.demo index                    # what each index holds and costs
python -m labs.week_44.demo resolve                  # three ways to merge names
python -m labs.week_44.demo ask q08 --pipeline graph
python -m labs.week_44.demo ask q13 --model base     # slang the base model can't link
python -m labs.week_44.demo compare                  # six pipelines, both models
python -m labs.week_44.demo compare --set heldout
python -m labs.week_44.demo tune                     # retrieval before and after training
python -m labs.week_44.demo sweep                    # choose the learning rate on dev pairs
python -m labs.week_44.demo dimensions               # shorter vectors
python -m labs.week_44.demo mixed                    # new query model, old index
python -m labs.week_44.demo update                   # one new incident, stale reports
python -m labs.week_44.demo access                   # what a summary can leak
python -m labs.week_44.demo smoke                    # everything, with assertions, for CI
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from dataclasses import asdict

from labs.week_44.corpus import Document, Question, load_documents, load_questions
from labs.week_44.evaluate import (
    compare,
    compare_dimensions,
    compare_embeddings,
    evaluate,
    mixed_index,
    score,
    sweep,
    to_json,
    tuned_model,
)
from labs.week_44.graph import Resolution, extract, modularity
from labs.week_44.reports import stale_reports
from labs.week_44.search import PIPELINES, KnowledgeBase, Pipeline

NEW_INCIDENT = Document(
    id="inc-125",
    kind="incident",
    title="INC-125 report",
    topic="hydraulic-leak",
    access="staff",
    text="INC-125: T21 at Low Fell stopped for 17 hours. The HP-14 hydraulic pump "
    "leaked during a cold start. Cause: seal wear.",
)
CLAIM = "240,000"


def _knowledge(model: str) -> KnowledgeBase:
    return KnowledgeBase(tuned_model() if model == "tuned" else None)


def index_payload() -> dict[str, object]:
    kb = KnowledgeBase()
    mentions: Counter[str] = Counter()
    for document in kb.documents:
        names = {m for r in extract(document) for m in (r.source, r.target)}
        mentions.update({kb.resolver.key(m) for m in names})
    repeated = sum(n > 1 for n in mentions.values())
    levels = [
        {
            "communities": len(groups),
            "modularity": modularity(kb.graph, groups),
            "report_words": sum(r.words for r in KnowledgeBase(report_level=i).reports),
        }
        for i, groups in enumerate(kb.levels)
    ]
    reports = sum(len(groups) for groups in kb.levels)
    return {
        "documents": len(kb.documents),
        "document_words": sum(d.words for d in kb.documents),
        "entities": len(kb.graph.types),
        "relations": len(kb.graph.edges),
        "levels_coarsest_first": levels,
        "model_calls_a_real_index_would_make": {
            "vector index": 0,
            "extraction, one per document": len(kb.documents),
            "merging descriptions, one per repeated entity": repeated,
            "reports, one per community": reports,
            "graph index total": len(kb.documents) + repeated + reports,
        },
    }


def resolve_payload() -> dict[str, object]:
    modes: tuple[Resolution, ...] = ("exact", "first-word", "typed")
    out: dict[str, object] = {}
    for mode in modes:
        kb = KnowledgeBase(tuned_model(), resolution=mode)
        causes = sorted(n for n, t in kb.graph.types.items() if t == "cause")
        kestrel = kb.answer("Which sites use pumps from Kestrel Hydraulics?", "graph")
        out[mode] = {
            "entities": len(kb.graph.types),
            "causes": len(causes),
            "seal wear stoppages": kb.count("What are the main causes?").totals,
            "global questions right from reports": evaluate(kb, "reports").by_category[
                "global"
            ],
            "sites that use Kestrel Hydraulics pumps": [
                s for s in kestrel.steps if s.startswith(("named", "path"))
            ],
        }
    return out


def _find(qid: str) -> Question:
    for which in ("tuning", "heldout"):
        for question in load_questions(which):
            if question.id == qid:
                return question
    raise SystemExit(f"unknown question {qid!r}")


def ask_payload(text: str, pipeline: Pipeline, model: str) -> dict[str, object]:
    known = _find(text) if text[1:].isdigit() and text[0] in "qh" else None
    question = known.question if known else text
    context = _knowledge(model).answer(question, pipeline)
    out: dict[str, object] = {"question": question, **asdict(context)}
    out["words"] = context.words
    if known is not None:
        out["complete"] = score(known, context)
    return out


def compare_payload(which: str) -> dict[str, object]:
    out: dict[str, object] = {}
    for model in ("base", "tuned"):
        out[model] = {
            name: {
                "complete": result.total,
                "of": len(result.complete),
                "by_category": {
                    k: f"{a}/{b}" for k, (a, b) in result.by_category.items()
                },
                "mean_words": result.mean_words,
                "missed": [q for q, good in result.complete.items() if not good],
            }
            for name, result in compare(_knowledge(model), which).items()
        }
    return out


def tune_payload() -> dict[str, object]:
    return {
        name: {group: asdict(result) for group, result in groups.items()}
        for name, groups in compare_embeddings().items()
    }


def update_payload() -> dict[str, object]:
    """Add one incident and see how much of each index has to be made again."""
    documents = load_documents()
    out: dict[str, object] = {"vectors to add": 1, "documents to extract": 1}
    for level, name in enumerate(("coarsest", "middle", "finest")):
        before = KnowledgeBase(documents=documents, report_level=level)
        after = KnowledgeBase(documents=[*documents, NEW_INCIDENT], report_level=level)
        stale = stale_reports(before.reports, after.reports)
        out[f"{name} reports to rewrite"] = f"{stale} of {len(after.reports)}"
    return out


def access_payload() -> dict[str, object]:
    """Follow a restricted fact through the graph for a reader who may not see it."""
    question = "Which company makes the seal in the HP-12 hydraulic pump?"
    staff = load_documents()
    readable = {d.text for d in staff}
    everything = load_documents(frozenset({"staff", "commercial"}))
    shared = KnowledgeBase(documents=everything).answer(question, "graph")
    shared.documents = [text for text in shared.documents if text in readable]
    separate = KnowledgeBase(documents=staff).answer(question, "graph")
    return {
        "one graph, documents filtered at the end": {
            "claim visible to staff": CLAIM in shared.text,
            "facts": shared.facts,
        },
        "graph built from staff documents": {
            "claim visible to staff": CLAIM in separate.text,
            "facts": separate.facts,
        },
    }


def smoke() -> dict[str, object]:
    index = index_payload()
    assert index["entities"] == 81 and index["relations"] == 120
    tuned, base = _knowledge("tuned"), _knowledge("base")
    results = compare(tuned)
    assert results["graph"].by_category["multi-hop"] == (6, 6)
    assert results["vector"].by_category["multi-hop"] == (0, 6)
    assert results["graph"].by_category["field-hop"] == (3, 3)
    assert evaluate(base, "graph").by_category["field-hop"] == (0, 3)
    assert results["reports"].by_category["global"] == (3, 4)
    assert results["table"].by_category["global"] == (4, 4)
    assert results["routed"].total == 18
    mixed = mixed_index()
    assert mixed["old index, new query model"] < mixed["rebuilt index"]
    leak = to_json(access_payload())
    assert leak.count('"claim visible to staff": true') == 1
    return {
        "status": "ok",
        "routed_complete": f"{results['routed'].total}/{len(results['routed'].complete)}",
        "mixed_index_mrr": mixed,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0] if __doc__ else ""
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in "index resolve tune sweep dimensions mixed update access smoke".split():
        sub.add_parser(name)
    ask = sub.add_parser("ask", help="show the context one question would get")
    ask.add_argument("text", help="a question id such as q08, or your own question")
    ask.add_argument("--pipeline", choices=PIPELINES, default="routed")
    ask.add_argument("--model", choices=("base", "tuned"), default="tuned")
    table = sub.add_parser("compare", help="all pipelines, both embedding models")
    table.add_argument("--set", choices=("tuning", "heldout"), default="tuning")
    args = parser.parse_args(argv)

    payload: object
    if args.command == "ask":
        payload = ask_payload(args.text, args.pipeline, args.model)
    elif args.command == "compare":
        payload = compare_payload(args.set)
    elif args.command == "sweep":
        payload = {str(rate): asdict(result) for rate, result in sweep().items()}
    else:
        payload = {
            "index": index_payload,
            "resolve": resolve_payload,
            "tune": tune_payload,
            "dimensions": compare_dimensions,
            "mixed": mixed_index,
            "update": update_payload,
            "access": access_payload,
            "smoke": smoke,
        }[args.command]()
    sys.stdout.write(to_json(payload) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
